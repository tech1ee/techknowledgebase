---
title: "How Asynchronous Work Evolved on Android"
aliases:
  - Android Asynchronous Work Evolution
created: 2025-12-22
modified: 2026-11-07
type: overview
area: android
confidence: high
cs-foundations:
  - concurrency-models
  - thread-pools
  - cooperative-scheduling
  - structured-concurrency
tags:
  - topic/android
  - topic/threading
  - type/overview
  - level/intermediate
related:
  - "[[android-handler-looper]]"
  - "[[android-asynctask-deprecated]]"
  - "[[android-executors]]"
  - "[[android-rxjava]]"
  - "[[android-coroutines-guide]]"
  - "[[android-flow-guide]]"
  - "[[android-coroutines-mistakes]]"
  - "[[android-async-testing]]"
  - "[[android-threading]]"
prerequisites:
  - "[[android-threading]]"
  - "[[concurrency-fundamentals]]"
reading_time: 24
difficulty: 5
---

# How Asynchronous Work Evolved on Android

Android did not replace one concurrency system with a succession of universal winners. It accumulated tools that solve different parts of the problem: a thread executes code; a queue schedules work on a thread; an executor manages tasks; a stream composes values over time; a lifecycle scope owns cancellable in-process work; and a scheduler such as WorkManager records deferrable work so it can be attempted after the app or device stops.

The useful question is not “Which API is newest?” It is: **who owns this work, what must cancel it, where can blocking happen, and must the request survive process death?** Once those boundaries are clear, the history makes sense. New abstractions made common code easier to compose and test, but none removed the need to choose ownership, error, delivery, and persistence policies.

> **Scope.** This is a historical and architectural map, checked against first-party platform and library documentation on 2026-11-07. It connects Android threading and legacy APIs to executors, RxJava, Kotlin coroutines and Flow, lifecycle-aware UI collection, and WorkManager. For implementation detail, continue to [[android-coroutines-guide]], [[android-flow-guide]], or [[android-coroutines-mistakes]].

## Start with the problem, not the API

“Asynchronous” describes when a caller gets control back; it does not necessarily mean work runs in parallel or on a different thread. A callback can be asynchronous while the underlying operation uses one worker. A `suspend` function can resume on the main thread. A Flow can be cold, hot, buffered, or conflated. A WorkManager request can be persistent while still waiting for constraints and system scheduling.

Before choosing an API, answer four questions:

1. **What is the work?** A one-time request, a stream of changing data, a CPU-heavy calculation, a user-visible transfer, or deferrable maintenance?
2. **Who owns it?** A view, a screen model, an application service, or the operating system's work scheduler?
3. **What is its delivery contract?** Is the latest state enough? Must every event be observed? Can an operation be retried safely?
4. **What does “complete” mean?** Finish while this screen exists, finish during this process, or remain scheduled across process/device restart?

These questions separate concerns that old code often bundled into one callback. They also prevent a common migration mistake: changing the syntax to coroutines while leaving an unbounded lifetime, blocking main-thread work, or non-idempotent retry behind.

## Why the main thread still matters

Android's main thread dispatches input and coordinates much of the user interface. If it is blocked, the app cannot promptly respond to input or advance its visible UI. Android documents an input-dispatch ANR when an app fails to respond to an input event within five seconds. That is a diagnostic threshold for one ANR condition, not a safe amount of time to block: ordinary interactions should remain responsive well before a timeout. Other ANR conditions have their own triggers and timing; there is no single “all Android work gets five seconds” rule. [Android ANR guidance](https://developer.android.com/topic/performance/issues/anr)

Rendering has a separate budget. At 60 Hz, a display refreshes about every 16.7 milliseconds; at 120 Hz, a frame interval is about 8.3 milliseconds. The app's main thread does not own that entire interval: input, layout, drawing, RenderThread, GPU work, and system scheduling all take part. A slow disk read or large calculation in a UI callback can therefore cause visible jank without ever approaching an ANR. Measure the actual frame and thread path instead of treating “under five seconds” as responsive. [Slow rendering and frame intervals](https://developer.android.com/topic/performance/vitals/render)

