---
title: "Java Executors on Android: Pools, Queues, and Ownership"
aliases:
  - Android Executors Guide
  - ThreadPoolExecutor on Android
created: 2025-12-22
modified: 2026-11-07
type: deep-dive
area: android
confidence: high
cs-foundations:
  - thread-pool
  - task-scheduling
  - resource-pooling
tags:
  - topic/android
  - topic/threading
  - topic/jvm
  - type/deep-dive
  - level/advanced
related:
  - "[[android-async-evolution]]"
  - "[[android-threading]]"
  - "[[android-asynctask-deprecated]]"
  - "[[android-coroutines-guide]]"
prerequisites:
  - "[[android-threading]]"
  - "[[android-asynctask-deprecated]]"
reading_time: 28
difficulty: 7
---

# Java Executors on Android: Pools, Queues, and Ownership

An executor separates **submitting a task** from **deciding where and when it runs**. That indirection is useful on Android: a repository can accept an executor rather than constructing threads, tests can supply a deterministic executor, and an application can apply a deliberate queue and concurrency policy. The abstraction does not provide lifecycle ownership by itself. An executor can still block the UI, grow a queue without bound, lose a failure in a `Future`, or keep doing work after the screen that requested it has gone away.

This chapter explains the `Executor` family, the queueing algorithm of `ThreadPoolExecutor`, what the standard factory methods actually configure, how rejection and shutdown behave, and how to select an owner on Android. It replaces fixed “optimal pool size” formulas with measurement and explicit workload assumptions. For Kotlin-first screen work, structured coroutines are often a better composition tool; Java executors remain useful for Java libraries, bounded blocking adapters, and APIs that explicitly accept an `Executor`.[^1][^2]

## Separate execution policy from ownership

`Executor` has one method: `execute(Runnable)`. The caller asks for work to run without choosing whether the implementation uses the current thread, a new thread, a pool, or a queue. `ExecutorService` adds a managed lifecycle, task submission methods that return `Future`, and shutdown operations. `ScheduledExecutorService` adds delayed and periodic execution. `ThreadPoolExecutor` is one concrete `ExecutorService`; it is not the only executor implementation.[^3][^16]

A `Runnable` has no return value. A `Callable<T>` returns a value and may throw checked exceptions. `submit` wraps completion in a `Future<T>`; `execute` accepts a `Runnable` and returns no handle. `Future.get()` blocks the calling thread until the result is available, so never use it on Android's main thread to wait for background work.[^3][^17]

| API | Caller receives | Main responsibility |
|---|---|---|
| `Executor.execute` | No result handle | Define the executor's scheduling and rejection behavior. |
| `ExecutorService.submit` | A `Future` | Observe completion/failure and choose cancellation ownership. |
| `ScheduledExecutorService.schedule` | A scheduled future | Define delay, repetition, cancellation, and shutdown policy. |
| `ThreadPoolExecutor` | A configurable pool | Bound workers and queue, name threads, and handle saturation. |
| Coroutine dispatcher/scope | Structured coroutine execution | Choose a scope/lifetime and preserve cancellation through the call chain. |

Do not mix up **execution** and **ownership**. A pool decides which worker runs a task; a `ViewModel`, repository, application component, or persistent scheduler decides how long the work should exist. Likewise, a lifecycle-aware observer can stop collecting UI state while a shared application-level worker continues. See [[android-threading]], [[android-coroutines-guide]], and [[android-background-work]].

## The `ThreadPoolExecutor` submission algorithm

A `ThreadPoolExecutor` is configured with a core size, a maximum size, a keep-alive duration, a work queue, a `ThreadFactory`, and a `RejectedExecutionHandler`. Its submission algorithm is important because it is not simply “use up to the maximum threads, then queue.” In order:[^5]

1. If fewer workers exist than `corePoolSize`, try to create a worker for the new task.
2. Otherwise, try to place the task in the work queue.
3. If queueing fails, try to create another worker up to `maximumPoolSize`.
4. If that also fails, invoke the rejection handler.

