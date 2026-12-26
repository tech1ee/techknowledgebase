---
title: "Observer: Subscriptions, State, Events, and Lifecycle"
aliases:
  - "Observer: реакция на изменения состояния"
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/design-patterns
  - topic/kotlin
  - pattern/behavioral
related:
  - "[[design-patterns-overview]]"
  - "[[strategy-pattern]]"
  - "[[state-pattern]]"
  - "[[kotlin-flow]]"
  - "[[android-state-management]]"
---

# Observer: Subscriptions, State, Events, and Lifecycle

Observer is a way to notify interested consumers through a subscription contract instead of making one producer call every consumer directly. That separation is useful when the set of consumers changes independently of the producer. It does not make delivery durable, ordered, asynchronous, lifecycle-aware, or leak-free by itself. Those guarantees belong to the concrete subscription or stream API.

Kotlin offers several mechanisms that can express parts of this problem: callback interfaces, functions, delegated properties, `Flow`, `StateFlow`, `SharedFlow`, and Compose state. They are not four successive replacements where each makes the previous one obsolete. Each carries a different contract. A setter callback is synchronous property observation; a `StateFlow` exposes current state to asynchronous collectors; a `SharedFlow` broadcasts values under configurable replay and buffering rules; Compose state participates in the Compose snapshot system. Select by what consumers need to observe and how long they should observe it.

The companion module [ObserverExamples.kt](ObserverExamples.kt) provides executable examples for a direct subscription, a property delegate, current state, broadcast events, and adapting a callback API to `Flow`. It uses Kotlin/JVM and `kotlinx.coroutines`; Android lifecycle and Compose APIs are explained separately and are not simulated in the module.

## Prerequisites and vocabulary

This chapter assumes you understand functions, interfaces, properties, and coroutines. Begin with [[design-patterns-overview]] for the catalog and pattern-selection vocabulary. Compare [[strategy-pattern]] when a caller chooses a policy, and [[state-pattern]] when an object’s own behavior changes across explicit states. A stream can carry state or events, but the fact that it is a stream does not decide which domain contract it represents.

A **subject** is the source that owns or publishes values. An **observer** subscribes and reacts to notifications. In a direct Observer design, subscribers register with the subject, which keeps a subscription list and invokes them on change. In a brokered publish/subscribe design, publishers and subscribers communicate through a mediator such as a topic or event broker; they may not know each other or the same publisher. Everyday use often blurs these labels, so state whether a producer owns the listener list or a separate broker routes messages.

| Question | Why it matters |
|---|---|
| Is the value durable state or a one-time event? | A new observer often needs the latest state; replaying a past navigation event may be wrong. |
| Who owns subscription lifetime? | A listener that outlives its screen can retain objects or keep work running. |
| What happens when a consumer is slow? | The source may block, buffer, conflate, drop, or fail. |
| Are order and delivery important? | A `Set`, callback list, `SharedFlow`, and persistent queue make different promises. |
| Which thread or coroutine context runs handlers? | Synchronous callbacks run where the subject invokes them unless the API says otherwise. |
| What does failure mean? | One listener throwing can interrupt other listeners; a stream may instead close or propagate an exception. |

## Start with the dependency problem

Imagine a price source that directly redraws a chart, updates a portfolio screen, writes analytics, and sends alerts. Every new consumer forces a change to the source and introduces another dependency. A subscription boundary lets the source publish a change while consumers implement their own reactions.

```mermaid
flowchart LR
    Source[State source] --> Contract[Subscription contract]
    Contract --> Chart[Chart observer]
    Contract --> Alert[Alert observer]
    Contract --> Audit[Audit observer]
    Chart -. registers and cancels .-> Contract
    Alert -. registers and cancels .-> Contract
    Audit -. registers and cancels .-> Contract
```

The producer no longer needs concrete chart or alert types. That is the benefit. The extra contract also creates work: registration, removal, event shape, dispatch semantics, failure behavior, and object lifetime must be defined. If there is only one consumer and one caller, a direct function call may be clearer.

## A direct observer contract

A small synchronous implementation makes those decisions visible. This example is single-thread-confined, does not replay the current value on subscription, suppresses assignments equal to the current value, and iterates over a snapshot of listeners when publishing. The subscription handle is idempotent. An observer exception propagates from `set` and stops later callbacks in that dispatch; a real system may instead isolate and report subscriber failures.

