---
title: "Composition and Inheritance: Choosing the Right Relationship"
created: 2026-02-19
modified: 2026-11-01
type: concept
status: published
tags:
  - topic/programming
  - topic/oop
  - topic/kotlin
related:
  - "[[oop-fundamentals]]"
  - "[[solid-principles]]"
  - "[[coupling-cohesion]]"
  - "[[decorator-pattern]]"
  - "[[kotlin-oop]]"
  - "[[kotlin-advanced-features]]"
prerequisites:
  - "[[code-explained-from-zero]]"
  - "[[testing-fundamentals]]"
reading_time: 17
difficulty: 3
---

# Composition and Inheritance: Choosing the Right Relationship

Inheritance and composition solve different design problems. Inheritance creates a subtype relationship and may also reuse implementation. Composition builds behavior from objects that a type holds or receives as collaborators. Delegation forwards part or all of an interface to another object. Here, “composition” is the broad design sense; it does not assert that every collaborator shares the owner’s lifecycle in the stricter UML sense. Kotlin supports all three, but its syntax does not make their contracts interchangeable.

A useful question is not simply whether a diagram looks like “is-a” or “has-a.” Ask what callers are entitled to expect from the type, which behavior may vary, and which implementation details could change independently. Inheritance can be the clearest answer when a subtype preserves its parent’s behavioral contract or a framework requires an extension point. Composition is useful when behavior is a replaceable part. Kotlin’s `by` syntax reduces forwarding code for interfaces, while still leaving the delegated object’s own behavior and state in control.

The [[CompositionExamples.kt|complete Kotlin/JVM example module]] compiles the examples on the local Kotlin compiler and runs 25 assertions. Its [runner](../../cs-fundamentals/examples/check_composition_examples.py) verifies that every published Kotlin block is an exact excerpt from the complete source file. The observed `HashSet` example is scoped to the locally tested Oracle Java 17 runtime; the collection contract does not promise its internal call sequence.

The distinction matters in everyday APIs. A subtype can compile and still reject inputs that its parent accepted, return a weaker result, or leave required state behind after a call.

## Separate the type relationship from implementation reuse

A subtype promises callers that the new type can be used wherever the parent type is expected. That promise concerns behavior: preconditions, results, invariants and observable side effects. Matching method names or inheriting fields does not prove that a subtype keeps the parent’s contract. The behavioral tests in [[solid-principles]] explain this as the Liskov Substitution Principle.

Implementation inheritance is one way to reuse code. A child inherits accessible state and methods; its own constructors must initialize the child and invoke the parent constructor as required by the language. Its behavior can also depend on which parent methods call one another. That coupling is acceptable when the parent was designed and documented for extension. It becomes a maintenance risk when a child silently depends on implementation choices that the parent contract never guaranteed.

Composition means an object stores or receives another object and uses it to perform a task. The relationship may be expressed with a concrete class or an interface. Use an interface when an implementation must vary or a test needs a fake. Separate component ownership can justify the same boundary. Otherwise, direct construction may be simpler because a wrapper without a real seam adds indirection without reducing coupling.

Picture a plugin system. Different providers may wrap libraries with unrelated inheritance trees, while a shared interface gives callers one stable contract. Each adapter preserves its provider’s semantics at the boundary, so consumers do not need to learn those internal types.

Delegation is a forwarding technique. In Kotlin, `class Wrapper(value: Service) : Service by value` asks the compiler to implement the interface by forwarding its members to `value`. A wrapper can override selected members, but those overrides do not change how the delegated object calls its own methods. This distinction matters when a default method calls another method on `this`.

| Technique | What it expresses | Coupling to consider |
|---|---|---|
| Subtyping | A value can honor a parent type’s behavioral contract | Changes to the parent’s contract and extension hooks affect every subtype |
| Composition | One object owns or uses another collaborator | The owner still depends on that collaborator’s API and lifecycle |
| Interface delegation | An object forwards interface members to a delegate | Calls forwarded to the delegate execute in the delegate’s context |

