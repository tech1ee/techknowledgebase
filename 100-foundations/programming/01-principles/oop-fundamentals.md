---
title: "Object-Oriented Programming: Objects, Contracts, and Boundaries"
aliases:
  - "Основы ООП: четыре столпа объектно-ориентированного программирования"
created: 2026-02-19
modified: 2026-11-01
type: concept
tags:
  - topic/programming
  - topic/oop
  - topic/kotlin
related:
  - "[[solid-principles]]"
  - "[[composition-vs-inheritance]]"
  - "[[coupling-cohesion]]"
  - "[[kotlin-oop]]"
  - "[[design-patterns-overview]]"
  - "[[type-systems-fundamentals]]"
  - "[[functional-programming]]"
---

# Object-Oriented Programming: Objects, Contracts, and Boundaries

Object-oriented programming (OOP) is a way to organize a program around values that expose behavior through defined interfaces. It is not a single recipe for modeling the world, and it does not require every value to be a class. The useful question is narrower: **which decisions and state belong together, and what should other parts of the program be allowed to rely on?**

Kotlin makes several choices visible in the syntax: classes are closed to inheritance unless marked `open`; interfaces can describe behavior without owning mutable fields; `sealed` hierarchies let the compiler check a known set of cases; and `by` can delegate an interface to another object. These features help express design choices. They do not make a design sound automatically. A `final` class can still have a poor API, and an interface can still expose too much.

This chapter introduces four teaching lenses—**encapsulation, inheritance, polymorphism, and abstraction**—then connects them to Kotlin's type system and to practical design decisions. The phrase “four pillars” is a popular teaching framework, not a universally agreed formal definition of OOP. Different languages and traditions emphasize different ideas.

## Prerequisites

| Topic | Why it helps | Review |
|---|---|---|
| Kotlin values, functions, nullability, and classes | The examples use `val`, `private`, interfaces, and sealed types. | [[kotlin-basics]] |
| Types and subtyping | Helps explain what a function may accept and what an implementation promises. | [[type-systems-fundamentals]] |

## A working mental model

An object can combine **state** (facts it currently holds) with **operations** that read or change that state. A caller interacts through an API. In a class-based language, that API may be a set of public properties and methods; other OOP traditions describe interactions as messages. These descriptions overlap, but they are not interchangeable: an ordinary Kotlin method call is not necessarily an asynchronous message sent to an independent actor.

The deeper connection is to **abstraction** and **information hiding**. A module or object should make its promises clear while keeping changeable implementation decisions behind a boundary. David Parnas's classic work on modular decomposition is useful background, but an object is only one possible boundary. A function, module, process, database transaction, or service API can also hide a design decision.

### The four lenses

| Lens | Question to ask | Kotlin mechanisms that may help |
|---|---|---|
| **Encapsulation** | Which state must remain valid, and who may change it? | Visibility, private setters, constructors, immutable values |
| **Inheritance** | Is the subtype contractually substitutable for its base type? | `open`, `abstract`, `sealed`, interfaces |
| **Polymorphism** | Can one caller use several implementations through a stable contract? | Interfaces, subtyping, generics, overloads |
| **Abstraction** | What details can a caller safely ignore? | Interfaces, functions, modules, sealed domain types |

These lenses overlap. An interface is an abstraction; a class can encapsulate state; subtyping enables one kind of polymorphism. Treat the table as a set of design questions, not four independent language features.

```mermaid
flowchart LR
    A[Domain rule and invariant] --> B[Encapsulated state]
    B --> C[Small public contract]
    C --> D[Several implementations]
    D --> E[Callers depend on behavior]
    E -->|Change implementation behind contract| D
    E -->|Change promised behavior| C
```

The boundary matters because implementation changes and contract changes have different costs. Replacing an in-memory cache with a remote cache can be local if callers depend on a suitable cache contract. Changing what “cache miss” means may affect every caller, even if the implementation is hidden.

## 1. Encapsulation: protect decisions and invariants

