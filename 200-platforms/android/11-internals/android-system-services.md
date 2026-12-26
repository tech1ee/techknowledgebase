---
title: "Android system services and system_server: AMS, ATMS, WMS, and package management"
aliases:
  - "System Server и системные сервисы Android: AMS, WMS, PMS"
created: 2026-02-19
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
tags:
  - topic/android
  - topic/system-services
  - topic/internals
  - type/deep-dive
  - level/expert
related:
  - "[[android-binder-ipc]]"
  - "[[android-boot-process]]"
  - "[[android-activitythread-internals]]"
  - "[[android-kernel-extensions]]"
  - "[[android-architecture]]"
  - "[[android-process-memory]]"
  - "[[android-handler-looper]]"
  - "[[android-window-system]]"
  - "[[android-service-internals]]"
  - "[[android-app-components]]"
  - "[[android-broadcast-internals]]"
  - "[[android-intent-internals]]"
cs-foundations: [ipc, process-model, resource-management, security-model, event-driven]
prerequisites:
  - "[[android-binder-ipc]]"
  - "[[android-boot-process]]"
  - "[[android-architecture]]"
reading_time: 24
difficulty: 9
---

# Android system services and `system_server`: AMS, ATMS, WMS, and package management

Suppose an app asks Android to launch an Activity. The app does not directly create a window, choose a process, inspect every installed package, and schedule its own lifecycle callback. It submits a request through framework code. System components validate and coordinate the work, the app process receives a lifecycle transaction, and the display stack eventually presents a frame. The path crosses ownership boundaries; it is not a fixed five-service call chain.

That distinction is the useful mental model for Android internals: **a framework API is a client contract, a system service owns part of the policy or state, Binder is one communication mechanism, and the responsible implementation may live in `system_server` or another process.** The exact collaborators and startup order vary by Android release and device. This chapter follows those boundaries so that a source-code tour does not turn into a false universal diagram.

## What counts as a system service?

A system service is a platform component that provides or enforces an operating-system capability, such as activity/task management, windows, package metadata, power policy, or notifications. “System service” describes a role, not a single Java base class or process location. Android framework services can be hosted inside `system_server`, in native daemons, in vendor processes, or in separately updated modules. They may communicate through Binder, local in-process interfaces, sockets, callbacks, or a combination of mechanisms. The [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview) explains the cross-process transport; it does not imply that every service call crosses Binder.

Several names that sound alike refer to different things:

| Name | Responsibility | Common confusion |
|---|---|---|
| `system_server` | A privileged framework process hosting many Java system services | It is not itself a single service and does not host every Android service. |
| A framework service, such as `ActivityManagerService` | Owns a part of framework policy/state and often exposes a Binder interface | Its class name, published Binder name, and app-facing API need not match. |
| `SystemServiceManager` | Starts and tracks services that use the framework's `SystemService` lifecycle within `system_server` | It is not the Binder service registry. |
| `ServiceManager` | Native/Java-facing Binder context manager used for service registration and lookup in relevant contexts | It does not start every daemon or own every service lifecycle. |
| `SystemServiceRegistry` | Maps app-facing `Context.getSystemService(...)` requests to client-side manager objects | A lookup does not necessarily mean a fresh Binder transaction. |
| `getSystemService()` | Public Android API for obtaining a typed or named framework manager | The returned manager is a client façade, not the privileged server object. |

The distinction between a server object and its client manager is a practical security boundary. An app can hold a `WindowManager` or `PowerManager` object without receiving the privileges of `system_server`; calls are checked by the API, server, permission/app-op policy, and sometimes the kernel. A manager may perform local setup, parcel data, call a Binder interface, or combine several mechanisms.

## Where services live and how they start

`system_server` is launched from the Zygote process during Android boot. The boot chapter traces that route in [[android-boot-process]]. Once the framework process starts, `SystemServer` initializes services and their dependencies. In current AOSP source, the startup code is organized into groups such as bootstrap, core, other, and APEX services, with work also occurring at boot phases and through deferred callbacks. That is evidence for the inspected AOSP branch, not a promise that every release, product, or OEM image uses the same list or ordering. See the current [AOSP `SystemServer` implementation](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/java/com/android/server/SystemServer.java).

A simplified dependency path looks like this:

```mermaid
flowchart LR
    Init[Android init launches Zygote] --> Zygote[Zygote forks system_server]
    Zygote --> SS[SystemServer initializes framework]
    SS --> SSM[SystemServiceManager starts managed services]
    SSM --> Phases[Services receive relevant boot-phase callbacks]
    Phases --> Ready[Some services become ready]
    Ready --> Clients[Apps use public framework APIs]
    Clients -->|Binder when the API needs remote work| Server[Owning service or separate process]
    Server --> Policy[Permission and state checks at the boundary]
```

The diagram is intentionally not a complete boot sequence. It omits native daemons, hardware services, vendor processes, asynchronous initialization, and services started by mechanisms other than `SystemServiceManager`. “`system_server` exists” does not mean that every service is ready; “a service registered” does not mean that every user, package, display, or storage domain is fully initialized.

`SystemServiceManager` invokes lifecycle methods on managed service objects and announces boot phases. A service may start other components, wait for dependencies, publish a Binder endpoint, register local interfaces, or defer some work. The exact pattern is visible in the [AOSP lifecycle manager](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/SystemServiceManager.java) and in individual services. AOSP source is valuable for understanding one implementation snapshot; public SDK documentation is the better contract for app behavior.

### Three registries, three questions

When debugging “the service is missing,” first ask which lookup is involved:

1. **Service startup:** Has the responsible component been initialized for this boot phase, user, or feature?
2. **Binder publication:** Has a process published the Binder endpoint under a name in the relevant Binder context?
3. **App-facing manager lookup:** Does this `Context` know how to create or fetch the public manager object for that API?

These steps can be related, but they are not interchangeable. `SystemServiceManager` manages a lifecycle; Binder `ServiceManager` publishes or retrieves handles; `SystemServiceRegistry` maps public API calls to manager fetchers. Treating all three as “the service registry” hides the failure boundary.

## The major framework owners

The service names below are useful entry points into AOSP. Responsibilities overlap at request boundaries, and some classes have been split or reorganized. Read the API contract and the implementation for the Android release you are diagnosing.

### Activity and task management: AMS and ATMS

`ActivityManagerService` (AMS) owns broad process and application lifecycle coordination, while `ActivityTaskManagerService` (ATMS) owns much of Activity/task/display transition policy in current AOSP. The split moved responsibilities that had accumulated in AMS into a more focused service. It did **not** make all Activity launching a two-object transaction or guarantee the same class boundary forever. See the current [AMS source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/am/ActivityManagerService.java) and [ATMS source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/wm/ActivityTaskManagerService.java).

A typical launch may involve client framework code, an ATMS entry point, task/display policy, package and permission checks where needed, process-start coordination through AMS and Zygote if the target process is absent, a callback/transaction to the app's `ApplicationThread`, and window/display work. A warm launch can reuse a process; an already-running task can take a different path; permission state, users, profiles, display mode, and launch options alter decisions. **Counterexample:** there is no rule that every `startActivity()` must call PackageManagerService, WindowManagerService, AMS, ATMS, and Zygote in that exact order. The owning code and branch conditions decide which collaborators are needed.

The client and server lifecycles also differ. `ActivityThread` runs in an app process and receives framework transactions; AMS/ATMS coordinate from system-side code. A client callback can be delayed or fail even when a server-side request returned. See [[android-activitythread-internals]] and [[android-app-startup-performance]].

### Process importance and reclamation

Android tracks process state and importance because memory is finite and many app processes may remain cached. AMS and `OomAdjuster` compute importance from current relationships and activities—such as visible UI, foreground work, service/provider bindings, and other platform state—and communicate relevant state to lower layers. The kernel's low-memory handling and Android's `lmkd` participate in reclaim decisions. Current AOSP's [OomAdjuster](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/am/OomAdjuster.java) shows implementation details; the [Android `lmkd` documentation](https://source.android.com/docs/core/perf/lmkd) describes the userspace low-memory daemon.

Do not memorize a table of fixed `oom_score_adj` values as an app-lifecycle contract. Values and mappings can change, and a process's state is not determined by its Java component type alone. The public [`RunningAppProcessInfo`](https://developer.android.com/reference/android/app/ActivityManager.RunningAppProcessInfo) documentation exposes limited process information and warns that some fields are only useful to system or diagnostic callers. Apps should design for process death and persist appropriate state rather than trying to control the system's ranking.

