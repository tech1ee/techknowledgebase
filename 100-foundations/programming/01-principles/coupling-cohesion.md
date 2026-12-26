---
title: "Coupling and Cohesion: Reasoning About Change Across Boundaries"
aliases:
  - "Coupling и Cohesion: фундаментальные метрики дизайна"
created: 2026-02-19
modified: 2026-11-01
type: concept
status: published
tags:
  - topic/programming
  - topic/design
  - topic/kotlin
related:
  - "[[solid-principles]]"
  - "[[composition-vs-inheritance]]"
  - "[[oop-fundamentals]]"
  - "[[clean-code]]"
  - "[[200-platforms/android/05-architecture/android-clean-architecture|Clean Architecture on Android]]"
  - "[[android-modularization]]"
prerequisites:
  - "[[code-explained-from-zero]]"
  - "[[oop-fundamentals]]"
  - "[[composition-vs-inheritance]]"
reading_time: 18
difficulty: 3
---

# Coupling and Cohesion: Reasoning About Change Across Boundaries

A design decision matters when a requirement changes. If changing a tax rule requires editing the email sender, or a database field rename forces unrelated screens to change, the code has dependencies that make change travel farther than the underlying behavior requires.

**Coupling** describes dependencies across a boundary: what one part must know or coordinate with another. **Cohesion** describes how closely the responsibilities inside a part belong together. These are complementary ways to inspect a design, not competing scores. A system needs dependencies to collaborate; the aim is to make essential dependencies explicit and keep unrelated reasons to change apart.

The [[CouplingCohesionExamples.kt|Kotlin examples]] show several of these boundaries in a small runnable module. Its [checker](../../cs-fundamentals/examples/check_coupling_cohesion.py) compiles every published Kotlin excerpt and runs contract assertions. The examples use integer minor currency units, in-memory collaborators and a small event bus; they are teaching models, not payment, database or production messaging systems.

## Start with the change you need to make

Imagine a team changing how an order total is calculated. A cohesive price calculator groups the rules that change together. A mail adapter can remain separate because its delivery protocol has a different reason to change. The order service still depends on both parts, but the boundary makes the relationship visible.

That gives two practical questions:

1. **Inside one module, which behavior changes for the same reason?** Keep that behavior close enough to understand and test as a unit.
2. **Between modules, what contract must each side know?** Avoid making a caller depend on another module's private representation, unrelated services or lifecycle.

```mermaid
flowchart LR
  change[One planned change] --> inside[Inspect responsibilities inside each module]
  change --> across[Trace dependencies between modules]
  inside --> cohesion[Group behavior that changes together]
  across --> coupling[Keep required contracts explicit]
  cohesion --> outcome[Changes stay near the behavior they affect]
  coupling --> outcome
```

This is a design lens, not a recipe to split every method into a class. A useful module may contain several operations when they protect one invariant or serve one clear purpose. Conversely, operations all named `User...` may still belong to different policies and owners.

## Cohesion: why the responsibilities are together

Classic structured-design literature describes a range of cohesion categories, from accidental grouping to parts that cooperate on one task. The categories help explain *why* operations were placed together. They are not a universal ranking that can assign a quality score to every class. Terminology and the number of categories vary across sources.

| Category | Why the parts are grouped | A diagnostic question |
|---|---|---|
| **Coincidental** | They happen to share a file or utility object | Would moving any operation change the meaning of the others? |
| **Logical** | They perform broadly similar kinds of work | Does one flag select unrelated policies, such as email, age and JSON validation? |
| **Temporal** | They run during the same lifecycle moment | Do these startup tasks also share ownership, configuration or a reason to change? |
| **Procedural** | They run in an order, without a stronger data or purpose relationship | Is order the only thing connecting permission checks, report formatting and notification delivery? |
| **Communicational** | They operate on the same data or record | Are the operations really part of one invariant, or do they merely receive the same large object? |
| **Sequential** | One operation's output is the next operation's input | Is the pipeline a clear unit, or is it coordinating unrelated side effects? |
| **Functional** | The parts cooperate to provide one well-defined behavior | Can a reader state the responsibility and its contract without listing unrelated features? |

Consider a toolbox that formats dates, estimates shipping and validates email addresses. Those methods share a convenient location, not a responsibility. This is a classic example of **coincidental cohesion**. If the same object instead contains several parsers selected by a `kind` flag, their common label does not guarantee that they share the same data or policy; this resembles **logical cohesion**.

