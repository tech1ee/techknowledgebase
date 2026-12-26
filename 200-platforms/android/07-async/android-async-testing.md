---
title: "Testing Asynchronous Kotlin and Android Code"
created: 2026-02-14
modified: 2026-11-07
type: deep-dive
status: published
confidence: high
tags:
  - topic/android
  - topic/kotlin
  - type/deep-dive
  - level/intermediate
related:
  - "[[kotlin-testing]]"
  - "[[android-testing]]"
  - "[[android-coroutines-guide]]"
  - "[[android-flow-guide]]"
  - "[[kotlin-coroutines]]"
  - "[[android-background-work]]"
prerequisites:
  - "[[android-coroutines-guide]]"
  - "[[kotlin-testing]]"
reading_time: 30
difficulty: 5
---

# Testing Asynchronous Kotlin and Android Code

Coroutine tests become dependable when they control the things that make asynchronous code difficult to reason about: scheduling, time, cancellation, and the lifetime of collectors. The `kotlinx-coroutines-test` library supplies a virtual-time scheduler and test dispatchers. Android's coroutine guidance shows how to replace `Dispatchers.Main` in local JVM tests. Turbine is an optional library that makes assertions about `Flow` emissions concise.

The central idea is simple: **make time and dependencies controllable, then assert on observable behavior**. A coroutine test is not automatically deterministic just because it uses `runTest`; any production dispatcher, real network, database, clock, or unmanaged scope can still introduce real concurrency and nondeterminism.

> **Prerequisites**
> - [[android-coroutines-guide]] — coroutine scopes, dispatchers, structured concurrency, and cancellation.
> - [[kotlin-testing]] — test lifecycle, assertions, fakes, and mocks.
> - [[android-flow-guide]] — cold `Flow`, `StateFlow`, and `SharedFlow`.

## The learning path

Start by testing a suspending function with `runTest`. Next, learn how a `TestDispatcher` schedules launched work and how virtual time advances. Then replace `Dispatchers.Main` when a local JVM test exercises `viewModelScope`. Finally, choose a test style for streams: read a `StateFlow.value` when only the current state matters, or collect emissions when the transitions themselves are part of the contract.

This order matters. Turbine cannot repair a test that uses the wrong scheduler, and `advanceUntilIdle()` cannot make a real HTTP request deterministic. First control the boundary; then choose the assertion tool.

## Why async tests fail

An asynchronous operation has more than one relevant moment: it is requested, scheduled, started, suspended, resumed, and eventually completed or cancelled. A test that asserts between those moments can observe a valid intermediate state—or can accidentally depend on a scheduling detail that production does not guarantee.

| Symptom | Likely cause | Better approach |
|---|---|---|
| A test passes locally and flakes on CI | It relies on real timing, shared mutable state, or an uncontrolled dispatcher | Inject dependencies and test dispatchers; assert on behavior rather than sleeps |
| A `viewModelScope` test crashes on the JVM | Local JVM tests do not have Android's main looper | Replace `Dispatchers.Main` for the test, or inject the scope/dispatcher where appropriate |
| `delay(5_000)` makes a unit test take five seconds | The code is not running on the test scheduler | Run it on a `TestDispatcher` that shares the test's scheduler |
| A Flow collector never finishes | A hot stream is infinite by design | Launch it in a managed background scope and cancel it, or use a bounded collection |
| An expected intermediate `StateFlow` value is missing | `StateFlow` is conflated; a slow collector may observe only the latest value | Assert on `.value` for state, or deliberately interleave emissions and collection when transitions matter |

### A useful mental model

`runTest` creates a test coroutine and a `TestCoroutineScheduler`. A `TestDispatcher` submits coroutine work to that scheduler. Advancing the scheduler runs eligible work and moves **virtual** time; it does not sleep the test thread. To control a delay, the coroutine must be using a dispatcher backed by that same scheduler.