~~~mermaid
flowchart TD
    SUBMIT[Task submitted] --> CORE{Workers below core size?}
    CORE -->|yes| CREATE[Create a worker for this task]
    CORE -->|no| QUEUE{Queue accepts task?}
    QUEUE -->|yes| WAIT[Task waits in the work queue]
    QUEUE -->|no| MAX{Workers below maximum size?}
    MAX -->|yes| EXTRA[Create an additional worker]
    MAX -->|no| REJECT[Invoke rejection policy]
~~~

This means queue choice changes how `maximumPoolSize` is used. An unbounded queue generally accepts work after the core workers are busy, so the pool has little reason to grow toward its maximum. A bounded queue creates back-pressure at a chosen capacity; once it fills, the pool may grow and eventually reject. A `SynchronousQueue` stores no task: it hands work directly to a worker or forces the executor to add a worker/reject. These are workload policies, not interchangeable implementation details.[^5]

### Bounded queues and saturation

An unbounded `LinkedBlockingQueue` can grow as fast as callers submit work. If arrival rate stays above service capacity, memory use and queue latency grow until the workload changes or the process runs out of resources. Setting a maximum pool size does not bound that queue. A bounded `ArrayBlockingQueue` caps queued tasks and makes saturation observable; the application must then decide whether to reject, run work on the caller, drop replaceable work, or persist it elsewhere.[^5][^6]

A queue that is too small can reject legitimate bursts; a queue that is too large can accept more work than the user can wait for. Choose capacity from the application's latency and memory budget, not from a universal “tasks per core” ratio. A task stuck waiting in a queue is still stale work if the user has already changed screens or entered a new query.

A simple queueing intuition is enough for a first diagnosis: if tasks arrive faster than workers complete them for long enough, backlog grows. Mobile workloads are bursty, task durations vary, and devices share CPU and memory with rendering; use this model to notice overload, not to calculate one universally correct pool size.

### Core size, maximum size, and keep-alive

`corePoolSize` describes the normal retained worker count; `maximumPoolSize` is an upper limit reached when the queue cannot accept more tasks. With the default `ThreadPoolExecutor` policy, non-core idle threads can time out after the keep-alive duration. Core threads normally remain until shutdown, unless core-thread timeout is enabled. These settings must be read together with the queue and submission algorithm.[^5]

Here is a bounded Java pool. The numbers are illustrative, not recommended defaults. The owner creates this pool once for the repository/application scope, injects it where needed, and closes it when that owner ends. An `AbortPolicy` makes saturation visible to the submitter instead of running arbitrary work on that caller thread.

~~~java
final class CatalogWorkPool implements AutoCloseable {
    private final AtomicInteger sequence = new AtomicInteger();
    private final ThreadPoolExecutor io = new ThreadPoolExecutor(
        2, 4, 30L, TimeUnit.SECONDS,
        new ArrayBlockingQueue<Runnable>(32),
        task -> new Thread(task, "catalog-io-" + sequence.incrementAndGet()),
        new ThreadPoolExecutor.AbortPolicy()
    );

    void enqueue(Runnable task, Consumer<RejectedExecutionException> onRejected) {
        try {
            io.execute(task);
        } catch (RejectedExecutionException saturated) {
            onRejected.accept(saturated); // Choose a product-specific policy.
        }
    }

    @Override public void close() {
        io.shutdown(); // Stop intake; accepted work is allowed to finish.
    }
}
~~~

The finite queue prevents unlimited pending tasks, but it does not make those tasks current or safe to retry. The owner still needs request deduplication, cancellation/stale-result handling, and a policy for the rejection callback. If work should survive app process death, put a durable request into a scheduler rather than retaining it only in this pool.

A common sizing starting point is to use limited parallelism for CPU-bound work and more concurrency for operations that spend much of their time waiting on blocking I/O. That is a hypothesis to test, not a law. On Android, device CPU count, thermal state, memory pressure, storage speed, network variability, and contention with rendering all affect a useful configuration. Measure queue wait, task duration, rejection count, CPU use, memory, and user-visible frame/input latency on representative devices before tuning.[^1][^8]