Startup code gives a useful counterexample. Database initialization, configuration loading and analytics setup may all run at startup, which explains their **temporal** grouping. A `StartupCoordinator` can still be a legitimate orchestration boundary if it owns startup order and failure handling. It should delegate each task to the component that owns that behavior rather than absorb all three implementations.

A report workflow that checks permissions, fetches records, formats a document and sends it has a **procedural** relationship if order is the main connection. A pipeline is **sequential** when one step's result feeds the next. A `UserRepository` that queries and updates one user store illustrates **communicational** cohesion, though a repository that also sends emails and edits UI state would cross into separate responsibilities.

A price calculator offers a more focused example of **functional** cohesion: it accepts order lines and a tax policy, then returns a price breakdown. Subtotal, discount and tax calculations are present because together they define that result. A class is not cohesive merely because all of its methods mention “price”; pricing, invoice delivery and tax reporting may change for different reasons.

The useful test is not “does this class have one method?” A class with one method may still coordinate unrelated concerns, and a cohesive module may expose several operations over one stable model. Look at shared invariants, callers, data flow, ownership and likely change requests. That connects to [[clean-code]] and the responsibilities discussed in [[solid-principles]], without turning “one responsibility” into a rule to minimize class size.

```kotlin
class CheckoutCalculator(private val taxBasisPoints: Int) {
    fun totalMinorUnits(items: List<CartItem>): Int {
        require(taxBasisPoints in 0..10_000)
        val subtotal = items.sumOf { item ->
            require(item.quantity >= 0)
            item.unitPriceMinor * item.quantity
        }
        return subtotal + subtotal * taxBasisPoints / 10_000
    }
}
```

The calculator's small contract makes its inputs, invariant and result easy to exercise. The example deliberately uses integer minor units to avoid presenting binary floating point as a safe money representation. Real currency code must also define currency, rounding and overflow behavior; this function is not a complete financial calculation. The simple `Int` arithmetic here is unchecked and suitable only for small teaching values; a production implementation must choose an amount type and checked arithmetic appropriate to its domain.

## Coupling: what crosses the boundary

A classic structured-design taxonomy distinguishes several ways modules can depend on each other. The labels below are useful diagnostic vocabulary, not a law that every system must fit one fixed seven-step scale. “Message coupling” is often discussed separately in object-oriented designs; it is not necessary to force it into the original structured-design list.

| Category | What crosses the boundary | Typical risk and a useful caveat |
|---|---|---|
| **Content** | A component reaches into another's implementation or private representation | Bypasses the owning contract; reflection is one possible mechanism |
| **Common** | Components read or write shared global state | Hidden ordering, ownership and concurrency assumptions; immutable shared configuration is different |
| **External** | Components depend on the same external protocol, file format, API or vendor contract | A schema change can affect both; an explicit versioned adapter can contain the change |
| **Control** | A caller passes a flag that chooses the callee's internal branch | The caller learns the callee's options; a small, stable mode flag can still be appropriate |
| **Stamp** | A whole record or structure crosses a boundary, but the receiver uses only part of it | The receiver may depend on fields or schema it does not need; passing the full domain object may nevertheless express the correct contract |
| **Data** | A caller supplies the values the operation needs through its declared API | The dependency remains; a well-named value object can be clearer than many primitive parameters |
| **Message / event** | A sender emits a message and one or more consumers react | The sender may not know recipients, yet both sides still depend on event schema, delivery guarantees and versioning |

**Content coupling** is not the same as common coupling. Reflection that modifies another class's private field crosses its representation boundary. Two modules that read and write the same mutable singleton exhibit common coupling, even if neither can inspect the other's private fields.

A shared JSON field is an **external contract** when two components independently rely on it. Replacing a string key with a shared DTO makes the dependency visible to the compiler and centralizes the schema; it does not erase the dependency. Versioning and compatibility remain design questions.

A boolean such as `send(report, includeDetails)` can be harmless when it represents one stable option. It becomes **control coupling** when the flag selects different workflows that the caller must understand, for example choosing PDF, spreadsheet or email delivery inside one service. Separate formatter strategies make those choices explicit when they vary independently. This is the sort of boundary explored in [[composition-vs-inheritance]].

A function that receives `Customer` but reads only `email` may exhibit **stamp coupling** in the classic taxonomy. That does not mean every record should be decomposed into primitive arguments. If the function's contract is “send to this customer,” the object may be exactly right. If it only needs a destination, a narrower `EmailAddress` parameter can avoid dependence on unrelated customer fields. Choose the shape from the caller-facing contract, not from a category name alone.

```kotlin
fun interface Mailer {
    fun send(address: String, message: String)
}

class WelcomeService(private val mailer: Mailer) {
    fun welcome(email: String) = mailer.send(email, "Welcome")
}
```