```mermaid
flowchart LR
    A[runTest creates TestScope] --> B[TestCoroutineScheduler]
    B --> C[StandardTestDispatcher queues work]
    D[advanceTimeBy / runCurrent / advanceUntilIdle] --> B
    C --> E[Coroutine resumes at virtual time]
    F[Dispatchers.IO or real network] -. outside virtual clock .-> G[Real scheduling and time]
```

The diagram also marks the boundary of the abstraction. If code switches to `Dispatchers.IO`, a delay there is not skipped by the test scheduler. Injecting a test dispatcher can make a coroutine path controllable; it does not simulate an operating system, Android lifecycle, socket, database engine, or device scheduler.

## Set up the test dependencies

Add the coroutine test artifact with the same version as the coroutine runtime used by the project. Keep test-library versions in the version catalog or dependency-management system so that the guide's example does not freeze an old release into your build.

```kotlin
// build.gradle.kts — illustrative dependencies; use the versions selected by your project.
dependencies {
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:<coroutines-version>")
    testImplementation("org.jetbrains.kotlin:kotlin-test-junit5:<kotlin-version>")

    // Optional: use only if the project chooses Turbine for Flow assertions.
    testImplementation("app.cash.turbine:turbine:<turbine-version>")

    // Android instrumented or local Android-aware tests may also need:
    // testImplementation("androidx.test:core:<androidx-test-version>")
    // testImplementation("androidx.work:work-testing:<workmanager-version>")
}
```

For JUnit 5, configure the platform in the project as usual. The examples below use Kotlin test assertions and `runTest`; they do not depend on MockK. A fake often produces a clearer and more robust test than a mock, especially for repositories and observable state.

## First principles: `runTest` and virtual time

`runTest` is the coroutine builder intended for tests. It gives the test a `TestScope`, collects uncaught child-coroutine failures, and uses a test scheduler. With test dispatchers, delays can advance virtual time without waiting for that amount of wall-clock time.

```kotlin
@Test
fun `retry waits two virtual seconds`() = runTest {
    val start = currentTime

    delay(2_000)

    assertEquals(2_000, currentTime - start)
    // The scheduler advanced; the test did not sleep for two seconds.
}
```

Virtual time only governs coroutines dispatched through a `TestDispatcher` using the same scheduler. A call to a real clock such as `System.currentTimeMillis()`, blocking I/O, or `withContext(Dispatchers.IO)` remains real work. Do not mistake “the test uses `runTest`” for “the whole application is virtualized.”

### Two schedulers, one timeline

If a class accepts more than one test dispatcher, create them from the test's `testScheduler`. All test dispatchers used in one test should share that scheduler; otherwise each clock advances independently and ordering becomes confusing.

```kotlin
@Test
fun `injected dispatchers share virtual time`() = runTest {
    val io = StandardTestDispatcher(testScheduler)
    val cpu = StandardTestDispatcher(testScheduler)
    val events = mutableListOf<String>()

    launch(io) {
        delay(1_000)
        events += "io"
    }
    launch(cpu) {
        delay(500)
        events += "cpu"
    }

    advanceTimeBy(500)
    runCurrent() // Run work scheduled at the current virtual instant.
    assertEquals(listOf("cpu"), events)

    advanceTimeBy(500)
    runCurrent()
    assertEquals(listOf("cpu", "io"), events)
}
```

### The three scheduler controls

| Operation | What it does | Typical use |
|---|---|---|
| `runCurrent()` | Runs work scheduled for the current virtual time | Let a launched coroutine start, without advancing the clock |
| `advanceTimeBy(duration)` | Moves virtual time forward and runs tasks scheduled before the target time | Check debounce, timeout, retry delay, or periodic logic at a boundary |
| `advanceUntilIdle()` | Runs queued work and advances through scheduled delays until the scheduler has no eligible work | Finish a finite operation before asserting its final result |

At a boundary, be explicit. If work is scheduled exactly at the new target time, call `runCurrent()` after advancing when your assertion depends on that work having run. This makes the intended instant visible in the test instead of relying on a one-millisecond workaround.

