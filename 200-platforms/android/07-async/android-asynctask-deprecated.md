---
title: "Android AsyncTask: History, Failure Modes, and Migration"
aliases:
  - Android AsyncTask Guide
created: 2025-12-22
modified: 2026-11-07
type: deep-dive
area: android
confidence: high
cs-foundations:
  - thread-pool
  - producer-consumer
  - callback-pattern
  - memory-leak-patterns
tags:
  - topic/android
  - topic/threading
  - type/deep-dive
  - level/intermediate
related:
  - "[[android-async-evolution]]"
  - "[[android-handler-looper]]"
  - "[[android-executors]]"
  - "[[android-threading]]"
  - "[[android-coroutines-guide]]"
prerequisites:
  - "[[android-overview]]"
  - "[[android-threading]]"
reading_time: 24
difficulty: 5
---

# Android `AsyncTask`: History, Failure Modes, and Migration

`AsyncTask` once made a common Android job look simple: do work away from the main thread, then show its result. The API combined a worker operation, progress callbacks, and UI-thread callbacks in one subclass. That convenience also hid decisions about queueing, cancellation, object lifetime, failure delivery, and what should happen when an Activity is recreated.

The class has been deprecated since API level 30. Existing code still runs, and understanding it helps when maintaining older applications, reading old examples, or explaining why modern code separates execution from lifecycle ownership. The useful lesson is not “callbacks are always bad.” It is that asynchronous work needs an explicit owner, an explicit result contract, and a lifetime that matches the product requirement.

This chapter distinguishes what the API actually guaranteed from common assumptions, then shows how to migrate a screen request to lifecycle-aware coroutines, how to choose a Java `Executor` when needed, and when persistent work belongs in `WorkManager`.

## What problem did it solve?

On early Android versions, developers commonly created a `Thread`, performed I/O there, and posted a `Runnable` back to the UI thread through a `Handler`. That approach works, but each feature must manage the handoff, progress, cancellation, and errors. `AsyncTask` bundled a familiar callback sequence around `Thread` and `Handler` so that a short background computation could publish results on the main thread. Because that thread also handles UI input and drawing, a blocking task there can make the app appear frozen.[^1][^2][^15]

The class is a useful example of a **template-method-style API**: a framework controls the sequence and calls overridable hooks. `onPreExecute()` runs before the task is submitted; `doInBackground()` computes off the main thread; `publishProgress()` requests a progress callback; and completion is delivered through `onPostExecute()` or a cancellation callback. That design reduces boilerplate, but it does not make the work lifecycle-aware or durable.

| Callback | Intended role | Typical thread | What it does not promise |
|---|---|---|---|
| `onPreExecute()` | Prepare UI or task state | Main thread | A later callback is guaranteed if the process is killed. |
| `doInBackground()` | Perform the computation | Executor worker | Blocking work is bounded, cancellable, or safe to repeat. |
| `onProgressUpdate()` | Present progress requested by `publishProgress()` | Main thread | Every intermediate progress value must be rendered. |
| `onPostExecute(result)` | Present a successful result | Main thread | The originating Activity still exists or represents the current screen. |
| `onCancelled(...)` | Respond to cancellation | Main thread | The underlying operation and its side effects have been rolled back. |

The parameterization `AsyncTask<Params, Progress, Result>` makes the three directions visible: values go into the task, optional progress values come back during work, and a result is delivered at completion. A `Void` type was often used for an unused parameter or progress value. The generic shape is not an error model; expected failures still need an explicit representation and policy.

## Execution order changed across Android versions

The API's executor policy changed at the platform level. The reference documents this history: tasks were initially serial, Android 1.6 (Donut, API 4) changed the default to a thread pool, and Android 3.0 (Honeycomb, API 11) made `execute()` serial again. Parallel execution remained possible through `executeOnExecutor(THREAD_POOL_EXECUTOR, ...)`. The policy depended on the Android runtime, not simply on the app's `targetSdkVersion`.[^1]

