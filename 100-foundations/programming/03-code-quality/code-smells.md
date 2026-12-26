---
title: "Code smells: signals for design investigation"
created: 2026-02-19
modified: 2026-11-06
aliases:
  - "Code Smells: распознавание запахов кода"
type: concept
tags:
  - topic/programming
  - topic/code-quality
  - topic/kotlin
related:
  - "[[refactoring-catalog]]"
  - "[[legacy-code-strategies]]"
  - "[[clean-code]]"
  - "[[solid-principles]]"
---

# Code smells: signals for design investigation

A change that should take five minutes takes an afternoon. A small rule must be edited in several places, and each edit risks leaving one path behind. Those experiences are useful clues about design, but they do not prove that a particular class is “bad.” A **code smell** is a visible hint that a design may be making change harder. Martin Fowler’s short definition deliberately leaves room for judgment: a smell often points toward a deeper problem, yet some long methods and data-only objects are entirely reasonable in context.[^fowler-smell]

A smell is not a runtime failure, a security finding, or a measurable defect by itself. A bug means behavior is wrong for some input or state. A smell suggests a question: *what cost or risk does this structure create here?* A linter can flag a pattern or threshold; it cannot decide whether the design is harmful to this team and system.

This chapter assumes you can read basic functions, classes, and tests. The goal is not to memorize a canonical list or remove every warning. It is to connect an observable symptom to the behavior of the codebase, then make the smallest justified change while preserving behavior. The companion [[refactoring-catalog]] describes named transformations; [[legacy-code-strategies]] discusses how to make such changes when tests or boundaries are weak.

## A practical investigation loop

1. **Notice a repeated cost.** Examples include changing the same rule in several files, needing a large setup to test one branch, or repeatedly reading unrelated details to understand one operation.
2. **Describe the symptom without diagnosing it yet.** “This function is 70 lines” is an observation. “It has several independent policies that change for different reasons” is a design hypothesis.
3. **Inspect actual use and change history.** Ask which edits arrive together, which responsibilities vary independently, whether the code is stable, and whether the apparent duplication is accidental or represents different domain rules.
4. **Choose no change or one small refactoring.** Extract a function, move behavior, introduce a type, consolidate a rule, or remove genuinely dead code. Do not create a framework merely to make the diagram look cleaner.
5. **Verify behavior and compare the result.** Run focused tests, inspect the diff, and check whether the original change now has a clearer home. A passing test suite reduces risk; it does not prove that the new design is universally better.

```mermaid
flowchart TD
    A[Notice a repeated maintenance cost] --> B[Describe the observable symptom]
    B --> C[Inspect callers tests and change history]
    C --> D{Is a design problem causing the cost?}
    D -->|No or unclear| E[Keep the code and record the question]
    D -->|Yes| F[Choose one behavior-preserving refactoring]
    F --> G[Run tests and inspect the diff]
    G --> H{Did the change improve the stated cost?}
    H -->|No| I[Revert or try a smaller change]
    H -->|Yes| J[Keep the change and update tests or docs]
```

## Common signals and possible responses

This is a working selection, not a complete taxonomy. Names and groupings vary among books and tools. Fowler’s online catalog is useful because it describes refactorings as individual transformations rather than promising one universal cure for each smell.[^catalog]