The arrows represent different promises. A subtype participates in its parent’s contract. A composed owner controls how it uses a collaborator. A delegated wrapper exposes an interface while forwarding selected calls to another object.

```mermaid
flowchart LR
  subgraph Inheritance
    Child[Subtype] -->|must preserve| Parent[Parent contract]
  end
  subgraph Composition
    Owner[Owner] -->|has or uses| Collaborator[Collaborator]
  end
  subgraph Delegation
    Wrapper[Interface wrapper] -->|implements| API[Interface contract]
    Wrapper -->|forwards calls to| Delegate[Delegate object]
  end
```

Composition does not automatically make a design loosely coupled. An owner that constructs a large concrete dependency internally may be more difficult to replace than a small, documented subtype. Choose the seam that reflects real variation or an explicit ownership boundary, then test that boundary.

Consider caching: it changes behavior. A wrapper can isolate that policy, so its contract must specify freshness, invalidation and what a call that bypasses the cache promises.

## A concrete fragile-base example

A subclass can extend a collection and count each `add`, then also increment the counter before calling `addAll`. On the tested Oracle Java 17 runtime, the inherited `AbstractCollection.addAll` loops over its elements and calls `add` on the receiver. Virtual dispatch therefore reaches the subclass override as well as the manual increment:

```kotlin
private class InstrumentedHashSet<E> : HashSet<E>() {
    var addCount = 0
        private set

    override fun add(element: E): Boolean {
        addCount++
        return super.add(element)
    }

    override fun addAll(elements: Collection<E>): Boolean {
        addCount += elements.size
        return super.addAll(elements)
    }
}
```

For three new elements, this example reports six calls while the set contains three values. Reviewers should trace the full dispatch path across inherited methods and exercise the public operation, because an override body alone can hide how a superclass routes work. This example does not make every inheritance relationship invalid. The subclass’s counter assumes how a parent implements bulk insertion, even though `Set.addAll` does not promise that a particular implementation will call the child’s `add` method. The Oracle JDK 17 source distributed with the local runtime confirms this call path. This observation supports the behavior of this runtime; it is not a guarantee about every Java or Kotlin collection.

The counter also needs a precise name. `addCount` above records calls, including attempts to insert a value that may already exist. It does not count distinct values added. This matters because an example that looks like a subtype bug can also be an instrumentation contract bug.

The issue is often called the fragile base class problem: a child relies on behavior that the parent never made part of its contract. Not every change to a base implementation causes such a failure, and “inheritance always breaks encapsulation” is too broad. The risk is strongest when parent methods call overridable methods, a subclass changes their meaning, and the relationship was not designed for that extension. Leonid Mikhajlov and Emil Sekerinski’s 1998 paper is a source for further reading on the problem; the citation identifies the paper but does not claim this chapter reproduces its formal argument.

Java’s legacy `Stack` illustrates a different API-design tradeoff. In Java 17 it extends `Vector`, so the stack type also exposes list operations that do not follow a LIFO-only interface. The official documentation recommends the `Deque` interface for stack operations. The class remains part of Java’s API, so this example does not establish why it was originally designed that way or claim that compatibility is the only reason it remains. Likewise, `Properties` extends `Hashtable<Object, Object>` even though its property-list values are strings; its typed property methods should be used when the property contract is intended.

## Kotlin inheritance is opt-in

Kotlin classes and members are final unless declared `open`. A type author must choose which classes can be subclassed and which methods can be overridden:

```kotlin
open class Animal(val name: String) {
    open fun sound(): String = "unknown"
    fun breathe(): String = "breathing"
}

class Dog(name: String) : Animal(name) {
    override fun sound(): String = "bark"
}
```

This default makes extension points visible in source, but it does not prove that an `open` class is safe to extend. A library that invites subclassing still needs to state constructor invariants, which methods can be overridden, what order methods run in, and whether callbacks may re-enter the object. An `open` class is an API commitment. Client subclasses may depend on protected state or callback order, so the author must document those hooks or keep them closed. Joshua Bloch’s *Effective Java* is a useful further reference on designing types for inheritance, but a book title or publisher page is not a substitute for the contract of the specific class.