Encapsulation groups related data and operations and controls access to them. Its purpose is not to make every field private. It is to prevent callers from depending on details they do not need and, where the type owns an invariant, to route changes through operations that preserve that invariant.

Consider a balance stored in minor currency units. If callers can set it directly, they can bypass the rules for deposits and withdrawals. A small API makes the allowed operations explicit:

```kotlin
class Account(initialMinorUnits: Long = 0) {
    var balanceMinorUnits: Long = initialMinorUnits
        private set

    init {
        require(initialMinorUnits >= 0) { "An opening balance cannot be negative" }
    }

    fun deposit(amountMinorUnits: Long) {
        require(amountMinorUnits > 0) { "Deposit must be positive" }
        // Kotlin/JVM: fail instead of silently wrapping when a Long overflows.
        balanceMinorUnits = Math.addExact(balanceMinorUnits, amountMinorUnits)
    }

    fun withdraw(amountMinorUnits: Long): Boolean {
        require(amountMinorUnits > 0) { "Withdrawal must be positive" }
        if (amountMinorUnits > balanceMinorUnits) return false
        balanceMinorUnits -= amountMinorUnits
        return true
    }
}
```

The property is readable by callers but writable only through the class. `Math.addExact` is a JVM library call that makes overflow an explicit failure rather than silently wrapping a `Long`; common Kotlin multiplatform code needs a platform-neutral checked-add implementation. This is still a teaching example: real financial systems need currency identity, rounding rules, authorization, persistence, concurrency control, audit trails, and jurisdiction-specific policy. Encapsulation helps enforce local rules; it does not supply the rest of a payment system.

Kotlin's visibility modifiers provide different boundaries:

| Modifier | Approximate scope in Kotlin |
|---|---|
| `public` | Visible wherever the declaration is accessible; this is the default. |
| `private` | Inside the declaring class or file, depending on the declaration. |
| `protected` | In the declaring class and its subclasses; not merely because code shares a package. |
| `internal` | Within the same Kotlin module. This is not the same as Java package-private access. |

“Internal” is a source-level module boundary, not a security mechanism. JVM bytecode and Java interoperability may expose implementation details differently from Kotlin source access. Do not put secrets behind visibility modifiers; use a real security boundary.

### Read-only is not the same as deeply immutable

A `val` prevents reassignment of the reference. It does not make the referenced object immutable. Likewise, Kotlin's `List<T>` interface does not expose mutating operations through that reference, but another reference may still mutate the underlying collection. If an object must protect its own collection, keep the mutable instance private and decide whether to return a snapshot, a read-only view, or a purpose-built query API.

```kotlin
class TaskBoard {
    private val mutableTasks = mutableListOf<String>()

    val tasks: List<String>
        get() = mutableTasks.toList() // A snapshot; changes do not affect the board.

    fun add(task: String) {
        require(task.isNotBlank())
        mutableTasks.add(task)
    }
}
```

The snapshot costs time and memory proportional to the number of tasks. For a large collection, a read-only view or operations such as `findTask(id)` may be more appropriate. Choose the boundary based on the ownership and performance contract, not a blanket rule to copy every collection.

Kotlin `data class` is useful for values whose primary purpose is to carry data. The compiler generates component functions, equality, hashing, string representation, and `copy()` from primary-constructor properties. `copy()` is **shallow**: nested mutable objects remain shared. `val` properties are usually a good default for value objects, but they do not guarantee deep immutability.

```kotlin
data class User(val id: Long, val displayName: String)

fun dataClassCopyExample() {
    val original = User(7, "Mina")
    val renamed = original.copy(displayName = "Mina A.")
    check(original.displayName == "Mina")
    check(renamed.displayName == "Mina A.")
}
```

### When accessors do not buy encapsulation

A public getter and setter for every field may merely repackage the same mutable state. If a setter permits an invalid transition, the object has not protected its invariant. On the other hand, accessors are not inherently bad: a derived property, validated setter, or compatibility-preserving API can be useful. Ask what rule the boundary enforces.

## 2. Inheritance: reuse a contract, not just code

