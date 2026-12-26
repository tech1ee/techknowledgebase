---
title: "Strategy: Choosing Interchangeable Behavior"
aliases:
  - "Strategy: взаимозаменяемые алгоритмы"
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
  - "[[state-pattern]]"
  - "[[observer-pattern]]"
  - "[[kotlin-functional]]"
  - "[[dry-kiss-yagni]]"
---

# Strategy: Choosing Interchangeable Behavior

A report exporter may render the same summary as a short line for a status panel or as a longer sentence for an email. The exporter should know how to pass a summary to a formatter; it need not contain every formatting rule. Strategy makes a behavior choice explicit and lets a caller supply one implementation behind a stable contract.

In the classic pattern, a context uses a Strategy interface and interchangeable concrete strategies. Kotlin can express that contract with an interface, a `fun interface`, or a function type. A lambda is often the smallest useful strategy, but it is not automatically a new nominal type: a Kotlin `typealias` only gives another name to an existing type. Use the representation that makes the contract, configuration, lifetime, and debugging needs clear.

Strategy is not a requirement to replace every `when` with a class. A small closed choice may be simpler as an enum and one exhaustive expression. The pattern becomes useful when callers need to select or supply substantial behavior independently of the context. See [[design-patterns-overview]] for the pattern-selection vocabulary, and [[state-pattern]] for behavior selected by an object’s domain state rather than by a caller’s algorithm choice.

## Prerequisites and vocabulary

This chapter assumes familiarity with functions, interfaces, and lambdas. A **strategy** is a replaceable policy or algorithm. The **context** is code that uses the strategy while handling the rest of a task. The **client** or composition root chooses which strategy to provide. A **contract** is the behavior and type that implementations promise to the context.

The design separates two questions:

1. What work does the context own regardless of the selected policy?
2. Which part of the work may vary, and what input/output contract should it follow?

If a candidate strategy reaches back into the context to change unrelated state, depends on hidden globals, or requires many type checks, the seam may be in the wrong place.

## The conditional that keeps growing

Suppose one function mixes report rendering and mode selection:

```kotlin
fun render(summary: Summary, style: String): String = when (style) {
    "compact" -> "${summary.title} [${summary.completed}/${summary.total}]"
    "sentence" -> "${summary.title}: ${summary.completed} of ${summary.total} items are complete."
    else -> error("Unknown style: $style")
}
```

The string selector can be misspelled, and every new style edits the same function. More importantly, the context now owns every formatter’s details. This may be acceptable for two trivial branches in one private function. It becomes harder to change when formats have substantial logic, separate configuration, separate owners, or independent tests.

A typed closed choice can already improve the string contract:

```kotlin
enum class SummaryStyle { COMPACT, SENTENCE }
```

If this list is stable and all formatting stays tiny, an enum plus `when` may be the clearest design. Strategy is not automatically superior. The following implementation moves the varying behavior behind an explicit function contract.

## A function type can be the strategy

```kotlin
data class Summary(
    val title: String,
    val completed: Int,
    val total: Int
)

typealias SummaryFormatter = (Summary) -> String

fun detailedFormat(summary: Summary): String =
    "${summary.title}: ${summary.completed} of ${summary.total} items are complete."

val compactFormat: SummaryFormatter = { summary ->
    "${summary.title} [${summary.completed}/${summary.total}]"
}

class SummaryExporter(private val formatter: SummaryFormatter) {
    fun render(summary: Summary): String = formatter(summary)
}
```

The context depends on the formatter’s input/output shape, not its concrete implementation. The caller can pass a named function, lambda, or function value:

```kotlin
val summary = Summary("Build", completed = 7, total = 10)
val sentence = SummaryExporter(::detailedFormat).render(summary)
val compact = SummaryExporter(compactFormat).render(summary)
```

`typealias SummaryFormatter = (Summary) -> String` improves readability, but Kotlin documents a type alias as an alternate name for the same underlying type; it does not create a distinct nominal type. If the API needs a separately named contract that callers can implement, discover in tools, or evolve with additional methods, use an interface or `fun interface` instead.

A strategy may capture configuration in a closure:

```kotlin
fun prefixedFormat(prefix: String): SummaryFormatter = { summary ->
    "$prefix: ${summary.title} [${summary.completed}/${summary.total}]"
}
```

The captured value is part of that function value’s behavior. If the strategy also owns mutable state, resources, or a lifecycle, an object or explicit service may communicate that ownership more clearly than an anonymous closure.

```mermaid
flowchart LR
    Client[Composition root or caller] -->|selects and supplies| Strategy[Formatter contract]
    Strategy --> Compact[Compact implementation]
    Strategy --> Detailed[Detailed implementation]
    Exporter[SummaryExporter context] -->|invokes supplied strategy| Strategy
    Client --> Exporter
```

