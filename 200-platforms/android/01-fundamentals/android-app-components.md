---
title: "Android application components: entry points, lifetimes, and trust boundaries"
aliases:
  - "Компоненты приложения: Activity, Service, BR, CP"
created: 2025-12-17
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
lang: en
status: reviewed
cs-foundations:
  - component-model
  - ipc-mechanisms
  - intent-pattern
  - process-lifecycle
tags:
  - topic/android
  - topic/app-components
  - type/deep-dive
  - level/intermediate
related:
  - "[[android-overview]]"
  - "[[android-architecture]]"
  - "[[android-activity-lifecycle]]"
  - "[[android-process-memory]]"
  - "[[android-context-internals]]"
prerequisites:
  - "[[android-overview]]"
---

# Android application components: entry points, lifetimes, and trust boundaries

Imagine a shipping application that must show a quote when the user taps a parcel, share a receipt with another app, and retry an upload after the device reconnects. It would be tempting to call all three jobs “background work.” Android treats them differently because they have different entry points, lifetimes, and permissions. The central design question is not which component is most powerful; it is which platform contract matches the work, and what must remain true if the process disappears.

This chapter explains Android's four application component types: **activities, services, broadcast receivers, and content providers**. The manifest declares activities, services, providers, and any receivers that should be resolvable while the app is not already running; a receiver can also be registered dynamically while its owner is alive. The system can resolve requests and invoke a component without requiring the user to launch the application through one universal developer-written `main()` function. That does **not** mean every component runs in its own process, that the rest of the app is never loaded, or that component callbacks run to completion regardless of process death. Most components normally run in the app's process, and that process is managed by the operating system. Keep three layers separate: a component is an Android entry-point contract; a process is an operating-system execution container; a task is a navigation grouping of activities.

## The four components and the boundaries between them

| Component | Use it when the platform needs to… | What it does not promise |
|---|---|---|
| **Activity** | Present or coordinate a user interaction, such as opening quote details. | One activity is not necessarily one screen, and its in-memory state is not durable. |
| **Service** | Offer a component API for started or bound work that has a service-specific contract. | A service does not automatically get a worker thread, a user-visible interface, or immunity from process termination. |
| **BroadcastReceiver** | Deliver a broadcast event to a short callback. | It is not a general-purpose job runner or a precise timer. |
| **ContentProvider** | Expose structured data through `content://` URIs and `ContentResolver`. | Declaring a provider does not automatically make its data safe or public. Access depends on export and permission policy. |

An **Intent** describes an action or identifies a component to activate. An **explicit** intent names its target, commonly an activity inside the same app. An **implicit** intent describes an action and data type so Android can find an eligible handler; another application may be selected. An intent is a routing request, not a permission check and not a place for large or secret payloads. Validate incoming actions and extras as untrusted input whenever the sender can be outside your process.