A foreground service changes user-visible execution policy and notification obligations; it is not a promise that the process cannot be killed or that arbitrary work may run indefinitely. Android places release-dependent restrictions on starting and running foreground services. Use the current [foreground-service guidance](https://developer.android.com/develop/background-work/services/fgs) and choose among foreground service, [JobScheduler](https://developer.android.com/reference/android/app/job/JobScheduler), [WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started), and user-initiated work according to the job's semantics. [[android-process-memory]] covers process importance and memory reclamation from the app perspective.

A useful counterexample is a music player that remains visible in Recents after the user swipes its task away. The task record is navigation history; it does not prove the process still exists, and task removal is not identical to force-stop or to a memory-pressure kill. If the user returns, Android may recreate the process and Activity from saved state and durable storage. Conversely, a process can remain alive after its Activity is no longer visible. When analyzing a bug, record task state and process state separately rather than inferring one from the other.

### Windows, displays, and input

`WindowManagerService` (WMS) coordinates window tokens, hierarchy, focus, visibility, transitions, layout, and interactions with display and input subsystems. Current AOSP implementation is available in [WindowManagerService](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/wm/WindowManagerService.java). WMS is not the pixel compositor: SurfaceFlinger composes layers, and input dispatch involves the input system. The responsibilities meet during drawing and interaction, but they are not one “window service.”

This helps diagnose symptoms by ownership. A window can exist in a hierarchy but fail to produce a visible frame because the app has not drawn, a surface is unavailable, composition is delayed, or the display is off. Input can be delayed by a blocked app main thread even when system-side window placement succeeded. For app-facing APIs and the broader display path see [[android-window-system]] and [[android-handler-looper]].

Window type, z-order, focusability, and touch behavior are API- and policy-constrained. An app cannot bypass overlay restrictions by choosing a magic window type. Overlay permissions, app-op state, target SDK, display area, multi-window mode, and system policy affect what is allowed. **Counterexample:** “my dialog is behind another window, so the app needs a larger z-order integer” is not a safe diagnosis; it may be a token, focus, lifecycle, or permission issue.

### Packages, permissions, and intent resolution

Package management is not a single boot-time scan followed by a static database. Package installation, update, parsing, user state, permission state, code paths, and visibility are managed through system-side components and storage. PackageManagerService (PMS) is a central implementation in current AOSP, but permission enforcement can involve the permission manager, AppOps, package state, user/profile state, and service-specific checks. See [PMS source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/pm/PackageManagerService.java) and Android's [permission overview](https://developer.android.com/guide/topics/permissions/overview).

A manifest declaration is not the same as a granted runtime permission. Some permissions are install-time, some require user consent, some are signature/privileged, and special access may be controlled through app-ops or settings. The API call and the protected operation may each enforce policy. The server must not trust a package name supplied by a client as proof of identity; Binder calling identity and permission checks matter. See [[android-binder-ipc]] for caller identity and authorization boundaries.

Think of authorization as a sequence of gates, not one Boolean stored in the manifest: package installation establishes declarations; the user or policy may grant a runtime permission; an app-op may separately allow or deny a sensitive operation; the service validates the Binder caller and resource ownership; and the kernel may constrain the final operation. Not every API uses every gate. A `SecurityException` is evidence that some boundary denied an operation, not proof that “PMS forgot the manifest entry.” Inspect the exact API's documentation and the relevant permission/app-op state on the device and user profile where the failure occurs.

Package visibility also means an app may not be allowed to enumerate every installed package. Intent resolution considers the intent, installed components, user/profile context, enabled state, exported status, permissions, and visibility rules. It may return no match, multiple candidates, or a system-selected handler. **Counterexample:** “PMS must return every installed app to every caller” contradicts least privilege and current package-visibility policy.

### Power and other resource services

Power management involves framework policy, kernel interfaces, hardware-specific components, and user/device state. `PowerManagerService` coordinates system behavior, while wake locks, idle modes, alarms, thermal constraints, and vendor power components have distinct contracts. Acquiring a wake lock is a request with a lifecycle and battery cost; it is not a way to pin an app process in memory. A screen-off device can continue selected work without implying that the app is foreground or immune to process death.

Other services—such as notification, alarm, connectivity, sensor, media, location, and job scheduling—have their own API surfaces and policy. Some are hosted in `system_server`; some have native or modular components; some work through more than one server. Ask “which component owns this state and what contract does the public API promise?” before drawing a process map. [[android-architecture]] and [[android-kernel-extensions]] connect framework ownership to Binder, HAL, kernel, SELinux, and memory pressure.

## Follow a request from app API to system owner

An app uses `Context.getSystemService(...)` to obtain a framework manager. Android's public [Context API](<https://developer.android.com/reference/android/content/Context#getSystemService(java.lang.Class)>) describes typed lookup. `SystemServiceRegistry` contains app-side fetchers, and `ContextImpl` supplies context-specific behavior in current AOSP. Some managers are cached for a context; some require specialized construction or context state. The exact `SystemServiceRegistry` implementation is in [AOSP source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/SystemServiceRegistry.java), and context lookup is in [ContextImpl](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/ContextImpl.java).

```java
import android.content.Context;
import android.view.WindowManager;

/** App-side example: obtain the public manager, not the privileged server. */
public final class WindowManagerAccess {
    private WindowManagerAccess() {}

    public static WindowManager requireWindowManager(Context context) {
        WindowManager manager = context.getSystemService(WindowManager.class);
        if (manager == null) {
            throw new IllegalStateException("WindowManager is unavailable in this context");
        }
        return manager;
    }
}
```

This small Java example shows the app-facing typed API and the nullable lookup boundary; it does not access the privileged `WindowManagerService` object directly. It was compiled against the Android SDK stubs, not run on a device. In real code, use the appropriate Activity or application context for the manager's lifecycle and verify API availability for the minimum supported SDK. Do not keep an Activity context in a long-lived singleton.

The manager may perform work locally before it reaches a remote endpoint. If the API uses Binder, the request is marshalled and dispatched on the target process's Binder threads; the service may call into other services or schedule asynchronous work. Binder's synchronous call behavior can block the caller, while `oneway` calls and callbacks have different completion semantics. A method returning does not universally mean “the visual result is already on screen” or “the requested job has finished.”

For one illustrative cold launch, follow the intent through the client framework, task/activity policy, process-start decision, app-thread transaction, window policy, app drawing, and composition. A warm process omits process creation; a launch that reuses an existing task may take a different branch; an Activity can be created before its first frame is presented. The diagram names ownership boundaries rather than promising method-by-method call order:

```mermaid
flowchart LR
    A[App requests launch] --> B[Client framework]
    B --> C[Activity and task policy]
    C -->|process already exists| E[Schedule app lifecycle work]
    C -->|process absent| D[Process start coordination]
    D --> F[Zygote starts app process]
    F --> E
    E --> G[App creates and draws UI]
    C --> H[Window and display policy]
    G --> I[Surface composition and frame presentation]
    H --> I
```

This is a teaching model, not a trace. To validate a real device path, capture the Android build fingerprint, launch mode, task state, process state, display mode, and a system/app trace. A source-code method name alone does not prove that a branch ran on that device.

### Trust and identity at the boundary

The kernel Binder driver supplies transaction identity to the server, but authorization remains an application-level policy. Services validate the caller, check permissions/app-ops and object ownership, validate arguments, and avoid holding locks across unsafe callbacks or long operations. A method that is safe for the system UID is not automatically safe for an app caller. If code clears Binder calling identity to make a privileged follow-up call, it must restore identity in a `finally`-equivalent scope and must not use the cleared identity to authorize the original request.

The broader principle applies outside Android: transport-level identity and domain authorization answer different questions. A valid connection says who invoked the boundary; it does not by itself prove that the caller may mutate this user's object. Compare the general service-boundary patterns in [[android-binder-ipc]] and [[android-service-internals]].

## Watchdog and failure recovery

Android includes watchdog mechanisms that monitor selected system-server threads, handlers, locks, and timing conditions. In the inspected AOSP branch, timeout defaults and checks are configurable and include hardware/build influences; they are not an invariant “60 seconds and reboot” API. On a suspected stall, a watchdog may collect diagnostics and trigger recovery behavior, but the response depends on the type of failure, build, and release. Read the current [Watchdog source](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/Watchdog.java) rather than applying a remembered constant.

A watchdog cannot prove that every subsystem is healthy. A service can return stale data, be slow without crossing a timeout, or fail outside a monitored path. Conversely, a long operation may be expected during a controlled boot phase. **Counterexample:** “I saw a watchdog log, so the framework always reboots exactly one minute after any blocked service” overstates both the trigger and the recovery policy.

## Diagnose by evidence, not by service-name guess

`dumpsys` asks a running service to print diagnostic state where the service implements a dump path and the caller has permission. Output is not a stable app API, and availability differs by service, Android release, user build, and privilege. The [dumpsys guide](https://developer.android.com/tools/dumpsys) shows the command form and examples. On a device you own and are authorized to inspect, start with a bounded question:

```bash
adb shell dumpsys -l
adb shell dumpsys activity
adb shell dumpsys window
adb shell dumpsys package com.example.app
adb shell dumpsys power
```

These commands ask for snapshots; they do not change system state. Their output can be large, permission-limited, or formatted differently on another build. Prefer targeted options documented for the service and capture a timestamp/build fingerprint when comparing results. `adb shell dumpsys activity` is a broad activity-system dump, not a universal process-kill explanation. `dumpsys package` reflects package-manager state, not necessarily every runtime permission or app-op decision at the instant of a later operation.

For an ANR, inspect the ANR trace and identify the blocked thread and wait chain; a system API call may be where the app is waiting, not the root cause. Android's [ANR guidance](https://developer.android.com/topic/performance/vitals/anr) explains main-thread responsiveness. A Binder call on the main thread can block, but “all calls through `getSystemService()` are IPC” is false: retrieving a cached manager is ordinarily local; a later manager operation may or may not call remotely. Move genuinely blocking work off the UI thread, but do not blindly move every API call to a worker: some APIs require a specific thread or lifecycle, and moving the call does not fix a server-side lock cycle.

For an app process that disappeared, correlate process state, memory pressure, user-visible importance, and system logs. Do not infer cause from a retained Recent-task card: task history and process lifetime are separate. For a slow launch, separate process start, app initialization, first draw, and presentation of a frame; use traces rather than guessing from service names. [[android-app-startup-performance]] gives a measurement route.

### A practical ownership checklist

1. **Name the user-visible symptom.** Is a callback absent, an operation denied, a frame late, a process gone, or a job interrupted?
2. **Find the public contract.** Check API-level, permission, lifecycle, thread, and background-execution requirements.
3. **Locate the state owner.** Use framework docs and current AOSP source for AMS/ATMS, WMS, package management, power, or another service.
4. **Draw the boundary actually crossed.** Distinguish local manager lookup, synchronous Binder, asynchronous callback, native service, and kernel interaction.
5. **Collect scoped evidence.** Use app traces, ANR data, `dumpsys`, and logs available on the tested build. Record device, Android version, user state, and reproduction steps.
6. **Test a competing explanation.** A visible task may have no process; an existing window may have no presented frame; a declared permission may not be granted; a successful API return may not mean the work completed.
7. **Fix at the owning layer.** Change app lifecycle or threading when the app owns the bug; report a platform/vendor issue with reproducible evidence when the failure is below the app contract.

## Common misconceptions

| Claim | More accurate model |
|---|---|
| “`system_server` is one service containing all Android system services.” | It is one important process hosting many services. Other platform services run elsewhere, and process placement can change. |
| “Every framework service has its own AIDL interface.” | Some expose Binder interfaces; others use local interfaces, callbacks, native IPC, or internal implementation details. |
| “Every `getSystemService()` call performs Binder IPC.” | The call obtains an app-side manager through context/registry code. A later method may perform IPC, local work, or both. |
| “The foreground-service process cannot be killed.” | Foreground services have user-visible and policy requirements, but they do not create an absolute process-survival guarantee. |
| “Recent tasks are running processes.” | A task may remain in history after its process exits. Launching it can require a new process. |
| “A manifest permission means the call will succeed.” | Declaration, runtime grant, special access, app-op, caller identity, user state, and service-specific policy can all matter. |
| “A Watchdog log always means a 60-second wait followed by reboot.” | Monitoring and recovery depend on current implementation, settings, hardware, and failure type. |
| “A system-server trace proves the app has drawn.” | Activity/task coordination and frame production/presentation are separate stages. |

## Connections and next steps

- [[android-binder-ipc]] — transaction, identity, thread-pool, callback, and death semantics.
- [[android-boot-process]] — how `init`, Zygote, and `SystemServer` fit into startup.
- [[android-art-runtime]] — ART execution and the system/app runtime boundary.
- [[android-activitythread-internals]] — client-side lifecycle and application threads.
- [[android-window-system]] — windows, surfaces, displays, input, and frame presentation.
- [[android-process-memory]] — process importance, memory pressure, and reclaim.
- [[android-handler-looper]] — event loops and main-thread responsiveness.
- [[android-app-components]] and [[android-service-internals]] — public component and service lifecycle contracts.
- [[android-broadcast-internals]] and [[android-intent-internals]] — delivery and resolution behavior.
- [[android-kernel-extensions]] — Binder driver, SELinux, lmkd, and kernel interactions.

The most reliable way to learn `system_server` is to follow one request at a time: begin with the public API, identify the state owner, verify the actual process boundary in the release's source, and confirm the behavior with a trace or service dump. The request path is a graph with branches and asynchronous edges—not a memorized chain of service acronyms.

## Sources and implementation snapshots

Public behavior should be checked against Android's documentation for the API level under test. AOSP source links below track `refs/heads/main` as retrieved on 2026-11-06; they are moving implementation snapshots, not stable API contracts. The accompanying local cache records HTTP status, retrieval identity, extracted text, and SHA-256 for every attempt. Two outdated routes returned 404 and are retained as failed, uncited attempts.

### Current AOSP implementation inspected

- [`SystemServer.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/java/com/android/server/SystemServer.java)
- [`SystemServiceManager.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/SystemServiceManager.java)
- [`ActivityManagerService.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/am/ActivityManagerService.java)
- [`ActivityTaskManagerService.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/wm/ActivityTaskManagerService.java)
- [`OomAdjuster.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/am/OomAdjuster.java)
- [`WindowManagerService.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/wm/WindowManagerService.java)
- [`PackageManagerService.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/pm/PackageManagerService.java)
- [`Watchdog.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/services/core/java/com/android/server/Watchdog.java)
- [`SystemServiceRegistry.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/SystemServiceRegistry.java)
- [`ContextImpl.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/ContextImpl.java)

### Public Android documentation

- [Process lifecycle](https://developer.android.com/guide/components/activities/process-lifecycle)
- [`Context.getSystemService(Class)`](<https://developer.android.com/reference/android/content/Context#getSystemService(java.lang.Class)>)
- [Low memory killer daemon](https://source.android.com/docs/core/perf/lmkd)
- [Binder overview](https://source.android.com/docs/core/architecture/ipc/binder-overview)
- [Permission overview](https://developer.android.com/guide/topics/permissions/overview)
- [Foreground services](https://developer.android.com/develop/background-work/services/fgs)
- [Persistent work with WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started)
- [`PowerManager`](https://developer.android.com/reference/android/os/PowerManager)
- [`JobScheduler`](https://developer.android.com/reference/android/app/job/JobScheduler)
- [ANR guidance](https://developer.android.com/topic/performance/vitals/anr)
- [`RunningAppProcessInfo`](https://developer.android.com/reference/android/app/ActivityManager.RunningAppProcessInfo)
- [`dumpsys`](https://developer.android.com/tools/dumpsys)

### Reading implementation without overgeneralizing

- Fowler's *Patterns of Enterprise Application Architecture* can help recognize the service-locator vocabulary; it does not establish that Android's Binder manager implements the entire pattern in one way.
- GoF's *Design Patterns* provides mediator and façade vocabulary; service boundaries in AOSP should be identified from code rather than mapped one-to-one to a pattern label.
- Tanenbaum's *Modern Operating Systems* is a background reference for resource management and process models, not documentation of Android's current process-importance values.

The original chapter listed several incident stories and exact performance/timeout figures without reproducible primary evidence. Those claims were removed rather than repeated as facts. For performance diagnosis, capture a trace and define the measured interval; for incident reports, retain the device/build, reproduction, and source record.