| Smell or signal | Question that tests the diagnosis | Possible response and a useful counterexample |
|---|---|---|
| **Long Method / Large Class**: unrelated decisions or responsibilities accumulate in one unit | Do its parts change for independent reasons, or is the sequence itself important? | Extract a function or move a cohesive responsibility. A long, ordered protocol may be easier to audit in one place; a large generated or cohesive file is not necessarily a design problem. |
| **Long Parameter List / Data Clumps**: several values repeatedly travel together | Do these values describe one concept, have shared rules, or recur as a stable group? | Introduce a parameter object when it models a real request or invariant. Named arguments improve call-site readability but do not make unrelated inputs cohesive. |
| **Primitive Obsession**: strings or numbers carry distinct domain meaning at important boundaries | Could callers confuse these values or construct invalid states? | Use an enum or domain type when it prevents a real mistake. A one-off local string may need no wrapper, and a wrapper still needs careful validation at external boundaries. |
| **Duplicate Code**: similar logic must change together to preserve one rule | Is it truly the same policy, or only similar syntax that represents different rules? | Extract or centralize shared behavior when the reasons for change match. Keep separate policies separate when they are expected to evolve independently. |
| **Repeated Switch / Conditional Policy**: the same closed set of cases is interpreted in several places | When a case is added, must every operation stay consistent? Is the set actually closed? | Centralize policy or model closed alternatives with an exhaustive match. A small local conditional is often clearer; an open plugin set should not be forced into a closed hierarchy. |
| **Refused Bequest**: a subtype inherits operations it cannot meaningfully support | Does the subtype violate the contract clients rely on, or is the interface simply too broad? | Split capabilities or prefer composition where it clarifies the contract. A subtype-specific restriction is not automatically wrong if the contract explicitly allows it. |
| **Parallel Inheritance Hierarchies**: adding one variant repeatedly requires a matching class in another hierarchy | Are the paired types representing one relationship that changes together? | Put the varying behavior behind one stable abstraction or use composition. Separate hierarchies may be intentional when their lifecycles differ. |
| **Divergent Change**: one unit is edited for several unrelated reasons | Are those reasons truly independent, with different owners and tests? | Split responsibilities only at an understandable boundary. A cohesive module can legitimately change for several related requirements. |
| **Shotgun Surgery**: one kind of change requires edits across many units | Is one rule or mapping scattered without a clear owner? | Consolidate the behavior or make the boundary explicit. Schema migrations, generated code, and cross-layer API changes may legitimately touch many files. |
| **Feature Envy / Message Chain**: behavior reads through many details owned elsewhere, or clients traverse `a.b.c.d` | Does the current owner know too much about another object's representation? Would moving behavior reduce knowledge without harming a layer boundary? | Move behavior or expose a focused operation when ownership is genuinely wrong. A reporting adapter may properly read several public fields; a chain can be acceptable in a deliberate query or fluent API. |
| **Middle Man**: a wrapper forwards calls without adding a meaningful contract | Does the wrapper enforce authorization, retries, transaction scope, compatibility, or another responsibility? | Remove a pointless forwarding layer. Keep one that adds a stable boundary, policy, or lifecycle. A percentage-of-forwarded-methods threshold cannot decide this. |
| **Lazy Class / Speculative Generality**: a unit or abstraction has little current responsibility and exists mainly for a hypothetical future | Does the abstraction reduce a current coupling or improve a current substitution point? | Inline or remove after checking API compatibility and usage. Keep a small interface when it is an intentional extension point or a boundary owned by another module. |
| **Dead Code**: unreachable branches, unused private functions, or obsolete commented-out implementations | Is it truly unreachable and unsupported, including reflection, generated use, plugins, or external callers? | Confirm usage and compatibility, then delete; version control preserves history. Public extension points may not show internal call sites. |
| **Comments as a smell**: comments repeat visible syntax or compensate for unclear names | Is the comment redundant, or does it preserve a reason the code cannot show? | Improve opaque names and structure, but retain rationale, safety assumptions, workarounds, and public contracts. Comments are not a smell by themselves. |

Two frequently confused change patterns illustrate the causal approach. **Divergent change** means one unit is modified for several unrelated reasons. **Shotgun surgery** means one kind of change forces edits across many units. The first may call for separating responsibilities; the second may call for consolidating ownership. Neither diagnosis follows from a file count alone: a deliberate API migration can touch many files, and a cohesive module can legitimately respond to several related changes.

## Refactor the cause, not the metric

A line threshold is a prompt for inspection, not a universal boundary. A 40-line function can be easy to follow if it expresses one cohesive algorithm; a 12-line function can be difficult if it hides a policy decision behind vague names. The same is true of parameter counts, nesting depth, fields, and methods. Tool thresholds are configuration choices, not laws of software design.

Suppose a function both chooses which tasks are active and computes their estimate. If the selection rule is independently meaningful, extracting that rule can improve naming, reuse, and testing. If the extracted function is called once and merely renames a single obvious expression, the change may add navigation without reducing complexity.

```kotlin
data class Task(val title: String, val isOpen: Boolean, val estimateHours: Int)

// Before: filtering policy is hidden inside the calculation.
fun openEstimateBefore(tasks: List<Task>): Int =
    tasks.filter { it.isOpen }.sumOf { it.estimateHours }
```

```kotlin
// After: the rule now has a name that other code can share and test.
fun openTasks(tasks: List<Task>): List<Task> = tasks.filter(Task::isOpen)

fun openEstimate(tasks: List<Task>): Int =
    openTasks(tasks).sumOf(Task::estimateHours)
```