Inheritance creates a subtype relationship: a value of the subtype can be used where the base type is expected, subject to the base type's contract. It may also reuse implementation, but code reuse alone is weak justification. A subclass inherits the assumptions and obligations of its parent, sometimes including ones the child cannot honor.

Kotlin classes and member functions are `final` by default. Marking a declaration `open` permits further inheritance or overriding. An `abstract` class cannot be instantiated and may require subclasses to implement abstract members. A `sealed` class or interface constrains its direct subtypes, which is useful when the set of cases is intentionally closed. Kotlin requires direct subclasses to stay in the same package; multiplatform projects add source-set rules. These are different tools: `open` permits extension, `abstract` requires completion, and `sealed` describes a restricted hierarchy.

```kotlin
open class BaseRepository {
    open fun save(record: String): String = "saved: $record"

    fun validate(record: String) {
        require(record.isNotBlank())
    }
}

class UserRepository : BaseRepository() {
    override fun save(record: String): String = "user ${super.save(record)}"
}

abstract class Shape {
    abstract fun area(): Double
}

class Rectangle(private val width: Double, private val height: Double) : Shape() {
    init {
        require(width >= 0 && height >= 0)
    }

    override fun area(): Double = width * height
}
```

An override should preserve the promises that callers rely on. This is the practical side of the Liskov Substitution Principle: if a function accepts a `Shape`, replacing one valid subtype with another should not break the function's stated expectations. Merely having the right method signatures is not enough. Liskov and Wing's paper develops a behavioral account of subtyping; this chapter uses the principle as a design test, not as a formal proof. For more detail, continue to [[solid-principles]].

### A counterexample: a stack is not a list

A stack promises last-in, first-out operations. If it subclasses a list and exposes indexed insertion or arbitrary removal, callers can use inherited operations that violate the stack abstraction. This is a contract mismatch, even when inheritance makes `push` easy to implement.

```kotlin
open class EditableSequence<E> {
    protected val elements = mutableListOf<E>()

    fun addAt(index: Int, value: E) {
        elements.add(index, value)
    }
}

class InheritedStack<E> : EditableSequence<E>() {
    fun push(value: E) = elements.add(value)
    fun pop(): E = elements.removeAt(elements.lastIndex)
}

fun inheritedStackCounterexample(): List<Int> {
    val stack = InheritedStack<Int>()
    stack.push(1)
    stack.push(2)
    stack.addAt(1, 3) // A caller can bypass the stack's push/pop API.
    return listOf(stack.pop(), stack.pop(), stack.pop())
}
```

`EditableSequence` itself can legitimately promise indexed insertion. The problem is exposing that broader API on a type that callers intend to use only through a stack's LIFO operations. This is an abstraction leak; it is not, by itself, proof that `InheritedStack` violates the sequence's contract. Composition keeps the two contracts distinct and exposes only the stack operations the caller needs:

```kotlin
class Stack<E> {
    private val elements = mutableListOf<E>()

    val size: Int get() = elements.size

    fun push(value: E) {
        elements.add(value)
    }

    fun pop(): E {
        check(elements.isNotEmpty()) { "Cannot pop an empty stack" }
        return elements.removeAt(elements.lastIndex)
    }

    fun peek(): E {
        check(elements.isNotEmpty()) { "Cannot peek at an empty stack" }
        return elements.last()
    }
}
```

The two designs expose different capabilities. Inheritance leaks the indexed-sequence operation into the stack API; composition keeps storage behind the narrower stack contract.

```mermaid
flowchart LR
    CallerA[Caller] -->|push / pop| Inherited[InheritedStack]
    Inherited -->|inherits indexed mutation| Sequence[EditableSequence]
    CallerB[Caller] -->|push / pop only| Composed[Stack]
    Composed -->|owns privately| Storage[MutableList]
```

Inheritance can be appropriate when the subtype genuinely satisfies the base contract and the base type was designed for extension. If the relationship is “has a” or “uses a,” composition is usually the clearer starting point. It is not a law that composition always wins; it is a way to keep the exposed contract as small as the use case permits. See [[composition-vs-inheritance]].