| Platform period | Default behavior | Practical consequence |
|---|---|---|
| Before Donut | One background thread, serial tasks | One slow task could delay every later task. |
| Donut through Gingerbread | Thread pool, tasks may overlap | Callers had to tolerate concurrency and protect shared state. |
| Honeycomb and later | Serial executor for `execute()` | An unrelated slow task could delay later tasks in the process-wide serial queue. |
| Explicit executor | Caller selects an executor | Concurrency and queue policy become the caller's responsibility. |

This was not a violation of the Liskov Substitution Principle. It was a behavior change between platform releases that applications had to account for. Nor is “serial” synonymous with “safe”: it prevents two tasks in that executor from running simultaneously, but it does not prevent stale results, unbounded waiting, duplicate requests, or races with work running elsewhere. The current API documentation also warns that globally serializing unrelated work can create excessive queueing, while one shared pool is not an ideal policy for every kind of job.[^1]

~~~mermaid
flowchart LR
    OLD[Early Android: one worker] --> DONUT[Donut: pool by default]
    DONUT --> HONEY[Honeycomb: serial execute by default]
    HONEY --> DEPREC[API 30: deprecated]
    HONEY --> OPT[Explicit executor remained available]
~~~

The sequence explains historical behavior; it is not a recommendation to choose one of these legacy executors for new code. For current alternatives, see [[android-async-evolution]] and [[android-executors]].

## Five recurring failure modes

### 1. A task can retain a screen longer than intended

A non-static inner task or anonymous class created by an Activity implicitly captures the enclosing instance. If the worker continues after a configuration change, the task can keep the old Activity and its view tree reachable until the task releases the reference. That is a lifetime/retention problem; it is not automatically a memory leak in every execution. It becomes more serious when the task is long-running, holds additional resources, or posts a result to a screen that is no longer current.[^3][^4]

~~~java
// Legacy shape: the non-static inner class holds the enclosing Activity.
private final class LoadTask extends AsyncTask<String, Void, String> {
    @Override protected String doInBackground(String... urls) {
        return download(urls[0]);
    }

    @Override protected void onPostExecute(String result) {
        resultView.setText(result); // Which Activity instance owns this view now?
    }
}
~~~

Using a `static` nested class and a `WeakReference<Activity>` can reduce one strong-reference path, but it does not provide a sound ownership model by itself. A weak reference may already be cleared, a result may belong to an obsolete request, and a worker may still consume resources. Prefer moving screen state and request ownership to a `ViewModel` when the work should survive Activity recreation; use a persistent scheduler only when work must outlive the screen and survive process death.

### 2. Configuration changes and process death are different events

A rotation or another configuration change can destroy and recreate an Activity while the process and task continue. The old task does not automatically reconnect to the new Activity. The old screen may receive a late callback, or the new screen may have no way to observe the result. A `ViewModel` can preserve screen-level state across configuration recreation, but it does not survive process death. If an operation must be rescheduled after process death, that is a different requirement and may call for durable input and `WorkManager`.[^4][^5]

Do not solve this by retaining an Activity in a static field. That trades a callback race for a process-lifetime reference and can keep views, windows, and contexts alive indefinitely. Represent the data needed to repeat or resume the operation, then give that work to the owner whose lifetime matches the requirement.

### 3. Cancellation is a request, not rollback

`cancel(true)` asks the task to cancel and may interrupt its worker thread. The code must cooperate with interruption or check `isCancelled()`; a library call may not stop promptly. Cancellation also does not undo a request already accepted by a server, a file already written, or a database mutation already committed. It prevents some future local work and changes which completion callback is delivered; it is not a transaction rollback.[^1][^6]

~~~java
@Override protected String doInBackground(URL... urls) {
    for (URL url : urls) {
        if (isCancelled()) return null;
        downloadOne(url); // The operation itself must define cancellation behavior.
    }
    return "complete";
}
~~~