```kotlin
@Test
fun `task runs at the one second deadline`() = runTest {
    var finished = false
    launch { delay(1_000); finished = true }

    advanceTimeBy(1_000)
    assertFalse(finished) // The boundary is explicit; queued current-time work remains.

    runCurrent()
    assertTrue(finished)
}
```

The scheduler is a discrete-event model, not a faster CPU. It is excellent for testing the order of scheduled coroutine work. It does not prove thread safety for code that accesses shared state from multiple real threads: a single-threaded test scheduler can serialize operations that race in production.

### Finite work and work that never completes

Structured concurrency is the default. A test should normally wait for its children to complete and should fail when a child leaks. For a collector that is intentionally long-lived, use `backgroundScope`; its children are cancelled when the test ends.

```kotlin
@Test
fun `background collector observes updates and is cancelled with test`() = runTest {
    val source = MutableStateFlow("offline")
    val seen = mutableListOf<String>()

    backgroundScope.launch {
        source.collect(seen::add)
    }
    runCurrent()
    source.value = "online"
    runCurrent()

    assertEquals(listOf("offline", "online"), seen)
}
```

Use `backgroundScope` for work that belongs to the test but should not be expected to finish, such as observing `StateFlow`. It is not a disposal mechanism for arbitrary detached production scopes. Prefer keeping production coroutines under an injected or lifecycle-owned scope.

## Choose a test dispatcher intentionally

`runTest` uses a `StandardTestDispatcher` by default. It queues newly launched coroutines until the test yields or advances the scheduler. This gives the test control over when work begins and is usually the clearest choice for business logic and timing-sensitive behavior.

`UnconfinedTestDispatcher` starts new coroutines eagerly until their first suspension point. It can simplify a focused test whose contract does not depend on scheduling order. It is not a substitute for production scheduling and can hide assumptions about when a coroutine starts.

```kotlin
@Test
fun `standard dispatcher makes the launch boundary visible`() = runTest {
    var ran = false
    launch { ran = true }

    assertFalse(ran) // The child is queued, not yet run.
    runCurrent()
    assertTrue(ran)
}
```

```kotlin
@Test
fun `unconfined dispatcher starts eagerly`() = runTest {
    var ran = false
    launch(UnconfinedTestDispatcher(testScheduler)) { ran = true }

    assertTrue(ran) // Eager until the coroutine suspends.
}
```

Do not classify one dispatcher as “safe” and the other as “unsafe.” They express different scheduling policies. Use the standard dispatcher when order and virtual time matter; use unconfined only when eager start is a deliberate simplification and the behavior under test remains meaningful under production scheduling.

## Test code that uses `Dispatchers.Main`

Android's main dispatcher is backed by the UI thread. A local JVM test does not have Android's main looper, so a class using `viewModelScope` may need a test replacement. Android instrumented tests run on a device and generally should not replace the real main dispatcher.

Set `Dispatchers.Main` before constructing code that captures or launches from it, then reset it in teardown. A JUnit 4 rule is a common reusable pattern:

```kotlin
@OptIn(ExperimentalCoroutinesApi::class)
class MainDispatcherRule(
    val dispatcher: TestDispatcher = StandardTestDispatcher(),
) : TestWatcher() {
    override fun starting(description: Description) {
        Dispatchers.setMain(dispatcher)
    }

    override fun finished(description: Description) {
        Dispatchers.resetMain()
    }
}
```

```kotlin
class ProfileViewModelTest {
    @get:Rule
    val mainRule = MainDispatcherRule()

    @Test
    fun `load publishes the profile`() = runTest {
        val viewModel = ProfileViewModel(FakeProfileRepository())

        viewModel.load("p-17")
        advanceUntilIdle()

        assertEquals(ProfileUiState.Ready("Ada"), viewModel.uiState.value)
    }
}
```

When `Dispatchers.Main` is replaced by a `TestDispatcher`, a `runTest` created afterward can use the same scheduler. For cases with an explicit dispatcher parameter, pass the test's scheduler rather than creating an unrelated one. Keep tests that mutate global `Dispatchers.Main` isolated from one another; do not run those tests concurrently unless the test framework and rule setup guarantee isolation.

### Inject dispatchers at real execution boundaries

