---
title: "Singleton: Scope, Shared State, and Kotlin Objects"
aliases:
  - "Singleton: объект в единственном экземпляре"
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/design-patterns
  - topic/kotlin
  - pattern/creational
related:
  - "[[design-patterns-overview]]"
  - "[[factory-pattern]]"
  - "[[kotlin-oop]]"
  - "[[android-dependency-injection]]"
---

# Singleton: Scope, Shared State, and Kotlin Objects

A Singleton is a creational design pattern for restricting a type to one instance within a chosen scope and providing a way to reach it. Kotlin’s `object` declaration makes a singleton-shaped object concise, and Kotlin documents its initialization as thread-safe and performed on first access. That guarantee concerns creation. It does not make mutable fields safe, make the object process-wide, or make every dependency a good global.

The practical question is not simply “Should this class be a singleton?” First name the scope: one object declaration per loaded class, one instance in a dependency-injection component, one per request, or one shared resource across processes? Those are different contracts. Then ask whether callers should reach the value globally or receive it explicitly. [[design-patterns-overview]] gives the broader pattern-selection method; [[factory-pattern]] explains the related construction boundary.

## Prerequisites and vocabulary

This chapter assumes familiarity with classes, properties, constructors, and interfaces. A **singleton instance** is one object within some defined scope. **Global access** means that unrelated code can reach it without receiving a reference through a constructor or function. **Singleton scope** in a dependency-injection container means that the container reuses a binding within the lifetime of a particular component or scope. A singleton-scoped service can still be passed explicitly to its consumers.

Do not use “one per application” without stating what application means. On the JVM, an object declaration is initialized within the runtime’s class-loading model. Separate processes do not share a heap, and separately loaded copies can have separate static state. A Kotlin `object` is not a cross-process service, distributed lock, durable store, or cluster-wide singleton.

## What Kotlin `object` does—and does not—promise

An object declaration defines a type and its reusable instance together:

```kotlin
object TextRules {
    fun isBlank(value: String): Boolean = value.isBlank()
}
```

Kotlin documents object-declaration initialization as thread-safe and performed on first access. That is a useful language guarantee. The exact JVM bytecode shape is an implementation detail; code should depend on Kotlin’s documented behavior rather than on a decompiler screenshot or a presumed generated field name.

An object declaration is appropriate when one named implementation is naturally shared and its scope is understood. Examples include a stateless rule set or a named implementation of an interface. It is not automatically appropriate for a database pool, repository, user session, network client, or mutable cache. Those resources have dependencies and lifecycle requirements that often belong in an application or request composition root.

```kotlin
object IdSequence {
    private val nextValue = java.util.concurrent.atomic.AtomicInteger(0)

    fun next(): Int = nextValue.incrementAndGet()
}
```

The atomic counter protects this particular increment operation. The `object` keyword alone would not make `nextValue++` atomic. A single reference can still expose unsafe mutable state, race conditions, ordering surprises, or test interference.

### Instance scope is not object state safety

Safe initialization answers: “Do concurrent first accesses observe a correctly initialized instance?” It does not answer: “Can concurrent callers safely mutate every field?” For mutable state, choose a synchronization contract appropriate to the operations: immutable values, atomics for suitable independent updates, a lock or coroutine `Mutex` for compound invariants, or a thread-safe data structure with the required atomic operation. A concurrent map does not make a multi-step read/modify/write transaction atomic unless the chosen method guarantees that operation.

The module [[SingletonExamples.kt]] demonstrates an atomic counter and explicit constructor injection. It intentionally does not claim that a process-global mutable session or cache is safe merely because its holder is declared with `object`.

## `object`, `companion object`, and `lazy` are separate choices

A standalone `object` has a name of its own. A `companion object` is an object associated with a class and is commonly used for class-level factories or named constants. Neither form creates an instance per caller. A companion can implement an interface, which can make a class’s construction boundary explicit:

```kotlin
interface UserFactory {
    fun fromEmail(email: String): User
}

class User private constructor(val name: String) {
    companion object : UserFactory {
        override fun fromEmail(email: String) =
            User(email.substringBefore('@'))
    }
}
```

This factory method does not make returned `User` instances singletons. Each call may create a new value. Construction location and instance cardinality are separate design decisions.

Object initialization and a lazy property inside the object are also distinct. The declaration below initializes the `ReportConfig` object on first access; its `renderer` value is then computed on first access to that property:

```kotlin
private var rendererInitializations = 0
private fun buildRenderer(): String {
    rendererInitializations++
    return "plain-text"
}

object ReportConfig {
    val renderer by lazy { buildRenderer() }
}
```

Kotlin’s default `lazy` mode, `SYNCHRONIZED`, ensures only one initializer result is published and other accessing threads observe it. If initialization throws, a later access attempts initialization again. `PUBLICATION` may run the initializer more than once under a race, while publishing one result; therefore the initializer must tolerate repeated execution. `NONE` makes no thread-safety guarantee and is only suitable when access is confined appropriately. Do not put non-repeatable side effects—such as charging, sending a message, or creating an externally registered resource—in an initializer whose mode can execute it more than once.

```kotlin
private val synchronizedValue by lazy {
    computeValue()
}

private val publicationValue by lazy(LazyThreadSafetyMode.PUBLICATION) {
    computePureValue()
}

private val threadConfinedValue by lazy(LazyThreadSafetyMode.NONE) {
    computeThreadConfinedValue()
}
```

A `lazy` delegate caches a property value; it is not a general resource lifecycle manager. If a connection, file, or coroutine scope must be closed, replaced, or recovered after failure, give that resource an explicit owner and cleanup policy.

## The hidden-dependency problem

Consider this service:

```kotlin
class HiddenReceiptService {
    fun send(message: String) {
        GlobalMessageSink.publish(message)
    }
}
```

A reader of `ReceiptService`’s constructor cannot see its message-sink dependency. A test may also need to mutate or replace global state between cases. Constructor injection makes the relationship visible without requiring a DI framework:

```kotlin
fun interface MessageSink {
    fun publish(message: String)
}

class ReceiptService(private val sink: MessageSink) {
    fun send(message: String) = sink.publish(message)
}

class RecordingSink : MessageSink {
    val messages = mutableListOf<String>()
    override fun publish(message: String) {
        messages += message
    }
}

fun explicitInjectionExample() {
    val recording = RecordingSink()
    val service = ReceiptService(recording)
    service.send("ready")
    check(recording.messages == listOf("ready"))
}
```

This is dependency injection by constructor, even though no container is present. In production, a composition root can choose a shared implementation; a test can pass a recording fake. The service’s behavior stays independent of the choice.

```mermaid
flowchart LR
    Caller[Application composition root] -->|constructs with explicit dependency| Service[ReceiptService]
    Caller -->|chooses implementation| Sink[MessageSink]
    Service -->|uses injected contract| Sink
    Test[Test] -->|passes recording fake| Service
```

This diagram shows two separate ideas: the caller chooses the implementation, while the service names the contract it needs. Reuse does not require hidden access. Conversely, constructor injection does not itself guarantee a fresh instance or eliminate shared state; the composition root decides whether to reuse or recreate the dependency.

## DI singleton scope is still a scope

Dependency-injection containers can provide one dependency instance for a defined component. For example, Hilt documents an application `SingletonComponent` and shorter-lived activity, retained-activity, ViewModel, and service components. An unscoped binding may instead be created on each request. The component’s lifetime determines the reuse boundary; `@Singleton` does not mean one object across operating-system processes or every test container.

Use such a scope when sharing is intentional, the resource’s lifetime matches that component, and its concurrency contract is known. Keep the dependency explicit at consumers. In a unit test of a constructor-injected class, instantiate it with a fake directly; a container is not required. Container-level tests are useful when the wiring or scope behavior itself is what you need to verify.