Treat cancellation, failure, and success as distinct outcomes. If an operation may be repeated after cancellation or retry, design it to be idempotent or give it a stable request identifier. See [[android-coroutines-guide]] for cooperative coroutine cancellation and [[android-background-work]] for persistent scheduling.

### 4. Failure is not a typed screen result

The `AsyncTask` API has no `Result<Success, Failure>` return contract and no `onError()` callback. Its reference warns about exception behavior. The current AOSP implementation shown in the source cache catches `ExecutionException` in the task's `FutureTask` completion path and throws a `RuntimeException` with the original cause; that failure is not delivered to `onPostExecute()` as an ordinary UI state. Behavior across versions and the exact failure path should not be treated as a stable error-handling abstraction.[^1][^2]

Catch expected failures at a boundary where the application can decide what they mean. Convert expected network or validation errors into a result/state value; do not catch every `Throwable`, hide programmer errors, or swallow `CancellationException`. A useful UI model separates loading, content, and failure so the view does not infer failure from an empty string or a missing callback.

~~~kotlin
sealed interface LoadState<out T> {
    data object Loading : LoadState<Nothing>
    data class Content<T>(val value: T) : LoadState<T>
    data class Failed(val message: String) : LoadState<Nothing>
}
~~~

### 5. A queue can turn short tasks into stale work

With a serial executor, one slow task can delay later tasks even when they are unrelated. With a bounded thread pool, too many blocking or long-running jobs can occupy workers and increase queue latency. Creating a new pool per button press merely moves the problem: it adds thread/resource management and may create too much concurrency. A shared executor still needs a deliberate queue, concurrency limit, and shutdown policy.[^1][^7]

For interactive search, starting a new task for every keystroke can also waste work: older results may complete after newer queries. A serial queue preserves submission order but may show stale answers; a pool may complete out of order. The product usually wants the latest query, cancellation of obsolete work where possible, and a request token or query check before publishing. For a sequence of dependent operations, a serial executor may be correct; for independent CPU-bound work, bounded parallelism may be appropriate; for durable upload, neither choice alone is sufficient.

~~~mermaid
sequenceDiagram
    participant UI as Screen
    participant A as Request A
    participant B as Request B
    UI->>A: submit older query
    UI->>B: submit newer query
    B-->>UI: newer result arrives
    A-->>UI: older result arrives later
    Note over UI: Reject stale result or cancel obsolete work
~~~

## Diagnose the symptom before replacing the class

The word “AsyncTask bug” can refer to several different failures. Identify the boundary that failed before choosing a replacement; moving the same ownership mistake into a coroutine or executor does not fix it.

| Symptom | Inspect | A useful verification |
|---|---|---|
| Activity remains reachable after leaving the screen | Heap path from the task/callback to the old Activity or View | Reproduce a slow request, rotate or navigate away, then inspect a heap dump or leak trace. |
| New screen shows old data | Request identity and completion order | Delay request A, start request B, then make A finish last; assert A cannot overwrite B. |
| Later task waits unexpectedly | Which executor received each submission and whether a worker blocks | Log submission/start/finish timestamps and inspect queue depth; do not infer parallelism from `execute()`. |
| Cancellation appears ineffective | Whether the blocking call responds to interruption or cancellation | Cancel during each operation boundary and verify both the worker and external side effect contract. |
| Failure leaves a spinner or crashes away from the UI | Executor exception path and state transitions | Inject expected I/O failure and programming failure separately; assert expected failure is rendered and defects remain visible. |

These checks separate retention, stale-state publication, queue latency, cancellation, and error reporting. A heap dump can show that an object is reachable; it cannot by itself prove a permanent leak. A serial executor can explain queue delay; it does not prove a deadlock. A cancelled `Future` can show the request was made; it does not prove an HTTP server stopped processing. Diagnose with the evidence appropriate to the contract.

## Migrate by choosing the owner first