### Delegation with `by`

Kotlin interface delegation lets a class implement an interface by forwarding unmodified operations to a supplied object. The class can override selected methods. This is useful for decorators and adapters, but the delegated object remains part of the class's behavior and lifecycle; delegation does not erase coupling.

```kotlin
interface Logger {
    fun log(message: String)
    fun error(message: String)
}

class ConsoleLogger : Logger {
    override fun log(message: String) = println("LOG: $message")
    override fun error(message: String) = System.err.println("ERROR: $message")
}

class PrefixLogger(
    private val delegate: Logger,
    private val prefix: String
) : Logger by delegate {
    override fun log(message: String) = delegate.log("$prefix $message")
}
```

The compiler generates forwarding implementations for the delegated members; there is no reflective method lookup required by the language feature. Do not infer “zero runtime cost” from that fact. Allocation, dispatch, inlining, and performance depend on the target platform, compiler, and call site. Measure if performance matters.

## 3. Polymorphism: one caller, different behavior

Polymorphism means that code can work with values through a common operation while the behavior or accepted type varies. The most visible form in everyday OOP is **subtype polymorphism**: a variable declared as an interface can refer to different implementations, and an overridden method is selected for the runtime object.

```kotlin
interface MessageChannel {
    fun deliver(message: String): String
}

class EmailChannel : MessageChannel {
    override fun deliver(message: String) = "email: $message"
}

class ConsoleChannel : MessageChannel {
    override fun deliver(message: String) = "console: $message"
}

fun notify(channel: MessageChannel, message: String): String =
    channel.deliver(message)

val outputs = listOf(
    notify(EmailChannel(), "Build finished"),
    notify(ConsoleChannel(), "Build finished")
)
```

The function `notify` depends on the operation promised by `MessageChannel`, not on either concrete implementation. This does **not** mean every new implementation can be added without any other changes: configuration, dependency wiring, exhaustive `when` branches, tests, and operational concerns may also need updates. An interface creates a seam; the whole system still has to connect it.

Other useful type-theory categories include **parametric polymorphism** (one implementation works for a family of types) and **ad-hoc polymorphism** (different implementations are selected for distinct types, often through overloads or type-class-like mechanisms). Kotlin supports generics and overloads. Extension functions deserve a separate note: they look like members at the call site, but their dispatch is resolved from the declared receiver type; they do not override a member virtually.

```kotlin
fun String.label(): String = "text: $this"

open class Parent
class Child : Parent()

fun Parent.kind(): String = "parent extension"
fun Child.kind(): String = "child extension"

val value: Parent = Child()
val extensionResult = value.kind() // "parent extension": static receiver type
```

Operator overloading is a form of overload selection: an operator such as `+` maps to a conventionally named function such as `plus`. Use it when the operation has familiar, unsurprising semantics. A money example must at least check currency compatibility, but production money types also need explicit rounding, currency metadata, overflow handling, and domain rules. Operator syntax cannot make an invalid arithmetic model safe.

```kotlin
data class Money(val minorUnits: Long, val currency: String) {
    operator fun plus(other: Money): Money {
        require(currency == other.currency) { "Currencies must match" }
        return Money(Math.addExact(minorUnits, other.minorUnits), currency)
    }
}

val subtotal = Money(1_000, "USD")
val shipping = Money(250, "USD")
val total = subtotal + shipping
```

Generics provide parametric polymorphism while preserving type relationships:

```kotlin
class Repository<T : Any> {
    private val items = mutableListOf<T>()

    fun add(item: T) {
        items.add(item)
    }

    fun find(predicate: (T) -> Boolean): T? = items.find(predicate)
    fun snapshot(): List<T> = items.toList()
}
```

The bound `T : Any` excludes nullable values here, simplifying the example's contract. Kotlin generics on the JVM generally use type erasure. `inline` functions may declare `reified` type parameters for certain runtime checks and class-literal operations, but that does not restore arbitrary nested generic arguments: at runtime, a check generally cannot distinguish `List<String>` from `List<Int>`. Reification has constraints and can increase generated code through inlining. Use a type token or explicit serializer when a library needs richer runtime type information. See [[type-systems-fundamentals]].