This extraction is useful only if “open task” is a meaningful shared rule or separate test boundary. If the filter is trivial and local, the first version may be preferable. Refactoring is a design choice whose outcome should be judged against a stated cost, not the number of methods created.[^catalog]

## Kotlin types help, but they do not choose the design

Kotlin’s `data class` generates methods such as equality, hashing, string representation, destructuring components, and copying from properties in the primary constructor. That makes a data carrier concise; it does not decide whether the properties form one concept, validate domain rules, or belong together.[^data-classes]

```kotlin
data class DateRange(val startYear: Int, val endYear: Int) {
    init {
        require(startYear <= endYear) { "The range must not be reversed" }
    }
}

enum class ReportFormat { TEXT, HTML }

data class ReportOptions(
    val range: DateRange,
    val format: ReportFormat = ReportFormat.TEXT,
    val includeArchived: Boolean = false
)

fun describe(options: ReportOptions): String =
    "${options.format}: ${options.range.startYear}–${options.range.endYear}"
```

Here `ReportOptions` is a plausible parameter object because the values describe one report request and the date range has its own invariant. Named arguments and defaults make Kotlin calls easier to read and can remove repetitive overloads, but they do not fix unrelated parameters, invalid combinations, or a function with too many responsibilities.[^functions]

A `value class` can give a wrapped value a distinct Kotlin type and may be represented using its underlying value in supported contexts. Boxing and representation depend on context and backend, so “zero overhead” is too broad as a performance promise. A value class can validate at construction, but persistence, Java interop, deserialization, and other construction paths still need deliberate validation.[^value-classes]

```kotlin
@JvmInline
value class UserId(val value: Long) {
    init { require(value > 0) }
}

@JvmInline
value class InvoiceId(val value: Long) {
    init { require(value > 0) }
}

data class Invoice(val id: InvoiceId, val owner: UserId)
```

Now the compiler can reject accidentally passing an `InvoiceId` where a `UserId` is expected, while both still use a `Long` representation in many compiled call sites. A type alias would only provide another name for the same type. This distinction is useful when the semantic difference matters; wrapping every primitive can create ceremony without protecting a meaningful invariant.[^value-classes]

A sealed hierarchy with an exhaustive `when` is useful when a set of alternatives is intentionally closed and each case needs its own data.[^sealed] It does **not** automatically replace every conditional: a small conditional can remain clearer, and independently deployable or plugin-defined cases may require an open design. Likewise, a function type can represent a simple behavior parameter; a named interface can be clearer when the abstraction has identity, several operations, lifecycle, documentation, or a meaningful public contract. Choose the representation from the need, not from a rule that one language feature “kills” a smell.

```kotlin
sealed interface Delivery

data object StandardDelivery : Delivery
data class InternationalDelivery(val country: String) : Delivery

fun deliveryLabel(delivery: Delivery): String = when (delivery) {
    StandardDelivery -> "Standard"
    is InternationalDelivery -> "International to ${delivery.country}"
}
```

The `when` is exhaustive for this sealed type. That helps when adding a case to a closed model, but it is a poor fit if new cases must be supplied by independent modules or plugins.

Kotlin extension functions have member-like call syntax, but dispatch is static: the selected extension is based on the declared receiver type at compile time. An extension does not add a true member to the receiver or grant access to its private state. It can organize a transformation using public APIs; it cannot repair poor ownership just by moving the code to another file.[^extensions]

## What a tool can and cannot tell you

Static analyzers are useful for repeatable mechanical checks: complexity, unused private declarations, formatting, suspicious constructs, and project-specific limits. Their rules and defaults change by tool and version, and many are configurable. If a team adopts Detekt or an IDE inspection, pin the tool version and inspect that version’s current rule documentation and configuration before publishing exact names or thresholds. A finding is evidence to review, not an automatic instruction to refactor.

Tests have a different role. A focused characterization test can preserve existing behavior while code moves. A type checker can prevent some invalid combinations. Neither proves that the chosen abstraction matches the domain. Pair automated checks with review questions:

- Can a maintainer explain the rule and its owner without tracing unrelated files?
- Do changes that should travel together share a clear boundary?
- Are callers simpler, or did the refactoring merely move indirection elsewhere?
- Does the test describe observable behavior rather than mirror private implementation details?
- Is the abstraction used now, or is it speculative machinery for a hypothetical future?