Injecting a dispatcher is useful when production code must switch execution context. It makes the boundary visible and lets tests control coroutine delays on that dispatcher. It does not mean every `suspend` function needs a dispatcher parameter: a suspending function that does not block and does not choose a context can inherit its caller's context.

```kotlin
class SearchRepository(
    private val api: SearchApi,
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
) {
    suspend fun search(query: String): List<String> = withContext(ioDispatcher) {
        api.search(query)
    }
}

@Test
fun `repository switches through the test scheduler`() = runTest {
    val io = StandardTestDispatcher(testScheduler)
    val repository = SearchRepository(FakeSearchApi(listOf("compiler")), io)

    assertEquals(listOf("compiler"), repository.search("comp"))
}
```

Keep dispatcher injection scoped and purposeful. A `DispatcherProvider` can help a large codebase manage boundaries consistently, but a wrapper with no policy can merely add ceremony. Test the repository's observable result; separately test that expensive or blocking work is placed on the intended dispatcher when that is a real requirement.

## Test a `ViewModel` and its state

The simplest `StateFlow` test often reads its current value after the operation is complete. This verifies state as a data holder and avoids coupling the test to collector timing.

```kotlin
data class Profile(val name: String)
sealed interface ProfileUiState {
    data object Loading : ProfileUiState
    data class Ready(val name: String) : ProfileUiState
}

interface ProfileRepository {
    suspend fun load(id: String): Profile
}

class ProfileViewModel(private val repository: ProfileRepository) : ViewModel() {
    private val _uiState = MutableStateFlow<ProfileUiState>(ProfileUiState.Loading)
    val uiState: StateFlow<ProfileUiState> = _uiState.asStateFlow()

    fun load(id: String) {
        viewModelScope.launch {
            val profile = repository.load(id)
            _uiState.value = ProfileUiState.Ready(profile.name)
        }
    }
}
```

With a fake repository, the test controls the result without encoding MockK call-order details:

```kotlin
private class FakeProfileRepository : ProfileRepository {
    override suspend fun load(id: String) = Profile("Ada")
}

@Test
fun `load exposes ready state`() = runTest {
    val viewModel = ProfileViewModel(FakeProfileRepository())

    viewModel.load("p-17")
    advanceUntilIdle()

    assertEquals(ProfileUiState.Ready("Ada"), viewModel.uiState.value)
}
```

`StateFlow` always has a current value and conflates updates: a collector is not guaranteed to observe every intermediate assignment. Use an emission-by-emission assertion only when each transition is part of the contract. If you need to assert that a loading state is observable before completion, make the dependency suspend on a test-controlled signal, assert `Loading`, then release it and assert `Ready`.

## Test `Flow`: producer, consumer, and contract

First decide which side of the stream the subject owns:

1. **The subject consumes a Flow:** provide a fake producer whose emissions the test controls.
2. **The subject exposes a Flow:** collect only as much as the contract requires.
3. **The subject exposes state:** prefer its current value unless intermediate transitions matter.

For a finite cold flow, standard operators are often enough:

```kotlin
@Test
fun `repository emits cached then refreshed values`() = runTest {
    val values = repository.observeProducts().toList()

    assertEquals(listOf(cachedProducts, refreshedProducts), values)
}
```

`toList()` only completes if the flow completes. It is the wrong assertion for a long-lived database observation, `StateFlow`, or UI state stream. Bound collection with `take(n)`, use `first()` for the first value, or cancel a managed collector when the stream is intentionally infinite.

### `StateFlow` and `SharedFlow` are different contracts

`StateFlow` is state: it has an initial/current value and conflates equal or rapidly replaced values. `SharedFlow` is a configurable broadcast stream. With `replay = 0`, a value emitted before a subscriber starts is not retained for that late subscriber. Tests must model those semantics rather than assume both types are queues.

For example, this test can miss an event because the event is emitted before collection starts:

```kotlin
viewModel.save() // Emits to MutableSharedFlow(replay = 0).
viewModel.events.first() // Subscribes too late; the event is already gone.
```