The context handles the stable job—receiving a `Summary` and returning rendered output—while the caller selects the formatting policy. This diagram does not imply the client must construct every strategy directly; a factory or configuration layer may make that choice. It shows that the choice is outside the context’s algorithm.

## The nominal interface form

An interface is useful when a strategy has meaningful identity, multiple operations, named configuration, or a public extension contract. Kotlin’s `fun interface` allows a single-abstract-method interface to be implemented with a lambda while retaining the named interface type:

```kotlin
fun interface SummaryPolicy {
    fun format(summary: Summary): String
}

class Dashboard(private val policy: SummaryPolicy) {
    fun display(summary: Summary): String = policy.format(summary)
}

val dashboard = Dashboard(SummaryPolicy { summary ->
    "${summary.title} — ${summary.completed}/${summary.total}"
})
```

Choose an interface because its contract benefits from a name or future behavior—not because Strategy always requires three classes. Conversely, passing an unlabelled `(Summary) -> String` through several unrelated layers can obscure what the function is expected to mean. Domain-specific names make behavior easier to read.

## Compile-checked example and tests

The module [[StrategyExamples.kt]] contains the declarations and this executable check. It verifies two implementations, a configured closure, and an independent fake. The test demonstrates substitution at the boundary; it does not claim that a larger system follows OCP automatically.

```kotlin
fun main() {
    val summary = Summary("Build", completed = 7, total = 10)
    check(SummaryExporter(::detailedFormat).render(summary) ==
        "Build: 7 of 10 items are complete.")
    check(SummaryExporter(compactFormat).render(summary) == "Build [7/10]")

    val configured = SummaryExporter(prefixedFormat("Daily"))
    check(configured.render(summary) == "Daily: Build [7/10]")

    val testPolicy: SummaryFormatter = { "fake output" }
    check(SummaryExporter(testPolicy).render(summary) == "fake output")

    val policy = SummaryPolicy { item -> "${item.title}: ${item.total - item.completed} remaining" }
    check(Dashboard(policy).display(summary) == "Build: 3 remaining")
    println("Strategy contract checks passed")
}
```

The visible differences are small because formatting is a small algorithm. For a more substantial strategy—such as a configurable retry policy, ranking rule, or file encoder—keep its configuration and failure semantics near the implementation and define what the context does when it fails. A replaceable callback is not a substitute for specifying timeout, resource ownership, cancellation, validation, or data compatibility.

## Choosing the selection boundary

| Situation | Clear starting point | Why |
|---|---|---|
| One tiny, stable branch | `when` expression | The complete choice is visible in one place. |
| Closed set of same-shaped options | Enum or sealed value plus `when` | The compiler can help check the listed alternatives. |
| Caller supplies one behavior | Function type or `fun interface` | The context can use a policy without knowing its implementation. |
| Strategy has configuration, multiple operations, or identity | Class implementing an interface | The object gives the policy a named contract and place to keep state. |
| Choice is application configuration | Composition root or factory | Callers do not have to select an implementation at every use site. |
| Choice changes because a domain object transitioned | State machine / State model | The behavior follows current state and allowed events, not an algorithm request. |
| The behavior must be observed by many subscribers | Observer or stream | Strategy chooses behavior; it does not define notification delivery. |

```mermaid
flowchart TD
    Variation{Why does behavior vary?}
    Variation -->|Caller or configuration chooses policy| Strategy[Strategy contract]
    Variation -->|Domain events change current mode| State[State machine or State model]
    Variation -->|Few stable local alternatives| When[Enum or sealed value plus when]
```

The selection boundary should be as narrow as the real variation. If a strategy is selected based on a user’s access policy, do not let an untrusted caller choose an arbitrary implementation without authorization. Strategy defines a software substitution seam, not an access-control rule.

## Strategy, State, callbacks, and delegation

Strategy and State can have similar interfaces, but the responsibility differs. A caller or composition root chooses a Strategy for a task. State-dependent behavior follows the context’s current state and its transition policy. Some applications combine them—for example, a workflow state may select a validation policy—but keeping the two decisions named can make tests and change boundaries easier to see.

A callback may also accept a function, but a single callback is not automatically the Strategy pattern. Look for the stable context contract, interchangeable implementations, and an intentional choice among them. Likewise, Kotlin’s `by` interface delegation forwards members to an object; it is a language feature for implementing/delegating an interface, not a policy-selection framework by itself. See [[observer-pattern]] when the goal is to subscribe to changes rather than supply an algorithm.

## Common mistakes and counterexamples