Do not apply a bare `N = cores` rule to every executor, or the formula `cores × (1 + wait/service)` as if it were optimal for every mobile app. Those formulas can be rough starting points in constrained models, but they omit task dependencies, queue limits, competing work, energy, and latency goals. For ordinary Kotlin code, prefer a platform/library dispatcher with a stated contract; introduce a custom pool when its isolation or bounded concurrency solves a concrete problem.[^9][^10]

## Standard factory methods: convenience with defaults

The `Executors` factory methods are concise, but their queue and thread behavior matters:[^6]

| Factory | Typical implementation policy | Main risk |
|---|---|---|
| `newFixedThreadPool(n)` | Fixed worker count with an unbounded shared queue | Backlog and memory can grow without bound. |
| `newSingleThreadExecutor()` | One worker with queued tasks; later tasks run serially | A slow task delays unrelated work behind it. |
| `newCachedThreadPool()` | Creates workers as needed and reuses idle ones, with direct handoff and a high maximum | A burst of blocking submissions can create many threads. |
| `newScheduledThreadPool(n)` | Scheduled pool with delayed/periodic tasks and a delay queue | Scheduling is in-process and not durable; delayed tasks can accumulate. |

The table describes the Java API's standard factory behavior, not a guarantee about the whole Android platform. A fixed pool can be perfectly reasonable when input is bounded and the queue is acceptable. A cached pool can suit short-lived independent tasks when concurrency is limited by design. The unsafe step is choosing a factory because its name sounds appropriate without inspecting the workload, queue, and ownership.

A scheduled executor is for process-local timing, not reliable work after app exit or reboot. It does not replace `WorkManager`, and a periodic task is not guaranteed to run at an exact wall-clock instant. If a job must be deferred, constrained, and rescheduled across process death, choose a persistent work API. See [[android-background-work]].[^11]

## Rejection is part of the contract

Saturation is not an exceptional edge case; it is what a bounded executor does when its capacity is consumed. The standard policies have different semantics:[^5][^12]

- **`AbortPolicy`** throws `RejectedExecutionException`. The caller can surface, retry, or route the failure intentionally.
- **`CallerRunsPolicy`** runs the task on the thread that called `execute`, unless the executor is already shut down. If submission came from the main thread, the fallback can block UI input and drawing. It is back-pressure through the caller, not “free capacity.”
- **`DiscardPolicy`** drops the new task without reporting failure.
- **`DiscardOldestPolicy`** removes the queue head and retries the new submission. That can silently lose work the application previously accepted.

Dropping may be acceptable only when the dropped task is replaceable, such as a redundant refresh superseded by a newer state. It is usually unacceptable for durable writes, payments, or audit events. `CallerRunsPolicy` can protect a producer from overfilling a queue but has thread-affinity consequences. A policy must preserve the product's correctness contract.

~~~mermaid
sequenceDiagram
    participant UI as Main thread
    participant Pool as Saturated pool
    UI->>Pool: submit task
    Pool-->>UI: saturation invokes caller-runs
    Note over UI: Task now runs on the submitting thread
    UI->>UI: input and drawing wait
~~~

## `execute`, `submit`, `Future`, and failures

`execute(runnable)` gives the caller no `Future`. If the task throws an unchecked exception, the executor's worker thread's uncaught-exception path can observe it. `submit(callable)` records the outcome in a `Future`; an exception is stored and is rethrown to the caller of `get()` as an `ExecutionException`. If nobody calls `get()` or otherwise inspects the result, the failure may go unnoticed. Neither method automatically turns a worker failure into UI state.[^3][^17]

Prefer converting expected errors into an explicit return value or reporting them through an owner-controlled channel. Keep programmer errors visible. Do not call `Future.get()` on the main thread; observe completion asynchronously, use a lifecycle-aware state holder, or use a coroutine bridge when appropriate.

~~~java
Future<Result> future = executor.submit(() -> repository.load());

