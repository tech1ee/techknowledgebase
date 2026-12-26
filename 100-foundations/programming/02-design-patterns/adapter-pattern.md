---
title: "Adapter: Translate One Contract into Another"
aliases:
  - "Adapter: совместимость несовместимых интерфейсов"
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/design-patterns
  - topic/kotlin
  - pattern/structural
related:
  - "[[design-patterns-overview]]"
  - "[[decorator-pattern]]"
  - "[[kotlin-interop]]"
  - "[[kotlin-advanced-features]]"
  - "[[composition-vs-inheritance]]"
  - "[[solid-principles]]"
---

# Adapter: Translate One Contract into Another

Two components may perform compatible work yet expose different contracts. A client expects one operation, while a library, device, database, or older module offers another. An **Adapter** stands at that boundary: it accepts the contract the client needs, translates the call or value, and delegates to the existing component.

Think of a temperature display that expects Celsius while an old sensor reports Fahrenheit. The sensor does not need to be rewritten, and the display need not learn every vendor's API. A small adapter converts the value and lets both components keep their own contract.

The pattern is useful when the mismatch is real and likely to recur. It is not a synonym for every wrapper, conversion function, framework class named `Adapter`, or language feature that makes interoperation shorter. First identify what the caller promises and what the existing component actually provides; then decide whether a named adapter clarifies the boundary.

## Prerequisites

| Topic | Why it helps | Review |
|---|---|---|
| Interfaces and contracts | An adapter implements the interface its client expects. | [[oop-fundamentals]] |
| Composition and inheritance | Most adapters hold and delegate to an existing object. | [[composition-vs-inheritance]] |
| Kotlin extensions and interoperation | These can help express conversions, but they do not all create substitutable adapters. | [[kotlin-interop]] |
| Coroutines, if adapting callbacks | Cancellation and callback cleanup are part of the boundary contract. | [[kotlin-advanced-features]] |

The coroutine examples share these imports; place them at the top of the Kotlin file containing the examples:

```kotlin
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.yield
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.channels.onFailure
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.take
import kotlinx.coroutines.flow.toList
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
```

## The shape of an object adapter

In the classic object form, the client depends on a **Target** contract. The **Adaptee** already exists but exposes a different API. The **Adapter** implements Target and holds the Adaptee. It maps inputs, results, errors, or units where the two contracts differ.

```mermaid
flowchart LR
    Client[Client] --> Target[Target contract]
    Adapter[Adapter] -. implements .-> Target
    Adapter -->|translates and delegates| Adaptee[Existing Adaptee]
```

The arrow from Adapter to Target describes a type relationship; the arrow to Adaptee shows where the work is delegated. The client knows the target contract and need not import the vendor type. The adapter should preserve the meaning of the operation, not merely rename a method.

Here the display wants Celsius, but the existing thermometer returns Fahrenheit:

```kotlin
@JvmInline
value class Celsius(val degrees: Double)

interface TemperatureSource {
    fun currentTemperature(): Celsius
}

class LegacyThermometer {
    fun readFahrenheit(): Double = 68.0
}

class ThermometerAdapter(
    private val legacy: LegacyThermometer
) : TemperatureSource {
    override fun currentTemperature(): Celsius =
        Celsius((legacy.readFahrenheit() - 32.0) * 5.0 / 9.0)
}

class TemperatureDisplay(private val source: TemperatureSource) {
    fun label(): String = "${source.currentTemperature().degrees} °C"
}
```

The adapter does two related jobs: it presents the method the display expects and converts the unit returned by the old API. If the conversion has rounding, invalid-value, or precision requirements, those belong in the contract and its tests. The example uses a simple `Double` conversion to make the boundary visible; it is not a metrology or sensor-accuracy guarantee.

### Participants and direction

| Participant | Responsibility | Question to ask |
|---|---|---|
| **Client** | Calls the operation it understands. | Does it depend only on Target? |
| **Target** | States the contract the client needs. | Are units, errors, nulls, and side effects explicit? |
| **Adaptee** | Supplies an existing but differently shaped API. | Which behavior must be preserved? |
| **Adapter** | Maps the target operation to the adaptee operation. | Is the translation clear and tested? |

