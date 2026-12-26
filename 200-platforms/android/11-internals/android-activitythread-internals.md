---
title: "ActivityThread: lifecycle dispatch inside an Android app process"
aliases:
  - "ActivityThread: внутри процесса Android-приложения"
created: 2026-02-19
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
tags:
  - topic/android
  - topic/activitythread
  - topic/internals
  - type/deep-dive
  - level/expert
related:
  - "[[android-activity-lifecycle]]"
  - "[[android-handler-looper]]"
  - "[[android-binder-ipc]]"
  - "[[android-system-services]]"
  - "[[android-context-internals]]"
  - "[[android-boot-process]]"
  - "[[android-app-startup-performance]]"
  - "[[android-service-internals]]"
  - "[[android-architecture]]"
cs-foundations: [event-loop, process-model, ipc, lifecycle, state-restoration]
prerequisites:
  - "[[android-architecture]]"
  - "[[android-handler-looper]]"
  - "[[android-binder-ipc]]"
  - "[[android-system-services]]"
reading_time: 21
difficulty: 8
---

# `ActivityThread`: lifecycle dispatch inside an Android app process

`ActivityThread` is not a `Thread`. It is an internal framework object created inside an app process. It connects the process to Android's system side, receives lifecycle and configuration work through its `ApplicationThread` Binder endpoint, and arranges for much of that work to run on the process's main Looper. That is why `onCreate()` is an Activity callback—not the first code executed after the process starts—and why a Binder request can be received on one thread but delivered to application code on another.

This chapter follows three separate events that are often collapsed into a single “launch”: the system decides to launch or resume a component, the app process performs lifecycle work, and the UI eventually draws and presents a frame. It also separates configuration recreation from process death. These distinctions let you debug lifecycle behavior without relying on a memorized twelve-step call chain.

## First, separate the names

| Name | Where it lives | What it does |
|---|---|---|
| `ActivityThread` | App process | Maintains client-side process state and dispatches framework operations. Despite the name, it is not a Java `Thread`. |
| Main thread / UI thread | App process | Runs the main `Looper` and most Activity lifecycle callbacks and UI work. |
| `ApplicationThread` | App process, as a Binder stub | Receives system-side callbacks through the `IApplicationThread` interface and forwards transaction work into the client framework. |
| `ActivityTaskManagerService` / `ActivityManagerService` | System side, commonly `system_server` | Coordinates task/activity policy and process lifecycle work. Exact collaboration varies by Android build and launch path. |
| `ClientTransaction` / `TransactionExecutor` | App process framework | Represents and dispatches grouped client callbacks and lifecycle requests. “Transaction” here does not promise database-style atomicity. |
| `ActivityClientRecord` | App process framework | Internal client bookkeeping for an Activity token, intent, callbacks, and related state. It is not the server's `ActivityRecord`. |
| `Instrumentation` | App process framework/test environment | Provides hooks used by framework startup and instrumentation-based tests. It is not a general AOP layer around every callback. |