This service is coupled to the `Mailer` contract and the meaning of its arguments. It is easier to test and substitute because the delivery mechanism is supplied at the boundary. Constructor injection has not reduced the number of concepts the service relies on; it has made the dependency explicit and independently replaceable. A service that accepts a mode can also be a reasonable boundary when the mode represents one stable choice:

An event bus moves dependency from a direct call path to a message contract. The publisher need not know which consumers subscribe, but consumers rely on event names, payload meaning, ordering, delivery and retry policy. Events can lower knowledge of recipients while increasing the importance of schema and operational guarantees. Avoid describing an event bus as “zero coupling.”

## Package metrics: a lens, not an objective score

Robert C. Martin's 1994 paper *OO Design Quality Metrics: An Analysis of Dependencies* defines measures for a category (commonly interpreted as a package or component). It is a proposed pattern for reasoning about package dependencies, not a universal measure of code quality. The paper itself cautions readers against requiring every design to conform unconditionally to its metrics.

- **Afferent coupling (`Ca`)** counts classes outside a category that depend on classes inside it. It approximates incoming dependency pressure.
- **Efferent coupling (`Ce`)** counts classes inside a category that depend on classes outside it. It approximates outgoing dependency pressure.
- **Instability (`I`)** is `Ce / (Ca + Ce)`, when the denominator is nonzero. `I = 0` means no outgoing class dependencies under the chosen counting rules; `I = 1` means no incoming dependencies. These numbers do not directly measure how hard the code is to change.
- **Abstractness (`A`)** is the fraction of abstract classes in a category. A Kotlin or Java analysis must state how its tool counts interfaces and generated classes.
- The proposed **Main Sequence** is `A + I = 1`. **Distance (`D`)** from it is `|A + I - 1|`.

In Martin's model, a stable component with no abstractions can be hard to change because clients depend on concrete classes. A very abstract component with no dependents can be abstraction without a useful client. The Main Sequence is a way to find packages worth inspecting; it is not a target every package should hit. The paper explicitly calls the baseline an arbitrary standard that may not fit every application.

For example, suppose one package has `Ca = 8` and `Ce = 2`, so `I = 2/(8+2) = 0.2`. If the chosen analysis counts four abstract classes out of five, then `A = 0.8`, and `D = |0.8 + 0.2 - 1| = 0`. That places the package on the line under those counting assumptions. It does not prove the package is well designed: clients may depend on an unstable API, the abstraction may be unnecessary, or the package boundary may be wrong.

The formula also needs a denominator. If `Ca + Ce = 0`, `I` is undefined, not zero. Small packages can swing sharply when one class edge changes. Tooling may count dependencies differently, so compare values only when the unit, exclusions and method are the same. Use the number to ask a design question, then inspect the concrete dependencies and change history.

## Direction and assembly in a Kotlin application

Dependency injection helps when a policy depends on a replaceable service or when the composition boundary should choose an implementation. It does not make the dependency disappear. This diagram shows one possible compile-time arrangement: both a use case and a database adapter depend on the repository contract; the application root constructs them and supplies the adapter.

```mermaid
flowchart LR
  caller[Application or feature] -->|calls| service[Order service]
  service -->|depends on| port[Order repository contract]
  adapter[SQL repository adapter] -->|implements| port
  root[Composition root] -. creates and injects .-> service
  root -. creates and injects .-> adapter
```

The composition root is allowed to know about concrete classes because wiring is its job. The order service still depends on the repository contract, and the SQL adapter still depends on that contract's shape. A small application with one stable implementation may be clearer without extra interfaces; a mock is not automatically a reason to invent a permanent abstraction.

Kotlin offers language features that can make boundaries more explicit, but none of them eliminates the need to reason about dependencies. `data class` syntax supplies value-oriented operations, but it cannot decide whether the fields express one domain concept. For example, a small policy can enforce its own invariant even when callers use the generated `copy` operation:

```kotlin
data class DiscountPolicy(val basisPoints: Int) {
    init { require(basisPoints in 0..10_000) }
}

fun copyExampleRejectsInvalidPolicy(): Boolean {
    val standard = DiscountPolicy(500)
    return runCatching { standard.copy(basisPoints = 12_000) }.isFailure
}
```

The invariant lives with the value that owns it; the class syntax alone would not provide that guarantee.

A mode parameter is not automatically a design smell. This function receives a finite, named choice and exhaustively handles both supported formats; callers do not need to know its implementation details. If each mode grows into a separate workflow with different policy, collaborators or release cadence, split the strategies at that boundary instead.