```mermaid
flowchart TD
    ProcessA[Process A] --> LoaderA[Its loaded classes and state]
    LoaderA --> ObjectA[Object declaration instance A]
    ProcessB[Process B] --> LoaderB[Its loaded classes and state]
    LoaderB --> ObjectB[Object declaration instance B]
    Note[No shared heap or singleton identity across processes]
    ObjectA -. separate .- Note
    ObjectB -. separate .- Note
```

For a mobile app, an application-level DI component can share an instance among objects in that component, while separate app processes still have separate memory. On a server, a per-container singleton may be duplicated by multiple containers, workers, or replicas. If coordination must span those boundaries, use an explicit IPC or distributed coordination design with its own failure and consistency model.

## When a singleton is a poor fit

### Hidden dependencies and test coupling

A call such as `Analytics.track(...)` can hide network I/O, clock access, persistence, or global mutation. It becomes harder to reason about and isolate than a declared dependency. A small stateless formatting function is different: it needs no lifetime or mutable state to coordinate.

**Counterexample:** a class with one method that depends on a clock and a notification client does not become simpler because both are `object` declarations. It has two meaningful collaborators. Inject them, then choose their sharing scope at the composition root.

### Shared mutable state

Global caches and session holders can leak state between requests or tests. They need eviction, synchronization, tenant isolation, and cleanup policies. A named global makes access easy; it does not define who may mutate the value or when it is reset.

### Lifetime mismatch

A process-wide object is usually the wrong owner for a request-scoped transaction, screen-scoped resource, or user-specific session. Reusing an object longer than its dependencies remain valid can retain stale credentials, contexts, or resources. Scope according to the dependency graph and lifecycle, not according to how convenient a global property looks.

### Overstated resource savings

“Without a singleton, every module creates its own connection pool” is not a valid general argument. A composition root or DI scope can share one pool without global access, and a pool library may already control its internal resources. First identify repeated construction and the actual cost; do not assume one instance is always faster or safer.

## A decision guide

| Requirement | Starting point | Check before choosing |
|---|---|---|
| Pure calculation or named stateless policy | Top-level function or `object` | Would an ordinary function be simpler? Is there any state to own? |
| One well-known implementation with no replaceable dependency | Kotlin `object` | Is its scope one loaded runtime instance, and is its state immutable or synchronized? |
| A class-level construction function | `companion object` or top-level factory | Does each call create a new value, return a cached value, or enforce identity? State that contract. |
| Reuse inside one application component | DI binding with an explicit component scope | Does the resource lifetime match the component? Can consumers still receive it explicitly? |
| Request-, screen-, or test-specific resource | Constructor/function parameter or shorter DI scope | Who creates, cancels, closes, and replaces it? |
| Shared state across processes or replicas | IPC, database, or distributed coordination mechanism | What consistency, failure, persistence, and ownership guarantees are required? |
| Expensive value computed at first property access | `lazy` with an explicit thread-safety mode | Can initialization repeat? What happens on exception, cancellation, or resource cleanup? |

A singleton can be the right implementation for a genuinely unique, well-scoped object. A global mutable registry used to avoid passing dependencies is a different design. Name the scope and access path before judging either one.

## Common misconceptions

- **“Kotlin `object` is thread-safe.”** Its initialization is documented as thread-safe. Its ordinary mutable properties and multi-step methods are not automatically synchronized.
- **“There can only be one in the entire program.”** The relevant runtime scope matters; separate processes do not share one object identity.
- **“A DI singleton is global.”** It is reused within a configured component/container lifetime. Other components, tests, containers, processes, or replicas may have other instances.
- **“`companion object` means every created class instance shares a cached value.”** It means the companion is associated with the class. A factory method can still create a fresh value every call.
- **“`lazy` makes resource setup safe.”** The mode controls initialization and publication. It does not define disposal, retries beyond the initializer exception behavior, or the safety of side effects.
- **“All singleton patterns are automatically untestable.”** Tests can often call a pure object directly. Hidden mutable state and hard-coded external dependencies are the specific sources of coupling; constructor injection or resettable globals may be appropriate depending on the contract.
- **“Singleton always saves memory or connections.”** The actual object graph, pool implementation, scope, and construction cost determine that. Measure or inspect the resource owner instead of inferring benefits from the name.