Before replacing a task, answer these questions:

1. **What must remain true if the screen disappears?** If nothing, cancel with the screen. If state should remain through recreation, use a `ViewModel`. If work must be scheduled after process death, persist the request and use an appropriate background-work API.
2. **What does the caller need to observe?** A one-time result, a stream of progress, or durable state? Choose a suspending function, `Flow`, or persisted data accordingly.
3. **Can the operation be cancelled or repeated safely?** Confirm the underlying I/O honors cancellation; make writes idempotent where retries are possible.
4. **How are errors represented?** Define expected failures at the repository boundary and preserve cancellation.
5. **What concurrency policy is needed?** Avoid accidental global serialization or unbounded parallel work.

### Translate the contract, not callback names

There is no single replacement class with identical semantics. Use this mapping to restate what the old task did, then choose the right owner and type:

| Legacy hook or behavior | Modern expression | Decision still required |
|---|---|---|
| `onPreExecute()` shows loading | Set a `Loading` state before starting | Is loading screen state, progress, or an operation shared by several screens? |
| `doInBackground()` performs work | A main-safe `suspend` repository operation or executor task | Which dispatcher/executor, and does the underlying API cooperate with cancellation? |
| `publishProgress()` sends updates | State or a progress `Flow` | Can intermediate percentages be conflated, and should production stop with no observers? |
| `onPostExecute()` renders a result | Emit/publish immutable UI state | How are stale requests rejected, and what happens if the screen is no longer active? |
| `cancel()` changes completion callback | Cancel the owning `Job`/`Future` | Does cancellation stop only local waiting or also a lower-level operation? |
| A queued task runs later | A bounded executor or a persistent scheduler | Is ordering required, and must the request survive process death? |

Progress values are often snapshots such as `{ bytesReceived, totalBytes }`, so a UI can render the newest state rather than process every intermediate callback. If each update represents an auditable event or a non-repeatable action, it is not merely progress state and needs a different delivery contract. `StateFlow` conflation is useful for current progress but is not a durable log; see [[android-flow-guide]].

### Screen request in Kotlin

A typical screen-scoped load can use a main-safe repository method and a `ViewModel` state holder. `viewModelScope` is cancelled when the `ViewModel` is cleared. It survives configuration recreation when the same `ViewModel` is retained by the owner; it is not a process-death guarantee. The UI separately collects state with a lifecycle-aware API.[^8][^9]