```kotlin
fun interface ChangeObserver<T> {
    fun changed(before: T, after: T)
}

class Subscription(private val cancelAction: () -> Unit) : AutoCloseable {
    private var closed = false

    override fun close() {
        if (!closed) {
            closed = true
            cancelAction()
        }
    }
}

class ObservableState<T>(initial: T) {
    private var current = initial
    private var nextId = 0L
    private val observers = linkedMapOf<Long, ChangeObserver<T>>()

    val value: T get() = current

    fun subscribe(observer: ChangeObserver<T>): Subscription {
        val id = nextId++
        observers[id] = observer
        return Subscription { observers.remove(id) }
    }

    fun set(next: T) {
        val previous = current
        if (previous == next) return
        current = next
        observers.values.toList().forEach { it.changed(previous, next) }
    }
}
```

The source updates its value before calling observers. Therefore a callback can read the new value. Snapshotting the listener collection avoids mutating the collection currently being iterated, but an observer removed during a dispatch may still appear in that dispatch’s snapshot. Those are implementation choices, not universal Observer guarantees. This implementation also is not safe for concurrent subscription and publication; confine it to one thread or provide an explicit synchronization/dispatch policy.

In the runnable checks, one subscriber records the old/new pair, an equal assignment causes no notification, and closing the subscription twice prevents later notifications. These tests demonstrate this class’s contract only; they do not establish a general listener API, UI lifecycle, or concurrent safety.

### Failure and reentrancy are part of the contract

Consider two observers: the first throws, and the second expects every change. If dispatch is a plain `forEach`, the exception escapes and the second observer is not called for that change. Catching exceptions and continuing is a different contract and should report failures somewhere useful. Similarly, an observer that changes the subject again while processing a notification can trigger nested dispatch. If reentrant updates are possible, define whether nested events are allowed, queued, coalesced, or rejected.

Do not silently promise “all subscribers are notified” unless the implementation actually isolates callback failures and handles mutation during dispatch. A return type such as `AutoCloseable`, a cancellation function, or a collector `Job` can make unsubscription explicit, but no handle can decide the owning lifecycle for its caller.

## Property observation is narrower

Kotlin’s `Delegates.observable(initial) { property, old, new -> ... }` runs its handler after each assignment. `Delegates.vetoable` calls its handler before assignment and accepts the new value only when the handler returns `true`. These delegates are useful for a local property rule; they do not create a general multi-subscriber event bus.

```kotlin
class Profile {
    val changes = mutableListOf<Pair<String, String>>()

    var name: String by Delegates.observable("Unknown") { _, old, new ->
        changes += old to new
    }

    var age: Int by Delegates.vetoable(0) { _, _, proposed ->
        proposed >= 0
    }
}
```

The handler is synchronous with the assignment, so slow work runs on the setter’s caller. The standard delegate has no lifecycle scope and no thread-safety guarantee. If the callback persists to disk or calls the network, the property assignment now has that side effect and latency; a separate application operation or stream may make the boundary easier to control. If validation determines whether a value is legal, prefer enforcing the invariant where the value enters the domain rather than relying on incidental UI property observation.

## State and events are different requirements

A state consumer usually asks, “What is true now?” A new observer should see a current value, and intermediate updates may be conflated when a consumer is slow. An event consumer asks, “What happened?” Replaying a past event, dropping one, or processing one twice may have a different consequence. Modeling a one-time action as state can repeat it when a screen re-collects; modeling current state as a zero-replay event can leave a new screen with no value to render.

| Contract | Example | Typical stream shape |
|---|---|---|
| Current state | Selected tab, loading/result/error UI state | Retain and expose a current value; equal values may be conflated. |
| Transient event | Snackbar request, navigation command | Decide whether a late subscriber should replay it and what happens when nobody is collecting. |
| Durable work | Payment command, upload request, audit record | Persist and acknowledge according to application requirements; an in-memory observer stream is not a durable queue. |

### `StateFlow` publishes a current value

`StateFlow` is a hot flow subtype with a current value. A new collector can read the current state; updates are equality-conflated, and a slow collector may skip intermediate values while still seeing the latest one. It does not complete normally. These are useful state semantics, but they are not automatic UI-lifecycle management. A `StateFlow` held by a long-lived scope continues to exist even when no screen collects it.