Start collection before the action, or make the event durable/stateful if the product contract requires late observers to receive it. Do not increase `replay` solely to make a test pass; that changes production semantics.

## Turbine for emission assertions

[Turbine](https://github.com/cashapp/turbine) is an optional Cash App library that provides suspending assertions such as `awaitItem()`, `awaitComplete()`, and `awaitError()`. It is useful when the sequence of emissions is part of the behavior being tested. It is not required for testing Flow; Kotlin Flow operators and `runTest` may be sufficient.

```kotlin
@Test
fun `finite flow emits values and completes`() = runTest {
    flowOf("queued", "sent").test {
        assertEquals("queued", awaitItem())
        assertEquals("sent", awaitItem())
        awaitComplete()
    }
}
```

The `test {}` block owns a collector and checks that events are consumed. For hot flows that do not finish, cancel the collection explicitly:

```kotlin
@Test
fun `state stream reports a changed value`() = runTest {
    val state = MutableStateFlow("offline")

    state.test {
        assertEquals("offline", awaitItem())
        state.value = "online"
        assertEquals("online", awaitItem())
        cancelAndIgnoreRemainingEvents()
    }
}
```

The collector and the test are concurrent participants. Under `StandardTestDispatcher`, queued work may need `runCurrent()` or another scheduler yield before the item is available. Write the scheduling step explicitly when it is important to the scenario; do not change every test to an eager dispatcher just to avoid understanding its queue.

Use `testIn(backgroundScope)` inside a `turbineScope` when you need to coordinate multiple streams. Every created turbine must reach completion or be cancelled, and expected terminal events should be consumed. Turbine's wait timeout is a wall-clock guard against a stuck assertion; it is separate from `TestCoroutineScheduler` virtual time. A longer timeout cannot make a virtual-time task run.

### Do not over-assert on emissions

Tests should distinguish state from events. For state, checking the latest value is usually resilient. For event streams, order and count may be the contract, so an emission collector is appropriate. Test a sequence only if changing or dropping an item would be a user-visible or business-level defect.

```mermaid
sequenceDiagram
    participant T as Test
    participant C as Flow collector
    participant S as Subject under test
    participant F as Fake dependency
    T->>C: Start collection
    T->>S: Invoke action
    S->>F: Request data
    F-->>S: Controlled result
    S-->>C: State or event
    C-->>T: Assert only contract-relevant values
```

The ordering is deliberate: for a non-replayed `SharedFlow`, start the collector before triggering the action. For `StateFlow`, expect its current value first. For a cold Flow, collection itself starts the producer.

## Test cancellation, retry, and time boundaries

Cancellation is part of coroutine behavior, not just cleanup after a test. A broad `catch (Exception)` also catches `CancellationException`; production code should normally rethrow cancellation so a cancelled operation does not become a success/error state. Test cancellation when it affects product behavior or resource cleanup.

```kotlin
@Test
fun `cancellation is not converted into an ordinary failure`() = runTest {
    var cleanupRan = false
    val job = launch {
        try {
            awaitCancellation()
        } finally {
            cleanupRan = true
        }
    }

    runCurrent()
    job.cancelAndJoin()

    assertTrue(cleanupRan)
}
```

Avoid asserting a race by asserting that the race “must happen.” The test scheduler is single-threaded and deterministic; it can explore carefully chosen interleavings, but it cannot prove that production code is thread-safe. To test concurrent access, expose synchronization points or use a stress/property test designed for real parallel execution, and keep the deterministic unit test focused on the invariant.

### A retry example with virtual time

This small retry helper is intentionally finite. It retries only `IOException`, waits between attempts, and lets cancellation propagate:

```kotlin
suspend fun <T> retryIo(
    attempts: Int,
    initialDelayMillis: Long,
    operation: suspend () -> T,
): T {
    require(attempts > 0)
    require(initialDelayMillis >= 0)
    var wait = initialDelayMillis
    repeat(attempts - 1) {
        try {
            return operation()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: IOException) {
            delay(wait)
            wait = (wait * 2).coerceAtLeast(1)
        }
    }
    return operation()
}

@Test
fun `retry uses virtual time and stops after success`() = runTest {
    var calls = 0
    val result = retryIo(attempts = 3, initialDelayMillis = 100) {
        calls++
        if (calls < 3) throw IOException("temporary")
        "ok"
    }

    assertEquals("ok", result)
    assertEquals(3, calls)
    assertEquals(300, currentTime) // 100 ms + 200 ms, virtually advanced.
}
```

The exact expected time follows the helper's policy: after the first and second failures it waits 100 ms and 200 ms, then succeeds on the third call. A separate test should cover exhaustion and cancellation. Do not test a retry policy by waiting with `Thread.sleep`.

## Test repositories and database boundaries

A repository test should verify the policy that belongs to the repository: mapping, cache fallback, error translation, or the order in which a cache is updated. A mock can be useful for a narrow interaction, but a hand-written fake makes state transitions and failure scenarios easier to understand.

```kotlin
class FakeProfileStore : ProfileStore {
    private val values = mutableMapOf<String, Profile>()
    override suspend fun get(id: String): Profile? = values[id]
    override suspend fun save(profile: Profile) { values[profile.id] = profile }
}
```

Use a real in-memory Room database when the test is about SQL, DAO behavior, transactions, converters, or migrations. Mocking a DAO cannot validate SQL. An in-memory database isolates data between tests, but it is still an integration test of Room/SQLite and may require Android instrumentation or a supported Room KMP test setup. Close the database deterministically. See the official [Room database testing guide](https://developer.android.com/training/data-storage/room/testing-db).

For a DAO that returns Flow, collect a bounded behavior: observe the initial result and a result after an insert, then cancel the collector. Avoid assuming that a JVM local unit test has every Android database capability; choose a test target that matches the Room platform and driver in the project.

## Test WorkManager workers at the right layer

Separate a worker's business decision from scheduling policy. A worker unit test can verify how `doWork()` maps a repository result to `success`, `retry`, or `failure`, with fake dependencies and input data. A WorkManager integration test should exercise enqueuing, constraints, chains, cancellation, and persisted work state using WorkManager's testing APIs and test driver.

Do not claim that directly invoking `doWork()` proves OS scheduling, network constraints, retry backoff in production, or survival across process death. Those behaviors belong to WorkManager integration/device tests. Follow the current [official worker testing guide](https://developer.android.com/develop/background-work/background-tasks/testing/persistent/worker-impl); builder names and setup vary across the `Worker` and `ListenableWorker` testing APIs.

This distinction connects to [[android-background-work]]: unit tests verify the worker's decision, integration tests verify WorkManager's orchestration, and device behavior still depends on Android's execution constraints.

## Common failure patterns and their repairs

| Bad test pattern | Why it fails | Repair |
|---|---|---|
| `Thread.sleep(300)` to wait for debounce | Slows the suite and remains vulnerable to machine load | Advance the test scheduler by the debounce interval and run current-time tasks |
| `advanceUntilIdle()` on a never-ending collector | The scheduler is never idle while the collector is active | Put the collector in `backgroundScope`, collect a bounded number, or cancel it |
| Expect every `StateFlow` assignment to appear | Conflation allows intermediate values to be skipped | Assert current state, or suspend/control the producer between transitions |
| Collect `SharedFlow(replay = 0)` after emitting | The test subscribes after the event was discarded | Start the collector before triggering the event |
| Catch `Throwable` or `Exception` and turn it into ordinary error state | Cancellation may be swallowed and structured concurrency broken | Rethrow `CancellationException`; handle only expected failures |
| Use a different scheduler for an injected dispatcher | Advancing the test clock does not advance that dispatcher | Construct each `TestDispatcher` with `testScheduler` |
| Use mocks for every dependency | Tests become coupled to call order and implementation detail | Prefer fakes for stateful collaborators; mock only meaningful boundaries |
| Run a test that asserts “the race must occur” on `StandardTestDispatcher` | A serialized scheduler does not create real thread races | Assert invariants under explicit interleavings; use dedicated concurrent testing for thread-safety claims |
| Treat a direct worker call as proof that WorkManager constraints work | Direct invocation bypasses scheduler and OS integration | Add a WorkManager integration/device test for enqueueing and constraints |

## A compact decision guide

```mermaid
flowchart TD
    A[What does the code expose?] --> B{Current state or transitions?}
    B -->|Current state| C[Use runTest, control dependencies, assert value]
    B -->|Transitions are contract| D{Finite Flow or hot stream?}
    D -->|Finite| E[Collect bounded values or use Turbine and await completion]
    D -->|Hot / long-lived| F[Start collector first; use backgroundScope; cancel]
    A --> G{Does it depend on Main?}
    G -->|Yes, local JVM test| H[Replace Main before constructing subject; reset after]
    G -->|No or device test| I[Keep real platform dispatcher]
    A --> J{Does policy depend on delay?}
    J -->|Yes| K[Share testScheduler; advance virtual time at explicit boundaries]
    J -->|No| L[Run to completion and assert observable behavior]
```

Use this guide to select the smallest reliable mechanism. A repository that returns a single value does not need Turbine. A stream whose contract is “eventually shows the latest state” may not need to assert every intermediate emission. A platform scheduling claim cannot be established by a pure JVM unit test.

## A practical test checklist

- Use one `runTest` per coroutine test and keep the test body structured.
- Replace `Dispatchers.Main` only for local JVM tests that require it; reset it reliably.
- Share one `testScheduler` among every `TestDispatcher` in a test.
- Inject dispatchers at production context-switch boundaries; do not inject by rote.
- Prefer `StandardTestDispatcher` when ordering or time is part of the behavior.
- Use virtual time for delays; use explicit synchronization for suspending dependencies.
- Treat `StateFlow` as state and `SharedFlow` according to its replay/buffer configuration.
- Start collectors before actions when events are not replayed.
- Cancel collectors of hot/infinite streams; assert completion for finite cold streams.
- Verify cancellation propagation and cleanup where they are part of the contract.
- Use fakes for meaningful stateful dependencies and avoid assertions on incidental call counts.
- Match the test layer to the claim: unit, database integration, WorkManager integration, or device.

## How this connects to computer science and architecture

Async tests are small experiments in **controlled scheduling**. A scheduler provides repeatable choices of when queued work runs; virtual time separates logical deadlines from elapsed wall-clock time. This makes tests useful for exploring event order and state-machine transitions, but the test's model is narrower than the production runtime.

The same separation-of-concerns principle appears in architecture. A `ViewModel` should depend on an interface rather than own a network client. A repository should expose data behavior rather than force a test to inspect its cache implementation. Dispatcher injection is one instance of dependency inversion, but a fake repository is often the more important seam.

The ideas connect directly to:

| Topic | Connection |
|---|---|
| [[kotlin-coroutines]] | Structured concurrency, dispatcher contexts, cancellation, and exception propagation |
| [[kotlin-flow]] | Cold and hot streams, `StateFlow` conflation, `SharedFlow` replay, and collection lifetime |
| [[kotlin-testing]] | Test doubles, behavior-focused assertions, and test isolation |
| [[android-testing]] | Choosing between local JVM, instrumented, integration, and UI tests |
| [[android-architecture-patterns]] | Architecture boundaries that allow repositories and use cases to be replaced by fakes |
| [[android-dependency-injection]] | Constructing the subject with controlled collaborators |
| [[android-background-work]] | Separating worker logic tests from WorkManager scheduling tests |

## Sources and further reading

### Primary documentation

- [Testing Kotlin coroutines on Android](https://developer.android.com/kotlin/coroutines/test) — Android guidance for `runTest`, test dispatchers, scheduler sharing, dispatcher injection, and Main replacement.
- [Testing Kotlin flows on Android](https://developer.android.com/kotlin/flow/test) — Android guidance for fakes, finite collection, and `StateFlow`/`SharedFlow` semantics.
- [kotlinx-coroutines-test API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/) and [`runTest` reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/kotlinx.coroutines.test/run-test.html) — scheduler controls, scopes, timeout, and failure behavior.
- [Turbine](https://github.com/cashapp/turbine) — optional Flow test utility; consult the README for current API and timeout behavior.
- [Testing Worker implementation](https://developer.android.com/develop/background-work/background-tasks/testing/persistent/worker-impl) — WorkManager worker test builders and integration APIs.
- [Test and debug your Room database](https://developer.android.com/training/data-storage/room/testing-db) — choosing device and supported host-side database tests.

### Books and foundations

- Marcin Moskala, *Kotlin Coroutines: Deep Dive* — practical coverage of coroutine and Flow testing; check the edition for API-version alignment.
- Gerard Meszaros, *xUnit Test Patterns* — fakes, mocks, and other test doubles; useful for choosing the right seam rather than defaulting to mocks.
- Leslie Lamport, “Time, Clocks, and the Ordering of Events in a Distributed System” (1978) — an important foundation for reasoning about partial order in distributed events. A coroutine test scheduler is a useful local analogy, not the same problem as a distributed system clock.

## Check your understanding

1. Why does `runTest` not skip a `delay` inside code that switched to an uncontrolled `Dispatchers.IO` context?
2. A `StateFlow` is assigned `Loading` and then `Success` without suspending. Why might a collector see only `Success`, and when should a test care?
3. What can `advanceUntilIdle()` prove about a worker, and what can it not prove about Android's scheduling constraints?
4. For `MutableSharedFlow(replay = 0)`, why must collection start before the action if the test must observe the event?
5. When do two `TestDispatcher` instances need to share the same `TestCoroutineScheduler`?

### Short exercises

**Exercise A — retry boundary.** Adapt the retry test to fail all attempts. Assert the number of calls, the final exception, and the virtual time consumed. Add a cancellation case and confirm the cancellation is not converted into an ordinary failure.

**Exercise B — state versus event.** Write one test that checks only a ViewModel's final `StateFlow.value`, then a second test that proves a specific transition is observable by suspending a fake dependency between `Loading` and `Ready`.

**Exercise C — correct test layer.** For a constrained upload worker, list one unit-level assertion, one WorkManager integration assertion, and one device-level behavior that neither unit test can establish.

## Key ideas to remember

**Q: What does `runTest` control?**
A: It provides a test scope and scheduler. Delays are virtual only for work dispatched through test dispatchers sharing that scheduler; real I/O and unrelated dispatchers remain real.

**Q: Which dispatcher should I start with?**
A: `StandardTestDispatcher` makes queued work and timing explicit. `UnconfinedTestDispatcher` starts eagerly until suspension and is useful only when that scheduling difference is irrelevant to the assertion.

**Q: Should I test every `StateFlow` emission?**
A: Usually no. Treat it as current state and assert `.value`; assert transitions only when they are part of the contract, remembering that conflation can skip intermediate assignments.

**Q: Is Turbine required?**
A: No. It is a convenient optional library for emission-by-emission Flow assertions. Use standard Flow operators when they express the contract more simply.

**Q: What does an in-memory Room test validate?**
A: It exercises Room/SQLite behavior in the chosen test environment. A mocked DAO does not validate SQL, while a direct worker unit test does not validate WorkManager scheduling or Android OS constraints.

## Where to go next

| If you want to… | Continue with… |
|---|---|
| Understand coroutine cancellation and dispatchers | [[android-coroutines-guide]] and [[kotlin-coroutines]] |
| Design Flow APIs and state streams | [[android-flow-guide]] |
| Broaden test strategy from unit to UI and device tests | [[android-testing]] |
| Improve the architecture seams used by these tests | [[android-architecture-patterns]] and [[android-dependency-injection]] |
| Test real background-work orchestration | [[android-background-work]] |
| Recognize production coroutine bugs worth testing | [[android-coroutines-mistakes]] |

Suggested order: learn coroutine and Flow fundamentals, read [[kotlin-testing]], work through the scheduler and stream examples here, then compare test layers in [[android-testing]] and [[android-background-work]].