For apps that target Android 3.0 (API 11) or later, the default `StrictMode` policy detects main-thread network access and can throw `NetworkOnMainThreadException`. This is a guardrail, not the architectural reason to keep I/O off the main thread: a disk read, lock wait, or CPU loop can also freeze the UI. Disabling the policy with `permitAll()` hides a symptom and removes a useful development check; it does not make blocking I/O safe. [NetworkOnMainThreadException](https://developer.android.com/reference/android/os/NetworkOnMainThreadException), [StrictMode](https://developer.android.com/reference/android/os/StrictMode)

## The tools solve different layers

A helpful model has two axes. The **execution axis** is about running and composing work. The **ownership axis** is about who can stop it and whether a request remains recorded after the process ends. The tools overlap, but they do not all solve both axes.

```mermaid
mindmap
  root((Asynchronous work))
    Execution
      Thread and Looper
      Handler queue
      Executor and Future
      Coroutine dispatcher
    Composition
      One-shot result
      RxJava stream
      Flow and StateFlow
    Ownership
      ViewModel scope
      Application scope
      WorkManager request
        CoroutineWorker
```

```mermaid
flowchart TD
    EVENT[User input] --> SCREEN[View or Compose screen]
    SCREEN --> MODEL[ViewModel and viewModelScope]
    MODEL --> REPO[Repository suspend function or Flow]
    REPO --> DATA[Network, database, or in-memory source]
    MODEL -.-> APP[Application scope, process-bound]
    OS[WorkManager scheduler] -->|"stored request + constraints"| WORKER[Worker]
    WORKER --> DATA
```

The first diagram is a concept map, not a timeline or a claim that the APIs are interchangeable. Execution, composition, and ownership are separate decisions: a coroutine can run on an executor-backed dispatcher, return a one-shot result, or expose a Flow; a `CoroutineWorker` combines coroutine execution with a WorkManager request. The second diagram makes the lifetime boundary visible: an application coroutine scope is still in-memory and process-bound. WorkManager persists a request and coordinates eligible attempts; it does not promise execution at an exact time or turn the work itself into a transaction.

### Threads, `Looper`, and `Handler`

A `Thread` is an execution resource. Android's main thread runs a `Looper`, which processes a message queue. A `Handler` can post work to the queue associated with a Looper, so it remains useful when code must run on a particular thread or be scheduled relative to that thread. These primitives expose scheduling directly; they do not automatically give a task a screen lifetime, propagate a typed failure to a caller, or persist the request. Those policies belong to the surrounding code. [Handler](https://developer.android.com/reference/android/os/Handler), [Looper](https://developer.android.com/reference/android/os/Looper)

A Handler/Looper pair resembles an actor only in a limited sense: work is serialized through a queue on one thread. An actor model also makes state ownership and message handling explicit. A Handler by itself does not prevent unrelated code from sharing mutable state or retaining an Activity. The analogy is useful when it clarifies queueing; it is misleading when it suggests those safety guarantees are automatic.

### `AsyncTask`: a convenience wrapper with an implicit owner

`AsyncTask` packaged a common pattern: prepare on the UI thread, compute on a worker, publish progress, then return a result to the UI thread. It was added in API 3 and deprecated in API 30; the Android reference points to `java.util.concurrent` or Kotlin concurrency utilities as alternatives. Its callbacks were convenient, but the task did not know whether the Activity or view that it captured was still valid. Cancellation was cooperative, and callers still had to reason about configuration changes, task ordering, errors, and retention. The API's serial-versus-pool execution behavior also changed across platform versions, so implicit defaults made behavior harder to reason about. [AsyncTask reference](https://developer.android.com/reference/android/os/AsyncTask), [Android 11 behavior changes](https://developer.android.com/about/versions/11/behavior-changes-11#async-task)

Deprecation does not mean every old task instantly stopped working, nor does it imply there is one replacement for every use. A screen request is often better represented by a ViewModel coroutine; a task requiring durable deferrable scheduling may belong in WorkManager; Java code may use an executor; and an existing reactive pipeline may remain RxJava. Choose based on the contract, then migrate one boundary at a time.

### Executors and futures: general-purpose task management

`ExecutorService` separates submitting work from the policy that runs it. A `Future` gives the caller a handle to observe completion, retrieve a result, or request cancellation. This remains useful in Java code and at APIs that already expose futures. It does not attach the task to an Android lifecycle: the owner must retain and cancel the handle, shut down an owned executor when appropriate, and marshal UI updates to the main thread. `Future.cancel(true)` requests interruption; it cannot force arbitrary code to stop if that code ignores interruption. [Java `ExecutorService`](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/ExecutorService.html), [Java `Future`](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/Future.html)

Use an executor when its explicit queue/thread policy is the point, when integrating Java-only code, or when a library expects an executor. Do not introduce a private thread pool merely to make a call “asynchronous” if the platform library already offers an asynchronous API or the operation belongs to a lifecycle-aware coroutine scope.

### RxJava: composition over time

RxJava made chains of values and failures composable. Operators such as `map`, `flatMap`, and `combineLatest` can describe transformations and relationships that become cumbersome as nested callbacks. Schedulers choose execution contexts; a subscription returns a `Disposable` that lets the owner signal it is no longer interested. RxAndroid supplies Android-specific bindings such as a main-thread scheduler. The Reactive Streams specification is a separate interoperability protocol for asynchronous streams with bounded-demand semantics; not every RxJava type implements that protocol, and not every reactive stream has the same backpressure behavior. [RxJava](https://github.com/ReactiveX/RxJava), [RxAndroid](https://github.com/ReactiveX/RxAndroid), [Reactive Streams specification](https://github.com/reactive-streams/reactive-streams-jvm)

```kotlin
val disposable = api.profile(userId)
    .subscribeOn(Schedulers.io())
    .observeOn(AndroidSchedulers.mainThread())
    .subscribe(
        { profile -> render(profile) },
        { error -> showError(error) },
    )

// The owner must dispose at the boundary it chose.
```

The snippet omits ownership deliberately: disposing in `onStop()` may be right for visible-only work, while a screen model may own a request longer. A disposed subscription is not a universal guarantee that an underlying blocking call has been interrupted. The subscription's source and cancellation adapter matter.

RxJava remains a viable library, especially in a mature codebase with tested operators and team knowledge. Kotlin coroutines and Flow are the Android/Kotlin-first choice for many new APIs and are recommended in current Android guidance, but that is not a measured claim that coroutines are best for “95%” of tasks or that RxJava is unmaintained. Do not migrate only to follow a popularity narrative. Compare the operation's ownership, stream semantics, error model, adapters, and migration cost.

### Android Architecture Components: lifecycle is not a dispatcher

`ViewModel` and `LiveData` helped make screen state survive configuration recreation and made observation aware of a `Lifecycle`. LiveData notifies active observers; it does not, by itself, move a blocking repository call onto a worker thread. An executor, an asynchronous data source, or another execution API still has to perform the work. Lifecycle-aware observation solves “who should receive updates now?” rather than “where should this computation run?” [LiveData overview](https://developer.android.com/topic/libraries/architecture/livedata)

LiveData was not simply “replaced” by Flow. Both remain available. Flow integrates naturally with Kotlin operators and suspend functions; LiveData can still fit existing View-based Java or Kotlin code. Compose has its own state model. Choose a boundary that matches the app's architecture instead of translating every `LiveData` declaration mechanically.

### Kotlin coroutines and Flow: structured in-process work

A coroutine gives asynchronous work a `Job` and context. Structured concurrency connects child jobs to an owner, making cancellation and failure propagation visible. `suspend` makes sequential composition readable; it does **not** imply a background thread. A main-safe repository moves blocking work to an injected dispatcher, while an API that is already asynchronous should not receive a dispatcher switch by habit. Android's guidance recommends coroutines for Kotlin asynchronous code and shows lifecycle scopes for UI-related work. [Android coroutines](https://developer.android.com/kotlin/coroutines), [lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines), [Kotlin coroutines guide](https://kotlinlang.org/docs/coroutines-guide.html)

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import java.io.IOException
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class Profile(val id: String)
interface ProfileApi { fun blockingFetch(id: String): Profile }

class ProfileRepository(
    private val ioDispatcher: CoroutineDispatcher,
    private val api: ProfileApi,
) {
    suspend fun load(id: String): Profile = withContext(ioDispatcher) {
        api.blockingFetch(id) // This boundary owns the blocking call.
    }
}

sealed interface ProfileState {
    data object Idle : ProfileState
    data object Loading : ProfileState
    data class Ready(val profile: Profile) : ProfileState
    data class Failed(val message: String) : ProfileState
}

@HiltViewModel
class ProfileViewModel @Inject constructor(
    private val repository: ProfileRepository,
) : ViewModel() {
    private val _state = MutableStateFlow<ProfileState>(ProfileState.Idle)
    val state: StateFlow<ProfileState> = _state.asStateFlow()

    fun refresh(id: String) {
        viewModelScope.launch {
            _state.value = ProfileState.Loading
            try {
                _state.value = ProfileState.Ready(repository.load(id))
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: IOException) {
                _state.value = ProfileState.Failed(error.message ?: "Network error")
            }
        }
    }
}
```

The types `Profile`, `ProfileApi`, and `ProfileContent` are app-owned; the example focuses on the concurrency boundary and assumes the usual AndroidX Lifecycle, Compose, and Hilt dependencies. A production ViewModel may also cancel or coalesce earlier refresh jobs when the latest user intent should win: a lifecycle scope defines lifetime, not request deduplication. The `ViewModel` scope is appropriate because this state belongs to the screen model; it is cancelled when that ViewModel is cleared, not when the process dies. For visible-only collection in a View-based screen, use `repeatOnLifecycle`; in Android Compose, prefer lifecycle-aware collection for screen state when that is the desired contract. A cold `Flow` starts work for each collection; `StateFlow` and `SharedFlow` are hot types with explicit current-state/replay behavior. Kotlin Flow's default suspending emission is not the same as the Reactive Streams request-count protocol. `buffer`, `conflate`, `collectLatest`, and shared-flow configuration change how producers and collectors interact. [Kotlin Flow API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/), [Flow on Android](https://developer.android.com/kotlin/flow), [StateFlow and SharedFlow](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow)

```kotlin
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@Composable
fun ProfileScreen(profileId: String, viewModel: ProfileViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    ProfileContent(state, onRefresh = { viewModel.refresh(profileId) })
}
```

This is a state observation example, not a rule that all effects must be represented as state. `LaunchedEffect` is composition-owned work keyed by inputs; `rememberCoroutineScope` is useful when a UI event needs to launch a coroutine. Neither should become an accidental durable-work scheduler. [Compose state](https://developer.android.com/develop/ui/compose/state), [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects)

### WorkManager: scheduled intent beyond the process

Coroutines and WorkManager are not competing choices. A `CoroutineWorker` runs coroutine code inside a WorkManager request. Use WorkManager for work that should remain scheduled if the user leaves the screen, the app exits, or the device restarts, subject to constraints and system policy. It is designed for reliable, deferrable work, not precise deadlines or immediate execution. A periodic request has a minimum interval, but the interval is not an execution clock. Retries should be bounded by the work contract, and operations such as uploads should be idempotent or carry a deduplication key. [Persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent), [CoroutineWorker threading](https://developer.android.com/develop/background-work/background-tasks/persistent/threading/coroutineworker)

```kotlin
import android.content.Context
import androidx.hilt.work.HiltWorker
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import dagger.assisted.Assisted
import dagger.assisted.AssistedInject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.IOException

@HiltWorker
class UploadWorker @AssistedInject constructor(
    @Assisted appContext: Context,
    @Assisted params: WorkerParameters,
    private val uploader: Uploader,
) : CoroutineWorker(appContext, params) {
    override suspend fun doWork(): Result {
        val uploadId = inputData.getString("upload_id") ?: return Result.failure()
        return try {
            withContext(Dispatchers.IO) {
                uploader.uploadBlocking(uploadId)
            }
            Result.success()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (temporary: IOException) {
            Result.retry()
        } catch (invalid: InvalidUploadException) {
            Result.failure()
        }
    }
}
```

This excerpt assumes the Hilt `WorkerFactory` integration is configured; `Uploader` and `InvalidUploadException` are application-owned types. It focuses on the worker's retry and cancellation contract. `CoroutineWorker` uses `Dispatchers.Default` unless its coroutine context is customized. This example explicitly moves a blocking upload to `Dispatchers.IO`; a library's already-suspending upload API should not be wrapped mechanically. The work request persists the scheduling intent; the upload's server-side effect still needs its own idempotency and reconciliation design. If a user expects a transfer to continue visibly and immediately, evaluate the current user-initiated data-transfer or foreground-service guidance instead of treating all background work as a WorkManager job. [CoroutineWorker threading](https://developer.android.com/develop/background-work/background-tasks/persistent/threading/coroutineworker), [Hilt and WorkManager integration](https://developer.android.com/training/dependency-injection/hilt-jetpack#workmanager)

## Examples and counterexamples

Three near-misses show why the API name cannot guarantee the behavior:

1. **Counterexample: `suspend` around a blocking call.** Calling `legacyBlockingFetch()` inside `viewModelScope.launch` does not move it off the main thread. If the function blocks, the UI still blocks. Make the repository main-safe by moving only that blocking boundary to an injected I/O dispatcher; an already-suspending HTTP client usually manages its own suspension and should not be wrapped mechanically.
2. **Counterexample: an application scope as durable storage.** An application-owned coroutine can outlive one screen, but it lives in the current process. Process death cancels it. If the requirement includes rescheduling after process or device restart, persist a WorkManager request and make the operation safe to retry.
3. **Counterexample: retry as exactly-once delivery.** The server may commit an upload and the response may be lost before the worker records success. A retry can send the same operation again. Unique Work can coordinate duplicate requests under its selected policy, but only an idempotency key or equivalent server-side deduplication protects the external effect.

The positive examples follow the same contract-first rule: use a ViewModel-owned coroutine for a screen result, lifecycle-aware Flow collection for visible state, an explicitly owned executor for Java task policy, and WorkManager for deferrable scheduled intent. Those choices can be combined; they are not rungs on a replacement ladder.

## A practical comparison

| Tool | Best fit | Owner/cancellation | Main-thread behavior | What it does not promise |
|---|---|---|---|---|
| `Thread` + `Handler` | Low-level thread/Looper integration | You manage references, interruption, and message lifetime | Handler can post to the selected Looper | Lifecycle ownership, structured result/error flow, persistence |
| `AsyncTask` | Existing legacy code only | Cooperative cancellation; caller manages component relationship | Convenience callbacks return to UI thread | Safe configuration/process lifetime or a modern general-purpose abstraction |
| `ExecutorService` + `Future` | Java task submission and explicit execution policy | Caller owns executor and Future; interruption is cooperative | UI handoff remains explicit | Android lifecycle or durable scheduling |
| RxJava | Existing reactive pipelines or a deliberate reactive API | Subscription owner disposes; source determines cancellation behavior | Choose scheduler explicitly | Automatic Android lifecycle or one universal backpressure policy |
| Coroutines | One-shot or concurrent in-process work in Kotlin | Structured `Job` hierarchy; choose scope for owner | Dispatcher/context is explicit; `suspend` alone does not switch | Persistence across process death |
| Flow / `StateFlow` | Cold transformations or hot state/event contracts | Collection/share scope determines active work | Collection context and `flowOn` boundaries matter | That every value is delivered to an absent UI |
| WorkManager | Deferrable work that should remain scheduled | WorkManager stores request state; cancellation is explicit | Worker uses its configured coroutine/executor context | Exact time, immediate start, or server-side exactly-once effects |

The “best fit” column is intentionally contextual. A repository may expose `suspend` for a one-shot read and `Flow` for observable database state. The same app can keep RxJava in one subsystem, Java executors in another, and WorkManager for durable scheduling. Interoperability is usually safer when each boundary has one clear owner and one documented conversion.

## Choosing an approach by lifetime

```mermaid
flowchart TD
    Q{What must the user experience guarantee?}
    Q -->|Screen result; can stop with screen model| VM[ViewModel-owned coroutine]
    Q -->|Current state while UI is visible| UI[StateFlow or Flow plus lifecycle-aware collection]
    Q -->|Java task needs explicit pool/Future| EX[ExecutorService and owned Future]
    Q -->|Existing stream pipeline or Rx API| RX[RxJava with explicit scheduler and disposal]
    Q -->|Deferrable work must remain scheduled| WM[WorkManager with constraints and retry policy]
    Q -->|Exact alarm or ongoing user-visible transfer| PLATFORM[Choose the platform-specific API and policy]
```

Use these examples as starting points, then check the relevant platform rules:

| Example | Starting point | Reason and boundary |
|---|---|---|
| Refresh a screen after a tap | `viewModelScope.launch` | The ViewModel owns the request; cancellation on clear is usually appropriate. The repository still makes blocking calls main-safe. |
| Observe rows in Room | DAO `Flow`, exposed as screen state | Collection observes database invalidations; lifecycle collection stops and restarts with the UI. |
| Compute a large image transform | Injected CPU dispatcher or a bounded executor | CPU work needs a deliberate concurrency limit; moving it to a generic I/O pool is not a design by itself. |
| Sync local data eventually | WorkManager | The request can wait for network/battery constraints and be retried; do not promise an exact minute. |
| Upload with visible progress initiated by the user | Evaluate user-initiated transfer / foreground-service policy | User visibility, execution limits, and notification rules determine the platform API. |
| Maintain a mature Rx-based screen | RxJava may remain | Migration is justified by product or maintenance value, not by a claim that the library is obsolete. |
| Update a main-Looper widget from Java | `Handler` or a main executor | Posting onto a thread is exactly the needed primitive; a coroutine layer may be unnecessary. |

## A safe migration path

A migration should preserve behavior before it changes syntax. Start by writing down the current ownership and delivery contract, then change one producer/consumer boundary at a time.

1. **Find the owner.** Identify what starts the work, which screen or service may outlive it, and what currently cancels it. An Activity reference captured in a callback is a warning to revisit lifetime.
2. **Classify the result.** A single answer usually fits a suspend function. A changing database observation may fit `Flow`. Current screen state may fit `StateFlow`. A transient event needs an explicit replay/drop/acknowledgment policy. Durable work needs persisted scheduling and idempotent effects.
3. **Move blocking work at its source boundary.** Do not wrap every caller. Inject a dispatcher or executor where the implementation knows whether work blocks or consumes CPU.
4. **Preserve cancellation and errors.** Dispose/cancel the old subscription or Future, propagate coroutine cancellation, and handle only failures the feature can recover from. A retry is safe only when repeating the side effect is safe or deduplicated.
5. **Test the contract.** Assert result/state transitions, cancellation, retry decisions, and which work is enqueued. Virtual-time coroutine tests do not prove Android's WorkManager scheduler behavior; use the integration layer appropriate to that claim. See [[android-async-testing]].
6. **Remove the bridge last.** During a staged migration, adapters may be appropriate. Keep one owner across the bridge, document scheduler/context changes, and remove the legacy dependency only after callers have moved.

For an Rx migration, `Single<T>` often maps naturally to a suspend result, while a cold `Observable<T>` may map to `Flow<T>` if its cancellation and buffering semantics match. A hot `Subject` does not become a correct `SharedFlow` merely by renaming the type: decide replay, buffer, overflow, and what happens when no collector exists. Keep a reactive subsystem if its operators and behavior are valuable; avoid converting Rx → Flow → Rx through every layer.

For callback APIs, use the library's supported coroutine adapter when available. If writing a bridge, ensure cancellation unregisters or cancels the callback source, handle races between callback completion and cancellation, and avoid resuming a continuation twice. This bridge is not just syntax; it is an ownership contract. For Java callers, keep an executor or Future-facing facade when it makes the API easier to consume.

## Misconceptions worth correcting

- **“Async means another thread.”** It can mean a queued callback or suspended coroutine on the same thread. Inspect dispatchers and the operation.
- **“`suspend` makes blocking code safe.”** A blocking call can still block whichever thread invokes it. Move the blocking boundary.
- **“Lifecycle-aware means visible-only.”** A `lifecycleScope` is cancelled at destruction, not every time the UI falls below `STARTED`. Restartable collection needs an explicit lifecycle policy.
- **“Flow is RxJava with different names.”** Flow and Rx types differ in cold/hot defaults, cancellation, buffering, and demand contracts.
- **“WorkManager guarantees that a job runs at the requested time.”** It persists and schedules eligible deferrable work under platform policy; use another API when timing or user-visible execution changes the requirement.
- **“A newer library automatically fixes leaks.”** A scope that outlives the view can still retain UI state; an unmanaged subscription can still outlive its owner. Choose the owner first.
- **“A migration has to be all-or-nothing.”** A clear adapter boundary lets teams move Java callbacks, Rx, and coroutine APIs incrementally without blurring cancellation.

## Check your understanding

1. A ViewModel launches a request and the user rotates the device. What lifecycle object owns the request, and why may the same ViewModel remain available?
2. A worker must retry an upload after process death. Which part is persisted by WorkManager, and which part still needs server-side idempotency?
3. Why can a `suspend` repository function still cause jank?
4. What decision changes when an Rx `Observable` is hot rather than cold?
5. When is a Handler still the simplest correct tool?

**Suggested answers.** The ViewModel owns screen-model work and can survive configuration recreation, but not process death. WorkManager retains the work request and state, while the upload endpoint must avoid duplicate effects. `suspend` does not select a background dispatcher. Hot streams need an explicit no-subscriber/replay/buffer policy. A Handler remains appropriate when the requirement is to enqueue work on a specific Looper.

## Connections to the rest of the vault

- [[android-handler-looper]] explains the main Looper, queue ordering, and when Handler remains appropriate.
- [[android-asynctask-deprecated]] analyzes legacy behavior and migration hazards.
- [[android-executors]] covers pools, futures, cancellation, and Java/Kotlin interop.
- [[android-rxjava]] covers Rx types and operators in Android projects.
- [[android-coroutines-guide]] applies scopes, lifecycle, Flow, and Jetpack integrations.
- [[android-flow-guide]] focuses on cold streams, state, and lifecycle-aware collection.
- [[android-coroutines-mistakes]] catalogs ownership, dispatcher, cancellation, and event-delivery errors.
- [[android-async-testing]] shows deterministic coroutine and Flow tests.
- [[android-threading]] connects async abstractions to the main thread, synchronization, and profiling.

## Further reading

### Official Android and library documentation

- [ANR diagnosis](https://developer.android.com/topic/performance/issues/anr)
- [Slow rendering and frame intervals](https://developer.android.com/topic/performance/vitals/render)
- [Android 11 behavior change for AsyncTask](https://developer.android.com/about/versions/11/behavior-changes-11#async-task)
- [AsyncTask API reference](https://developer.android.com/reference/android/os/AsyncTask)
- [NetworkOnMainThreadException](https://developer.android.com/reference/android/os/NetworkOnMainThreadException)
- [StrictMode](https://developer.android.com/reference/android/os/StrictMode)
- [Handler and Looper](https://developer.android.com/reference/android/os/Handler), [Looper reference](https://developer.android.com/reference/android/os/Looper)
- [Persistent background work](https://developer.android.com/develop/background-work/background-tasks/persistent)
- [Coroutines on Android](https://developer.android.com/kotlin/coroutines)
- [Flow on Android](https://developer.android.com/kotlin/flow)
- [StateFlow and SharedFlow](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow)
- [LiveData](https://developer.android.com/topic/libraries/architecture/livedata)
- [Lifecycle-aware coroutines](https://developer.android.com/topic/libraries/architecture/coroutines)
- [Compose state](https://developer.android.com/develop/ui/compose/state) and [Compose side effects](https://developer.android.com/develop/ui/compose/side-effects)
- [CoroutineWorker threading](https://developer.android.com/develop/background-work/background-tasks/persistent/threading/coroutineworker)
- [Kotlin coroutines guide](https://kotlinlang.org/docs/coroutines-guide.html)
- [Kotlin Flow API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/)
- [RxJava](https://github.com/ReactiveX/RxJava), [RxAndroid](https://github.com/ReactiveX/RxAndroid)
- [Reactive Streams JVM specification](https://github.com/reactive-streams/reactive-streams-jvm)
- [Java ExecutorService](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/ExecutorService.html) and [Future](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/Future.html)

*Reviewed against the linked primary documentation on 2026-11-07. API availability and background-execution policy can change; check current platform documentation for the app's target SDK and use case.*