## 4. Abstraction: show the contract callers need

An abstraction leaves out details that a caller does not need for its task. A map, for example, keeps streets and landmarks relevant to navigation while omitting many physical details. In software, an interface can hide an implementation, but abstraction is broader: a well-named function can hide an algorithm, and a module can hide a file format.

An interface describes a contract. Kotlin interfaces can provide method bodies and computed properties, but they cannot hold per-instance backing fields. An abstract class can hold state and share implementation, but a class has only one direct superclass. Choose based on the contract and state relationship rather than a blanket “interface first” slogan.

```kotlin
interface Cache<K, V : Any> {
    fun get(key: K): V?
    fun put(key: K, value: V)
    fun contains(key: K): Boolean

    fun getOrPut(key: K, create: () -> V): V {
        if (contains(key)) return requireNotNull(get(key))
        return create().also { put(key, it) }
    }
}

class MemoryCache<K, V : Any> : Cache<K, V> {
    private val entries = mutableMapOf<K, V>()

    override fun get(key: K): V? = entries[key]
    override fun put(key: K, value: V) { entries[key] = value }
    override fun contains(key: K): Boolean = entries.containsKey(key)
}
```

Why include `contains` when `get` already returns nullable? Because this contract permits a `V` to be non-null here, but a cache design that allows nullable values would need a result type that distinguishes “missing” from “present with null.” The interface must make that semantic distinction explicit. Abstraction does not remove edge cases; it makes the contract a place to resolve them. This small example also omits concurrency: two callers can both observe a miss and run `create()` before either stores a value. A production cache contract must state whether it is thread-safe, whether loading is coalesced, and which consistency guarantees callers receive.

A `sealed` hierarchy is useful when a domain has a deliberately closed set of alternatives. The compiler can check an exhaustive `when` over the known cases in the relevant compilation context. That makes adding a new state safer when consumers are recompiled, but it also means a closed hierarchy is the wrong fit for an extension point meant to accept implementations from elsewhere.

```kotlin
sealed interface LoadState<out T> {
    data object Loading : LoadState<Nothing>
    data class Success<T>(val value: T) : LoadState<T>
    data class Failure(val message: String) : LoadState<Nothing>
}

fun <T> describe(state: LoadState<T>): String = when (state) {
    LoadState.Loading -> "loading"
    is LoadState.Success -> "loaded"
    is LoadState.Failure -> "failed: ${state.message}"
}
```

Sealed types are related to algebraic data types. A sum type represents one of several alternatives (`Loading | Success<T> | Failure`); a product type combines fields (`Success<T>` contains a `T`). Kotlin's `data class` and `sealed` features make many such models convenient. This is a useful connection to functional languages, not evidence that OOP and functional programming are mutually exclusive. Kotlin combines objects, functions, immutable values, and pattern-like exhaustive branching. Continue with [[functional-programming]].

## Kotlin and Java: compare specific choices

The languages overlap but are not identical. Compare the features relevant to a design, and keep the target platform and interoperability boundary in view.

| Concern | Kotlin | Java (modern language) | Design note |
|---|---|---|---|
| Inheritance | Classes and members are final unless opened. | Classes and members are generally overridable unless final or otherwise restricted. | Both can express deliberate extension; defaults differ. |
| Data carriers | `data class` generates component/equality/copy operations from constructor properties. | Records provide a distinct record model; ordinary classes can also be used. | Kotlin `copy()` is shallow; do not compare generated features without semantics. |
| Closed alternatives | `sealed class` and `sealed interface`. | Sealed classes/interfaces are available in modern Java. | Exhaustiveness rules differ by construct and language version. |
| Delegation | Interface delegation has `by` syntax. | Forwarding is commonly written explicitly or generated by tools. | Runtime behavior should be measured rather than labeled zero-cost. |
| Nullability | Nullable types are explicit in Kotlin source. | Java's type system does not universally enforce nullability; annotations and APIs help. | Platform types at Java boundaries still need care. |
| Visibility | Includes `internal`, scoped to a Kotlin module at source level. | Includes package access and module-system rules. | These boundaries do not replace runtime security controls. |