```mermaid
sequenceDiagram
    participant Store as MutableStateFlow
    participant UI as State collector
    Store->>UI: Current value 0
    Store->>UI: Update 1
    Store->>UI: Update 2
    Note over UI: A slow collector may see the latest value without each intermediate update
    UI-->>Store: Collection cancelled by its owner
```

A common Kotlin design keeps `MutableStateFlow` private and exposes `StateFlow` to readers. The runnable module demonstrates initial value, sequential updates, and state reads. A production state holder still needs an owner for mutation, a scope for derived flows, and a collection policy for each UI.

### `SharedFlow` broadcasts values under explicit replay/buffer rules

`SharedFlow` is a hot broadcast stream with configurable replay and buffering. With `replay = 0`, an emission made when there are no subscribers is not saved for a future subscriber. `extraBufferCapacity` helps with lagging active subscribers; it does not turn a zero-replay stream into durable storage. `tryEmit` can return `true` when there are no subscribers even though a zero-replay value is immediately lost. The companion module’s `expect` helper checks that behavior before collecting, then verifies an active subscriber receives the next event.

```kotlin
suspend fun stateAndEventExamples() = coroutineScope {
    val state = MutableStateFlow(0)
    val seen = mutableListOf<Int>()
    val sawZero = CompletableDeferred<Unit>()
    val sawOne = CompletableDeferred<Unit>()
    val collector = launch {
        state.take(3).collect { value ->
            seen += value
            if (value == 0) sawZero.complete(Unit)
            if (value == 1) sawOne.complete(Unit)
        }
    }
    sawZero.await()
    state.value = 1
    sawOne.await()
    state.value = 2
    collector.join()

    val events = MutableSharedFlow<String>(replay = 0, extraBufferCapacity = 1)
    val emittedWithoutSubscriber = events.tryEmit("not retained")
    val received = mutableListOf<String>()
    val eventCollector = launch(start = CoroutineStart.UNDISPATCHED) {
        events.take(1).toList(received)
    }
    events.emit("delivered to active collector")
    eventCollector.join()

    expect(seen == listOf(0, 1, 2))
    expect(emittedWithoutSubscriber && events.replayCache.isEmpty())
    expect(received == listOf("delivered to active collector"))
}
```

This event example is an in-memory broadcast, not exactly-once delivery. If a consumer must process work after restart, survive zero subscribers, or acknowledge completion, use a durable work/state design with explicit persistence and retry semantics. Do not choose `SharedFlow` merely because an event has multiple consumers.

## Flow is a stream interface, not one hot/cold behavior

The `flow { ... }` builder creates a cold flow: its block runs for each collection. The `Flow` interface itself does not imply coldness; `StateFlow` and `SharedFlow` are hot implementations. Flow operators also carry context and buffering rules. For example, `flowOn` changes the context of upstream operators without leaking that context downstream. These differences matter when moving work off a UI dispatcher or adapting a callback API.

A callback bridge must register when collection begins and unregister when collection ends. `callbackFlow` keeps its block alive with `awaitClose`; without it, the resulting flow closes when the block returns. A send can fail after cancellation or because a configured buffer is full, so producers need an explicit overflow/error policy rather than discarding the `trySend` result.

```kotlin
interface IntListener {
    fun onValue(value: Int)
    fun onError(cause: Throwable)
}

interface IntSource {
    fun addListener(listener: IntListener)
    fun removeListener(listener: IntListener)
}

fun IntSource.values(): Flow<Int> = callbackFlow {
    val listener = object : IntListener {
        override fun onValue(value: Int) {
            trySend(value).onFailure { cause ->
                close(cause ?: IllegalStateException("Callback value could not be buffered"))
            }
        }

        override fun onError(cause: Throwable) {
            close(cause)
        }
    }

    addListener(listener)
    awaitClose { removeListener(listener) }
}
```

The bridge example uses a deliberately simple source that emits only while a collector is active. The companion check calls `take(1)`, observes the value, then verifies that cancellation invokes `removeListener`. A real API may call back concurrently with cancellation; its registration/removal and buffer contracts must be checked separately. If values can arrive faster than downstream can handle them, choose a buffer, conflation, dropping policy, or backpressure protocol intentionally.

