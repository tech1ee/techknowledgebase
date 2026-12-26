---
title: "Decorator: Add Behavior Around an Existing Contract"
aliases:
  - "Decorator: добавление поведения через делегирование"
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
  - "[[adapter-pattern]]"
  - "[[builder-pattern]]"
  - "[[composition-vs-inheritance]]"
  - "[[solid-principles]]"
  - "[[kotlin-oop]]"
---

# Decorator: Add Behavior Around an Existing Contract

Suppose a text source already answers `read()`. A caller now needs to count reads, add a prefix, or cache a result, but the source itself should remain unchanged. A **Decorator** wraps that source, presents the same contract, and adds behavior before or after forwarding a call. Because each wrapper is itself a valid source, the caller can compose several of them.

The point is not to eliminate every forwarding method or to guarantee fewer classes. It is to keep an optional behavior at a boundary where it can be composed, tested, or omitted. A wrapper is useful only when the behavior and its new contract are clear. Logging can leak secrets; caching changes freshness; retries can repeat side effects. A decorator is not automatically transparent just because it implements the same interface.

## Prerequisites and the basic contract

This chapter builds on [[oop-fundamentals]], [[composition-vs-inheritance]], and [[solid-principles]]. It helps to know the difference between an interface contract and one implementation of that contract. [[adapter-pattern]] is a useful contrast: an Adapter translates one interface into another, while a classic Decorator keeps the component's interface and adds behavior around it.

Let `Component` be the contract the caller already uses. A `ConcreteComponent` supplies the original behavior. A `Decorator` also implements `Component`, but stores another `Component` and decides how to forward calls. A `ConcreteDecorator` adds one defined concern. Some designs name an abstract Decorator base; others implement each wrapper directly. Neither class count nor an abstract base class defines the pattern.

```mermaid
classDiagram
    class Component {
      <<interface>>
      +operation()
    }
    class ConcreteComponent {
      +operation()
    }
    class Decorator {
      -component: Component
      +operation()
    }
    class ConcreteDecoratorA {
      +operation()
    }
    class ConcreteDecoratorB {
      +operation()
    }
    Component <|.. ConcreteComponent
    Component <|.. Decorator
    Decorator o--> Component : wraps
    Decorator <|-- ConcreteDecoratorA
    Decorator <|-- ConcreteDecoratorB
```

The essential condition is substitutability at the boundary: existing clients accept either the original object or a wrapper through the same component contract. Each decorator may preserve, strengthen, or deliberately narrow observable behavior, but those decisions must still respect the contract promised to callers. For example, a timing wrapper that changes a thrown exception into a successful default value is not merely measuring time; it has changed error semantics.

## A small example: format the result in layers

Start with a contract and one concrete implementation. The first decorator surrounds the result with brackets; the second appends a suffix:

```kotlin
interface TextSource {
    fun read(): String
}

class FixedTextSource(private val text: String) : TextSource {
    override fun read(): String = text
}

class BracketDecorator(private val delegate: TextSource) : TextSource {
    override fun read(): String = "[${delegate.read()}]"
}

class SuffixDecorator(
    private val delegate: TextSource,
    private val suffix: String
) : TextSource {
    override fun read(): String = delegate.read() + suffix
}
```

The wrappers compose because both return `TextSource`:

```kotlin
val base = FixedTextSource("report")
val suffixFirst: TextSource = BracketDecorator(SuffixDecorator(base, ".gz"))
val bracketsFirst: TextSource = SuffixDecorator(BracketDecorator(base), ".gz")

check(suffixFirst.read() == "[report.gz]")
check(bracketsFirst.read() == "[report].gz")
```

The order is part of the behavior, not an implementation detail. In a call to `suffixFirst.read()`, the outer bracket wrapper calls the suffix wrapper, which calls the source; results then return outward. A useful mental model is a nested function composition, but not every decorator is mathematically a pure function: wrappers can hold state, perform I/O, throw exceptions, or change over time.

```mermaid
sequenceDiagram
    participant Caller
    participant Brackets
    participant Suffix
    participant Source
    Caller->>Brackets: read()
    Brackets->>Suffix: read()
    Suffix->>Source: read()
    Source-->>Suffix: report
    Suffix-->>Brackets: report.gz
    Brackets-->>Caller: [report.gz]
```

The same layering model applies to behavior around a database repository, file stream, HTTP client, or application service. Choose a component interface that represents what the caller needs; do not expose wrapper-specific types to every caller if the goal is interchangeable composition.

## Kotlin interface delegation with `by`

Kotlin can generate the forwarding members for an interface implementation:

```kotlin
class CountingTextSource(private val delegate: TextSource) : TextSource by delegate {
    var calls: Int = 0
        private set

    override fun read(): String {
        calls++
        return delegate.read()
    }
}
```

`by delegate` means the compiler supplies implementations for the interface members that this class does not override. The explicit `read()` adds the counting behavior. This is Kotlin class delegation; it is not reflection, a runtime proxy, or a guarantee about performance. The Kotlin reference describes the generated forwarding and the rules for overrides. Interface delegation does not make every Kotlin type delegatable: the delegated supertype must be an interface, and the wrapper can interact with the delegate only through the visible contract.

### An important dispatch boundary

An override on the wrapper handles calls made to that wrapper member. But a delegated method that executes on the delegate still uses the delegate as its own `this`. Its internal self-calls do not travel back through the wrapper.

```kotlin
interface Renderer {
    fun heading(): String
    fun body(): String
    fun render(): String
}

class BasicRenderer : Renderer {
    override fun heading(): String = "Default heading"
    override fun body(): String = "<p>Body</p>"
    override fun render(): String = "<h1>${heading()}</h1>${body()}"
}

class BrandedRenderer(private val delegate: Renderer) : Renderer by delegate {
    override fun heading(): String = "Branded heading"
}
```

```kotlin
val renderer = BrandedRenderer(BasicRenderer())
check(renderer.heading() == "Branded heading")
check(renderer.render() == "<h1>Default heading</h1><p>Body</p>")
```

The second result surprises readers who expect `render()` to call `BrandedRenderer.heading()`. The compiler-generated forwarding member is conceptually `render() = delegate.render()`. `BasicRenderer.render()` then invokes `heading()` on its own receiver. Kotlin's delegation documentation explicitly describes this limit: members overridden on the delegating class are not called from methods of the delegate object.

If a wrapper must control how its operations call one another, write the forwarding members explicitly and define that dispatch in the wrapper:

```kotlin
class ExplicitBrandedRenderer(private val delegate: Renderer) : Renderer {
    override fun heading(): String = "Branded heading"
    override fun body(): String = delegate.body()
    override fun render(): String = "<h1>${heading()}</h1>${body()}"
}
```

That explicit wrapper has more forwarding code to maintain, but its local behavior is visible. Another option is to redesign the component around smaller operations so the wrapper can compose the behavior it needs. Do not use `by` when the required semantics depend on the delegate calling back into the wrapper.

Multiple `by` clauses are possible, but if two delegates can implement the same member, the class must resolve that member explicitly. This is a useful compile-time signal: the language cannot infer which behavior should win. It also does not expose a delegate's private fields; wrappers should depend on the component contract, not reach into implementation details.

## Stateful decorators change more than call shape

Some wrappers add state. A memoizing source can avoid a repeated read:

```kotlin
class MemoizingTextSource(private val delegate: TextSource) : TextSource {
    private var cached: String? = null

    override fun read(): String = cached ?: delegate.read().also { cached = it }
}
```

This tiny example is deliberately limited: it caches one non-null `String`, has no invalidation, and assumes calls are sequential. For a database or network repository, cache keys, empty and missing results, authorization scope, expiration, refresh, concurrent misses, source errors, and invalidation after writes all need explicit policy. Caching is an example of a wrapper that changes semantics: the caller may receive an older value, and the delegate may not be called on every request.

Metrics have a similarly important placement choice. A counter outside a cache counts all caller requests, including hits. A counter inside a cache sees only cache misses that reach the underlying component. A timer outside the cache measures cache lookup plus any source work; a timer inside measures only the delegated work. These can both be useful, but they answer different questions. Name the metric for the boundary it measures.

```mermaid
flowchart LR
    Caller[Caller] --> Total[Request counter outside cache]
    Total --> Cache{Cache lookup}
    Cache -->|hit| Result[Return cached value]
    Cache -->|miss| Miss[Miss timer inside cache]
    Miss --> Source[Underlying source]
    Source --> Store[Store result]
    Store --> Result
```

A cache hit passes through the outer request counter but skips the inner timer and source. A miss crosses all three boundaries. This figure names measurement placement; it does not prescribe which metrics an application should collect.

The following event-recording wrapper makes call order and failure propagation observable without logging user data:

```kotlin
class TraceTextSource(
    private val delegate: TextSource,
    private val events: MutableList<String>
) : TextSource {
    override fun read(): String {
        events += "before"
        return try {
            delegate.read().also { events += "after" }
        } catch (failure: IllegalStateException) {
            events += "failed"
            throw failure
        }
    }
}
```