An adapter normally has a direction because one caller's expected contract is being translated to one provider's contract. Two directions can be useful, but each direction has its own mapping and information-loss questions. Make the relationship explicit instead of pretending two unlike APIs are interchangeable without conversion.

## Object adapter and class adapter

An **object adapter** contains an adaptee and delegates through it. This favors composition: the adapter can receive an instance, can usually work with a family of compatible implementations, and does not require changing the adaptee's class.

A **class adapter** uses inheritance to reuse an adaptee's implementation while also presenting the target contract. The textbook form may rely on multiple inheritance. Kotlin cannot inherit from two concrete classes; it can extend one `open` adaptee class and implement a target interface. That ties the adapter to the chosen class and requires that class to permit inheritance.

```kotlin
open class LegacyCounter {
    fun readOldCount(): Int = 7
}

interface CountSource {
    fun count(): Int
}

class CounterClassAdapter : LegacyCounter(), CountSource {
    override fun count(): Int = readOldCount()
}

class CounterObjectAdapter(
    private val counter: LegacyCounter
) : CountSource {
    override fun count(): Int = counter.readOldCount()
}
```

The two classes expose the same target behavior, but they have different dependencies. The class adapter inherits the adaptee implementation and can be substituted only where the class's construction and subclassing contract permit it. The object adapter composes an instance. Kotlin classes are `final` by default, so the class form is unavailable unless the adaptee author marks the class `open`; that language rule does not by itself make composition correct or inheritance incorrect. See [[composition-vs-inheritance]] and [[solid-principles]].

```mermaid
flowchart TB
    subgraph ObjectForm[Object adapter]
        OClient[Client] --> OTarget[CountSource]
        OAdapter[CounterObjectAdapter] -. implements .-> OTarget
        OAdapter --> OAdaptee[LegacyCounter instance]
    end
    subgraph ClassForm[Class adapter in Kotlin]
        CClient[Client] --> CTarget[CountSource]
        CAdapter[CounterClassAdapter] -. implements .-> CTarget
        CAdapter -->|inherits implementation from| CAdaptee[open LegacyCounter]
    end
```

## A conversion helper is useful, but it is not automatically the pattern

Kotlin extension functions let a library author write call syntax that looks attached to a type. They can be a convenient place for a small, stateless value conversion:

```kotlin
@JvmInline
value class Fahrenheit(val degrees: Double)

fun Fahrenheit.toCelsius(): Celsius =
    Celsius((degrees - 32.0) * 5.0 / 9.0)
```

This function translates one value representation into another. It is **not** a polymorphic object that implements `TemperatureSource`, and a client cannot inject it wherever that interface is required. Kotlin resolves extension functions statically using the receiver's declared type; they do not add a virtual method to the receiver class. Use a helper when a helper is enough. Use a named adapter object when the client needs an implementation of a target contract, when the translation has dependencies or state, or when it must be selected and replaced through polymorphism.

`typealias` is even narrower: it gives an existing type another name. It does not convert values, create a new runtime type, or prevent two aliases of the same underlying type from being mixed. For example, `typealias UserId = Long` and `typealias OrderId = Long` still refer to `Long`. A type alias can clarify a callback signature or a long generic type, but it is not an adapter or a substitute for a distinct domain type. See Kotlin's documentation on [extensions](https://kotlinlang.org/docs/extensions.html) and [type aliases](https://kotlinlang.org/docs/type-aliases.html).

### What Kotlin's `by` delegation does—and does not do

Kotlin's interface delegation can forward a contract to an object that already implements that **same** contract:

```kotlin
interface EventSink {
    fun publish(name: String)
}

class QueueEventSink : EventSink {
    private val queued = mutableListOf<String>()
    override fun publish(name: String) { queued.add(name) }
    fun pending(): List<String> = queued.toList()
}

class ForwardingEventSink(sink: EventSink) : EventSink by sink
```

This wrapper forwards `EventSink.publish` to an `EventSink`. It does not, by itself, adapt a legacy method such as `track(event: String)` into a different `publish(name: String)` contract, convert units, or map errors. When signatures or meanings differ, write the mapping explicitly; `by` can still forward the parts that genuinely match. This distinction prevents a compiler convenience from hiding a semantic mismatch. Kotlin's [delegation documentation](https://kotlinlang.org/docs/delegation.html) describes the forwarding mechanism.