For a single callback result, `suspendCancellableCoroutine` can adapt a one-shot API to a suspending function. It is not a substitute for a multi-value `callbackFlow`. Cancellation must unregister or cancel the underlying request, and callback/cancellation races need to follow the continuation API’s contract. The JDK or framework callback’s own thread and cancellation semantics remain relevant.

## Lifecycle-aware collection on Android

Flow cancellation follows coroutine ownership; it is not inherently tied to an Activity or Fragment becoming invisible. A coroutine launched in `lifecycleScope` is cancelled when that lifecycle is destroyed, but it can continue collecting while the UI is stopped unless collection is additionally limited. For a screen, use a lifecycle-aware collection API or `repeatOnLifecycle` with the lifecycle that owns the view. The official Android guidance uses `collectAsStateWithLifecycle` for Compose and documents `repeatOnLifecycle` for coroutine collection.

```kotlin
viewLifecycleOwner.lifecycleScope.launch {
    viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
        viewModel.uiState.collect(::render)
    }
}
```

This shape ties collection to the Fragment’s **view** lifecycle, not just the Fragment object, and cancels/restarts the collecting block as the lifecycle crosses the requested state. It does not make the upstream source durable or cancel a separately launched application-scope producer. Lifecycle, state ownership, and producer scope are three different decisions.

In Compose, `collectAsStateWithLifecycle()` converts a Flow to Compose `State` while collecting at an active lifecycle state. `mutableStateOf` is an observable Compose state holder; writes schedule recomposition for composables that read the state. Compose’s snapshot/runtime behavior is a framework contract, not simply the same callback list as GoF Observer. Use Compose state APIs and their lifecycle integration rather than hand-written view listeners when the goal is to render Compose UI.

## A problem-led selection guide

The decision table below is a compact selection guide; it is organized around delivery requirements rather than pattern names.

The guide is not a mapping from each problem to one mandatory library. A simple function can be right for one listener. A single source may expose state to one client and events to another. Decide the contract first, then choose a mechanism that makes its lifetime and delivery behavior visible.

| Need | Starting point | Questions to answer |
|---|---|---|
| One synchronous reaction | Function parameter or callback | Which thread invokes it? Can it throw? How does it detach? |
| One property’s assignment hook | `Delegates.observable`/`vetoable` | Does every assignment trigger it? Is synchronous side effect acceptable? |
| Cold asynchronous values | `Flow` | Does each collector restart work? Where do upstream operators run? |
| Current state for many readers | `StateFlow` | Who owns mutation? Can intermediate values be conflated? |
| Broadcast events | `SharedFlow` | Replay, active-subscriber buffering, no-subscriber behavior, and overflow? |
| Callback API with repeated values | `callbackFlow` | How is registration undone? What does failed `trySend` mean? |
| Callback API with one result | `suspendCancellableCoroutine` | How is the request cancelled, and what races can occur? |
| Compose rendering | Compose `State` or lifecycle-aware Flow collection | Which composables read the value? Which lifecycle starts collection? |
| Work that cannot be lost | Persistent queue, database transaction/outbox, or durable workflow | What is persisted, acknowledged, retried, and deduplicated? |

## Common failure modes and counterexamples

- **Assuming Flow cancels when a screen stops.** Cancellation follows the owning coroutine and scope. Use a lifecycle-aware collector for UI; separately decide whether the producer should keep running.
- **Calling `StateFlow` an event bus.** It represents current state, suppresses equal updates, and can conflate intermediate values. It is usually wrong for a log where every event matters.
- **Sending a one-shot event through `SharedFlow(replay = 0)` and assuming it waits for a collector.** Without subscribers it is not retained. Buffer and replay are not persistence.
- **Treating `extraBufferCapacity` as guaranteed delivery.** A buffer policy handles a bounded lag condition; it does not survive process death or acknowledge that work was processed.
- **Forgetting unregistration in a callback bridge.** `awaitClose` gives a place to remove the callback; it cannot invent the API’s cleanup method or resolve its concurrency bugs.
- **Discarding `trySend` failure.** A closed collector or full channel can make delivery fail. Choose whether to drop, retry, log, close, or signal upstream.
- **Running a slow callback inside a property setter.** Observer handlers are synchronous; hidden I/O in a setter couples mutation latency to a listener.
- **Assuming callback order is unspecified or guaranteed without checking the collection.** A set, list, broker, and flow API have different order contracts. If order matters, define and test it.
- **Building an event bus for one caller.** If one use case directly invokes one function, an observer registry may add avoidable state and cleanup.