A real logging wrapper should avoid dumping whole request or domain objects. Prefer a deliberately selected, redacted set of fields, and preserve the original exception unless the contract explicitly says otherwise. A retry wrapper needs even more care: retrying a read may be safe under one API contract, while retrying a payment or a non-idempotent write can duplicate effects.

A decorator may own resources, such as a stream, connection, or background task. Decide who closes it, whether `close()` is forwarded once, and what happens when one layer fails during cleanup. The Java I/O wrappers are instructive because `FilterInputStream` is an `InputStream` that contains another input stream, while `BufferedInputStream` adds buffering and mark/reset behavior. Their specific contracts—not the pattern name—define how reads and closing behave.

## A familiar library example: layered byte streams

A compressed file can be read through a chain of standard stream wrappers:

```kotlin
fun bufferedGzipInput(path: Path) =
    Files.newInputStream(path).let(::GZIPInputStream).buffered()
```

The file stream supplies compressed bytes; `GZIPInputStream` transforms them into decompressed bytes; the outer buffer adds read buffering to the resulting stream. These types share the `InputStream` contract, so a consumer can read the final wrapper without depending on the inner implementation. Use a `use`/`useLines` resource scope in a complete program so the outer close reaches the wrapped resources. The exact stream order affects what is buffered and transformed; it should follow the workload and API requirements, not a memorized nesting rule.

This is a concrete example of wrapper composition in the JDK. It is not proof that every wrapper-like API is the GoF pattern. For instance, a Java dynamic proxy dispatches interface calls to an `InvocationHandler`; Spring AOP may use proxies for advice, with documented self-invocation and proxy-type limitations. Those tools overlap in mechanics but have broader intents and their own contracts.

## Extensions and neighboring patterns

Kotlin extension functions are convenient when a caller needs an additional helper operation:

```kotlin
fun TextSource.hasText(): Boolean = read().isNotEmpty()
```

This does not wrap a source or override its existing `read()` method. Extensions are resolved from the declared receiver type rather than dispatched virtually as new members. Use one for a statically available convenience operation; use a decorator when an object must be passed through the original interface and existing calls should gain behavior.

| Approach | Main intent | Boundary to check |
|---|---|---|
| Decorator | Add composable behavior while retaining a component contract. | Does each wrapper preserve the promised semantics and failure behavior? |
| Adapter | Make an existing provider usable through a different target contract. | Is information or behavior lost while translating? |
| Proxy | Control access, identity, creation, or invocation of another object. | What does the proxy intercept, and where can calls bypass it? |
| Composite | Let a client treat a tree of parts and groups through one contract. | Which operations are meaningful for leaves and collections? |
| Strategy | Select one behavior implementation behind a stable contract. | Who chooses the behavior and when? |
| Chain or middleware | Pass control through ordered handlers that may stop, transform, or continue processing. | Is the next step explicit, and what is the request/response lifecycle? |
| Aspect-oriented advice | Apply cross-cutting behavior at join points through proxying or weaving. | Which join points are actually intercepted by the chosen mechanism? |

These categories are about intent, not mutually exclusive implementation mechanisms. Middleware and interceptors often behave like ordered wrappers; a proxy can itself add decorator-like behavior. Name the pattern only when its intent helps explain the design. See [[design-patterns-overview]] for the wider catalog.

```mermaid
flowchart TD
    Need{What must change?}
    Need -->|Keep interface; add behavior around calls| Decorator[Decorator]
    Need -->|Translate to a different interface| Adapter[Adapter]
    Need -->|Control access or invocation| Proxy[Proxy]
    Need -->|Build a tree of parts and groups| Composite[Composite]
    Need -->|Choose one interchangeable behavior| Strategy[Strategy]
    Need -->|Ordered handlers continue or stop a flow| Chain[Chain or middleware]
```

## Trade-offs and failure modes

A wrapper keeps one concern near a boundary, but it also adds an object, a frame in the call path, and another place to inspect state. Deep chains can make error handling, tracing, and debugging harder. There is no universal “three layers” limit: name and test the few layers the application needs, and simplify when a wrapper adds no independent policy.

Do not infer that a decorator automatically satisfies the Open/Closed Principle. It can support extension without editing the wrapped implementation when the component contract is stable and the application can change its composition. If every behavior requires changing the same interface, if callers need the concrete implementation's special methods, or if wrapper order is hidden in a maze of factories, the boundary may not be serving its purpose.

Be explicit about concurrency. A stateless decorator may be safe when its delegate is safe, but that does not prove it. A mutable cache or counter needs its own synchronization and lifecycle policy; thread safety also depends on the wrapped component. Likewise, `by` removes repetitive forwarding but does not make the wrapper immutable, thread-safe, or behaviorally transparent.