Kotlin also has interfaces with default method bodies. They can express shared behavior without imposing a class hierarchy, although an interface cannot store instance state. Use an abstract class when multiple implementations need shared state or a fixed algorithm with deliberate extension steps. Keep those steps narrow so an override cannot bypass required validation or cleanup.

```kotlin
abstract class TextProcessor {
    fun process(input: String): String {
        require(input.isNotBlank()) { "Input must not be blank" }
        return transform(parse(input.trim()))
    }

    protected abstract fun parse(input: String): String
    protected abstract fun transform(parsed: String): String
}

class UppercaseProcessor : TextProcessor() {
    override fun parse(input: String): String = input
    override fun transform(parsed: String): String = parsed.uppercase()
}
```

The public `process` method keeps the required sequence together, while subclasses supply the two named steps. This is the Template Method pattern. It fits when that sequence is a stable part of the contract. If the steps need independent implementations, separate collaborators may communicate the boundaries more clearly.

## Use sealed types to model a closed set of cases

A sealed class or interface restricts where direct subclasses may be declared, and the compiler can see the hierarchy when checking an exhaustive `when` expression. Kotlin’s current rules scope direct subclasses to the same package and module. Adding a new case can therefore reveal a missing branch in code that relies on exhaustiveness; an `else` branch still intentionally accepts all cases not named.

A sealed hierarchy is useful for a finite domain choice, especially when alternatives carry different data. It is not automatically “safe inheritance” for implementation reuse, and it need not use a class when an enum is enough.

```kotlin
sealed interface DeliveryResult {
    data class Accepted(val receiptId: String) : DeliveryResult
    data class Rejected(val reason: String) : DeliveryResult
    data object Queued : DeliveryResult
}

fun describe(result: DeliveryResult): String = when (result) {
    is DeliveryResult.Accepted -> "Accepted ${result.receiptId}"
    is DeliveryResult.Rejected -> "Rejected: ${result.reason}"
    DeliveryResult.Queued -> "Queued"
}
```

Here the alternatives carry different information, so named variants help callers handle each outcome. An enum with three names would not hold the receipt identifier or rejection reason. Conversely, when every case has the same shape and behavior, adding a hierarchy can make a small enum harder to use.

## Compose behavior behind an intentional interface

A wrapper can instrument a set without promising that its wrapper type is a kind of `HashSet`. Kotlin’s interface delegation supplies the unchanged `MutableSet` operations, while the wrapper defines exactly what it wants to count:

```kotlin
class InstrumentedSet<E>(private val inner: MutableSet<E>) : MutableSet<E> by inner {
    var successfulAdds = 0
        private set

    override fun add(element: E): Boolean {
        val changed = inner.add(element)
        if (changed) successfulAdds++
        return changed
    }

    override fun addAll(elements: Collection<E>): Boolean {
        var changed = false
        for (element in elements) {
            if (add(element)) changed = true
        }
        return changed
    }
}
```

This version counts successful insertions, so duplicates do not raise the counter. Its `addAll` deliberately calls the wrapper’s `add` and returns whether the set changed. A real collection may have a faster bulk operation, but if you use that method, define how instrumentation and the delegate’s implementation affect the result. Avoid claiming a performance advantage without measuring a named workload.

The constructor accepts a mutable set, so the original owner can still mutate that same set without going through the wrapper. The test demonstrates this aliasing case. Production code can transfer ownership, accept a read-only abstraction where mutation is not needed elsewhere, make a defensive copy when that matches the required semantics, or document shared mutation. A defensive copy also changes identity and may cost memory, so it is a design choice rather than a universal fix.

Kotlin generates forwarding members for the declared interface; it does not use reflection to discover methods. That does not mean the call is guaranteed to have zero runtime cost. At minimum, the wrapper stores and calls a delegate. JIT optimization and inlining depend on the compiler and runtime. The complete code tests behavior, not speed.

