---
title: "Android background work: WorkManager, jobs, alarms, and foreground services"
created: 2025-12-17
modified: 2026-11-07
type: deep-dive
area: android
confidence: high
cs-foundations: [process-lifecycle, power-management, scheduling, reliability, idempotency]
tags:
  - topic/android
  - topic/background-processing
  - type/deep-dive
  - level/advanced
related:
  - "[[android-overview]]"
  - "[[android-app-components]]"
  - "[[android-process-memory]]"
  - "[[android-threading]]"
  - "[[android-async-evolution]]"
  - "[[android-executors]]"
  - "[[android-service-internals]]"
  - "[[android-on-device-ai]]"
prerequisites:
  - "[[android-app-components]]"
  - "[[android-threading]]"
  - "[[android-activity-lifecycle]]"
reading_time: 27
difficulty: 6
---

# Android background work: WorkManager, jobs, alarms, and foreground services

Suppose a person edits a photo, presses **Upload**, and immediately leaves the app. A short, interruptible transfer can be a WorkManager request; for a qualifying long transfer directly started by the user on Android 14+, compare the UIDT contract below. Either way, it should resume when a suitable network is available, survive ordinary process death, and avoid creating a second copy if a retry follows an uncertain response. Now compare that with a navigation session: the user expects location updates and a visible, ongoing indication while the route is active. These are both “background work,” but they have different promises and should use different Android mechanisms.

The central design question is not “How can I keep my process alive?” Android owns process lifetime and may reclaim a process when it needs memory. Ask instead: **What work is owed to the user, when is it useful, what conditions must hold, and what should happen if the process disappears?** Choose a system API whose contract matches those answers. A coroutine is useful while its owning scope exists; it is not a durable job scheduler. A foreground service makes an ongoing, user-noticeable activity visible; it is not a way to evade background limits. WorkManager persists eligible deferrable work; it does not promise execution at a wall-clock deadline.

> **Prerequisites:** [[android-app-components]], [[android-activity-lifecycle]], [[android-process-memory]], and [[android-threading]]. For a related end-to-end example, see [[android-on-device-ai]]: downloading a model for later use is deferred persistent work, while generating a result for the screen currently open is foreground work.

## Choose the contract before the API

Start with a decision, not with a service class. “It must continue after the Activity closes” is not yet enough: does it need to happen eventually, remain visible while active, happen at a precise time, or transfer data because the user just asked it to?

```mermaid
flowchart TD
    A[What does the user expect?] --> B{Must it happen at a precise clock time?}
    B -->|Yes, and precision is core functionality| C[AlarmManager exact alarm<br/>with the required special access]
    B -->|No| D{Did the user explicitly start a transfer on Android 14+?}
    D -->|Yes| E[JobScheduler user-initiated data transfer]
    D -->|No| F{Must progress remain visible while ongoing?}
    F -->|Yes| G[Foreground service<br/>valid type, start context, notification]
    F -->|No| H{Must eligible work be retried or deferred persistently?}
    H -->|Yes| I[WorkManager<br/>constraints, retry, unique work]
    H -->|No| J[Coroutine / executor in the right lifecycle scope]
    K[Server event] --> L[Push delivery such as FCM,<br/>then handle a short event]
```

This tree is a guide, not an exemption table. Platform versions, target SDK, permissions, user action, and the exact task affect whether a mechanism is available. In particular, receiving a broadcast or push message does not grant a general right to start a long-running service. Treat the applicable API documentation and policy as part of the contract.

| Need | Typical fit | What it does **not** promise |
|---|---|---|
| Work tied to a visible screen or short interaction | Lifecycle-aware coroutine, executor, or another in-process mechanism | Survival after process death |
| Deferrable work that should be retried and rescheduled | WorkManager | An exact start time or uninterrupted execution |
| A currently active, user-noticeable activity | Foreground service (FGS), with a truthful type | Immunity from every limit or an indefinite runtime |
| A user-started upload/download on Android 14+ | JobScheduler user-initiated data transfer (UIDT), where its contract fits | A hidden generic job or immunity from cancellation |
| A user-facing event at a precise time | Exact `AlarmManager` alarm, only if precision is central | A generic periodic-work scheduler |
| A remote event | Push, commonly FCM, followed by appropriately bounded processing | Guaranteed immediate delivery or permission to do arbitrary work |