```kotlin
enum class ReportFormat { PDF, CSV }
fun renderReport(text: String, format: ReportFormat): String = when (format) {
    ReportFormat.PDF -> "PDF:$text"
    ReportFormat.CSV -> "CSV:$text"
}
```

### `internal` is a module visibility rule, not security

Kotlin `internal` declarations are visible within the same compilation module. In a Gradle project, that often corresponds to a Gradle module, subject to the build's compilation and friend-path configuration. It is not equivalent to Java package-private visibility, and neither mechanism is a security boundary against reflection or bytecode tools. Use `internal` to keep source APIs smaller; use process, module-system and deployment controls for stronger isolation.

### Sealed types make some dependency sets explicit

A sealed interface can represent a closed set of outcomes owned together, such as `Success`, `Rejected` and `Unavailable`. An exhaustive `when` expression can then make a newly added case visible to callers at compile time. This applies only where the expression is required to be exhaustive and no `else` absorbs future cases. Kotlin constrains direct subclasses of sealed types by package and module rules; check the official language reference when using multiplatform or cross-module hierarchies.

```kotlin
sealed interface LoadFailure {
    data object Missing : LoadFailure
    data class Unavailable(val retryAfterSeconds: Int) : LoadFailure
}

fun describe(failure: LoadFailure): String = when (failure) {
    LoadFailure.Missing -> "missing"
    is LoadFailure.Unavailable -> "retry in ${failure.retryAfterSeconds}s"
}
```

This makes the variants part of the contract. A sealed result is useful when one owner can govern the cases; it also couples each exhaustive consumer to that closed set, which is why adding a case can require consumer changes.

### Extensions add functions but do not add class members

An extension function is resolved from its declared receiver type and is dispatched statically. It can organize formatting or mapping logic in a layer without changing the receiver class, but the extension still depends on that receiver's public API and source/module visibility. It cannot override a class member or access a private member through its extension receiver; a member extension can still access the private members of its containing class.

```kotlin
open class ExtensionBase
class ExtensionChild : ExtensionBase()
fun ExtensionBase.label(): String = "base"
fun ExtensionChild.label(): String = "child"
fun labelThroughBase(value: ExtensionBase): String = value.label()
```

Although `ExtensionChild` has a more specific overload, `labelThroughBase(ExtensionChild())` returns `"base"`: the function resolves the extension from the declared `ExtensionBase` parameter type. This is not dynamic dispatch and does not override a class member. It reduces one direction of source ownership; it does not create “no coupling.”

### `Flow` is an API contract too

Kotlin `Flow<T>` can separate stream production from collection, and the `flow { ... }` builder is cold: its block runs for each collection. A `Flow` type alone does not guarantee a hot stream, replay, buffering, threading or a particular delivery policy. Consumers still depend on the element type, completion/error behavior and lifecycle. Document those guarantees at the boundary rather than treating the type name as a complete contract.

```kotlin
fun collectColdFlowTwice(): Triple<List<Int>, List<Int>, Int> {
    var executions = 0
    val values = flow {
        executions++
        emit(7)
    }
    val first = runBlocking { values.toList() }
    val second = runBlocking { values.toList() }
    return Triple(first, second, executions)
}
```

The example deliberately counts builder executions; it does not imply that every `Flow` is cold. Hot flow types have different sharing and lifecycle contracts.

## Common traps

- **Optimizing a number instead of a change path.** A low package count does not reveal which callers need to change together. Trace real source dependencies and recent changes.
- **Turning every collaborator into an interface.** Additional contracts and wiring have a maintenance cost. Introduce a boundary where variation, ownership or an external dependency makes it useful.
- **Calling dependency injection “decoupling.”** Injection moves construction and exposes an API; it does not remove the order service's need for a repository.
- **Confusing a data object with cohesion.** A `data class` groups fields syntactically. Its values are cohesive when they belong to one domain concept or invariant; generated `copy` still invokes the constructor, so constructor invariants are a reliable place to reject invalid combinations. Without such validation, a copied value can be structurally valid Kotlin and semantically invalid domain data.
- **Using a giant manager because every method names the same entity.** Authentication, profile, notification and export policies may change for different reasons even when they all mention a user.
- **Splitting until modules depend on one another to do anything.** Smaller modules are not automatically more independent. A public cross-module dependency carries build, ownership and API costs; do not invent timing comparisons without a measured project.
- **Mistaking JSON, events or strings for no contract.** Shared keys, schemas and delivery behavior are dependencies. Version and validate them where they enter the system.
- **Treating a sealed hierarchy as compile-time enforcement everywhere.** An `else`, an open interface or a different module boundary can change what the compiler knows.