A manifest entry makes a component discoverable to the system. The `android:exported` setting expresses whether other applications may invoke an entry point; intent filters describe matching actions, they do not authorize callers. Declare export policy deliberately, protect sensitive operations with permissions and application-level authorization, and validate all incoming data. Temporary URI grants are often a narrower choice for sharing one file than exporting a broad provider API. See the official [manifest guide](https://developer.android.com/guide/topics/manifest/manifest-intro), [component fundamentals](https://developer.android.com/guide/components/fundamentals), and [intents and filters guide](https://developer.android.com/guide/components/intents-filters).

```mermaid
flowchart LR
    User[User action] --> System[Android resolves a declared entry point]
    Other[Other application] -->|Intent or content URI request| System
    System --> Activity[Activity: interaction]
    System --> Receiver[Receiver: brief event callback]
    System --> Provider[Provider: URI-based data API]
    System --> Service[Service: started or bound component]
    Activity --> Process[App process: may host several components]
    Receiver --> Process
    Provider --> Process
    Service --> Process
    Process -->|may be stopped by the system| Lost[Transient process state is lost]
    Disk[Durable local/remote state] --> Restore[New process rebuilds from durable state]
    Lost --> Restore
    Work[WorkManager: deferrable persistent work] --> Attempt[Eligible worker attempt]
    Attempt --> Process
```

The diagram is a conceptual route, not an execution-order guarantee. The system may create a process to host a requested component, reuse an existing process, or terminate the process later. A process can host multiple components; `android:process` can configure a different process for some components, but that is a deliberate process-boundary decision, not the default meaning of “component.” Process termination affects all volatile state in that process. The [process lifecycle documentation](https://developer.android.com/guide/components/activities/process-lifecycle) explains how system importance depends on what the process is doing; there is no permanent ranked list that guarantees a service survives while an activity is killed independently.

## Activities: interaction, not a durable session

An activity supplies a window for UI and participates in navigation. It may host a Compose interface, Views, fragments, or a combination. It is misleading to equate “one activity” with “one screen”: some applications use multiple activities, while others host many destinations inside one activity. Choose the architecture that suits navigation and ownership; the component model does not mandate a single-activity design.

An activity has callbacks such as `onCreate`, `onStart`, `onResume`, `onPause`, `onStop`, and `onDestroy`. These mark changes in visibility and interaction, but real transitions depend on configuration changes, multi-window use, dialogs, navigation, and system actions. Use lifecycle-aware APIs for resources tied to visible UI. Do not save important account, purchase, or upload state only in an activity field. The system may kill the whole process without calling `onDestroy`. Saved instance state is for a bounded amount of transient UI state, not durable application storage. Persist durable facts in an appropriate local or remote data store, and reconstruct the screen from that state after recreation. The official [activity introduction](https://developer.android.com/guide/components/activities/intro-activities) and [activity lifecycle](https://developer.android.com/guide/components/activities/activity-lifecycle) explain these contracts.

Activities also participate in **tasks** and the back stack. These determine how launches appear in navigation and Recents; they are not a second application process or a persistence mechanism. Launch modes and task flags change behavior and should be selected only for a defined navigation requirement. A deep link can open a particular destination, but the app must still validate its URI, identity, and authorization before showing or changing protected data.

The small example project [App Components Lab](examples/app-components-lab/README.md) demonstrates a launcher activity opening a non-exported detail activity with an explicit intent. It builds as a standalone APK. The key behavior is intentionally small:

```java
Intent intent = new Intent(this, QuoteDetailActivity.class);
intent.putExtra(QuoteDetailActivity.EXTRA_QUOTE_ID, "Q-1042");
startActivity(intent);
```

The receiver reads the identifier and chooses what to display. In a real feature, it should load the quote from the application's repository and handle a missing, stale, or unauthorized identifier. An intent extra is a request parameter, not proof that the caller owns the referenced quote.

## Services: a component contract, not a thread

A service has no UI. A **started service** receives a start request and can continue after the starting activity is no longer visible, subject to platform limits on background execution. A **bound service** exposes an interface to clients that bind to it; its client relationship affects its lifetime. A service can be both started and bound. These are lifecycle and communication modes, not labels for “short” and “long” work.

A service runs on the main thread of its hosting process by default. Calling it a background service does not move its callbacks off that thread. Blocking file or network work in a service callback can still freeze the UI or trigger an application-not-responding error. Use appropriate asynchronous APIs or dispatch work away from the main thread, and coordinate cancellation and process recreation explicitly. A service is also not a separate process unless the manifest requests one.

A **foreground service (FGS)** is for work that remains noticeable to the user while the app is not in the foreground, such as active media playback or a user-visible navigation session. It requires a user-visible notification and, on current Android versions, a matching declared service type and permissions where applicable. Starting an FGS from the background is restricted; type-specific rules and exceptions vary with platform and target SDK. An FGS tells the system that the work is foreground and user-noticeable; it does not make the process immortal, guarantee completion, or substitute for persisting progress. Check the current [foreground-service guidance](https://developer.android.com/develop/background-work/services/foreground-services) before adding one.

For work that should be deferred until constraints are met and must be rescheduled across app/process restarts, use a scheduling API designed for that contract. **WorkManager** is the recommended library for many deferrable, persistent tasks: it records work and lets the system schedule attempts subject to constraints and resource policy. It does not mean “run at exactly 09:00,” and a worker may be stopped or retried. Make repeated attempts safe, persist checkpoints where necessary, and ensure external effects are idempotent or deduplicated. See [persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent).

For example, an upload queued when the user saves a receipt is usually different from a continuous user-visible transfer. The former may be unique, persistent work with a network constraint. The latter may require a user-initiated transfer or an FGS type, depending on the task and current platform rules. A periodic `BroadcastReceiver` is neither a precise scheduler nor a replacement for WorkManager. “Need it in the background” is not enough information to choose a service.

## Broadcast receivers: handle an event quickly

A receiver gets a broadcast `Intent` in `onReceive`. Receivers may be declared in the manifest or registered dynamically while the app is running. Manifest-declared receivers let the system resolve certain events without a visible activity, but platform restrictions apply; in particular, newer Android releases limit manifest registration for many implicit system broadcasts. Dynamic registration is useful while an owner such as an activity or service is alive, but unregister it at the correct lifecycle boundary.

Treat `onReceive` as a short callback. It normally runs on the main thread of the receiving process, and the process may become killable after the callback returns. Do not perform a long download, database migration, or retry loop there. `goAsync()` allows limited extra time after returning, but it is still bounded and must be completed; it is not a durable job API. Hand durable or deferrable work to an appropriate scheduler. Broadcast delivery time and ordering are not a reliable clock. Consult [broadcast guidance](https://developer.android.com/develop/background-work/background-tasks/broadcasts) and check the platform's restrictions for the specific action you need.

There is a security distinction between a system broadcast, an app-private broadcast, and a broadcast sent to exported receivers. Use explicit targeting or appropriate permissions when an action must be restricted. Do not treat a custom action string as authentication. Validate the sender when the platform exposes that information and validate the payload in all cases.

## Content providers: data access through a URI

A `ContentProvider` exposes data through a stable content URI and operations reached through `ContentResolver`, such as query, insert, update, and delete. A provider can support another app, a platform integration, or code in the same app. It is appropriate when callers need a provider contract and access policy; it is unnecessary ceremony when a feature merely needs to read its own database, for which the app's data layer can use its storage library directly.

A provider is a security boundary only when its authority, paths, export setting, permissions, and implementation enforce the intended access. Define the smallest data surface possible. Check caller access for each operation, validate URI segments and input values, and avoid exposing database details or privileged operations by accident. The [provider basics](https://developer.android.com/guide/topics/providers/content-provider-basics) guide describes providers, resolvers, and permission control.

For file sharing, use a `content://` URI from `FileProvider`, scope the configured paths narrowly, and grant temporary read access to the receiving app. Do not pass a raw filesystem path or `file://` URI as a substitute for a controlled share. Temporary URI access is a capability: give only the needed URI and permission flags, and do not share a broader directory than necessary. See [secure file sharing](https://developer.android.com/training/secure-file-sharing).

## Context, intents, and entry-point security

A `Context` is the handle through which code reaches resources, services, and application operations. The context's owner and lifetime matter. An activity context carries UI configuration and is tied to that activity; retaining it in a singleton can retain a destroyed screen. An application context is appropriate for app-wide operations that do not require an activity theme or window, but it is not a replacement for a lifecycle owner. Prefer passing the narrowest context required and make ownership visible.

For every component declared in the manifest, ask:

1. Who is allowed to invoke it: this application, selected apps, or any app?
2. What exact action or URI does it accept?
3. Which permission, URI grant, or authorization check protects the operation?
4. What data is read from the intent, provider call, or saved state, and how is it validated?
5. What state must survive activity recreation, process death, or a retry?

`android:exported` controls whether another app can invoke a component directly. An intent filter is a matching rule, not an access-control policy. Explicitly declare the intended exported value and protect entry points that handle sensitive data. If another app only needs to read one shared document, a temporary URI grant is usually narrower than a general exported provider. Do not assume that “explicit intent” means “trusted caller”: a different application can name an exported component explicitly.

## One feature, several different contracts

Apply the same shipping-quote feature to each entry point and notice what changes:

- The user taps a quote in the app: an **Activity** presents details. It receives an identifier, loads authorized data, and renders current state. UI state can be recreated; the quote itself belongs in the data layer.
- The user shares a receipt with a messaging app: an **Intent** communicates the share action and a **FileProvider** URI grants access to that file. The recipient does not get a raw path or general access to the application's storage.
- A network event or system event occurs: a **BroadcastReceiver** can react briefly, then enqueue eligible work. The broadcast callback is not the place to complete the upload.
- An upload can wait until the network is available: **WorkManager** persists scheduling intent and constraints. The worker must tolerate stop, restart, and retry.
- A user starts a continuous, visible activity such as navigation or media playback: a properly typed **foreground service** may be suitable, subject to current permissions, start restrictions, and user-visible notification rules.
- Another application needs structured access to a collection of records: a **ContentProvider** can expose a deliberate URI contract with permission checks. If no external or platform caller needs that contract, use the app's repository and database directly.

These examples show why choosing a component before defining the work is backwards. First specify the caller, visibility, duration, interruption behavior, durability, and trust boundary. Then select the API whose contract matches those requirements.

## Common misconceptions, corrected

| Misconception | More accurate model |
|---|---|
| “A service runs on a background thread.” | Service callbacks normally run on the hosting process's main thread. Threading is a separate choice. |
| “A foreground service cannot be killed.” | It is user-visible work with special treatment and restrictions, not an unconditional completion guarantee. Persist progress. |
| “The system kills unused activities but leaves a service running.” | The system manages process importance; it can terminate a process containing several components. Do not depend on a particular component surviving. |
| “A broadcast receiver can do the work.” | It receives an event and has a limited callback window. Schedule longer or durable work elsewhere. |
| “An intent filter makes a component safe.” | Filters route requests. Export settings, permissions, authorization, and input validation control access. |
| “A content provider is just another way to open a database.” | It defines a URI-based caller contract and access policy. Use it when that contract is needed. |
| “An activity is a screen and its fields survive rotation.” | Activities host UI and follow lifecycle transitions. Recreate or restore transient UI state; persist durable data separately. |
| “Android starts an entirely separate component process for every request.” | Multiple components commonly share one app process. Separate processes require explicit configuration. |

## A practical selection checklist

When a feature is described as “background,” make the request precise. Does the work need to begin immediately, continue while visible to the user, or wait until constraints are met? Can it be interrupted? Must it survive process death or device restart? Does it have an external caller? Does it expose a URI, a UI, a callback, or an ongoing task? Which result is durable, and who is allowed to read or change it?

Use an activity for user interaction, not as a durable worker. Use a receiver to translate an event into a quick reaction, not as an indefinite execution slot. Use a service only when the started/bound service contract or a permitted foreground use case is actually required. Use WorkManager or another system scheduler for suitable deferred work. Use a provider for structured URI access and FileProvider for controlled file sharing. These APIs are complementary, not competing implementations of one generic “component” abstraction.

For broader prerequisites, return to [[android-overview]] and [[android-architecture]]. To understand how intents are resolved and how data is carried, continue to [[android-intent-internals]]. For lifecycle and process state, read [[android-activity-lifecycle]] and [[android-process-memory]]. For repository ownership and UI/data separation, see [[android-repository-pattern]] and [[android-context-internals]]. The operating-system concepts connect to [[processes-threads-fundamentals]] and [[android-intent-internals]].

## Further reading

The versioned details of background execution, exported components, and permissions change over time. Use the current Android Developers pages for rules applicable to the app's compile SDK, target SDK, and device version:

- [App components](https://developer.android.com/guide/components/fundamentals)
- [Activities](https://developer.android.com/guide/components/activities/intro-activities) and [activity lifecycle](https://developer.android.com/guide/components/activities/activity-lifecycle)
- [Intents and intent filters](https://developer.android.com/guide/components/intents-filters)
- [Services](https://developer.android.com/develop/background-work/services), [foreground services](https://developer.android.com/develop/background-work/services/foreground-services), and [persistent work](https://developer.android.com/develop/background-work/background-tasks/persistent)
- [Broadcasts](https://developer.android.com/develop/background-work/background-tasks/broadcasts)
- [Content providers](https://developer.android.com/guide/topics/providers/content-provider-basics), [the app process lifecycle](https://developer.android.com/guide/components/activities/process-lifecycle), [manifest](https://developer.android.com/guide/topics/manifest/manifest-intro), [Context API](https://developer.android.com/reference/android/content/Context), and [secure file sharing](https://developer.android.com/training/secure-file-sharing)

The sample project is at [examples/app-components-lab](examples/app-components-lab/README.md). Its build confirms compilation and packaging only; it does not claim emulator execution or verify device-specific lifecycle behavior.
