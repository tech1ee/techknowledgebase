---
title: "Kotlin Coroutines on Android: Ten Failure Patterns and How to Fix Them"
created: 2025-12-22
modified: 2026-11-07
type: deep-dive
area: android
confidence: high
tags:
  - topic/android
  - topic/kotlin
  - topic/coroutines
  - type/deep-dive
  - level/intermediate
related:
  - "[[android-async-evolution]]"
  - "[[android-threading]]"
  - "[[kotlin-coroutines]]"
  - "[[android-async-testing]]"
  - "[[android-background-work]]"
cs-foundations: [structured-concurrency, cooperative-cancellation, thread-safety, exception-propagation]
prerequisites:
  - "[[android-threading]]"
  - "[[android-activity-lifecycle]]"
reading_time: 28
difficulty: 5
---

# Kotlin Coroutines on Android: Ten Failure Patterns and How to Fix Them

## Prerequisites

You should be comfortable reading a `suspend` function, launching a coroutine, and recognizing the Android main thread. If scopes and jobs are new, first read [[kotlin-coroutines]] and [[android-threading]]. For a hands-on treatment of virtual time, cancellation, and Flow tests, continue with [[android-async-testing]].

## Why coroutine bugs are usually ownership bugs

Coroutines make it inexpensive to suspend a task while it waits. They do not make work immortal, automatically non-blocking, safe to share, or correct for every screen lifecycle. Most production mistakes come from losing track of one of four things:

1. **Who owns this work?** The owner determines when it should stop.
2. **Where does it run?** A dispatcher schedules coroutine continuations; it does not change a blocking API into a suspending one.
3. **How does failure travel?** `Job`, `SupervisorJob`, `launch`, and `async` have distinct propagation rules.
4. **What is the value contract?** State, broadcast events, and durable work have different delivery and lifetime guarantees.

Use these questions before reaching for a new scope, dispatcher, or exception handler. A coroutine is not a thread: many coroutines may share a thread, and one coroutine may resume on a different thread after suspension. The analogy is useful only if you keep scheduling, ownership, and thread-safety separate.

```mermaid
flowchart TD
  A[An operation begins] --> B{Who needs the result?}
  B -->|One screen or ViewModel| C[Use the owner's lifecycle scope]
  B -->|App process, explicitly| D[Use an injected, named application scope]
  B -->|Must survive process death| E[Persist intent and schedule durable work]
  C --> F{What kind of operation?}
  D --> F
  E --> G[WorkManager or another durable system]
  F -->|CPU work| H[Default or injected dispatcher]
  F -->|Blocking call| I[IO or injected dispatcher]
  F -->|Already suspending, main-safe API| J[Keep caller context unless API says otherwise]
```

The diagram is a decision aid, not a rule that every network or database call needs an `IO` wrapper. Many Android libraries expose main-safe suspending APIs and perform their own scheduling. Confirm the API contract before adding another context switch. Android's coroutine guidance recommends making repository APIs main-safe and injecting dispatchers so tests can control execution ([best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices), [architecture guidance](https://developer.android.com/topic/libraries/architecture/coroutines)).

## 1. Launching unowned work in `GlobalScope`

`GlobalScope` has no parent `Job` representing a screen, request, or feature. A child launched there is not cancelled when a caller disappears. That makes it a poor default for UI work and a frequent way to create work whose result nobody can observe or cancel. It is not a theorem that the symbol can never appear in production: a deliberately process-lifetime task can be valid when that lifetime and failure policy are explicit. Prefer an owned application scope in that narrow case. If work must survive process death or device restart, a process scope is insufficient; persist the request and use a durable scheduler such as WorkManager.

**Bad fit: work outlives the screen that asked for it.**

```kotlin
fun refreshProfile() {
    GlobalScope.launch {
        val profile = api.fetchProfile()
        activity.show(profile) // The Activity may already be gone.
    }
}
```

The central defect is not merely that the reference might leak. The owner and cancellation contract are missing. A long request could waste bandwidth, and a completion could target stale UI. A weak reference does not repair ownership: it only changes whether one object can be reached, while leaving the task's purpose and result handling unresolved.

**Tie screen work to a screen-owned model.**