- **Replacing a two-branch `when` by a package of classes.** If the choice is local, stable, and trivial, Strategy can add indirection without isolating meaningful change.
- **Claiming a function `typealias` creates a new domain type.** It does not. Use a wrapper or nominal interface when the distinction must be enforced by the type system.
- **Putting every branch in an injected strategy without a clear contract.** The abstraction is useful only if callers can name what varies and implementations honor the same expectations.
- **Assuming Strategy automatically guarantees Open/Closed or Single Responsibility.** A context can still contain a growing selector or a strategy can absorb unrelated concerns. The design is judged by actual change boundaries.
- **Letting implementations secretly reach global services.** That hides dependencies again. Pass required collaborators explicitly to the strategy or its owner.
- **Using Strategy as authorization.** Selecting a policy object does not establish that the caller is allowed to use it.
- **Confusing strategy selection with dependency lifetime.** The caller may reuse a strategy, create one per operation, or obtain one from a container; its state and resources determine the appropriate lifetime.
- **Calling any lambda a Strategy.** A lambda is a representation. The pattern describes a replaceable behavior contract and how the context/client uses it.

## Exercises

1. Add a `CsvFormatter` and a formatter that omits incomplete items. Which belongs in a new strategy, and which is better represented as input data or a filter?
2. Add localization to `detailedFormat`. Where should locale configuration live, and how will tests pass two different locales without global mutation?
3. Replace `SummaryFormatter` with a `fun interface`. What contract clarity do you gain, and what ceremony do you add?
4. Keep the two formats in a `when` and compare the diff needed for a third format. At what point would you move the variation behind a strategy contract?
5. A policy makes a network call and can time out. Specify cancellation, failure, and retry behavior before injecting it.
6. A caller chooses a renderer from an HTTP request parameter. How would you map a safe user-facing enum to an allowed strategy rather than constructing arbitrary implementations?

## Review questions

1. What part of the context remains stable, and what behavior varies?
2. Who selects the behavior: caller, configuration, state transition, or runtime environment?
3. Is the function type sufficiently descriptive, or does the domain need a nominal interface?
4. Does a Kotlin `typealias` create a new runtime/type-system distinction?
5. Can tests substitute an implementation without mutating a global?
6. Which failures, side effects, resources, and lifecycle rules belong to the strategy contract?
7. Would a direct function or simple `when` be easier to understand?

## Key ideas

- Strategy encapsulates interchangeable behavior behind a contract used by a context.
- Kotlin function types and lambdas often express a small Strategy directly; a `typealias` is a name for an existing type, not a new nominal type.
- Interfaces or stateful strategy classes remain useful when behavior has identity, configuration, multiple operations, or a public extension boundary.
- Choose the smallest seam that isolates real change. A simple exhaustive `when` can be better than a hierarchy of classes.
- Strategy selection is caller/configuration-owned; State behavior follows current state and transition rules.
- The pattern does not automatically guarantee OCP, testability, authorization, thread safety, or a correct lifecycle.

## Further reading in this vault

- [[design-patterns-overview]] — choose a pattern by the changing contract and alternatives.
- [[state-pattern]] — behavior determined by current domain state.
- [[observer-pattern]] — subscriptions and event delivery, a different responsibility.
- [[kotlin-functional]] — function types, lambdas and higher-order functions.
- [[dry-kiss-yagni]] — avoid abstractions that do not isolate meaningful change.

## References

### Official Kotlin documentation

- Kotlin documentation: [Higher-order functions and lambdas](https://kotlinlang.org/docs/lambdas.html) describes first-class functions, function values and higher-order functions; [function types](https://kotlinlang.org/docs/lambdas.html#function-types) documents the function-type notation used by the examples.
- Kotlin documentation: [Functions](https://kotlinlang.org/docs/functions.html) covers function parameters and invocation.
- Kotlin documentation: [Type aliases](https://kotlinlang.org/docs/type-aliases.html) explicitly states that an alias does not create a new type.
- Kotlin documentation: [Interfaces](https://kotlinlang.org/docs/interfaces.html) describes interface contracts and members; [functional (SAM) interfaces](https://kotlinlang.org/docs/fun-interfaces.html) describes the Kotlin `fun interface` form and lambda conversion.
- Kotlin documentation: [Delegation](https://kotlinlang.org/docs/delegation.html) explains interface delegation via `by`, a related language feature rather than the Strategy selection rule.

### Further reading

- Gamma, Helm, Johnson, and Vlissides, *Design Patterns: Elements of Reusable Object-Oriented Software* (1994), for the classic Strategy participants and intent; the book text was not retrieved for this review.
- Norvig, “Design Patterns in Dynamic Languages” (1996), for a language-oriented discussion of pattern representations; the paper text was not retrieved here and no quotation or empirical claim is attributed to it.

*Technical and editorial review: 2026-11-06.*