Common mistakes include:

- **Calling any wrapper a Decorator.** Check whether it retains the component contract and adds behavior. A wrapper that translates another API is more naturally an Adapter.
- **Assuming order does not matter.** Cache, retry, metrics, compression, and logging can produce different results when nested differently.
- **Treating `by` as delegation through the wrapper.** Calls made inside the delegate use the delegate's receiver, as the renderer example demonstrates.
- **Caching without a freshness and authorization model.** A correct key may need tenant or user identity; otherwise one caller can receive another caller's result.
- **Logging values wholesale.** Secrets and personal data should not be exposed merely because a wrapper can observe them.
- **Adding wrappers with overlapping responsibilities.** Give each layer a named policy and test the composition at the boundary.
- **Claiming a speedup from generated forwarding.** Compiler output is not a benchmark; measure the workload and runtime that matter.

## Exercises

1. Wrap a `TextSource` with an elapsed-time recorder. Define whether it records successful calls, failures, or both; preserve the original result and exception.
2. Place a request counter outside and inside a memoizing wrapper. Construct a two-call example that shows why the counters differ.
3. Add a `CloseableTextSource`. Specify whether the outer wrapper or the caller owns closing, then test the behavior when the inner close fails.
4. Modify `BasicRenderer.render()` so it calls a different method on its own receiver. Predict which calls a Kotlin `by` wrapper can intercept, and verify the answer with a test.
5. A component exposes `getAccount(id)` and `transfer(from, to, amount)`. Which operations, if any, are safe to retry? State the idempotency or idempotency-key contract you would need.
6. A wrapper changes `null` into an empty result and logs the full request object. Which promised behavior changed, and what data-minimization policy would you use instead?
7. Compare an `InputStream` wrapper, a Java dynamic proxy, and Spring advice. What contract does each present to its caller, and which invocation paths can bypass the extra behavior?

## Key ideas

- A classic Decorator implements the same component contract as the object it wraps and adds behavior around calls.
- Composition lets a caller select and order wrappers; it does not erase the resulting configuration and testing complexity.
- Kotlin `by` generates forwarding for interface members. An override on the wrapper handles calls to that member, but a delegate's internal calls remain on the delegate.
- Stateful wrappers can change freshness, failure, retry, resource, security, and concurrency behavior. State those semantics as part of the contract.
- Extensions add statically resolved helpers; Adapters translate interfaces; Proxies control access; Composites represent part-whole trees; middleware and AOP have their own interception rules.
- No class-count or depth threshold, performance result, or design-quality score follows from the pattern name. Test the behavior at the boundary.

## Where to go next

| If you want to… | Continue with… | Connection |
|---|---|---|
| Compare structural-pattern intent | [[design-patterns-overview]] | Places decorators beside adapters, proxies, composites, and facades. |
| Translate a legacy interface | [[adapter-pattern]] | Contrasts a different target interface with same-contract wrapping. |
| Choose inheritance or composition | [[composition-vs-inheritance]] | Explains the ownership and change boundaries behind wrappers. |
| Review contracts and extension points | [[solid-principles]] | Connects wrappers to substitutability and change seams. |
| Build a configured object in steps | [[builder-pattern]] | A creational pattern that composes construction choices rather than wrapping runtime behavior. |
| Ground delegation syntax in Kotlin | [[kotlin-oop]] | Connects interface dispatch and class delegation to the language model. |

## References and further reading

### Primary language and platform documentation

- Kotlin: [delegation](https://kotlinlang.org/docs/delegation.html) and [interfaces](https://kotlinlang.org/docs/interfaces.html).
- Java SE 26: [`FilterInputStream`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/io/FilterInputStream.html), [`BufferedInputStream`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/io/BufferedInputStream.html), [`Proxy`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/lang/reflect/Proxy.html), and [`InvocationHandler`](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/lang/reflect/InvocationHandler.html).
- Spring Framework's current [proxying mechanisms](https://docs.spring.io/spring-framework/reference/core/aop/proxying.html) and [@AspectJ support](https://docs.spring.io/spring-framework/reference/core/aop/ataspectj.html). These describe Spring AOP, not the complete GoF Decorator pattern.

### Books and historical context

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), Decorator chapter. Historical bibliographic reference; full text not retrieved for this review.
- For Java API design more broadly, Bloch, *Effective Java*, 3rd edition (2018). Further reading; full text not retrieved for this review.

*Technical review: 2026-11-06.*