## Adapting callbacks to suspending functions or flows

Callback APIs often need a boundary before coroutine-based callers can use them. This is a genuine kind of adapter, but correctness includes cancellation and resource cleanup. A one-shot callback naturally maps to a suspending function; a repeating listener naturally maps to a `Flow`.

### One result: `suspendCancellableCoroutine`

The following example assumes the legacy API invokes at most one success or failure callback and returns a cancellation handle. It registers an underlying cancellation action with the coroutine. Production code must check the exact callback API's threading and cancellation contract; unregistering and callback completion may race.

```kotlin
data class Profile(val id: String)

interface ProfileCallback {
    fun onSuccess(profile: Profile)
    fun onFailure(error: Throwable)
}

fun interface CancelRequest {
    fun cancel()
}

interface LegacyProfileApi {
    fun fetch(id: String, callback: ProfileCallback): CancelRequest
}

suspend fun LegacyProfileApi.awaitProfile(id: String): Profile =
    suspendCancellableCoroutine { continuation ->
        val request = fetch(id, object : ProfileCallback {
            override fun onSuccess(profile: Profile) = continuation.resume(profile)
            override fun onFailure(error: Throwable) = continuation.resumeWithException(error)
        })
        continuation.invokeOnCancellation { request.cancel() }
    }
```

If the coroutine is cancelled, the handler asks the legacy operation to stop. This does not guarantee the underlying API can stop work; the adapter can only invoke the cancellation mechanism the API provides. The callback registration and removal operations need to be safe if cancellation races with callback completion. The coroutine API also has a prompt-cancellation guarantee: a result resumed concurrently with cancellation is not necessarily delivered to the caller. If the result owns a resource that must be closed when delivery loses that race, use the cancellation-aware resume overload described in the [official API reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/suspend-cancellable-coroutine.html).

### Repeated events: `callbackFlow`

A listener API may emit many values until a consumer stops collecting. `callbackFlow` provides a channel-backed bridge. `awaitClose` keeps the producer open and unregisters the listener when collection ends. `trySend` is non-blocking; inspect its result and choose what a failed send means for this event source rather than silently discarding it.

```kotlin
interface SignalListener {
    fun onSignal(value: String)
}

interface SignalSource {
    fun register(listener: SignalListener)
    fun unregister(listener: SignalListener)
}

@OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)
fun SignalSource.signals(): Flow<String> = callbackFlow {
    val listener = object : SignalListener {
        override fun onSignal(value: String) {
            trySend(value).onFailure { error ->
                // This adapter chooses to close the flow on failed delivery.
                close(CancellationException("Signal was not accepted"))
            }
        }
    }

    register(listener)
    awaitClose { unregister(listener) }
}
```

This snippet closes the flow if `trySend` fails; a lossy feed might instead count drops or use a deliberate conflation policy. `callbackFlow` is thread-safe for callback contexts, but that does not choose the right buffer size or loss policy for the application. A fast sensor may need conflation; an audit stream may require durable collection elsewhere. The official [callbackFlow API reference](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html) documents the default channel buffer and recommends `awaitClose` to clean up registrations. These details are why a callback bridge is more than replacing nested callbacks with a prettier syntax.

```mermaid
sequenceDiagram
    participant Caller
    participant Adapter
    participant Legacy as Callback API
    Caller->>Adapter: awaitProfile(id)
    Adapter->>Legacy: register callback
    Legacy-->>Adapter: result or failure
    Adapter-->>Caller: resume with mapped outcome
    Caller--xAdapter: cancellation
    Adapter->>Legacy: cancel or unregister
```

The sequence is conceptual: cancellation can race with a result, and some APIs cannot retract work already in progress. The adapter must document which outcome wins and whether cleanup is best-effort.

## Interoperability and framework examples

Some libraries and language features use the word “adapter” for a related boundary. Recognize the conversion, but distinguish the framework API from the GoF object pattern.

### Java SAM conversion