// A worker or callback may inspect this later; the UI thread must not block on get().
backgroundObserver.execute(() -> {
    try {
        Result result = future.get();
        mainHandler.post(() -> state.setValue(new Content<>(result)));
    } catch (ExecutionException failure) {
        mainHandler.post(() -> state.setValue(new Failed<>(failure.getCause())));
    } catch (InterruptedException interrupted) {
        Thread.currentThread().interrupt(); // Preserve the cancellation signal.
    }
});
~~~

This example is schematic: production code should avoid one executor waiting synchronously on work submitted to a saturated executor with the same workers. Such nested waits can starve the pool. Prefer composing asynchronous operations rather than occupying a worker in `get()`.

`Future.cancel(true)` requests cancellation and may interrupt a running worker. The task and the underlying library must cooperate. Interruption does not undo a committed file/database/network side effect; use idempotency, cleanup, or a transaction at the layer that owns that effect. See [[android-asynctask-deprecated]] for the related legacy cancellation lesson and [[android-coroutines-guide]] for coroutine cancellation.

## Shutdown and lifecycle

`shutdown()` stops accepting new tasks while allowing queued tasks to finish. `shutdownNow()` makes a best-effort attempt to interrupt active work and returns tasks that never started. It does not wait for completion; use `awaitTermination()` when the owner can safely wait. Waiting for executor termination on the main thread can itself freeze the UI, so do not perform long shutdown waits from an Activity callback.[^3]

~~~mermaid
stateDiagram-v2
    [*] --> Running
    Running --> ShuttingDown: shutdown()
    Running --> StopRequested: shutdownNow()
    ShuttingDown --> Terminated: queued and active tasks finish
    StopRequested --> Terminated: active work cooperates and stops
    StopRequested --> StopRequested: non-cooperative work may continue
~~~

An executor created per Activity or ViewModel needs a defined shutdown path, but creating a thread pool for each screen is often unnecessary. An application/repository-scoped executor can be shared across requests and closed by its owner; screen-specific requests still need cancellation or stale-result protection. A shared executor's lifecycle should not be ended by one screen. If a pool belongs to a dependency-injection container, give that binding a scope that matches the pool's intended lifetime and put a finite queue/concurrency policy behind it.

Thread names aid debugging. Use a `ThreadFactory` to name workers with a stable prefix and incrementing suffix, and consider priority only after measurement.[^4] Thread priority is not a substitute for bounded work or a responsive main thread. Android's `StrictMode`, system traces, and profilers can reveal accidental main-thread work and queue delays; see [[android-performance-profiling]].[^14]

## Android usage boundaries

### Keep UI work on the main thread and blocking work away from it

Android requires most view operations to occur on the main thread. Long blocking work there delays input and drawing. A `Handler` associated with `Looper.getMainLooper()` can post a callback, and Android provides main-executor APIs for callback-style boundaries. The UI handoff still needs a current owner and immutable result; returning to the main thread does not make a stale Activity current.[^8][^15]

### Use framework-provided executors intentionally

Some Android libraries accept executors or expose executor configuration. Room builders let an application configure the query executor and separately the transaction executor. The defaults may be suitable; overriding them changes contention and ordering for the work routed through each executor, so inspect the library contract and measure first.[^12]

Likewise, WorkManager has an executor configuration point, but ordinary app code should generally submit work through its request/scheduler API rather than bypassing it with a separate raw pool. A configured executor affects worker execution; it does not replace WorkManager's persistence, constraints, or scheduling model.[^13]

### Kotlin dispatchers versus custom pools

For Kotlin code, `Dispatchers.Default` is designed for CPU-intensive coroutine work and `Dispatchers.IO` for blocking I/O. The IO dispatcher has a documented parallelism limit that can be configured; it shares resources with Default in ways that make dispatcher names an abstraction rather than a promise of physically separate threads. Check the kotlinx.coroutines version in the app and avoid copying old thread-count formulas into every project.[^9][^10]