Neither language is categorically “better.” A team's libraries, runtime, build, interoperability needs, and maintenance skills matter. Kotlin/JVM ultimately interoperates with Java bytecode, so API design at the boundary deserves attention.

## Common overstatements

### “OOP is dead” or “OOP solves architecture”

Neither slogan helps decide where a rule belongs. OOP can make behavior and state easier to locate, but it can also produce deep inheritance trees, objects with too many responsibilities, mutable shared state, or layers that add indirection without clarifying a contract. Functional, procedural, data-oriented, and object-oriented techniques can coexist in one system. Choose the representation that makes a change and its invariants easiest to understand.

### “Inheritance is always bad” or “an `is-a` label proves it fits”

Inheritance is useful when substitutability is real and the base contract is intentionally designed for extension. A sentence like “a square is a rectangle” does not by itself prove that a mutable `Rectangle` API is a safe base for a `Square`: callers may expect width and height to vary independently. Check the operations and promises, not just the nouns. Conversely, a small sealed hierarchy or framework extension point may be a good fit.

### “Functional programming replaces OOP”

Functions and objects solve different organizational problems and often work together. A sealed expression tree can model a domain, while a pure recursive function evaluates it. This separates the data alternatives from one operation over them; adding a new expression case requires updating exhaustive consumers. An interface-based visitor may make the opposite trade-off. Neither layout is universally best.

### “Getters and setters are encapsulation”

They are syntax and access points, not a guarantee of a useful invariant. A setter that accepts any value can still expose all the state. Conversely, a public read-only property may be a perfectly good contract when its value is stable and harmless to expose.

## A practical design review

Before adding a class, interface, or hierarchy, walk through these questions:

1. **What rule does this type own?** If it has no state or invariant, a function or data value may be simpler.
2. **What must callers be able to do?** Publish that contract and hide incidental representation.
3. **Can the proposed subtype honor every promise of the base?** Test behavior at boundary cases, not only signatures.
4. **Are the alternatives open or closed?** Use an extension contract for external implementations; use a sealed set when exhaustive handling is valuable.
5. **Does sharing code imply sharing a reason to change?** Similar syntax alone does not establish a stable abstraction.
6. **What changes when a new case appears?** Trace construction, dispatch, tests, configuration, persistence, and user-visible behavior.
7. **Is the complexity buying clarity?** An interface or design pattern that only relocates code may increase the number of concepts readers must track.

These questions connect to [[coupling-cohesion]], [[solid-principles]], and [[design-patterns-overview]]. For code reuse decisions, see [[composition-vs-inheritance]].

## Exercises

1. **Encapsulation:** A `User` stores an email address with a public setter. What invariants might be required? Which belong in the value type, which belong in an account workflow, and which require external verification?
2. **Substitution:** A `Square` subclasses a mutable `Rectangle`. Find an operation that might violate caller expectations. Propose a value-oriented or interface-oriented alternative.
3. **Closed vs open:** Model a payment-processing outcome. Which parts are a fixed set of domain outcomes, and which parts should third-party processors be able to implement?
4. **Abstraction:** Design a cache interface for values that may themselves be `null`. How will it distinguish a cache miss from a stored null value?
5. **Polymorphism:** Replace `if (channel == "email") ... else if ...` with a contract. What registration or dependency-wiring changes remain when a new channel is added?
6. **Trade-off:** Compare an interface with two implementations to a single function with a parameter. Which makes the variation and its lifecycle easier to see?

## Key ideas