```kotlin
class ProfileViewModel(
    private val repository: ProfileRepository,
) : ViewModel() {
    private val _profile = MutableStateFlow<ProfileUiState>(ProfileUiState.Loading)
    val profile: StateFlow<ProfileUiState> = _profile.asStateFlow()

    fun refresh() = viewModelScope.launch {
        _profile.value = ProfileUiState.Loading
        _profile.value = try {
            ProfileUiState.Ready(repository.loadProfile())
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: IOException) {
            ProfileUiState.Failed(failure)
        }
    }
}
```

A `ViewModel` commonly survives configuration changes and its `viewModelScope` is cancelled when that ViewModel is cleared. It is not automatically a durable job queue. In a View-based screen, `lifecycleScope` ends with its lifecycle owner; collecting UI state should additionally respect visibility, as shown in mistake 7. For work intentionally shared across the process, inject a scope owned by the application component and give it a `SupervisorJob`, a name, a dispatcher policy, and an error-reporting path. Keep its API narrow so callers cannot silently create arbitrary immortal work. The `GlobalScope` API documentation itself describes its lifecycle as outside structured concurrency and recommends avoiding it for ordinary application work ([API reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-global-scope/)).

## 2. Treating `SupervisorJob` as an exception handler

A regular parent `Job` has fail-fast behavior: when a child fails with a non-cancellation exception, the failure cancels the parent and its other children. `SupervisorJob` changes this relationship so one child's failure does not cancel its siblings. It does **not** consume the exception, turn failure into a value, or make a failing operation succeed. The caller still needs an explicit failure policy.

A supervision boundary is useful when sibling tasks are independent—for example, loading recommendations while a primary profile request is still useful. It is confusing when dependent tasks need all-or-nothing semantics. In that case, use ordinary structured concurrency and let failure cancel the group.

```kotlin
suspend fun loadDashboard(): Dashboard = coroutineScope {
    val profile = async { repository.profile() }
    val notices = async { repository.notices() }
    Dashboard(profile.await(), notices.await()) // Failure cancels the sibling.
}
```

For independent tasks, isolate and report each failure where it is launched:

```kotlin
suspend fun refreshIndependentWidgets(
    report: (IOException) -> Unit,
) = supervisorScope {
    launch {
        try {
            repository.refreshWeather()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: IOException) {
            report(failure)
        }
    }
    launch {
        try {
            repository.refreshNews()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: IOException) {
            report(failure)
        }
    }
}
```