The current [AOSP `ActivityThread` source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/ActivityThread.java) is useful for studying implementation details. The public [Activity lifecycle guide](https://developer.android.com/guide/components/activities/activity-lifecycle) defines the app-facing callback contract. Those are different kinds of evidence: the source explains one branch's internals; the guide describes behavior app developers can build against.

## The process main loop

After Zygote creates an app process, Android's runtime invokes `ActivityThread.main()`. The method prepares the main `Looper`, creates the `ActivityThread` object, attaches the process to system-side management, obtains the framework's main handler, and enters the message loop. In current AOSP, the relevant path is visible in `ActivityThread.main()` and `attach()`; it is an implementation path, not a promise that every process type has identical startup work. [[android-boot-process]] traces the earlier device and Zygote startup stages.

The main loop is a queue, not a background worker pool. It serially runs callbacks and other work scheduled for that process's main thread. Long disk I/O, waits, or CPU-heavy work there can delay input and drawing. A lifecycle callback's completion does not guarantee that a frame has already been composed or presented. See [[android-handler-looper]] for the event loop, queue, and thread-affinity foundations.

A useful simplified picture is:

```mermaid
flowchart LR
    System[System-side activity/process policy] -->|Binder transaction| Stub[ApplicationThread Binder stub]
    Stub -->|schedule client transaction| Queue[ActivityThread main Handler and queue]
    Queue --> Executor[TransactionExecutor]
    Executor --> Instrumentation[Instrumentation and framework callbacks]
    Instrumentation --> Activity[Application Activity callbacks]
    Activity --> Draw[App measures and draws]
    Draw --> Present[Window/display pipeline presents a frame]
```

This diagram describes the common main-thread lifecycle route, not every callback or every Binder method. Some framework operations use other dispatch paths; a callback may be asynchronous; and drawing/presentation crosses into additional window and compositor components. A Binder stub receiving a method does not mean that user `onCreate()` is running on a Binder thread.

## From the system request to an Activity callback

For a cold launch, task/activity policy may ask system-side process management to create the app process. Zygote forks it, the app's entry point initializes the framework, and the process registers its application-thread endpoint. The system then sends client work. If the process already exists, process creation is skipped. If an existing task or Activity can be reused, another path may apply. Permissions, users, display state, launch mode, and the exact release affect the details.

Current AOSP represents many client lifecycle requests with `ClientTransaction` and transaction items. The system-side launch coordinator is part of `ActivityTaskManager` implementation; the app-side `ApplicationThread` receives transaction callbacks, and `TransactionExecutor` invokes the appropriate client work. Sources: [AOSP `ActivityTaskSupervisor`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/wm/ActivityTaskSupervisor.java), [`IApplicationThread.aidl`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/IApplicationThread.aidl), [client transaction dispatch](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/ClientTransactionHandler.java), [AOSP `ClientTransaction`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/servertransaction/ClientTransaction.java), and [AOSP `TransactionExecutor`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/servertransaction/TransactionExecutor.java).

```mermaid
flowchart LR
    Intent[App or launcher requests Activity] --> Policy[Task and Activity policy]
    Policy -->|existing process| AppThread[AppThread receives lifecycle work]
    Policy -->|new process required| Process[System coordinates process start]
    Process --> Zygote[Zygote forks app process]
    Zygote --> Bind[Process binds Application and providers]
    Bind --> AppThread
    AppThread --> Main[Main Looper dispatches callbacks]
    Main --> Activity[Activity creates or resumes]
    Activity --> Frame[App draws; frame presentation follows]
```

**Counterexample:** saying “`startActivity()` calls AMS, checks permissions in PMS, starts Zygote, then calls `onCreate()` in exactly twelve steps” confuses one possible cold path with a platform contract. A warm process does not need a Zygote fork; an existing task can take a different route; and successful Activity creation does not mean the first frame is visible. The number of services visited is not a reliable diagnostic shortcut. For the system-side owner boundaries, see [[android-system-services]]; for rendering and launch measurement, see [[android-app-startup-performance]] and [[android-window-system]].

### A transaction is a dispatch unit, not an atomic commit

A `ClientTransaction` can contain callback items plus a requested lifecycle state. For instance, a launch item can ask the client to create an Activity, while a lifecycle request can later bring it to the state needed by the task policy. The executor considers the Activity's current state and the requested state; it can perform required intermediate operations rather than replaying a single fixed list. The exact callbacks and transaction grouping depend on the source revision and scenario.

`TransactionExecutor` executes callbacks and reconciles lifecycle state using the current client state. The sequence helps coordinate work, but “transaction” does not mean that all operations are indivisible, that all side effects roll back if one callback throws, or that every possible lifecycle path invokes every callback exactly once. A callback can be delivered in a later queue turn, fail, or be followed by another system decision. This differs from a database transaction with commit/rollback semantics: if `onCreate()` writes to a file and then throws, Android does not undo that file write because the framework transaction failed.

The lifecycle API is best understood as callbacks describing changes in visibility, interaction, and ownership—not as an application-controlled finite-state machine with one universal path. An Activity can pause and resume without being destroyed; multi-window and top-resumed behavior adds distinctions; a configuration change may recreate it; and process death can end the process without delivering `onDestroy()`. Follow the [public lifecycle documentation](https://developer.android.com/guide/components/activities/activity-lifecycle), then inspect the release-matched `TransactionExecutor` only when an implementation question remains.

For example, a user can open a second Activity and later return to the first. The first may have received `onPause()` and `onStop()` but remain in memory; returning can bring that same instance back through `onRestart()`/`onStart()`/`onResume()` without another `onCreate()`. In split-screen or multi-window, “visible” and “top resumed” are not identical. Do not infer the Activity's in-memory identity from its visible state alone. Conversely, if the app process was killed, the system may create a new `ActivityThread` and new Activity objects. The restored screen may look similar, but it is not the old Java object continuing after a pause.

A helpful way to read an AOSP trace is to record two things before you map callbacks: the client's current lifecycle state and the state requested by the system. `TransactionExecutor` uses that context to determine the needed path for the current request. Do not turn one source branch's callback sequence into an app rule such as “every resume must be preceded immediately by a fresh create.” The public callbacks describe lifecycle transitions; internal transaction items explain how one implementation schedules them.

## Process bind and application initialization

`ActivityThread.handleBindApplication()` establishes process-level application state, including the app class loader, instrumentation configuration, the `Application` instance, providers, and other process-local components. The ordering matters: ContentProviders can be installed and have `onCreate()` invoked before `Application.onCreate()`. The exact initialization path depends on manifest declarations, startup providers, process configuration, and Android release. Current AOSP source in `ActivityThread` shows the implementation; the public [ContentProvider guide](https://developer.android.com/guide/topics/providers/content-providers) describes the component contract.

At a useful level of detail, startup attaches the application context and process metadata, creates the `Application` object, installs declared providers, and then invokes the application callback before normal Activity launch work proceeds. “The `Application` object exists” and “`Application.onCreate()` has run” are therefore separate milestones. Startup libraries that register providers may participate in this path, so check their initialization order and cost rather than assuming all setup begins in your own `Application` subclass.

This explains a common startup surprise. If a provider performs synchronous database migration, network access, or expensive dependency construction in `onCreate()`, it may delay app startup before the developer's `Application.onCreate()` log appears. The log ordering is evidence about startup order, not proof that the framework skipped application initialization. Keep provider initialization minimal and move deferrable work to a deliberate lifecycle or background-work boundary.

```mermaid
flowchart LR
    Fork[Zygote creates app process] --> Main[ActivityThread initializes main loop]
    Main --> Bind[System sends bind application data]
    Bind --> App[Framework creates Application instance]
    App --> Providers[Declared providers are installed]
    Providers --> AppCallback[Application.onCreate callback]
    AppCallback --> ActivityCallback[Later Activity lifecycle callbacks]
```

Treat the arrows as a simplified current framework path. A provider is not a universal dependency-injection hook, and initialization order across libraries or AndroidX startup components should be verified in that library's documentation and source.

## Configuration recreation and `ViewModel`

A configuration change can affect resources and layout—for example, window size, locale, font scale, or orientation. Depending on the app's manifest handling and the change, Android may deliver a configuration update or destroy and recreate an Activity. The [runtime changes guide](https://developer.android.com/guide/topics/resources/runtime-changes) explains the app-facing behavior.

When an Activity is recreated for a configuration change, a `ViewModel` can remain associated with the logical UI owner through the non-configuration retention path. That is not the same as keeping the old Activity instance alive. The old Activity must release view references; the new Activity creates new views and reconnects to the retained `ViewModel`. A `ViewModel` is not a durable database and does not survive process death merely because its class is still available. See the [ViewModel guide](https://developer.android.com/topic/libraries/architecture/viewmodel).

`ActivityClientRecord` and `Activity` implementation details have changed over time. In current source, non-configuration state is passed through framework records and the Activity's non-configuration instance mechanism; do not teach “ActivityClientRecord stores ViewModelStore” as a stable public rule. An app should depend on the `ViewModel` contract, not internal record fields.

### Client record is bookkeeping, not durable state

In current AOSP, the process-side Activity records are organized around Activity tokens and client objects. A record can associate a token with an Activity instance, intent, pending results, configuration, and lifecycle bookkeeping. The token lets framework code correlate a Binder-delivered command with the right local Activity; it is not a database primary key and is not an app-owned persistence mechanism. The server maintains its own Activity/task records and sends commands addressed to the client-side token.

That separation explains a common trap: both the system and the app process track aspects of an Activity, but neither record is the durable source of truth for user data. After process death, the old `ActivityClientRecord` and `Activity` objects are gone. When restoration occurs, new client-side objects are built and the app receives whatever saved state the framework retained. Persist important work in a repository or database, then use the bundle as a compact hint for rebuilding the current screen.

## Process death is different from recreation

Android may kill a background process to reclaim memory, as described in the [process lifecycle guide](https://developer.android.com/guide/components/activities/process-lifecycle). The app does not receive a last-chance callback for every kill, so `onDestroy()` is not a persistence hook. A stopped Activity may have had an opportunity to save a small amount of reconstructible UI state, but process death, task removal, force-stop, and device restart are distinct events with different restoration behavior.

The [state-saving guide](https://developer.android.com/topic/libraries/architecture/saving-states) recommends separating small transient UI state from persistent application data. `onSaveInstanceState()` and [`SavedStateHandle`](https://developer.android.com/topic/libraries/architecture/viewmodel-savedstate) help restore lightweight state when the framework recreates an owner. They are not a substitute for a database or durable file for user-authored or business-critical data. State restoration is conditional: an app must write the state, the system must retain an appropriate task/restoration context, and the serialized payload must fit the IPC/state mechanism.

A practical ownership split is:

| State | Appropriate owner | Example |
|---|---|---|
| View construction and references | Current Activity/view lifecycle | `View`, adapter, window, binding; rebuild them after recreation. |
| Small transient UI state | Saved state or `SavedStateHandle` | Selected tab, scroll position, current search query. |
| Screen/business state that must survive process death | Repository and durable storage | Draft message, completed order, downloaded-file metadata. |
| Configuration-retained in-memory work | `ViewModel` where appropriate | A screen's current model while an Activity is recreated. |

A saved-state `Bundle` travels through framework mechanisms and has practical size limits. Android documents `TransactionTooLargeException` when an IPC transaction cannot fit in the available Binder transaction buffer; the often-quoted 1 MiB is a shared buffer size in current documentation, not a safe per-Activity budget. Multiple transactions share constrained space, and exact implementation details can change. Store identifiers and small values, then reload larger content from a repository. See the [exception reference](https://developer.android.com/reference/android/os/TransactionTooLargeException) and public [`onSaveInstanceState()` contract](<https://developer.android.com/reference/android/app/Activity#onSaveInstanceState(android.os.Bundle)>).

### A small, compile-checked state example

```java
import android.app.Activity;
import android.os.Bundle;

public final class SearchActivity extends Activity {
    private String query = "";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState != null) {
            query = savedInstanceState.getString("query", "");
        }
        // Build the view and connect it to query; listeners should update query.
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        outState.putString("query", query);
        super.onSaveInstanceState(outState);
    }
}
```

This example demonstrates a small reconstructible value, not a guarantee that Android calls `onSaveInstanceState()` before every process death. It was compiled against Android API 35 SDK stubs; it was not launched on an emulator/device. For critical user data, persist changes when they occur instead of waiting for a lifecycle callback. The [`Activity.onSaveInstanceState()` reference](<https://developer.android.com/reference/android/app/Activity#onSaveInstanceState(android.os.Bundle)>) documents when the callback participates in framework state saving.

A counterexample makes the boundary clear: suppose an Activity edits a long note, and `query` is the only value written to saved state. If the process exits, the search query may be restored while the note edits disappear. The bundle restored the view's navigation context, not the note's source-of-truth data. Persist the note through the repository as the user edits or saves it; restore the selected note identifier and transient cursor position separately.

## `Instrumentation`: useful hook, limited claim

`Instrumentation` participates in framework-controlled process startup and provides APIs used by instrumentation tests. Android's public [`Instrumentation` reference](https://developer.android.com/reference/android/app/Instrumentation) defines the API; the [instrumented-test guide](https://developer.android.com/training/testing/instrumented-tests) explains the test process and runner. Test frameworks can coordinate Activity operations and wait for app idleness according to their own contracts.

It is misleading to describe Instrumentation as an AOP system that intercepts every method or as the universal mechanism behind all UI tests. A test runner may install or subclass it, and AndroidX test libraries add their own layers. The fact that an instrumentation test can launch an Activity does not mean production code should call internal instrumentation hooks or assume that every callback is observed by a test.

## Read the implementation by asking a concrete question

The main internal roles can be checked in the current official sources:

- [`ActivityThread.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/ActivityThread.java) — process startup, `ApplicationThread`, main handler, provider setup, client records, and Activity dispatch.
- [`ClientTransactionHandler.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/ClientTransactionHandler.java) — app-side transaction handler contract.
- [`IApplicationThread.aidl`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/IApplicationThread.aidl) — Binder-facing client-process interface.
- [`ClientTransaction.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/servertransaction/ClientTransaction.java) and [`TransactionExecutor.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/servertransaction/TransactionExecutor.java) — transaction container and callback/state sequencing.
- [`LaunchActivityItem.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/servertransaction/LaunchActivityItem.java) — launch callback item.
- [`Activity.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/Activity.java) — lifecycle, saved-state, and non-configuration behavior.
- [`Instrumentation.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/Instrumentation.java) — framework instrumentation implementation.
- [`ActivityTaskSupervisor.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/wm/ActivityTaskSupervisor.java) — server-side Activity launch coordination.

These links track the AOSP `refs/heads/main` snapshot retrieved on 2026-11-06. They are moving implementation links, not API guarantees or a source snapshot for every shipping device. The local source manifest records each retrieval and hash.

## Debugging checklist

When a callback seems late or absent, start with evidence rather than assuming “ActivityThread is stuck”:

1. Record the device/build, process, task, Activity state, window mode, and exact user action.
2. Check whether the process already existed. A cold process start includes bind/provider/application setup that a warm Activity resume does not.
3. Inspect the main thread: is it doing CPU work, waiting for I/O, blocked in a Binder call, or waiting on a lock? A Binder call is a possible wait site, not proof that Binder is the root cause. See the [Handler reference](https://developer.android.com/reference/android/os/Handler), [Looper reference](https://developer.android.com/reference/android/os/Looper), and [[android-binder-ipc]].
4. Separate server-side task policy from app-side callback execution. A request accepted by the system does not prove that `onCreate()` ran.
5. Separate Activity creation from a submitted draw and a presented frame. Use startup/system traces when the symptom is visual latency; see [[android-app-startup-performance]].
6. For a recreation, compare the old and new Activity identities and inspect the configuration. For suspected process death, verify process identity and durable-state restoration instead of expecting `onDestroy()`.
7. Keep the saved-state payload small. A `TransactionTooLargeException` points to an oversized transaction; it does not prove which application field alone exceeded the shared buffer.

## Check your mental model

- **A provider logs before `Application.onCreate()`.** This can follow the framework's provider installation order. Which provider is doing synchronous work, and can it be moved behind a deliberate startup boundary?
- **A rotation creates a new Activity but the screen model remains.** That is compatible with ViewModel retention across configuration change. Which objects must still be recreated because they belong to the old view/window?
- **An app is reopened after memory pressure.** A new process can reconstruct a task from saved state, but only durable storage can be relied on for critical data. Which state is a cache, and which state must not be lost?
- **A callback appears on a Binder thread in a trace.** Which layer received the transaction, and where is application lifecycle work dispatched? Verify the current implementation rather than moving all callbacks manually.

These contrasts are more useful than memorizing a callback list because they distinguish lifecycle, threading, ownership, and persistence—the four dimensions most often conflated in bug reports.

## Connections

- [[android-handler-looper]] — the main event loop and the thread on which lifecycle work is normally dispatched.
- [[android-binder-ipc]] — the process boundary, Binder threading, identity, and failure semantics.
- [[android-system-services]] — system-side task and process ownership.
- [[android-activity-lifecycle]] — the public callback contract and app-facing state.
- [[android-context-internals]] — construction of Activity/application contexts.
- [[android-boot-process]] — Zygote and process startup before `ActivityThread.main()`.
- [[android-app-startup-performance]] — process start, app initialization, first draw, and frame measurement.
- [[android-service-internals]] — service component lifecycle inside the process.
- [[android-architecture]] — the larger framework/runtime/kernel map.

The core discipline is to ask four questions separately: **who requested the work, which process owns the decision, which thread runs the app callback, and where the state lives if the process disappears?** Once those answers are explicit, lifecycle traces become interpretable instead of looking like magic.