Kotlin can use a lambda where a compatible single-abstract-method (SAM) interface is expected. Kotlin supports SAM conversion for Java interfaces and Kotlin `fun interface` declarations. This makes a callback concise; it does not mean every lambda is a separately designed Adapter object, and it does not automatically solve callback lifecycle or cancellation. See [Kotlin and Java interoperation](https://kotlinlang.org/docs/java-interop.html).

SAM conversion handles a particular callback shape; it does not translate a different protocol or decide what cancellation and errors should mean. When Java and Kotlin callers need genuinely different behavior or semantics, use an explicit boundary with tests.

### Persistence and UI boundaries

Room **type converters** translate a custom value to and from a type the database can persist in a column. They are representation converters, not necessarily GoF adapters: a converter may be only a pair of functions. The current Room documentation describes column converters and the library's supported storage types; pick the annotation and semantics for the Room version in use. Delimiter-joining a list without escaping is not a safe general serialization format, and persisting a complex value in one column may sacrifice database queryability.

Android's `RecyclerView` `ListAdapter` is a framework adapter that presents list data through RecyclerView's adapter contract and computes list updates through a differ. It is useful to recognize the role in that API, but its class name alone does not make every `ListAdapter` subclass an example of the classic GoF Adapter. Its `DiffUtil.ItemCallback` separates item identity from visible-content equality: `areItemsTheSame` identifies an item, and `areContentsTheSame` determines whether its rendered contents changed. An `old == new` comparison is correct only when equality captures the fields the UI displays. See the official [ListAdapter](https://developer.android.com/reference/androidx/recyclerview/widget/ListAdapter) and [DiffUtil.ItemCallback](https://developer.android.com/reference/androidx/recyclerview/widget/DiffUtil.ItemCallback) references.

Mapping an API response into a domain value—such as `UserResponse.toDomain()`—is another boundary conversion. It can isolate network naming, nullability, identifiers, and timestamps from domain rules. It is often called a mapper. Call it an Adapter in the broad sense only if that terminology helps your team; the important design question is which contract owns the conversion and how failures or lossy fields are handled.

## Adapter, Decorator, Facade, Bridge, and Proxy

These patterns can all involve a wrapper, so distinguish them by **intent**, not by the number of methods or the class shape.

| Pattern | Main intent | Interface relationship |
|---|---|---|
| **Adapter** | Make a provider usable through a contract the client already expects. | Translates between unlike contracts. |
| **Decorator** | Add a responsibility while preserving the component's contract. | Presents the same contract as the wrapped component. |
| **Facade** | Give clients a simpler entry point to a subsystem. | Introduces a higher-level interface over several components. |
| **Bridge** | Let two dimensions of a design vary independently. | Abstraction and implementation are separated from the start. |
| **Proxy** | Control or mediate access to an object. | Usually preserves the subject's contract. |

An Adapter can also log or validate at its boundary, and a Decorator can transform values internally. The name follows the primary responsibility. More than one wrapper may be composed when each boundary is explicit; there is no universal rule that adapters cannot be stacked.



The earlier diagrams are memory aids rather than a complete taxonomy. A type can combine roles; describe the reason for the boundary before choosing a pattern name.

## Keep the translation at the right boundary

An adapter may need to translate units, rename fields, map error types, supply defaults, or handle an old protocol. Those are part of making contracts compatible. The danger is not “any logic inside an adapter”; the danger is hiding a domain decision or state transition that belongs to a use case behind code that appears to be mechanical conversion.

For example, mapping an HTTP `404` response to `ProfileNotFound` may be a boundary translation if that is the repository contract. Deciding whether a blocked profile may place an order is a business policy and should be visible to the use case. If the conversion is lossy—such as collapsing several legacy errors into one—document and test that choice.

Before introducing an adapter, ask:

1. What exact contract does the caller need?
2. Which existing API or data format differs, and in what ways?
3. Does the conversion preserve meaning, or does it lose information?
4. How are null values, invalid input, errors, units, retries, and cancellation represented?
5. Will a named boundary reduce knowledge of the legacy/vendor API in callers?
6. Can a small pure conversion function solve the problem more clearly?
7. How will the mapping be tested with normal, boundary, and failure cases?

An adapter is unnecessary when the supposed mismatch is only a different local name and one obvious call site can remain direct. It is valuable when callers would otherwise repeat conversions, depend on a vendor-specific API, or confuse two different contracts.

## Exercises

1. A library returns Fahrenheit and a chart accepts Celsius. State the target contract, the adaptee method, the conversion formula, and one rounding or invalid-value case to test.
2. A function `typealias UserId = Long` is passed where an `OrderId` is expected. Why did the alias not protect the call? Which Kotlin type would make the distinction explicit?
3. A listener sends events on a background thread. What should cancellation unregister? What happens if an event arrives while the flow collector is closing?
4. A response mapper turns three server errors into `null`. Is that a pure representation choice or a domain policy? What information does the client lose?
5. A Kotlin class delegates `Repository` to an object that already implements `Repository`. Which work is forwarded automatically, and which mismatched method still requires explicit translation?
6. Compare a `RecyclerView.ListAdapter` with a GoF Adapter. What does each adapt, and why is the shared name insufficient to equate their design intent?

## Key ideas

| Idea | Remember |
|---|---|
| Adapter | Implements the target contract a client expects and translates calls or values to an existing adaptee. |
| Object form | Holds an adaptee and delegates; composition usually keeps the old class unchanged. |
| Class form | Inherits adaptee behavior and implements a target; Kotlin can extend one `open` class and interfaces, not multiple concrete classes. |
| Kotlin extensions | Useful for value conversions and convenience calls, but statically resolved and not polymorphic target implementations. |
| `typealias` | Renames a type but does not convert it or make aliases nominally distinct. |
| `by` delegation | Forwards an already matching interface; it does not invent semantic mappings for incompatible contracts. |
| Callback bridge | Must define cancellation, cleanup, callback threading, duplicate delivery, buffering, and loss behavior. |
| Pattern names | Use intent to distinguish Adapter from Decorator, Facade, Bridge, Proxy, or a framework API with “Adapter” in its name. |

## Where to go next

| Goal | Continue with | Why |
|---|---|---|
| Add behavior while keeping an interface | [[decorator-pattern]] | Contrasts interface-preserving decoration with contract translation. |
| Survey the pattern family | [[design-patterns-overview]] | Places structural patterns among the broader catalog. |
| Choose inheritance or composition | [[composition-vs-inheritance]] | Explains the trade-offs behind the two adapter forms. |
| Define substitutable contracts | [[solid-principles]] | Connects adapter behavior with LSP and dependency boundaries. |
| Review Kotlin/Java boundaries | [[kotlin-interop]] | Covers JVM-facing APIs and SAM conversion. |
| Revisit class and interface contracts | [[oop-fundamentals]] | Grounds Target and Adaptee in object-oriented APIs. |

## References and further reading

### Original pattern source

- Erich Gamma, Richard Helm, Ralph Johnson, and John Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), structural patterns chapter. The book is cited as the original GoF catalog; its full text was not retrieved during this review.

### Current Kotlin and coroutine documentation

- [Extensions](https://kotlinlang.org/docs/extensions.html), [type aliases](https://kotlinlang.org/docs/type-aliases.html), [delegation](https://kotlinlang.org/docs/delegation.html), and [Java interoperability](https://kotlinlang.org/docs/java-interop.html).
- kotlinx.coroutines API references for [`suspendCancellableCoroutine`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/suspend-cancellable-coroutine.html) and [`callbackFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/callback-flow.html).
- Android's current documentation for [Room type converters](https://developer.android.com/training/data-storage/room/referencing-data), [`RecyclerView.ListAdapter`](https://developer.android.com/reference/androidx/recyclerview/widget/ListAdapter), and [`DiffUtil.ItemCallback`](https://developer.android.com/reference/androidx/recyclerview/widget/DiffUtil.ItemCallback).

### Further reading

- Joshua Bloch, *Effective Java*, 3rd edition (2018), item 18, for the composition-over-inheritance discussion. Bibliographic reference; not a claim that the book was retrieved here.
- Freeman, Robson, Bates, and Sierra, *Head First Design Patterns* (2004), for an additional introductory presentation of wrapper-pattern intent. Bibliographic reference only.

*Technical review: 2026-11-06.*