## A delegated method runs on its delegate

A default interface method may call another method on the same receiver. With `by` delegation, the forwarded default method executes on the delegate object; overriding the second method on the wrapper does not rewrite calls inside that delegate. In this example, `printAll` runs on the delegate, so its calls to `printHeader` and `printBody` stay there. A direct call to the wrapper’s override follows a different path:

```mermaid
sequenceDiagram
  participant Caller
  participant Wrapper as CustomPrinter
  participant Delegate as CapturingPrinter
  Caller->>Wrapper: printAll()
  Wrapper->>Delegate: forwarded printAll()
  Delegate->>Delegate: printHeader()
  Delegate->>Delegate: printBody()
  Note over Delegate: Internal calls use the delegate implementation
  Caller->>Wrapper: printHeader()
  Wrapper->>Delegate: append custom header to delegate storage
```

```kotlin
interface Printer {
    fun printHeader()
    fun printBody()
    fun printAll() {
        printHeader()
        printBody()
    }
}

class CapturingPrinter : Printer {
    val lines = mutableListOf<String>()
    override fun printHeader() { lines += "=== Header ===" }
    override fun printBody() { lines += "Body" }
}

class CustomPrinter(private val printer: CapturingPrinter) : Printer by printer {
    override fun printHeader() { printer.lines += "*** Custom Header ***" }
}
```

The call `custom.printAll()` is forwarded to `CapturingPrinter.printAll()`, which calls the delegate’s header and body methods. A direct `custom.printHeader()` uses the override. If the wrapper needs a different `printAll`, override that method too and explicitly call the intended wrapper or delegate members. This is not a hidden exception: it follows from forwarding the method call to a separate object.

Class delegation can implement interfaces, not an abstract class. If behavior must be selected or changed at runtime, store a strategy object and call it explicitly; static `by` syntax forwards through the delegate chosen when the wrapper is constructed. Multiple interfaces can be delegated to separate objects, but that remains composition with explicit contracts, not multiple inheritance of class state.

## Property delegation has its own contract

Kotlin also allows a property to delegate its getter and setter. The standard library provides common policies, but callers still need to know when they run and what state they own.

| Delegate | Behavior | Check before choosing it |
|---|---|---|
| `lazy` | Computes on first access and caches the value | The default synchronization mode is thread-safe on the JVM; choose another mode only when its concurrency assumptions fit |
| `Delegates.observable` | Runs a handler after every assignment and receives the old and new values | The callback observes a completed assignment and does not veto it |
| `Delegates.vetoable` | Runs a handler before assignment and accepts or rejects the candidate | A rejected value leaves the previous value in place |
| `Map` | Reads a property value by its name in a supplied map | Missing keys or incompatible value types fail at access time |

```kotlin
class Settings {
    var changes = mutableListOf<String>()
    var theme: String by Delegates.observable("light") { _, old, new ->
        changes += "$old->$new"
    }
    var fontSize: Int by Delegates.vetoable(14) { _, _, new -> new in 8..72 }
    val configLoads = mutableListOf<String>()
    val config: String by lazy {
        configLoads += "loaded"
        "ready"
    }
}
```

This example makes each policy visible in the call site. `observable` receives the before/after values after each assignment; add an equality check in the handler if only unequal values should be recorded. `vetoable` accepts only the range used by this example, and `lazy` defers the configuration value until first access. It does not establish that every setting should use a property delegate; a property with an obvious explicit setter may be easier to debug.

A map-backed property is concise when the input schema and types are validated elsewhere. Otherwise, a missing key or incompatible value can fail later than the code that built the map. Keep validation close to the boundary where untyped data becomes a domain object.

```kotlin
class MapUser(private val values: Map<String, Any?>) {
    val name: String by values
}

private class TrimmedString {
    private var value = ""

    operator fun getValue(thisRef: Any?, property: KProperty<*>): String = value

    operator fun setValue(thisRef: Any?, property: KProperty<*>, newValue: String) {
        value = newValue.trim()
    }
}

class RegistrationForm {
    var username: String by TrimmedString()
}
```