## A practical review sequence

1. Name a concrete upcoming change or bug. “Improve architecture” is too vague to test.
2. Trace the data, control flow, shared state and ownership involved in that change. Identify what must change together and what currently changes only because of representation details.
3. Check the boundary contract: types, invariants, failure behavior, concurrency and lifecycle.
4. Move one behavior or introduce one narrow seam. Keep necessary coordination; remove accidental knowledge.
5. Test the observable contract on both sides of the boundary, then review the actual dependency graph or call sites.
6. If a metric is useful, define the counting rules first and use the result to choose an inspection target, not to pass or fail a design.

## Check your understanding

1. A `ReportService` contains PDF encoding, email delivery and monthly report SQL. Which planned changes reveal whether these operations belong together?
2. Explain how common coupling differs from content coupling. Give one example of each.
3. A function accepts a 12-field `Customer` but reads only `email`. When is a narrower parameter useful, and when does it make the contract less expressive?
4. Two modules use the same JSON field name. What coupling remains if both switch from a string key to a shared DTO?
5. A sender publishes `OrderPlaced`. Which dependencies remain even if it does not know the subscribers?
6. A category has `Ca = 8` and `Ce = 2`. Calculate `I`. With `A = 0.8`, calculate `D` and explain what it does not prove.
7. What should a tool document before counting Kotlin interfaces in `A`?
8. How does an injected `OrderRepository` change construction and testing? What dependency does the service still have?
9. Why is “all user-related code belongs in `UserManager`” not a cohesion test?
10. Describe a situation where an extra interface would make a small design harder to understand.

## Connected chapters and sources

| Goal | Resource | Connection |
|---|---|---|
| Explore behavioral contracts and dependency direction | [[solid-principles]] | Related design principles; not mathematical corollaries of two metrics |
| Compare subtype and collaborator boundaries | [[composition-vs-inheritance]] | Reuse, delegation and replaceable behavior |
| Review responsibilities and class boundaries | [[clean-code]] | Names, function focus and maintainability tradeoffs |
| Follow a component dependency rule | [[200-platforms/android/05-architecture/android-clean-architecture|Clean Architecture on Android]] | One architecture that applies dependency direction deliberately |
| See cross-platform module boundaries | [[android-modularization]] | Build modules, ownership and API surface in a Kotlin/Android context |
| Read the foundational structured-design paper | [Stevens, Myers and Constantine, “Structured design” (IBM Systems Journal, 1974)](https://doi.org/10.1147/sj.132.0115) | Primary bibliographic record; the locally retrieved copy was metadata-only |
| Read the proposed package metrics and their author's caveat | [Robert C. Martin, “OO Design Quality Metrics: An Analysis of Dependencies” (1994)](https://objectmentor.com/resources/articles/oodmetrc.pdf) | Author-hosted primary paper defining the metrics and warning against unconditional conformity |
| Read the related stability discussion | [Robert C. Martin, “Stability”](https://objectmentor.com/resources/articles/stability.pdf) | Author-hosted discussion of package dependency direction and stability |
| Read Conway's original formulation | [Mel Conway, “How Do Committees Invent?”](https://www.melconway.com/Home/Conways_Law.html) | Author's copy of the original article; use the relationship as a prompt to examine communication, not a fixed prediction |
| Check Kotlin module visibility | [Kotlin visibility modifiers](https://kotlinlang.org/docs/visibility-modifiers.html) | Current official language rules, including `internal` |
| Check sealed hierarchies | [Kotlin sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html) | Current official package/module and exhaustiveness rules |
| Check extension semantics | [Kotlin extensions](https://kotlinlang.org/docs/extensions.html) | Static resolution and receiver-type behavior |
| Check stream semantics | [Kotlin Flow](https://kotlinlang.org/docs/coroutines-flow.html) | Official coroutine flow documentation |
| Check data-class generation | [Kotlin data classes](https://kotlinlang.org/docs/data-classes.html) | Generated equality/copy behavior and limits |

The 1974 paper's DOI resolver did not return the paper body in the local check, so its link is a route to the primary publication, not evidence that the full article was read. Martin's 1994 author-hosted paper was read; it explicitly presents the metrics as a proposed pattern and cautions against unconditional use. The chapter does not infer that every SOLID principle or architectural rule is a mathematical consequence of coupling/cohesion.

---

*English translation and substantive technical review completed 2026-11-01. Kotlin examples and metrics are scoped in the accompanying audit and runner; no universal design score is claimed.*