## Counterexamples: code that looks suspicious but may be sound

- A long method can be an auditable, ordered protocol where extracting steps would hide important sequencing.
- A data-only class is often exactly right for a DTO, database row, event payload, or immutable result. Moving behavior into it may violate a layer boundary.
- Repeated-looking code may encode policies that are expected to evolve differently. Premature deduplication can couple them.
- A middle layer may deliberately enforce authorization, rate limits, retries, or transaction scope. Delegation is not pointless when the wrapper adds an important contract.
- An `else` branch may be intentional for forward compatibility when reading values from an external system. Exhaustiveness and resilience have different goals.
- A comment can preserve the reason for a workaround that the code alone cannot explain. The smell is stale or redundant commentary, not commentary itself.

## Check your understanding

<details>
<summary>1. How is a smell different from a bug?</summary>

A bug is incorrect behavior for some supported input or state. A smell is a clue that the structure may make understanding or change costly. A smell can exist without a bug, and a suspicious structure may be harmless in its context.
</details>

<details>
<summary>2. Do Kotlin data or value classes automatically remove primitive obsession?</summary>

No. A data class provides generated data-oriented operations; it does not create a domain concept or validate it automatically. A value class can distinguish one wrapped type from another and may avoid a wrapper allocation in supported representations, but performance and validation depend on the boundary and use case. Use a distinct type when it makes an invalid mix-up harder or expresses a meaningful invariant.
</details>

<details>
<summary>3. Do named arguments solve a long parameter list?</summary>

They can make a call’s values easier to identify, and defaults can remove repetitive overloads. They do not establish that the parameters belong together. Introduce a parameter object when the values form a coherent concept with shared rules or lifecycle, not merely to hide a long signature.
</details>

<details>
<summary>4. When is an extension function an appropriate home for behavior?</summary>

When it expresses a useful operation through the receiver’s public API and does not need to own or mutate hidden state. Its receiver-like syntax does not make it a member or change static dispatch. If the behavior belongs to the object’s invariant, prefer a real member or another explicit owner.
</details>

<details>
<summary>5. Should every comment that explains “what” be removed?</summary>

No. A redundant comment may signal that names or structure could improve. Comments that explain why a constraint exists, document an external contract, or preserve a non-obvious safety assumption can be essential.
</details>

## Further reading

- [[refactoring-catalog]] — small, named behavior-preserving transformations.
- [[legacy-code-strategies]] — characterization and safe change in code with weak tests.
- [[clean-code]] — readability and maintainability discussions; treat heuristics as context-dependent.
- [[solid-principles]] — responsibility and dependency heuristics, not a checklist to apply mechanically.
- Martin Fowler, [“Code Smell”](https://martinfowler.com/bliki/CodeSmell.html) — why a smell is an indication to investigate rather than proof of a problem.[^fowler-smell]
- Martin Fowler, [Refactoring catalog](https://refactoring.com/catalog/) — examples of transformations including Extract Function, Introduce Parameter Object, Replace Primitive with Object, and Remove Dead Code.[^catalog]
- [Kotlin data classes](https://kotlinlang.org/docs/data-classes.html), [value classes](https://kotlinlang.org/docs/inline-classes.html), [functions](https://kotlinlang.org/docs/functions.html), [extension functions](https://kotlinlang.org/docs/extensions.html), and [sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html) — language behavior referenced above.

[^fowler-smell]: Fowler explains that smells are quick-to-spot signals that may indicate deeper problems; they are not inherently bad, and the underlying design must be examined.
[^catalog]: The online catalog groups individual refactorings and explains their steps. A named transformation is a tool, not proof that it is right in every case.
[^data-classes]: The Kotlin documentation specifies which functions are generated and which primary-constructor properties participate. Data syntax does not enforce arbitrary domain invariants.
[^value-classes]: Kotlin documents distinct typing compared with type aliases and context-dependent runtime representation. The chapter avoids treating representation as a universal performance guarantee.
[^functions]: The Kotlin functions guide documents named arguments and defaults as call-site and overload conveniences; those features do not change the domain meaning of a signature.
[^extensions]: Kotlin documents extension dispatch as static with respect to the declared receiver type; extensions do not modify the receiver class.
[^sealed]: Kotlin documents that sealed direct subclasses/implementations are restricted to the relevant package and module, and that a `when` can be exhaustive over the known hierarchy. That is useful for a closed model; it does not establish that an open plugin boundary should be closed.