~~~kotlin
class TaskViewModel(
    private val repository: TaskRepository,
) : ViewModel() {
    private val _state = MutableStateFlow<LoadState<Task>>(LoadState.Loading)
    val state: StateFlow<LoadState<Task>> = _state.asStateFlow()

    fun load(id: Long) {
        viewModelScope.launch {
            _state.value = LoadState.Loading
            _state.value = try {
                LoadState.Content(repository.loadTask(id))
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (expected: IOException) {
                LoadState.Failed("Could not load this task. Try again.")
            }
        }
    }
}

class TaskRepository(
    private val service: TaskService,
    private val ioDispatcher: CoroutineDispatcher,
) {
    suspend fun loadTask(id: Long): Task = withContext(ioDispatcher) {
        service.fetchTask(id)
    }
}
~~~

This sketch has one important caveat: calling `load()` twice launches two jobs. If only the newest request should win, retain and cancel the prior job or model the request as a `Flow` with `flatMapLatest`; still verify the request identity before publishing when the underlying operation may ignore cancellation. The repository makes blocking work main-safe, while the `ViewModel` owns screen state. That separation also makes unit tests easier.

In Compose, collect state using `collectAsStateWithLifecycle()`; in a View-based screen, collect inside `repeatOnLifecycle(STARTED)`. Lifecycle-aware collection controls the UI observer. It does not by itself cancel a `viewModelScope` producer while the `ViewModel` remains alive.[^8][^9]

### Java when Kotlin coroutines are not an option

An `ExecutorService` makes execution policy explicit. Pair it with an explicit result/error type and a lifecycle-aware way to expose state; do not let an executor worker mutate a View. For example, a repository can execute work and publish immutable state to `LiveData`, while the Activity observes it with its lifecycle owner. The executor still needs a clear owner and shutdown policy, and cancelling a `Future` remains cooperative with the underlying operation.[^7][^11]

~~~java
// io is injected and owned by the application/repository, not created per screen.
Future<?> load(ExecutorService io, Handler main, TaskService service,
               long taskId, MutableState<LoadState<Task>> state) {
    return io.submit(() -> {
        try {
            Task task = service.fetchTask(taskId);
            main.post(() -> state.setValue(new Content<>(task)));
        } catch (IOException expected) {
            main.post(() -> state.setValue(new Failed<>(expected.getMessage())));
        }
    });
}
~~~

The `load` method accepts an injected executor and main-thread `Handler`, then returns its `Future` so the caller can observe or request cancellation. The application/repository owner creates and shuts down the executor; a screen does not create a new pool for each request. If this request is owned by a screen, the owner can retain the `Future` and cancel it when that ownership ends; cancellation remains cooperative. This is only an illustration of the boundary. A production implementation must prevent an older request from overwriting newer state, avoid shutting down a shared executor from one screen, handle executor rejection, and ensure cancellation is understood by `service.fetchTask`. For Java applications, choose lifecycle-aware state and task ownership deliberately; an `Executor` is an execution mechanism, not a lifecycle architecture.

### Work that must outlive the screen

Use `WorkManager` for deferrable work that should be scheduled reliably under declared constraints, such as a queued upload that can wait for network access. WorkManager persists scheduling information and reschedules work across app restarts and device reboots, subject to its documented constraints and system scheduling. It is not a promise of exact start time or a replacement for every interactive request. A visible, user-initiated long-running task may need a foreground service; a short screen load usually does not need either.[^12][^13]

Persist the work input, make the operation idempotent where it can be retried, and report progress through the worker's supported progress mechanism if the product needs it. See [[android-background-work]] for the scheduler choice and its limits.

~~~mermaid
flowchart TD
    QUESTION{How long must work live?}
    QUESTION -->|Only while screen exists| SCREEN[Lifecycle scope; cancel when owner ends]
    QUESTION -->|Across configuration recreation| VM[ViewModel-owned state and request]
    QUESTION -->|After process death, deferrable| WM[WorkManager with persisted input and constraints]
    QUESTION -->|Immediate, user-visible ongoing work| FG[Evaluate foreground-service requirements]
~~~

## A migration checklist

- Inventory every task and write down its input, output, expected failures, progress behavior, and side effects.
- Decide whether the work is screen-bound, configuration-surviving, or persistent across process death.
- Move network/database access behind a main-safe repository API.
- Preserve ordering only where it is part of the requirement; do not accidentally inherit a global queue.
- Make stale-result handling explicit for searches, refreshes, and repeated button presses.
- Propagate cancellation and keep external side effects idempotent or deduplicated where needed.
- Map expected errors to a state the UI can render, while allowing programming errors to remain visible.
- Replace progress callbacks with state or a progress stream only when the UI needs intermediate updates.
- Test success, failure, cancellation, recreation, duplicate input, and the chosen process-lifetime behavior with coroutine test dispatchers where applicable.[^10]
- Remove the legacy task only after its caller, owner, and tests have migrated.

A common migration mistake is translating each `onProgressUpdate()` call into `emit()` without deciding whether values can be conflated, whether the producer should stop when there are no collectors, or how state survives recreation. Another is replacing `AsyncTask` with `GlobalScope.launch`: the syntax changes, but ownership and cancellation problems remain. Start from lifetime and result semantics; then select [[android-coroutines-guide]], [[android-flow-guide]], [[android-executors]], or [[android-background-work]].

## Why the lesson still matters

A small callback API can hide global policy. `AsyncTask` bundled a queue choice with a UI callback convention, so developers often mistook “result delivered on the main thread” for “result delivered to the right live screen.” Those are separate guarantees. Thread confinement protects where a view is accessed; it does not prove that the view belongs to the current screen instance.

Structured concurrency improves the shape of ownership: child work is attached to a scope, cancellation follows that owner, and failures can be handled in the coroutine hierarchy. It still requires the right scope. `viewModelScope` is useful for screen state, `lifecycleScope` for work tied to a lifecycle, and WorkManager for deferrable persistent requests. None automatically makes arbitrary blocking code cancellable or an external side effect exactly once.[^6][^8][^12]

The evolution also shows why compatibility claims need precision. A platform implementation can change default ordering; that is not the same as changing an application's target SDK. A callback API can deliver completion on the UI thread; that is not the same as retaining the correct UI owner. A cancellation method can interrupt a worker; that is not the same as rolling back a remote request. These distinctions apply to modern APIs too.

## Connections

- [[android-async-evolution]] puts `AsyncTask` alongside `Handler`, Java executors, RxJava, coroutines, and WorkManager.
- [[android-handler-looper]] explains why the main thread owns UI event dispatch and how a `Handler` posts work.
- [[android-executors]] covers pools, queues, rejection, and execution policy.
- [[android-threading]] covers the main thread, worker threads, and responsiveness.
- [[android-coroutines-guide]] connects scopes, lifecycle, cancellation, repositories, and UI state.
- [[android-flow-guide]] distinguishes a one-shot result from an observable state stream.
- [[android-background-work]] helps select work that may need to outlive a screen or process.
- [[android-async-testing]] covers deterministic coroutine tests; [[android-testing]] covers Android boundaries.

## Check your understanding

1. Why did `AsyncTask` make a `Thread` plus `Handler` pattern easier to write? Which responsibilities did it still leave to the application?
2. What changed in default task ordering at Donut and Honeycomb? Why is this a platform-version question rather than a `targetSdkVersion` switch?
3. Explain why an inner task can retain an Activity without every execution necessarily becoming a permanent leak.
4. How are configuration recreation and process death different for a screen request?
5. What does `cancel(true)` request, and why is it not equivalent to undoing a server-side write?
6. Why is an expected network failure better represented as a state than inferred from a missing `onPostExecute()` callback?
7. Give an example where serial execution is desirable and one where global serialization causes stale or delayed UI results.
8. Which scope fits a screen load, and which tool might fit a deferrable upload that should be rescheduled after process death?
9. Why does `GlobalScope.launch` not solve the ownership problem by itself?
10. What tests would reveal stale-result publication when a user submits two searches quickly?

## Key cards

**Default executor history** — The default was serial, changed to a pool at Donut, then returned to serial at Honeycomb. The API's behavior varied by platform release; explicit executor selection was available.

**Retention versus leak** — A non-static inner task captures its Activity. It retains that object while the task is reachable, but the practical leak depends on duration and references; lifecycle ownership is the durable fix.

**Cancellation versus rollback** — Cancellation can stop cooperative local work. It cannot undo a request already accepted by a server or a committed write.

**Screen state versus durable work** — A ViewModel owns screen-level state across configuration recreation, not process death. WorkManager is for supported deferrable persistent scheduling, not exact-time execution.

**Execution versus ownership** — An executor chooses where and when a task runs. A lifecycle or scheduler decides who owns it and how long it should live.

## Sources and further reading

The Android API and implementation references below are primary sources for the legacy behavior. Current coroutine, lifecycle, executor, and WorkManager guides support the migration distinctions. Verify dependency versions and platform constraints for the application being maintained.

1. Android API reference, [`AsyncTask`](https://developer.android.com/reference/android/os/AsyncTask).
2. Android Open Source Project, [`AsyncTask.java`](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/os/AsyncTask.java?format=TEXT).
3. Android Developers Blog, [Painless Threading](https://android-developers.googleblog.com/2009/05/painless-threading.html).
4. Android Developers, [Handle configuration changes](https://developer.android.com/guide/topics/resources/runtime-changes).
5. Android Developers, [Processes and threads](https://developer.android.com/guide/components/processes-and-threads).
6. Android Developers, [Kotlin coroutines on Android](https://developer.android.com/kotlin/coroutines).
7. Oracle Java SE 17 API, [`ExecutorService`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ExecutorService.html).
8. Android Developers, [Coroutines with lifecycle-aware components](https://developer.android.com/topic/libraries/architecture/coroutines).
9. Android Developers, [UI state production](https://developer.android.com/topic/architecture/ui-layer/state-production).
10. Android Developers, [Testing Kotlin coroutines](https://developer.android.com/kotlin/coroutines/test).
11. Android Developers, [Persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent).
12. Android Developers, [Get started with WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started).
13. Oracle, [Java Language Specification §17: Threads and Locks](https://docs.oracle.com/javase/specs/jls/se17/html/jls-17.html).
14. Android Developers, [Threads and UI performance](https://developer.android.com/topic/performance/threads).

[^1]: The [`AsyncTask` reference](https://developer.android.com/reference/android/os/AsyncTask) describes its callback contract, deprecation, short-task intent, executor history, cancellation, and queueing trade-offs.
[^2]: Compare the API's warning about exception behavior with the current [AOSP implementation](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/os/AsyncTask.java?format=TEXT), which wraps an `ExecutionException` in a `RuntimeException` in its completion path. It is not a typed UI failure result.
[^3]: The 2009 Android Developers article, [Painless Threading](https://android-developers.googleblog.com/2009/05/painless-threading.html), explains the original Thread/Handler motivation and intended short-operation use.
[^4]: Android's [configuration-change guide](https://developer.android.com/guide/topics/resources/runtime-changes) distinguishes Activity recreation from process lifetime; an asynchronous callback does not automatically attach to the replacement Activity.
[^5]: Android's [process and thread documentation](https://developer.android.com/guide/components/processes-and-threads) explains that processes can be reclaimed independently of UI lifecycle; in-memory work is not durable scheduling.
[^6]: Android's [coroutines guide](https://developer.android.com/kotlin/coroutines) explains cancellation in Android work; cancellation does not roll back an already committed external side effect.
[^7]: Java's [`ExecutorService` contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ExecutorService.html) exposes submission, `Future` cancellation, and executor shutdown as separate responsibilities.
[^8]: Android's [coroutines guide](https://developer.android.com/kotlin/coroutines) and [lifecycle-aware components guide](https://developer.android.com/topic/libraries/architecture/coroutines) describe scopes and the `ViewModel` lifetime boundary.
[^9]: Android's [UI state production guide](https://developer.android.com/topic/architecture/ui-layer/state-production) describes observable screen state; the UI collector has its own lifecycle policy.
[^10]: Android's [coroutine testing guide](https://developer.android.com/kotlin/coroutines/test) documents deterministic coroutine testing and test dispatchers.
[^11]: Oracle's Java API contract for [`ExecutorService`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ExecutorService.html) separates task submission, `Future` cancellation, and executor shutdown.
[^12]: Android's [persistent background work overview](https://developer.android.com/develop/background-work/background-tasks/persistent) describes scheduler choices and constraints; persistence does not guarantee an exact execution time.
[^13]: Android's [WorkManager guide](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started) covers request constraints, unique work, and scheduling setup.
[^14]: The Java Language Specification's [threading chapter](https://docs.oracle.com/javase/specs/jls/se17/html/jls-17.html) provides the memory-model background for safe publication and visibility; avoiding a shared Activity reference alone does not define a correct concurrency policy.
[^15]: Android's [threads guide](https://developer.android.com/topic/performance/threads) explains main-thread responsibilities and why blocking work belongs elsewhere.