Use `withContext(Dispatchers.IO)` around a blocking boundary in a main-safe repository method, or inject a limited dispatcher/executor when isolation is required. Do not put every operation on a custom pool by habit. A suspend function can still block the thread if it calls blocking code without moving that boundary. See [[android-coroutines-guide]] and [[kotlin-coroutines]].

~~~kotlin
class CatalogRepository(
    private val api: BlockingCatalogApi,
    private val ioDispatcher: CoroutineDispatcher,
) {
    suspend fun loadCatalog(): Catalog = withContext(ioDispatcher) {
        api.fetchCatalog() // Blocking boundary is isolated here.
    }
}
~~~

This keeps the caller's API main-safe. It does not make `fetchCatalog()` cancellable if that library ignores interruption, and it does not decide how long the caller's coroutine should live.

## Choosing a policy

| Need | Good starting point | Reconsider when |
|---|---|---|
| CPU-heavy independent computations | `Dispatchers.Default` or a small bounded CPU pool | Traces show contention, blocked worker threads, or interference with latency-sensitive work. |
| A blocking Java API with bounded concurrency | Injected `ThreadPoolExecutor` with a finite queue and explicit rejection | The queue regularly saturates or work needs persistence/retry. |
| Screen-bound Kotlin request | `viewModelScope` plus a main-safe repository | The work must outlive the ViewModel or survive process death. |
| Deferrable work after app exit | WorkManager request with persisted input and constraints | It is immediate, ongoing user-visible work that requires another platform API. |
| Main-thread callback delivery | A main executor or main-looper handler | The result can arrive after the observer or screen has been replaced. |
| Delayed work only within the current process | `ScheduledExecutorService` or coroutine delay | The timer must survive process death or follow system constraints. |

A pool is not automatically faster than creating one thread for each rare task; it is a resource and scheduling policy whose benefit depends on reuse, load, and queueing. Similarly, coroutines are not automatically non-blocking: their value is structured composition, suspension, and cancellation when the underlying operations cooperate. Choose from the requirements, then measure.

## Check your understanding

1. Why can an unbounded queue keep a `ThreadPoolExecutor` from growing toward `maximumPoolSize`?
2. What happens when a bounded queue is full and the maximum worker count has been reached?
3. Why can `CallerRunsPolicy` be dangerous when submission originates from the Android main thread?
4. What does `shutdownNow()` attempt, and what must the caller do to wait for actual termination?
5. Why can a `Future` contain a failure that no UI ever observes?
6. When is a serial executor a deliberate policy, and when does it create unrelated head-of-line delay?
7. Which parts of an executor's lifetime belong to the application/container, and which belong to a screen request?
8. Why is a scheduled executor not a substitute for WorkManager?
9. What assumptions hide behind `cores × (1 + wait/service)` sizing advice?
10. What should you measure before changing pool size or queue capacity?

## Key cards

**Executor versus pool** — `Executor` separates submission from execution; `ThreadPoolExecutor` is one policy implementation with worker and queue limits.

**Queue before maximum** — With an unbounded queue, tasks can accumulate after core workers are busy; the maximum worker count often never becomes relevant.

**Rejection is behavior** — Abort, caller-runs, discard, and discard-oldest have different failure, latency, and data-loss consequences.

**Future failures** — `submit()` stores task failures in its `Future`; inspect completion rather than assuming an exception reaches the UI.

**Ownership** — The executor owner controls pool shutdown; the request owner controls cancellation/stale-result policy. Those owners may be different.

## Sources and further reading

Java SE API documentation and Android/Kotlin platform guides below support the implementation and migration claims. The examples are scoped to JVM executor behavior unless they explicitly name Android APIs; consult the app's Android and library versions before relying on an exact configuration point.