The custom delegate belongs only where automatic trimming is a real property contract. Otherwise, an explicit setter can be easier to discover. Since the delegate owns state, each delegated property needs the right lifetime; sharing a stateful delegate instance between unrelated owners can couple them unexpectedly.

## Choose by contract and expected variation

Use inheritance when the new type is genuinely substitutable for the parent and the parent was designed to expose the required extension points. Sealed hierarchies suit finite alternatives, and abstract classes suit stable shared algorithms or state. A framework may require a base class because lifecycle callbacks or construction rules are part of its contract. In that case, follow the framework’s documented hooks instead of creating a second informal base hierarchy around it.

Use composition when a collaborator represents a part, policy or service whose implementation may vary independently. It is often a clearer fit for logging, caching, formatting, persistence and retry policies than inheriting a “base” class that happens to contain helper methods. Pass a dependency at the boundary where it can be replaced or tested; do not turn every private helper into an interface.

Use Kotlin’s `by` delegation when an object should expose an interface that another object already implements and most behavior should pass through unchanged. Use explicit forwarding when the wrapper needs to alter method semantics or preserve an invariant across calls. In both cases, ask which object receives self-calls, who owns the mutable delegate, and whether the forwarding layer is useful to a caller.

| Situation | A reasonable starting point | Why it may fit |
|---|---|---|
| A finite set of domain outcomes with different data | Sealed interface or class | Exhaustive handling exposes missing cases |
| A fixed algorithm with a few documented customization steps | Abstract class | Shared sequence and state belong to one base contract |
| Behavior varies by configuration, tenant or test | Interface or function collaborator | Implementations can be selected independently |
| A wrapper adds logging or metrics to an existing interface | Composition, optionally `by` | Added behavior stays at a boundary instead of changing the wrapped type |
| A platform framework requires subclassing | Required framework base type | Lifecycle and construction rules are defined by that framework |
| A class inherits implementation from a third-party type | Reconsider the dependency | Uncontrolled extension hooks make assumptions harder to verify |

These are starting points, not a rule engine. A design with a single stable implementation may be simpler with direct construction. A public extension point deserves more documentation and compatibility care than an internal implementation. Measure the change against the actual call sites and tests rather than counting the number of classes or interfaces.

## Patterns describe intent, not a migration quota

The GoF book *Design Patterns: Elements of Reusable Object-Oriented Software* is useful further reading for recurring object collaborations. Its publisher page verifies bibliographic details, not every interpretation of a pattern. Many patterns can be expressed with different language features:

| Intent | A Kotlin-friendly shape | When it helps |
|---|---|---|
| Strategy | An interface or function stored by a consumer | A choice changes independently of the consumer |
| Decorator | A wrapper that implements the same interface | Added behavior belongs around a collaborator |
| Adapter | A type translating one interface into another | The caller and existing service use different contracts |
| Template Method | A documented abstract base with a fixed sequence | The algorithm is stable and only named steps vary |
| Observer | A callback, flow or event interface | Consumers need updates without owning the source |

A pattern name does not require a particular inheritance tree. A small function may express a strategy more clearly than a new class, while a framework extension point may legitimately be an abstract class. Choose the shape that preserves the intended behavior and is easiest for callers to understand.

## Review likely failure points

- **The delegate cannot see wrapper overrides.** Forwarded methods execute on the delegate. Override the method that owns the whole behavior when its internal calls must use wrapper behavior.
- **Shared mutable state bypasses instrumentation.** If callers retain another reference to the delegate, they can mutate it without passing through the wrapper. Document, control or deliberately isolate that alias.
- **A sealed hierarchy is used where a simple enum would do.** A sum of differently shaped results needs distinct data; identical values with no extra state may not.
- **Delegation hides runtime failures.** Map-backed properties rely on keys and types that should be validated near the map’s source.
- **A base class grows into a hidden service container.** Subclasses acquire helpers and state they do not need, which makes future changes harder to localize.
- **A wrapper duplicates an entire interface by hand.** If every method simply forwards and the contract matches, `by` may reduce boilerplate; if methods need transformation, explicit code keeps the behavior visible.