The callback reports expected I/O failure; it does not handle programming errors. `viewModelScope` uses supervised children so an unrelated child failure need not cancel every sibling, but that does not mean exceptions from `launch` are handled. A root `launch` failure can still reach the platform's uncaught-exception handling and crash the process. Catch expected errors at the operation boundary or use a handler for deliberate reporting at a root coroutine. Kotlin's exception documentation distinguishes propagation by `launch` and `async` and describes supervision as a change in propagation, not suppression ([exception handling](https://kotlinlang.org/docs/exception-handling.html)).

```mermaid
flowchart LR
  P[Parent coroutine] --> J[Regular Job]
  J --> A[Child A fails]
  J --> X[Parent is cancelled]
  X --> B[Sibling B is cancelled]
  P2[Supervising parent] --> S[SupervisorJob]
  S --> C[Child C fails; handle its failure]
  S --> D[Sibling D can continue]
```

Use `supervisorScope` for a local group whose children can fail independently. Avoid manually creating a `SupervisorJob` inside a function and never attaching or cancelling it: that simply introduces another owner whose lifetime must be managed. A `CoroutineExceptionHandler` is a last-resort handler for uncaught exceptions in a root coroutine context, especially `launch`. It is not a substitute for local recovery, and it does not receive an `async` failure instead of `await()`; `Deferred.await()` rethrows that failure to its caller.

## 3. Calling `runBlocking` from production UI or request code

`runBlocking` bridges a regular blocking caller to suspending code. It blocks the thread that calls it until its coroutine completes. A `delay` inside the block suspends the coroutine, but the outer call still prevents that caller from returning. On Android's main thread, this can freeze drawing and input; on a bounded worker pool, repeated blocking can consume the threads needed to make progress.

```kotlin
// Avoid in an Activity, ViewModel method, repository, or request handler.
val user = runBlocking { repository.loadUser() }
```

Keep a suspending call chain suspending instead:

```kotlin
fun refresh() = viewModelScope.launch {
    val user = repository.loadUser()
    show(user)
}
```

`runBlocking` is appropriate at a true synchronous boundary: a small command-line `main`, a test that intentionally exercises blocking integration, or a legacy API adapter that must block and is not on a latency-sensitive thread. For coroutine tests, prefer `runTest` and a shared test scheduler so virtual delays are deterministic; see [[android-async-testing]]. Never “fix” a UI call by wrapping it in `runBlocking(Dispatchers.IO)`: the call site still blocks its caller. Kotlin's coroutine builders document `runBlocking` as a bridge, not as a replacement for suspension ([coroutine guide](https://kotlinlang.org/docs/coroutines-guide.html)).

## 4. Swallowing cancellation or writing work that cannot stop

Cancellation is cooperative. A coroutine is cancelled by changing its `Job` state; code observes that cancellation at cancellable suspension points or when it checks the job. A CPU-bound loop that never suspends and never checks cancellation can keep running after its owner has moved on. Blocking APIs may not respond promptly to coroutine cancellation unless their own cancellation mechanism is connected.

```kotlin
// Wrong: cancellation is converted into an ordinary error value.
try {
    repository.load()
} catch (failure: Exception) {
    return Result.failure(failure) // Also catches CancellationException.
}
```

Catch only the error you can recover from, or rethrow cancellation first:

```kotlin
try {
    repository.load()
} catch (cancelled: CancellationException) {
    throw cancelled
} catch (failure: IOException) {
    showOfflineState(failure)
}
```

The same trap applies to Kotlin's `runCatching`, which catches `Throwable`, including `CancellationException`. Put cancellation-aware recovery in one reviewed helper rather than repeating an unsafe catch at every call site.

For CPU work with long loops, check periodically:

```kotlin
suspend fun encode(records: List<Record>): ByteArray {
    val output = ByteArrayOutputStream()
    for ((index, record) in records.withIndex()) {
        if (index % 256 == 0) currentCoroutineContext().ensureActive()
        output.write(encodeOne(record))
    }
    return output.toByteArray()
}
```

For a cancellable delay, use `delay`, not `Thread.sleep`. For a callback API, use a cancellable adapter such as `suspendCancellableCoroutine` and connect cancellation to the callback's cancel handle. For blocking APIs, move the blocking call to an appropriate dispatcher and check whether interruption or a library-specific cancel method is supported. A coroutine timeout can request cancellation; it cannot magically terminate arbitrary non-cooperative native or blocking work. The official guide emphasizes this cooperative contract and warns against consuming cancellation as an ordinary failure ([cancellation and timeouts](https://kotlinlang.org/docs/coroutines-cancellation.html)).

## 5. Choosing a dispatcher by habit instead of by the operation

A dispatcher answers **where continuations are scheduled**. It does not tell you whether a library call is already main-safe, and it does not make an expensive algorithm faster by itself.

| Dispatcher | Typical use | Not a guarantee |
|---|---|---|
| `Dispatchers.Main` | UI state and platform APIs that require the main thread | Not a place for blocking I/O or long CPU work |
| `Dispatchers.Default` | CPU-intensive Kotlin work, such as parsing or image transforms | Not a promise of one new thread per coroutine |
| `Dispatchers.IO` | Blocking I/O APIs that would otherwise occupy a CPU worker or the main thread | Not required around every suspending network or database API |
| Injected dispatcher | Tests, libraries, and code that needs a chosen execution policy | Does not make the underlying operation cancellable |

A clean boundary makes a blocking implementation main-safe:

```kotlin
class LegacyFileRepository(
    private val ioDispatcher: CoroutineDispatcher,
    private val files: BlockingFileClient,
) {
    suspend fun readDocument(id: String): Document =
        withContext(ioDispatcher) { files.read(id) }
}
```

The caller need not know the implementation blocks:

```kotlin
viewModelScope.launch {
    _state.value = UiState.Ready(repository.readDocument(id))
}
```

Room requires a `suspend` DAO method for one-shot coroutine queries and does not permit database access on the main thread; use that documented API rather than adding an `IO` switch by habit ([Room asynchronous queries](https://developer.android.com/training/data-storage/room/async-queries)). Similarly, a Retrofit suspend endpoint or another library's suspending API may already dispatch its blocking work internally. Check the library's contract and avoid redundant switches. Conversely, adding `suspend` to a method that calls `Thread.sleep` does not make it non-blocking; see mistake 10. Android recommends dispatcher injection and main-safe data-layer APIs ([best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)). Avoid teaching numeric pool-size rules: scheduler parallelism and I/O sharing are implementation details that can evolve and are not an application-level capacity contract.

## 6. Swallowing exceptions or assuming `launch` and `async` fail the same way

A `launch` returns a `Job`; it represents work with no result. An `async` returns a `Deferred<T>` whose result or failure is observed with `await()`. Under a regular parent, a non-cancellation child failure can cancel the parent immediately, even if the caller has not yet reached `await()`. Under supervision, the failure is isolated from siblings, but an `async` caller still needs to await and handle its `Deferred`.

```kotlin
suspend fun search(query: String): SearchResult = coroutineScope {
    val local = async { localIndex.search(query) }
    val remote = async { api.search(query) }
    merge(local.await(), remote.await())
}
```

This is structured parallelism: if either required result fails, the other task is cancelled. Do not launch these tasks into a detached scope and then pretend their failure is returned by `search`.

Handle expected domain or transport failures close to the operation that can recover. Let programming errors remain visible. When translating failure into UI state, preserve cancellation:

```kotlin
suspend fun loadState(): UiState = try {
    UiState.Ready(repository.load())
} catch (cancelled: CancellationException) {
    throw cancelled
} catch (failure: IOException) {
    UiState.Offline(failure.message ?: "Connection failed")
}
```

A `CoroutineExceptionHandler` can log or report an otherwise uncaught exception from a root `launch`; it cannot resume a failed coroutine or make a child successful. Put it on the actual root context, not every nested scope. For `async`, handle the exception where `await()` is called. Avoid an empty catch, `catch (Throwable) { }`, and “return an empty list” fallbacks that make an outage indistinguishable from a valid empty result. Kotlin's exception reference explains builder-specific propagation and the exception transparency of `CoroutineExceptionHandler` ([official reference](https://kotlinlang.org/docs/exception-handling.html)).

## 7. Capturing a `View` or `Activity` beyond its lifecycle

A coroutine closure can retain everything it captures. If a long-lived job captures an Activity, binding, or adapter, those objects remain reachable until the job finishes or is cancelled. This is a lifetime mismatch: a screen-owned task belongs in a screen-owned scope, while a ViewModel should expose state rather than hold a View.

Avoid “fixes” based on `WeakReference` or forced garbage collection. Garbage collection timing is not a reliable correctness contract, and a weak reference can simply turn a lifecycle bug into a missing callback.

For Views, use the **view** lifecycle for collection and start it only while the screen is visible:

```kotlin
viewLifecycleOwner.lifecycleScope.launch {
    viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
        viewModel.profile.collect(::render)
    }
}
```

`lifecycleScope` is cancelled when its owner is destroyed. `repeatOnLifecycle(STARTED)` additionally cancels the collection while the owner is below `STARTED` and starts a new collection when it returns. In a Fragment, `viewLifecycleOwner` matters because the Fragment can remain alive after its View has been destroyed. In Compose, use lifecycle-aware collection such as `collectAsStateWithLifecycle` when the UI should stop collecting while not visible. A ViewModel may outlive a configuration change, but it should not store an Activity or binding.

The essential review question is not “could this leak?” but “does the coroutine's owner outlive every object and result it uses?” Android's lifecycle coroutine guidance distinguishes the ViewModel, lifecycle, and view lifecycle scopes and demonstrates visibility-aware collection ([lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines), [Views guidance](https://developer.android.com/topic/libraries/architecture/views/coroutines-views)).

## 8. Holding a lock too long or using the wrong synchronization primitive

Coroutines can run concurrently, even when each coroutine is sequential. Shared mutable state therefore still needs a synchronization strategy. `Mutex` is useful when a critical section must suspend while waiting for exclusive access. It is not a universal replacement for an atomic value, a thread-safe collection, a database transaction, or an actor-style owner.

```kotlin
private val mutex = Mutex()
private val balances = mutableMapOf<AccountId, Long>()

suspend fun transfer(from: AccountId, to: AccountId, cents: Long) {
    require(cents > 0)
    mutex.withLock {
        val balance = balances.getValue(from)
        require(balance >= cents)
        balances[from] = balance - cents
        balances[to] = balances.getValue(to) + cents
    }
}
```

Keep the critical section small. Do not hold this in-memory lock while performing slow network I/O: it serializes unrelated callers and does not create a distributed transaction. If the state is persisted, enforce the invariant in the database transaction instead.

`Mutex.withLock` suspends while waiting and releases the lock in a `finally` path even when the protected block throws. Its `action` lambda is non-suspending, so a suspend call inside `withLock {}` does not compile. Unlike a JVM `synchronized` monitor, acquiring a coroutine mutex with `lock()` can suspend the waiter instead of blocking its thread. If a design truly must hold the lock across suspension, use `lock()` and release it in `finally`; first ask whether the operation can be redesigned so slow work happens outside the critical section. A normal Kotlin `synchronized {}` block is not suspending either. A lock can still be the wrong design when updates can be expressed as an atomic transform, confined to one owner, or enforced by a database transaction.

`MutableStateFlow.update` is atomic for its value, but its transform may be evaluated more than once under contention. Keep that lambda free of side effects:

```kotlin
_state.update { current -> current.copy(count = current.count + 1) }
```

Do not send analytics, increment an external counter, or consume a one-time token inside `update`. The official `Mutex` reference documents its suspending lock and JVM memory semantics ([API reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/)).

## 9. Using `StateFlow`, `SharedFlow`, and `Channel` as if they had the same delivery contract

Choose by the question the consumer asks:

- **StateFlow:** “What is the latest state?” It always has an initial value, retains a current value, and conflates updates for slow collectors. A nullable state value is allowed when `null` is part of the domain. Reading `.value` is thread-safe; updating a View still belongs on the right UI context.
- **SharedFlow:** “What values should active subscribers observe?” Replay, extra buffer capacity, and overflow policy determine behavior. The default has no replay and no extra buffer: when there are no subscribers, an emitted value is not retained; with active subscribers, `emit` can suspend until they accept it. Do not call that “exactly once” or assume every configuration drops events.
- **Channel:** “How do producers and receivers exchange in-memory messages?” Multiple receivers compete for elements rather than each receiving a broadcast copy. A channel is not a durable queue: process death loses in-memory messages, and it does not provide a persistent exactly-once business guarantee.

For durable actions—upload later, retry after reboot, or record a purchase workflow—persist the work intent and use WorkManager or a server-side durable queue as appropriate. A `SharedFlow` is an in-process communication primitive, not a job database.

```mermaid
flowchart TD
  Q{What does a new collector need?} -->|Current snapshot and future changes| S[StateFlow]
  Q -->|Broadcast to active collectors| H[SharedFlow]
  Q -->|One in-memory receiver consumes a message| C[Channel]
  Q -->|Must survive owner or process death| W[Persist intent and use durable work]
  S --> S1[Initial value; latest state; conflated]
  H --> H1[Replay and buffer policy define delivery]
  C --> C1[Receivers compete; not broadcast]
```

A common counterexample is a one-shot navigation event placed into `MutableSharedFlow(replay = 0)` before any collector is active. With no subscriber, that value is discarded. Decide whether the event should be represented as persistent UI state, replayed, buffered, or persisted. Each option changes semantics; no primitive can infer the intended behavior. The [Kotlin Flow guide](https://kotlinlang.org/docs/coroutines-flow.html) walks through cold and hot flows; consult the API descriptions for [StateFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/) and [SharedFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/), plus Android's [StateFlow and SharedFlow guidance](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow).

## 10. Putting a blocking call inside a `suspend` function

The `suspend` modifier means the function may suspend and resume through a continuation. It does not move the function to a worker thread and does not make a blocking call asynchronous.

```kotlin
// Still blocks whichever thread calls this function.
suspend fun loadLegacy(): String {
    Thread.sleep(500)
    return blockingClient.read()
}
```

Prefer an asynchronous/suspending library API. If only a blocking API exists, isolate it on an injected dispatcher and connect cancellation to the underlying operation where possible:

```kotlin
class LegacyRepository(
    private val ioDispatcher: CoroutineDispatcher,
    private val client: BlockingClient,
) {
    suspend fun load(): String = withContext(ioDispatcher) {
        client.read()
    }
}
```

This prevents the caller's main or CPU worker thread from being occupied, but it does not prove the call itself is interruptible. If `read()` can block forever and has no timeout or cancellation hook, the coroutine may remain unfinished even after cancellation was requested. Configure the client's timeout and use its cancellation mechanism. Do not use `delay` as a replacement for I/O; it only suspends for time.

## Debugging: follow ownership and context, not just thread names

Name long-lived scopes and important jobs with `CoroutineName` when logs or dumps need to show their purpose. Include request or entity identifiers in structured log fields, not only in a label that is lost at a boundary. Record when work starts, completes, fails, and is cancelled, without logging secrets or full personal data.

A thread dump can show blocked threads, but it is not a complete view of suspended coroutines. Use the coroutine debugger in the IDE or library-supported debug facilities for coroutine stacks and creation sites. A coroutine dump is a snapshot of diagnostic state, not proof that a job is leaking. Diagnose a suspected leak by tracing the owner, cancellation path, captured references, and whether the operation should have ended. For a lifecycle UI collection, inspect the owner transitions; for blocking I/O, inspect thread stacks and client timeouts; for missing output, inspect the collector/replay contract.

## Code-review checklist

1. **Owner:** Which scope owns this job, and what exact event cancels it?
2. **Lifetime:** Does the job retain a View, Activity, binding, or request beyond its valid lifetime?
3. **Durability:** Must the work survive process death? If so, why is it only in memory?
4. **Failure:** Where are expected failures translated or reported? Does cancellation still propagate?
5. **Concurrency:** Are sibling failures meant to cancel each other, or are they truly independent?
6. **Context:** Is the operation CPU-bound, blocking, or already main-safe and suspending?
7. **Testability:** Can dispatchers, clocks, and external clients be controlled in a deterministic test?
8. **State contract:** Does a consumer need current state, a broadcast, competing work distribution, or durable delivery?
9. **Shared state:** Is an invariant atomic, confined, protected by a short lock, or owned by a database transaction?
10. **Evidence:** Does the test cover the failure and cancellation case, not just the happy path?

## Cancellation-safe result conversion

Sometimes an API boundary intentionally returns a result-like value. Make the cancellation exception explicit so callers do not mistake “the owner no longer wants this work” for “the operation failed.”

```kotlin
suspend fun <T> runSuspendCatching(
    block: suspend () -> T,
): Result<T> = try {
    Result.success(block())
} catch (cancelled: CancellationException) {
    throw cancelled
} catch (failure: Exception) {
    Result.failure(failure)
}
```

This helper is not universally better than ordinary `try`/`catch`. It catches every other `Exception`, which may still be too broad for a domain boundary, and it does not make retry safe. Prefer catching the expected exception types and map them to a documented result contract. If you do retry, bound the attempts, use a deadline or backoff that respects cancellation, and avoid retrying non-idempotent work without an idempotency design. Never catch `Throwable` merely to produce `Result.failure`: fatal VM errors should not be normalized as routine application failures.

## Check your understanding

> [!question]- A `viewModelScope` request is cancelled when the phone rotates. Is that expected?
> Normally a ViewModel survives a configuration change, so its scope is not cancelled solely by rotation. Check whether the job was launched from an Activity or Fragment `lifecycleScope`, whether the ViewModel was actually cleared, whether a key change restarted a Compose effect, or whether a parent operation cancelled it. Follow the actual owner rather than assuming every cancellation is a leak.

> [!question]- A function is marked `suspend`, so can it safely be called from the main thread?
> Not necessarily. `suspend` permits suspension but does not choose a dispatcher. The API must be main-safe: it either performs blocking work elsewhere or uses non-blocking suspension. A blocking implementation needs an appropriate dispatcher and timeout/cancellation policy.

> [!question]- Does adding `SupervisorJob` mean a failed `launch` is handled?
> No. It can prevent that failure from cancelling sibling jobs. The exception still needs a local recovery or root-level reporting policy; otherwise an uncaught `launch` exception can reach the platform's uncaught handler.

> [!question]- Does `MutableSharedFlow(replay = 0)` always drop events?
> No. It does not retain emissions when there are no subscribers. With active subscribers, the default `emit` suspends until they receive the value. Replay, buffer capacity, and overflow policy alter the behavior.

> [!question]- Why must cancellation be rethrown from a broad catch?
> Cancellation is control flow from the owner. Turning it into a normal error result makes the cancelled task look successful or recoverable and can let unnecessary work continue. Catch cancellation separately and rethrow it.

## Key cards

**What does structured concurrency give you?**

A tree of jobs makes parent-child lifetime and failure propagation explicit. Cancelling an owner requests cancellation of its children. A scope is useful only when its owner and lifetime are clear.

**When is `SupervisorJob` useful?**

When independent child tasks should not cancel one another. It isolates sibling lifetime; it does not consume exceptions or remove the need for a failure policy.

**How do `launch` and `async` differ?**

`launch` returns a `Job` for work without a result. `async` returns `Deferred<T>` and its result or failure is observed by `await()`. A child failure may still cancel a regular parent before `await()` is called.

**Which dispatcher should I choose?**

Main for UI-affine work, Default for CPU-bound work, and IO for blocking I/O. First determine whether the API already suspends and is main-safe. Inject dispatchers where execution policy should be testable.

**How do I collect a Flow in a View?**

Use the view lifecycle and `repeatOnLifecycle(STARTED)` so collection stops while the view is not visible and restarts with the lifecycle. For Compose, use lifecycle-aware state collection when visibility should control collection.

**What is the difference between StateFlow and SharedFlow?**

StateFlow represents a current value and requires an initial value. SharedFlow broadcasts according to replay, buffer, and overflow settings. Neither is durable across process death.

## Sources and further reading

The primary references below support API and platform behavior. Their guarantees are deliberately separated from application-specific recommendations in this chapter.

- [Kotlin Coroutines guide](https://kotlinlang.org/docs/coroutines-guide.html) — coroutine builders and core concepts.
- [Kotlin cancellation and timeouts](https://kotlinlang.org/docs/coroutines-cancellation.html) — cooperative cancellation and cancellation-aware cleanup.
- [Kotlin exception handling](https://kotlinlang.org/docs/exception-handling.html) — propagation, supervision, `launch`, `async`, and exception handlers.
- [Android coroutine best practices](https://developer.android.com/kotlin/coroutines/coroutines-best-practices) — main-safe APIs and dispatcher injection.
- [Android lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines) — lifecycle and ViewModel scope boundaries.
- [Android coroutine collection in Views](https://developer.android.com/topic/libraries/architecture/views/coroutines-views) — visibility-aware collection from a View lifecycle.
- [`GlobalScope` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-global-scope/) — lifetime and structured-concurrency caveats.
- [`Mutex` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/) — suspending mutual exclusion and memory semantics.
- [`StateFlow` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/) and [`SharedFlow` API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/) — current-state and broadcast contracts.
- [Android StateFlow and SharedFlow](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow) — choosing a Flow type for UI state and events.

For the reasoning behind ownership and cancellation, Roman Elizarov's essay [Structured concurrency](https://medium.com/@elizarov/structured-concurrency-722d765aa952) is a useful conceptual reading, not an API contract. Roman Elizarov's [Java Concurrency in Practice](https://jcip.net/) remains useful background for visibility and shared-state reasoning, but its Java examples are not coroutine-specific. For Kotlin-specific depth, see Marcin Moskala, *Kotlin Coroutines: Deep Dive* (2022). Verify library behavior against the version your application actually ships; coroutine and AndroidX APIs evolve independently.

## Where to go next

| If you want to… | Continue with… | Why it connects |
|---|---|---|
| Learn coroutine builders and context | [[kotlin-coroutines]] | Establishes the primitives used throughout this chapter |
| Understand thread scheduling on Android | [[android-threading]] | Separates UI affinity, blocking, and dispatcher scheduling |
| Test cancellation and Flow deterministically | [[android-async-testing]] | Applies virtual time and controlled dispatchers to these failure cases |
| Schedule work that must persist | [[android-background-work]] | Moves from in-process coroutine lifetime to durable work ownership |
| Review Android lifecycle foundations | [[android-activity-lifecycle]] | Explains Activity, Fragment, View, and configuration-change lifetimes |
| Compare concurrency failures across clients | [[ios-concurrency-mistakes]] | Contrasts platform lifecycle and cancellation models |
| Return to the Android learning map | [[android-overview]] | Shows prerequisites and neighboring platform topics |