1. Oracle Java SE 17 API, [`ThreadPoolExecutor`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html).
2. Oracle Java SE 17 API, [`ExecutorService`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ExecutorService.html).
3. Oracle Java SE 17 API, [`Executors`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Executors.html).
4. Oracle Java SE 17 API, [`ThreadFactory`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ThreadFactory.html).
5. Oracle Java SE 17 API, [`RejectedExecutionHandler`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/RejectedExecutionHandler.html).
6. Android Developers, [Threads and UI performance](https://developer.android.com/topic/performance/threads).
7. Android Developers, [Kotlin coroutines on Android](https://developer.android.com/kotlin/coroutines).
8. kotlinx.coroutines API, [`Dispatchers.IO`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-i-o.html) and [`Dispatchers.Default`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-default.html).
9. Android Developers, [Persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent).
10. AndroidX Room API, [`RoomDatabase.Builder.setQueryExecutor`](https://developer.android.com/reference/androidx/room/RoomDatabase.Builder#setQueryExecutor(java.util.concurrent.Executor)) and [`setTransactionExecutor`](https://developer.android.com/reference/androidx/room/RoomDatabase.Builder#setTransactionExecutor(java.util.concurrent.Executor)).
11. AndroidX Work API, [`Configuration.Builder.setExecutor`](https://developer.android.com/reference/androidx/work/Configuration.Builder#setExecutor(java.util.concurrent.Executor)).
12. Android API reference, [`StrictMode`](https://developer.android.com/reference/android/os/StrictMode).
13. Android Developers, [Processes and threads](https://developer.android.com/guide/components/processes-and-threads).
14. Oracle Java SE 17 API, [`Executor`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Executor.html).
15. Oracle Java SE 17 API, [`Future`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Future.html).

[^1]: `Executor` separates task submission from the execution mechanism; see Oracle's [`Executor`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Executor.html) contract and Android's [threading guidance](https://developer.android.com/topic/performance/threads).
[^2]: Android's [Kotlin coroutines guide](https://developer.android.com/kotlin/coroutines) describes coroutine dispatchers and structured work as a Kotlin alternative.
[^3]: See Oracle's [ExecutorService](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ExecutorService.html) and [Executors](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Executors.html) APIs for lifecycle and task-submission methods.
[^4]: `ThreadFactory` controls worker creation and naming; see Oracle's [`ThreadFactory` API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ThreadFactory.html).
[^5]: The `ThreadPoolExecutor` API documents the worker/queue/growth/rejection algorithm, keep-alive, and rejection handlers: [reference](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html).
[^6]: The `Executors` API documents the standard factories and their backing queue/thread policies: [reference](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Executors.html).
[^8]: Android's [thread performance guide](https://developer.android.com/topic/performance/threads) describes main-thread responsiveness and background execution.
[^9]: Android's [Kotlin coroutines guide](https://developer.android.com/kotlin/coroutines) explains `Dispatchers.Default` and `Dispatchers.IO` use on Android.
[^10]: The kotlinx.coroutines [`Dispatchers.IO`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-i-o.html) and [`Dispatchers.Default`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-default.html) API references document their intended workloads and configuration contracts.
[^11]: Android's [persistent work guide](https://developer.android.com/develop/background-work/background-tasks/persistent) explains why in-process scheduling and persistent background scheduling are distinct.
[^12]: Room documents its distinct [query executor](https://developer.android.com/reference/androidx/room/RoomDatabase.Builder#setQueryExecutor(java.util.concurrent.Executor)) and [transaction executor](https://developer.android.com/reference/androidx/room/RoomDatabase.Builder#setTransactionExecutor(java.util.concurrent.Executor)) configuration points.
[^13]: WorkManager's [executor configuration](https://developer.android.com/reference/androidx/work/Configuration.Builder#setExecutor(java.util.concurrent.Executor)) configures worker execution; it does not replace WorkManager request persistence or constraints.
[^14]: Android's [`StrictMode` reference](https://developer.android.com/reference/android/os/StrictMode) describes detecting selected accidental main-thread operations; it is not a general performance profiler.
[^15]: Android's [process and thread guide](https://developer.android.com/guide/components/processes-and-threads) explains main-thread responsibilities and worker-thread boundaries.
[^16]: The Java [`Executor` API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Executor.html) is the minimal submission contract.
[^17]: Oracle's [`Future` API](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/Future.html) documents blocking `get()`, cancellation requests, and exception retrieval.