A refactor from inheritance to composition is worthwhile when it repairs a specific contract or makes a real behavior boundary replaceable. The operation alone is not an improvement. Keep a characterization test for observable behavior, make one structural change, run the relevant tests, and compare the new dependency path with the old one.

## Check your understanding

1. What behavior must a subtype preserve before callers can safely use it in place of its parent?
2. Which assumption causes the instrumented set to count six calls for three inserted values on the tested Java 17 runtime?
3. Why does the `Set.addAll` contract not promise that the base implementation will call an overridden `add` method?
4. What does Kotlin generate for `Interface by delegate`, and which calls still run on the delegate?
5. Why is `custom.printAll()` different from a direct call to `custom.printHeader()`?
6. When does an interface boundary enable useful substitution, and when is it an extra layer without a real use?
7. What does a rejected `vetoable` assignment do to the stored value?
8. What should be checked before trusting a map-backed delegated property?
9. Name one case where an abstract base class is clearer than composition.
10. Pick a base class in your code. Which parts of its behavior are guaranteed to subclasses, and which are only implementation details?

## Connected chapters and references

| Goal | Resource | Connection |
|---|---|---|
| Learn the behavioral subtype contract | [[solid-principles]] | Substitution is a promise about behavior, not just an inheritance arrow |
| Understand coupling and cohesive boundaries | [[coupling-cohesion]] | Composition still has dependency costs that should be visible |
| See a wrapper pattern in use | [[decorator-pattern]] | A decorator adds behavior while preserving a caller-facing interface |
| Review object-model basics | [[oop-fundamentals]] | Classes, interfaces, state and polymorphism |
| Review Kotlin type and feature choices | [[kotlin-oop]], [[kotlin-advanced-features]] | Language rules that support these designs |
| Study the design-pattern catalog | [Design Patterns](https://www.informit.com/store/design-patterns-elements-of-reusable-object-oriented-9780201633610) | Publisher record for the GoF book; the full text was not reviewed here |
| Study inheritance and API contracts in Java | [Effective Java](https://www.pearson.com/en-us/subject-catalog/p/effective-java/P200000000138/9780134685991) | Publisher record for Joshua Bloch’s book; use its examples with the specific JDK contract in view |
| Explore Kotlin design guidance | [Effective Kotlin](https://kt.academy/book/effectivekotlin) | Author/publisher reference for Kotlin practices; its rules are guidance to evaluate in context |
| Read the fragile-base problem paper | [Mikhajlov and Sekerinski, “A Study of the Fragile Base Class Problem”](https://doi.org/10.1007/BFb0054099) | Bibliographic record and publisher page; this chapter does not reproduce the paper’s formal model |

For language details, consult Kotlin’s official guides to [inheritance](https://kotlinlang.org/docs/inheritance.html), [class delegation](https://kotlinlang.org/docs/delegation.html), [delegated properties](https://kotlinlang.org/docs/delegated-properties.html), [sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html), [interfaces](https://kotlinlang.org/docs/interfaces.html), and [collections](https://kotlinlang.org/docs/collections-overview.html). For the Java examples, compare the [Java 17 `Stack`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Stack.html), [`Vector`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Vector.html), [`Properties`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Properties.html), [`HashSet`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/HashSet.html), and [`AbstractCollection`](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/AbstractCollection.html) contracts. The local test’s observation about `AbstractCollection.addAll` comes from the tagged [OpenJDK 17.0.12 source](https://github.com/openjdk/jdk17u/blob/jdk-17.0.12-ga/src/java.base/share/classes/java/util/AbstractCollection.java); implementation details should not be generalized into a collection-interface guarantee.

---

*English translation and substantive review completed 2026-11-01. The runnable module verifies selected Kotlin/JVM and Oracle Java 17 behavior; it is not a performance benchmark or a claim about every collection implementation.*