## Exercises

1. Extend the direct observer example with a listener that removes itself during notification. State whether it still receives the in-progress notification and explain why.
2. Add a callback that throws. Decide whether later listeners should run and implement/report the chosen error policy.
3. Change the `StateFlow` example so a slow collector pauses after value `1` while the producer writes `2`, `3`, and `4`. Observe which values arrive, then explain why this is appropriate for some state but not an event log.
4. Configure a `SharedFlow` with one replayed value. Show what a new subscriber receives, and explain why that still does not provide durable processing.
5. Adapt a fake callback API that can emit concurrently with cancellation. Define what cleanup is guaranteed by the provider and how the bridge handles a failed send.
6. Draw the owner graph for a ViewModel, screen collector, and application-scope producer. Which cancellation should stop each one?

## Review questions

1. Is this a direct observer relationship or brokered publish/subscribe? Which component owns routing?
2. Does the consumer need current state, each event, a query, or durable work?
3. Is the producer’s value changed before listeners run? What happens if one observer throws or re-enters the source?
4. Who closes the subscription, collector job, channel, and underlying resource?
5. Does a new collector see a current value or only future emissions? Which values can be conflated, buffered, replayed, or lost?
6. Which dispatcher invokes work, and who is responsible for moving expensive operations?
7. What is the exact lifetime: property, screen view, ViewModel, application, or persisted process-independent work?
8. Which counterexample would prove a direct function or constructor is simpler than an observer abstraction?

## Key ideas

- Observer names a subscription relationship, not a universal delivery protocol. Direct Observer and brokered publish/subscribe have different ownership boundaries.
- Property delegates, callbacks, cold flows, hot state/event flows, and Compose snapshot state are related tools with different contracts—not a fixed evolutionary ladder.
- `StateFlow` is current state with equality conflation; a slow collector can skip intermediate updates. `SharedFlow` is broadcast with explicit replay/buffering; a zero-replay value can be lost when nobody subscribes.
- Cancellation follows scope ownership. Lifecycle collection, source lifetime, and durable work are separate concerns.
- `callbackFlow` needs cleanup in `awaitClose`, and producers should handle `trySend` failure. A bridge does not remove the source API’s threading or cancellation rules.
- Write down replay, ordering, overflow, failure, thread/context, and lifecycle semantics before calling an observer mechanism reliable.

## Further reading in this vault

- [[design-patterns-overview]] — locate Observer among behavioral patterns and distinguish event flow from object state.
- [[strategy-pattern]] — vary a policy selected by a caller rather than notify consumers of a change.
- [[state-pattern]] — make valid state transitions explicit.
- [[kotlin-flow]] — deeper Flow, StateFlow, SharedFlow, and coroutine operators.
- [[android-state-management]] — Android state holders and UI lifecycle decisions.
- [[android-mvvm-deep-dive]] and [[android-mvi-deep-dive]] — state/event boundaries in application architecture.

## References

### Primary language, library, and platform documentation

- Kotlin documentation: [delegated properties](https://kotlinlang.org/docs/delegated-properties.html), for `observable`, `vetoable`, and delegate behavior.
- `kotlinx.coroutines` API: [`Flow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/), [`StateFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/), [`SharedFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/), [`callbackFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html), [`suspendCancellableCoroutine`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/suspend-cancellable-coroutine.html), and [`flowOn`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/flow-on.html). These sources support their documented operator, replay, conflation, cancellation, context, and callback contracts.
- Android Developers: [StateFlow and SharedFlow](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow), [coroutines and lifecycle](https://developer.android.com/topic/libraries/architecture/coroutines), and [Compose state](https://developer.android.com/develop/ui/compose/state). These guides support Android collection and Compose behavior; they do not make Flow itself lifecycle-aware.

### Further reading

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), for the classic Observer participants; the book text was not retrieved for this review.
- Eugster et al., “The Many Faces of Publish/Subscribe” (2003), and Bainomugisha et al., “A Survey on Reactive Programming” (2013), are further reading for broader models; their full texts were not retrieved here and no empirical or historical claim is attributed to them.

*Technical and editorial review: 2026-11-06.*