The useful connection to [[android-process-memory]] is process importance: foreground UI, visible components, and active services influence how the system prioritizes processes, but **process importance is not durable storage**. Store the work description and progress outside volatile process memory. The related OS idea is [[os-scheduling]]: the system arbitrates constrained resources; an app expresses eligibility and priority instead of controlling a private timer that overrides the scheduler. Android documents these boundaries in its [process lifecycle guidance](https://developer.android.com/guide/components/activities/process-lifecycle).

## Three different kinds of “survival”

These are often collapsed into one misleading claim that a task “runs in the background.” Keep them separate:

1. **Thread survival:** a thread continues while its process and runtime remain alive. The system can kill the process; a coroutine or `ExecutorService` does not preserve itself by existing.
2. **Work-record survival:** a scheduler can keep a request and arrange a later attempt after process death or reboot, subject to the API’s contract, constraints, and platform state. WorkManager is designed for this category.
3. **Effect correctness:** if an operation is attempted more than once, the outside world still ends in the intended state. This is the application’s responsibility—usually idempotency, a server-side idempotency key, a durable checkpoint, or reconciliation.

Surviving an ordinary process death is not the same as surviving force-stop, user cancellation, uninstall, cleared application data, invalid credentials, permanent failure, or a constraint that never becomes true. Schedulers cannot make a server accept a request, make a network appear, or promise that the user will not cancel work.

### A reliability model for retries

Consider a client that sends a payment request. The server processes the payment, but the response is lost. The worker cannot know whether the effect occurred; blindly repeating a non-idempotent request could charge twice. No Android scheduling policy can resolve that ambiguity. The client and service need an idempotency key or a queryable operation identifier. For a photo upload, a content hash plus a server-side “create if absent” operation can make retries safe. For a large file, persist the upload session and acknowledged byte range, then resume from the durable checkpoint.

This resembles distributed-systems delivery semantics: a scheduler may retry attempts, but “exactly once” across a phone, network, and server is not a consequence of unique work or a worker result. Design the **effect** to be idempotent and make the local record reflect acknowledged progress. See [[architecture-resilience-patterns]] and [[api-rest-deep-dive]] for retry and request-safety patterns.

## Doze and App Standby: why clocks are not yours to control

Android introduced power-management restrictions because independent timers, wakeups, scans, and network polls prevent the device from sleeping efficiently. [Doze](https://developer.android.com/training/monitoring-device-state/doze-standby) applies when the system considers the device idle under its power policy; [App Standby Buckets](https://developer.android.com/topic/performance/appstandby) apply restrictions to apps based on usage state and standby bucket. The system can defer network access, jobs, syncs, and alarms and batch eligible work into maintenance opportunities. Exact timing and eligibility depend on device state and platform policy. There is no portable “maintenance window every N minutes” schedule to build a product promise around.

Standby buckets such as `active`, `working_set`, `frequent`, `rare`, and `restricted` communicate a system assessment of app use. They affect scheduling opportunities and quotas, but the effective policy is not a universal fixed table of “X jobs per hour.” It changes with Android release, target SDK, exemptions, charging/idle state, user interaction, and sometimes device-maker behavior. Do not reproduce numeric quotas from a single experiment as platform guarantees.

The product implication is simple: if a sync can occur later, express its requirements as constraints and allow batching. If the user expects a notification of a server event, use an appropriate push strategy rather than polling every few minutes. If the user expects a precise alarm-clock event, that is a distinct, user-visible function with a special permission model and battery cost.

> **Counterexample:** A periodic timer in a service that wakes every 15 minutes is not a reliable workaround for deferred work. It consumes resources while alive, loses its state when the process is reclaimed, and still faces execution limits. Use periodic WorkManager only when the work is genuinely periodic and inexact; use an alarm only when time semantics require an alarm.

## WorkManager: persistent, deferrable work

WorkManager is Jetpack’s recommended API for [persistent, deferrable work](https://developer.android.com/develop/background-work/background-tasks/persistent) that should be scheduled and retried even when the app process is no longer alive. It stores work requests, applies constraints, observes their state, and delegates to a platform scheduler suitable for the device. “Persistent” describes the scheduling record, not a guarantee of immediate or uninterrupted execution. A request requiring unmetered network can remain blocked until that network is available; a user can stop the app; an attempt can fail permanently.

### A worker should have a small, explicit contract

For the photo example, store the photo in app-owned durable storage first. Pass a stable identifier—not an Activity, open stream, or large object—in `Data`. The worker loads current state, performs an idempotent upload, and records a server acknowledgment. This Kotlin example shows the worker’s shape; `PhotoRepository` represents application code that must implement the durable and idempotent behavior described above. A minimal Android project compiling this pattern is preserved in [the WorkManager example](../../../900-system/_audits/examples-2026-11-07/android-background-work/README.md); the build compiles and packages but does not execute against a device.

```kotlin
class UploadPhotoWorker(
    appContext: Context,
    params: WorkerParameters,
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        val photoId = inputData.getString(KEY_PHOTO_ID)
            ?: return Result.failure()

        return try {
            // The repository uses a stable idempotency key and persists the
            // server's acknowledgment before returning success.
            val uploaded = PhotoRepository(applicationContext)
                .uploadIfNeeded(photoId, idempotencyKey = photoId)

            if (uploaded) Result.success()
            else Result.retry()
        } catch (e: IOException) {
            // Retry only failures that may become successful later.
            Result.retry()
        } catch (e: AuthenticationException) {
            // A permanent/account-action failure should not loop forever.
            Result.failure()
        }
    }

    companion object {
        const val KEY_PHOTO_ID = "photo_id"
    }
}
```

Then describe **when** it is eligible. `NetworkType.CONNECTED` means a connected network is available; it does not mean Wi-Fi, unlimited data, or that the server is reachable. Add `UNMETERED` only when the product really should wait for an unmetered connection. Constraints narrow eligibility; they do not reserve a network for the worker.

```kotlin
val request = OneTimeWorkRequestBuilder<UploadPhotoWorker>()
    .setInputData(workDataOf(UploadPhotoWorker.KEY_PHOTO_ID to photoId))
    .setConstraints(
        Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build(),
    )
    .setBackoffCriteria(
        BackoffPolicy.EXPONENTIAL,
        WorkRequest.MIN_BACKOFF_MILLIS,
        TimeUnit.MILLISECONDS,
    )
    .build()

WorkManager.getInstance(context).enqueueUniqueWork(
    "upload-photo:$photoId",
    ExistingWorkPolicy.KEEP,
    request,
)
```

`KEEP` avoids enqueuing another unfinished request with the same unique name. It does **not** deduplicate server-side effects if the worker is retried. `REPLACE` cancels/replaces existing work; `APPEND` adds work after the existing chain, including failure semantics that should be chosen deliberately. A unique name is an application-level coordination key, not a lock across different names or a distributed transaction.

### Results, retry, and state

Workers return `Result.success()`, `Result.failure()`, or `Result.retry()`. Retry uses configured backoff; it is not a request to spin immediately. A worker should return `retry` for plausibly transient conditions and `failure` for terminal conditions that need user or application action. If upstream state can change, validate it on every attempt. Persist a meaningful checkpoint before acknowledging a stage so that a new worker instance can resume.

Work states include `ENQUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`, `BLOCKED`, and `CANCELLED`. A request may be delayed while constraints are unmet. A chain can express prerequisites, but the graph describes dependencies—not an exact execution time or a universal FIFO guarantee. Keep input/output payloads small; use a database or file for larger state. Observe work for UI status, but do not use an observer as the source of truth for critical server state.

Unique work solves a common enqueue race: two screens or app entry points may ask for the same logical sync. Choose `KEEP`, `REPLACE`, `APPEND`, or a related policy according to whether new intent should be ignored, supersede existing work, or follow it. This is distinct from idempotency: deduplicating scheduling requests cannot retract an HTTP operation already accepted by a remote service.

### Periodic and expedited work are not deadlines

Periodic WorkManager requests are intentionally inexact. The [minimum repeat interval](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work#schedule-periodic-work) is 15 minutes, and a flex interval can define a window in which the work is eligible. Battery saving, quotas, constraints, and system batching can move the actual execution later. Do not use it for an alarm clock, an exact reminder, or a promise such as “this runs at 09:00.” For one-time work, use a one-time request rather than encoding it as a periodic task.

[Expedited work](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work#schedule-expedited-work) requests higher priority for eligible, time-sensitive work, subject to quota. It is for short work that is important to the user now—not an escape hatch for indefinite processing. If quota is unavailable, choose explicitly whether WorkManager should fall back to ordinary work or drop the request. A long operation may need to show progress using an appropriate foreground mechanism or, for a directly user-started transfer on Android 14+, UIDT. The word “expedited” does not promise a particular start latency.

### Work chains: order dependencies, not magic reliability

Use a chain when one result must precede another: prepare a file, upload it, then update metadata. If the upload is retried, the later stage waits according to the chain’s policy. For independent files, parallel work may be appropriate, followed by a dependent aggregation step. Keep operations idempotent; a chain coordinates work requests but cannot create an atomic transaction spanning local disk and a remote server.

```mermaid
flowchart LR
    A[Read durable upload record] --> B[Prepare / checksum]
    B --> C[Upload chunk or object<br/>idempotent server operation]
    C --> D[Persist acknowledgment]
    D --> E[Notify UI / clean up]
    C -. transient network failure .-> F[Backoff and retry]
    F --> C
```

## Foreground services: visible ongoing work

Use an FGS only when the activity is noticeable to the user while it runs: for example, active navigation, media playback, a call, or a transfer the user is watching. Android’s [FGS overview](https://developer.android.com/develop/background-work/services/fgs) describes this visibility contract. An FGS increases process importance and displays an ongoing notification. It remains subject to background-start rules, type-specific requirements, user cancellation, process/system limits, and version-specific timeouts. It is not a generic “keep alive” switch.

On Android 8.0 (API 26)+, an app that starts an FGS using `startForegroundService()` must promote it with `startForeground()` within five seconds. Modern Android adds further requirements. For apps targeting API 31+, [background starts are generally restricted](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start) except for documented exemptions. For apps targeting API 34+, declare the appropriate FGS type and its type-specific permission, in addition to `FOREGROUND_SERVICE`; some types also require a runtime permission or an eligible while-in-use state. A manifest declaration alone does not make a background launch valid.

The type must match the real work. For example, navigation/location, media playback, data sync, and camera capture have distinct declarations and prerequisites. If a purpose-built scheduler exists, prefer it for deferrable work. Android 15 restricts starting a `dataSync` FGS from a `BOOT_COMPLETED` receiver for apps targeting API 35+, and applies time limits to some service types.

For apps targeting API 35+ on Android 15+, all `dataSync` FGS instances share up to six hours of background time in a rolling 24-hour period; `mediaProcessing` has a separate six-hour budget. When a limit is reached, `Service.onTimeout()` is called and the service must stop promptly. Bringing the app to the foreground resets the relevant timer as documented by Android. The `shortService` type has a much shorter timeout and stricter behavior; it is not a replacement for data sync. Treat these limits as lifecycle requirements: persist resumable state, handle timeout, and make the user-visible action stoppable.

### Foreground notification and permission nuance

An FGS requires a notification to communicate ongoing work. Android 13 introduced the runtime `POST_NOTIFICATIONS` permission for notifications, but [denying it does not by itself prevent an app from starting an FGS](https://developer.android.com/develop/ui/views/notifications/notification-permission#exemptions). The system still indicates FGS activity through system UI (including the active-app/task-manager surface), even when the notification is not shown in the notification drawer. Therefore, explain why a permission helps the user, request it in context when appropriate, and never assume a denied notification permission means the operation can be hidden.

> **Counterexample:** A nightly analytics sync is not user-noticeable merely because the developer wants it to finish quickly. Use deferrable work, batch events, and retry safely. An always-on service that wakes periodically to imitate a scheduler spends battery and still does not guarantee a deadline.

## User-initiated data transfer on Android 14+

Android 14 introduced JobScheduler’s user-initiated data transfer jobs for qualifying uploads and downloads that the user explicitly starts and expects to continue. This API supplies an appropriate system-managed execution model and user-visible progress surface. The current Android guide describes this API through `JobScheduler` directly; it does not document a Jetpack WorkManager wrapper for UIDT jobs. Declare the required job metadata and follow the documented notification/progress contract. It is designed for a directly user-initiated transfer, not periodic sync, silent prefetch, or a transfer that simply happens to be large.

The UIDT contract is exempt from App Standby Bucket quotas, but that does not mean “unlimited” or uncancellable. The system and user can stop work, constraints and job conditions matter, and the app must support stop/retry and persist progress. Where the task qualifies, prefer UIDT over a long-running WorkManager worker that would otherwise need an FGS. Work through the [UIDT stop and scheduling rules](https://developer.android.com/develop/background-work/background-tasks/uidt). WorkManager itself can run a long worker through an FGS on supported configurations, but doing so can consume job quota and requires a valid service type on newer Android targets.

## Alarms: use clock time only when clock time is the feature

An `AlarmManager` alarm is appropriate for a user-facing time event that should be triggered outside the process lifetime. Most apps should prefer an inexact alarm or WorkManager. Android’s [alarm guide](https://developer.android.com/develop/background-work/services/alarms) explains the exact/inexact distinction. On Android 12+ devices, `SCHEDULE_EXACT_ALARM` is the user-granted special-access option. Apps targeting API 33+ may instead declare `USE_EXACT_ALARM` only when their core use case qualifies; it is granted differently and is subject to Play policy. Check access and handle revocation before relying on `SCHEDULE_EXACT_ALARM`.

Use an exact alarm when precision is central to a core alarm-clock or calendar-style function—not merely to refresh a feed “on schedule.” Exact alarms are resource-intensive and intentionally harder to obtain. An inexact `set()` alarm is never delivered before its trigger time, but on Android 12+ it may be invoked within a system-defined window (commonly up to an hour) unless power restrictions such as Doze or Battery Saver defer it further. A `setWindow()` window targeted by Android 12+ apps is subject to a ten-minute minimum in the documented case. These are API guarantees and caveats, not a promise that all devices behave identically under all restrictions.

If the alarm’s receiver must perform more than a short action, use the receiver to schedule a job or WorkRequest. Do not perform network transfer in the receiver and assume it can run arbitrarily long. Also distinguish elapsed time from civil time: “in 30 minutes” and “at 7:30 local time” respond differently to reboot, time-zone changes, daylight-saving transitions, and clock edits. Store the intended semantic event and reschedule appropriately when required.

## Version timeline: which constraint changed?

| Platform milestone | Practical lesson |
|---|---|
| Android 6 (API 23) | Doze and App Standby defer background activity under power-saving conditions. Do not assume an alarm or network request wakes a sleeping device on your preferred schedule. |
| Android 7 (API 24) | Doze behavior broadened; manifest-declared implicit broadcasts were restricted. Use supported callbacks or scheduled work rather than waking every app on common system events. |
| Android 8 (API 26) | Background service starts and implicit broadcasts were limited; `startForegroundService()` has the five-second promotion requirement. Move deferrable work to a scheduler. |
| Android 9 (API 28) | App Standby buckets refined resource restrictions according to usage. Avoid hard-coding a quota table as if it were a stable app contract. |
| Android 12 (API 31) | Background FGS starts are restricted with specific exemptions; exact alarm access rules apply to relevant targets. |
| Android 13 (API 33) | Notification permission is runtime-controlled; exact alarm permission/use-case rules distinguish `SCHEDULE_EXACT_ALARM` and `USE_EXACT_ALARM`. |
| Android 14 (API 34) | Apps targeting API 34+ must declare FGS types and associated permissions as applicable. JobScheduler UIDT provides a contract for qualifying user-started transfers. |
| Android 15 (API 35) | `dataSync` and `mediaProcessing` FGS limits apply to target-35+ apps; `dataSync` FGS launch from `BOOT_COMPLETED` is restricted for those targets. |

Compatibility is often keyed to both the device OS and the app’s target SDK, not just the phone’s Android version. Read the behavior-change page for each platform release and test the target configurations your app supports. The table is a map for investigation, not an exhaustive list of every exception or later change.

## Test under the condition you claim to support

Do not validate deferred work only on a plugged-in emulator with an active screen. Test process death, device idle, network loss, constrained networks, retries, duplicate enqueue, user cancellation, app update/reboot where relevant, notification-permission denial, and API/target-SDK transitions. Android’s [Doze test procedure](https://developer.android.com/training/monitoring-device-state/doze-standby#testing_doze) is a starting point for device-level checks. Inject repositories and clocks so worker logic can be tested independently; use WorkManager’s testing library and test driver to control constraints and initial delays in unit/integration tests. Those tests verify your code path, not the OEM’s full scheduler policy.

On a development device, the official Doze testing flow uses `adb` to force idle and then restore the device. A representative sequence is:

```sh
adb shell dumpsys deviceidle force-idle
# Inspect the app's observable state and log the work result.
adb shell dumpsys deviceidle unforce
adb shell dumpsys deviceidle step
```

Use the documented test instructions for the OS version rather than treating a hand-run command as a production guarantee. For Android 15 FGS timeout behavior, Android’s compatibility flag can enable the test path on a compatible Android 15 device:

```sh
adb shell am compat enable FGS_INTRODUCE_TIME_LIMITS your.package.name
```

Also test the failure paths your data contract depends on. Kill the process after the server has accepted a request but before the client records the response. If retry causes a duplicate effect, fix idempotency/checkpointing rather than changing scheduler API. Observe WorkManager’s state and Android’s job/FGS diagnostics; do not infer correctness from a log line saying only “scheduled.”

### A compact scenario matrix

| Scenario | Expected design response |
|---|---|
| Photo upload waits for Wi-Fi | WorkManager request stays ineligible until its constraint is satisfied; it must not spin. |
| Network disappears mid-upload | Worker stops/fails/retries according to the API, resumes from durable state, and uses an idempotent server operation. |
| User taps “Cancel upload” | Cancel the corresponding unique work/UIDT job and persist the user’s choice so an app restart does not silently enqueue it again. |
| User leaves during a transfer they explicitly started | Use UIDT when its Android 14+ contract fits; otherwise choose a documented, valid visible-work API and handle stop conditions. |
| A reminder is due at 08:00 | Use an alarm only if exact clock-time behavior is central; otherwise use an inexact reminder and explain its timing semantics. |
| App receives a push while backgrounded | Process the message within its allowed path; schedule longer work instead of starting an unrestricted service. |
| One-time model download for a later offline session | Use WorkManager for eligible deferrable or interruptible downloads; assess UIDT for a qualifying longer transfer directly started by the user on Android 14+. In both cases, persist progress, support cancellation, and verify model integrity; see [[android-on-device-ai]]. |

## Common reasoning errors

### “The process is alive, therefore the work is safe”

False. Process liveness is temporary, and memory is volatile. Persist the job’s intent and checkpoint independently. A foreground process may be less likely to be killed, but that probability is not a completion guarantee.

### “Unique Work means exactly once”

False. Unique work helps coordinate enqueues under one application-defined name. Retries, process death after a remote commit, and multiple keys still require idempotent external effects.

### “A foreground service has no timeout”

False. It has a user-visibility purpose, launch constraints, type-specific permissions and requirements, user controls, and newer time budgets. A generic data-sync FGS is not exempt because it has a notification.

### “Periodic work runs every 15 minutes”

False. Fifteen minutes is the minimum repeat interval for periodic work. Actual execution is inexact and can be later due to constraints and system policy.

### “Exact alarms are just a more reliable WorkManager”

False. Alarms express time semantics, consume scarce resources, and have special access and policy conditions. WorkManager expresses deferred task eligibility and persistence. Select based on the user-facing contract.

## Further connections

- **Process and component lifecycle:** [[android-process-memory]], [[android-app-components]], [[android-activity-lifecycle]], and [[android-service-internals]] explain what an Android process and service are—and what they do not guarantee.
- **Concurrency:** [[android-threading]], [[android-async-evolution]], and [[android-executors]] explain in-process execution. Background scheduling is a different layer from thread management.
- **Networking and server correctness:** [[android-networking]], [[architecture-resilience-patterns]], and [[api-rest-deep-dive]] connect OS retries to HTTP failure ambiguity and safe repeated operations.
- **Data and offline operation:** [[android-data-persistence]], [[android-room-deep-dive]], and [[android-on-device-ai]] show how durable records, files, and model downloads make scheduled work resumable.
- **Push:** [[android-firebase-platform]] helps distinguish event-driven delivery from polling. Push delivery itself is not an exact-time guarantee.

## Check your understanding

1. A worker uploads a document, receives a timeout, and retries. How can you avoid creating two remote documents if the first request succeeded but its response was lost?
2. Why is a 15-minute periodic request not a valid way to promise a reminder at exactly 09:00?
3. A person taps “Download for offline use,” then closes the screen. What data must be durable before work starts, and how will cancellation and integrity checks work?
4. What extra evidence would you need before choosing an FGS instead of WorkManager for an upload?
5. Why does a unique WorkManager name not make a database update and remote API call one atomic transaction?

## References and source notes

Platform contracts and version behavior were checked against first-party Android documentation on 2026-11-06. The source cache and per-URL receipts are preserved under `900-system/_audits/source-cache-2026-11-06/android-background-work/`.

1. [Optimize for Doze and App Standby](https://developer.android.com/training/monitoring-device-state/doze-standby)
2. [App Standby Buckets](https://developer.android.com/topic/performance/appstandby)
3. [Background Execution Limits (Android 8)](https://developer.android.com/about/versions/oreo/background)
4. [Persistent work with WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent)
5. [Define work requests, periodic and expedited work](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work)
6. [Manage and uniquely name work](https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/manage-work)
7. [Chain work](https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/chain-work)
8. [Long-running workers and foreground execution](https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/long-running)
9. [Foreground services overview](https://developer.android.com/develop/background-work/services/fgs)
10. [Launch a foreground service](https://developer.android.com/develop/background-work/services/fgs/launch)
11. [Restrictions on starting foreground services from the background](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)
12. [Foreground service types and permissions](https://developer.android.com/develop/background-work/services/fgs/service-types)
13. [Foreground service timeouts](https://developer.android.com/develop/background-work/services/fgs/timeout)
14. [Alarms and exact-alarm access](https://developer.android.com/develop/background-work/services/alarms)
15. [User-initiated data transfers](https://developer.android.com/develop/background-work/background-tasks/uidt)
16. [Android 15 foreground-service behavior changes](https://developer.android.com/about/versions/15/changes/foreground-service-types)
17. [Optimize battery use for background work](https://developer.android.com/develop/background-work/background-tasks/optimize-battery)
18. [Broadcasts and background limits](https://developer.android.com/develop/background-work/background-tasks/broadcasts)
19. [Android process lifecycle](https://developer.android.com/guide/components/activities/process-lifecycle)
20. [Notification permission and FGS exemptions](https://developer.android.com/develop/ui/views/notifications/notification-permission#exemptions)

The legacy `.../persistent/how-to/define-work`, `.../how-to/testing-worker-impl`, old exact-alarm route, and older version-change paths returned 404 during the check. They are not cited; current links above replace them. The [Android 16 behavior-change reference](https://developer.android.com/about/versions/16/behavior-changes-16) was inspected, but no Android 16 scheduler rule was added here beyond what that page documents. Platform behavior evolves: recheck official docs when raising `targetSdk` or changing service types.