## Exercises

1. Add a mutable field to `TextRules`. Which behavior becomes order-dependent? Rewrite the example as a pure top-level function or state why a scoped owner is needed.
2. In the `PUBLICATION` example, make the initializer increment a counter. Run two threads and explain why initializer side effects must tolerate repeated execution.
3. Write two `ReceiptService` tests that pass different `RecordingSink` instances. What test state would have leaked if the sink had been global?
4. A server has four worker processes and three replicas. How many Kotlin `object` instances may exist? Which design should own a cross-replica lock?
5. A lazily initialized database client can fail during setup and must later be closed. Define retry, cleanup, and replacement behavior before choosing `lazy`.

## Review questions

1. What exact scope makes the object unique: class loader, DI component, request, process, or another boundary?
2. Is the global access path needed, or can construction choose an implementation and pass it explicitly?
3. Which mutable operations require atomicity or synchronization? Is the invariant larger than one atomic operation?
4. Which dependencies can a test replace without reflection or global reset hooks?
5. What lifecycle owns initialization, cancellation, closing, replacement, and test isolation?
6. Can a lazy initializer run more than once? What happens if it throws?
7. Does the requirement span processes or replicas? If so, why would an in-memory object be sufficient?

## Key ideas

- A singleton is defined relative to a scope. “One per application” must identify the process, component, container, or runtime boundary.
- Kotlin `object` offers concise named-instance syntax and documented thread-safe, first-access initialization; this does not protect mutable operations.
- `companion object` construction methods do not imply that constructed values are singletons. `lazy` property initialization is another independent contract.
- DI can reuse an instance inside a component while keeping dependencies explicit. Scope, concurrency, and lifecycle still need deliberate design.
- A process-local object cannot coordinate a database cluster or independent processes. Cross-boundary requirements need IPC or a durable/distributed mechanism.
- Prefer the narrowest useful scope and explicit dependencies when state, external resources, tests, or replacement matter.

## Further reading in this vault

- [[design-patterns-overview]] — select patterns by the change and access boundary.
- [[factory-pattern]] — separate construction choice from instance lifetime.
- [[android-dependency-injection]] — application and shorter-lived Android scopes.
- [[kotlin-oop]] — Kotlin objects, companions, and class relationships.
- [[solid-principles]] — dependency direction and responsibility boundaries.

## References

### Official language, runtime, and platform documentation

- Kotlin documentation: [Object declarations and expressions](https://kotlinlang.org/docs/object-declarations.html) describes object-declaration initialization and companion objects.
- Kotlin documentation: [Delegated properties](https://kotlinlang.org/docs/delegated-properties.html#lazy-properties) and [the `lazy` API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/lazy.html) describe the initialization modes and retry behavior.
- Oracle, [Java Language Specification, §12.2.2](https://docs.oracle.com/javase/specs/jls/se25/html/jls-12.html#jls-12.2.2) on class-loader consistency and [§12.4.2](https://docs.oracle.com/javase/specs/jls/se25/html/jls-12.html#jls-12.4.2) on class initialization. These support JVM context, not a claim about every Kotlin target’s generated bytecode.
- Android Developers: [Hilt components and scopes](https://developer.android.com/training/dependency-injection/hilt-android#scoping) describes component-bound reuse; [Hilt testing](https://developer.android.com/training/dependency-injection/hilt-testing) explains replacing bindings and constructing constructor-injected classes directly in unit tests.

### Further reading

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), for the original Singleton pattern description; the book text was not retrieved for this review.
- Bloch, *Effective Java*, 3rd ed. (2018), Item 3, for Java singleton construction techniques; the book text was not retrieved here.
- Fowler, “Inversion of Control Containers and the Dependency Injection Pattern” (2004), for the terminology and composition boundary; the article was not retrieved in this review.

*Technical and editorial review: 2026-11-06.*