| Concept | Remember |
|---|---|
| Encapsulation | Protect meaningful invariants and avoid exposing representation by accident. |
| Inheritance | A subtype inherits a behavioral obligation, not merely a convenient implementation. |
| Polymorphism | A stable caller contract can support multiple behaviors; it does not wire the whole application automatically. |
| Abstraction | Omit details that callers do not need, while making edge-case semantics explicit. |
| Kotlin `final` | Inheritance requires an explicit choice, but finality alone does not make an API well designed. |
| `sealed` | Use for intentionally closed alternatives and exhaustive handling, not open plugin ecosystems. |
| `by` | Compiler-generated interface forwarding improves expression; do not assume a universal performance result. |
| `data class` | Generated value operations follow primary-constructor properties; `copy()` is shallow. |
| Generics and `reified` | Generics preserve compile-time relationships; `reified` enables limited runtime operations, not arbitrary recovery of erased nested types. |

## Where to go next

| Goal | Continue with | Why |
|---|---|---|
| Turn principles into design guidance | [[solid-principles]] | Discusses responsibilities and dependencies. |
| Choose between a hierarchy and a composed object | [[composition-vs-inheritance]] | Develops the contract and change-path trade-offs. |
| Study Kotlin's object model | [[kotlin-oop]] | Covers language constructs in more detail. |
| See reusable design solutions | [[design-patterns-overview]] | Connects patterns to forces and consequences. |
| Compare object and functional styles | [[functional-programming]] | Shows how functions and data models complement each other. |
| Return to the foundations map | [[programming-overview]] | Reorients the programming sequence. |

## References and further reading

### Primary language documentation

- [Kotlin: Classes](https://kotlinlang.org/docs/classes.html)
- [Kotlin: Inheritance](https://kotlinlang.org/docs/inheritance.html)
- [Kotlin: Visibility modifiers](https://kotlinlang.org/docs/visibility-modifiers.html)
- [Kotlin: Interfaces](https://kotlinlang.org/docs/interfaces.html)
- [Kotlin: Sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html)
- [Kotlin: Data classes](https://kotlinlang.org/docs/data-classes.html)
- [Kotlin: Extensions](https://kotlinlang.org/docs/extensions.html) — includes the static-resolution behavior of extension functions.
- [Kotlin: Generics](https://kotlinlang.org/docs/generics.html) — variance, erasure, and reified type parameters.
- [Kotlin: Inline and value classes](https://kotlinlang.org/docs/inline-classes.html) — representation and boxing caveats.
- [Java Language Specification, Java SE 25, Chapter 8](https://docs.oracle.com/javase/specs/jls/se25/html/jls-8.html) — classes, members, inheritance, and overriding.

### Foundational work

- Barbara Liskov and Stephen Zilles, “Programming with Abstract Data Types” (1974). Useful background on data abstractions and their use, not an official definition of a four-pillar OOP canon.
- Luca Cardelli and Peter Wegner, “On Understanding Types, Data Abstraction, and Polymorphism” (1985). A broad account of type and polymorphism concepts; its taxonomy is not a Kotlin feature list.
- David L. Parnas, “On the Criteria To Be Used in Decomposing Systems into Modules” (1972). A classic account of modular decomposition and information hiding. The local retrieval route was inaccessible during this review, so claims here are kept at the conceptual level rather than presented as a verified quotation.
- Barbara Liskov and Jeannette Wing, “A Behavioral Notion of Subtyping” (1994), *ACM Transactions on Programming Languages and Systems*, 16(6), 1811–1841. [DOI](https://doi.org/10.1145/197320.197383). The bibliographic identity was verified through Crossref; the paper itself was unavailable through the local routes tried, and no quotation is reproduced here.
- Alan Kay, “The Early History of Smalltalk” (1993). A first-person historical perspective on Smalltalk and object-oriented ideas. The publisher route was inaccessible during this review; no quotation from the paper is reproduced here.

### Books

- Joshua Bloch, *Effective Java*, 3rd edition (2018), especially the guidance on designing or prohibiting inheritance and preferring interfaces for defining types. Treat the advice as a design heuristic, not a proof that every class should be closed.
- Dmitry Jemerov and Svetlana Isakova, *Kotlin in Action* (2017), for Kotlin classes, interfaces, and data classes.
- Marcin Moskala, *Effective Kotlin* (2021), for idiomatic API and type design.
