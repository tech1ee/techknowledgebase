---
title: "Refactoring Catalog: Techniques for Improving Code"
aliases:
  - Каталог рефакторингов: техники улучшения кода
created: 2026-02-19
modified: 2026-11-06
type: concept
tags:
  - topic/programming
  - topic/refactoring
  - topic/kotlin
related:
  - "[[code-smells]]"
  - "[[legacy-code-strategies]]"
  - "[[clean-code]]"
  - "[[solid-principles]]"
---

# Refactoring Catalog: Techniques for Improving Code

Refactoring changes a program's internal structure while preserving the behavior that callers and other observers rely on. It is a controlled way to make the next change easier: clarify a name, isolate a decision, move behavior beside the data it protects, or remove a needless indirection. It is not a synonym for rewriting a feature, fixing a defect, or changing architecture. Martin Fowler describes it as a series of small, behavior-preserving transformations whose cumulative design effect can be substantial; small steps reduce the risk and duration of an unsafe intermediate state. [Fowler's book overview](https://martinfowler.com/books/refactoring.html)

This page is a practical selection of techniques, not a complete or numbered reproduction of a book's catalog. Fowler's [online catalog](https://refactoring.com/catalog/) groups operations and includes alternative names. IDEs also use their own labels. The goal here is to help you choose a transformation, understand when it helps, and see where a familiar technique would change behavior or add complexity.

A code smell is a reason to investigate, not proof that a refactor is needed. First ask what change is hard, which behavior must stay stable, and what evidence would catch an accidental change. [[code-smells]] helps identify the pressure; [[legacy-code-strategies]] explains how to create a narrow safety net when tests are missing.

## The safe-change loop

A refactoring is behavior-preserving only relative to an agreed observation boundary. That boundary can include return values, exceptions, persisted state, emitted messages, ordering, timing constraints, public APIs, and interactions with other processes. A green test suite is useful evidence, not a mathematical proof that every possible observation is unchanged. Tests can be incomplete, and a test that repeats the implementation's assumptions may preserve the wrong behavior.

Keep a behavior change separate from a structural change when practical. If a requirement says that a fee should change, first make that product change explicit and test it; then restructure the result. Combining the two makes a failing test harder to explain and review.

```mermaid
flowchart LR
    A["Name the pressure and behavior"] --> B["Choose a small transformation"]
    B --> C["Run focused checks"]
    C --> D{"Same intended observations?"}
    D -- "Yes" --> E["Review diff and record checkpoint"]
    E --> A
    D -- "No or unclear" --> F["Restore, narrow, or revise the step"]
    F --> A
    G["Desired behavior change"] -. "track separately" .-> H["Specify and test the change"]
```

For a change with an adequate test suite, a practical loop is:

1. **State the reason.** For example, “discount policy is duplicated in two invoice paths,” not “this class feels bad.”
2. **Record important observations.** Include boundaries and failure cases, not just the happy path.
3. **Make one cohesive structural change.** Avoid mixing new requirements into the same diff.
4. **Run the smallest relevant checks, then the broader suite.** A passing unit test cannot replace an integration check when the boundary includes persistence or a remote API.
5. **Inspect the diff.** Look for changed defaults, evaluation order, null handling, exceptions, rounding, resource lifetime, and public signatures.
6. **Keep a reviewable checkpoint.** A commit is useful when it gives the team a clear restore point; not every keystroke needs its own commit.

When tests are absent or unreliable, do not pretend that an IDE command proves equivalence. Establish a characterization baseline around the behavior that must remain, or create a seam that allows the dependency to be observed. See [[legacy-code-strategies]] for choosing between a test, a seam, a wrapper, and a larger migration boundary.

## Choose by the change you want to make

| Pressure | Candidate technique | First question |
|---|---|---|
| A block has a distinct purpose or is difficult to name in context | Extract Function | Can the extracted function have a clear contract and few dependencies? |
| An expression hides a business meaning | Extract Variable | Does a name reveal the rule better than another helper call? |
| The same related arguments travel together | Introduce Parameter Object | Is this a real concept with a useful invariant or behavior? |
| A literal has policy or domain meaning | Replace Magic Literal with Symbolic Constant | Is the value actually stable, or is it configuration? |
| A decision is duplicated across operations | Decompose Conditional, then consider a closed type or strategy | Is the set of cases closed, and do cases own different behavior? |
| A calculation is repeated and its meaning belongs to a domain object | Replace Temp with Query or move the rule | Is recomputation cheap and stable? |
| A helper mostly formats public data from another type | Move Function; in Kotlin, an extension may be suitable | Is this presentation logic or an invariant the type must protect? |
| Creation intent is ambiguous or construction must validate | Introduce a Factory Function | Would a named constructor function improve the contract? |
| A loop hides a simple transformation | Replace Loop with Pipeline | Does the pipeline preserve order, laziness, and side-effect behavior? |
| An algorithm is hard to understand or unnecessarily slow | Substitute Algorithm | What observable details—especially tie-breaking—must remain? |

These are options, not prescriptions. A short `when` over a genuinely closed set can be clearer than a class hierarchy. A three-argument function is not automatically a design problem. A constant used once can still be valuable if it names a policy; a constant used many times can still be misleading if it hides configuration or units.

## Selected techniques

### 1. Extract Function

Extract a block when it has a meaningful purpose, can be named clearly, and has a manageable set of inputs and outputs. A comment such as “calculate the total” may indicate a useful boundary, but line count alone does not. The extracted function should explain *why* the work exists, not merely replace a block with a name that restates its syntax. Fowler’s [Extract Function](https://refactoring.com/catalog/extractFunction.html) entry describes the transformation and its motivation.

The executable example at the end of this note keeps invoice line calculation separate from orchestration. It also makes invalid quantities explicit. Extraction is less helpful when it creates a long parameter list, returns several loosely related values, or forces callers to understand implementation details. In those cases, first identify the true concept or leave the code together.

### 2. Extract Variable, then decide whether to extract a function

Give a complex expression a name when that name makes the rule easier to read or review. A variable can be better than a helper when the value is local and computed once. A function is a better boundary when the operation has a stable purpose, is reused, needs its own tests, or hides substantial work.

```kotlin
import java.time.LocalDate
import java.time.temporal.ChronoUnit

data class RenewalAccount(val isActive: Boolean, val expiresOn: LocalDate)

fun renewalIsDue(account: RenewalAccount, renewalDate: LocalDate): Boolean {
    val eligibleForRenewal = account.isActive && account.expiresOn <= renewalDate
    return eligibleForRenewal
}
```

Do not add names that merely repeat the expression, such as `val result = calculateResult()`. And do not extract every Boolean into a one-use helper if that makes the decision harder to see at the call site.

### 3. Introduce a Parameter Object

Group arguments only when they represent a coherent concept. The example uses a half-open date interval `[start, endExclusive)`: the start is included, the end is excluded. This convention makes adjacent ranges non-overlapping and makes the number of calendar days agree with the boundary model. It also validates the range once.

The phrase “more than two parameters” is not a useful rule by itself. Three unrelated values should not be bundled into an arbitrary bag. A parameter object earns its place when callers repeatedly pass the same group, when the group has an invariant, or when it can acquire meaningful behavior such as `contains` or `overlaps`. Kotlin's `data class` supplies value-oriented operations such as equality and `copy`, but it does not make a mutable object deeply immutable. Fowler describes the related [Introduce Parameter Object](https://refactoring.com/catalog/introduceParameterObject.html) transformation. [Kotlin data classes](https://kotlinlang.org/docs/data-classes.html)

### 4. Replace a Magic Literal with a Symbolic Constant

Name a literal when the name clarifies policy, units, or intent. `MAX_RETRY_ATTEMPTS` communicates more than `3`, while `GRAVITY_METERS_PER_SECOND_SQUARED` communicates more than `9.81`. A shared value is not automatically a constant: if it varies by deployment, customer, or date, model it as configuration or data instead of freezing it in source.

Prefer names that state units and boundary meaning. `TIMEOUT = 30` is weaker than `CONNECT_TIMEOUT_MILLIS = 30_000`. Avoid a bag of constants whose names do not explain the relationship or owner of the policy.

### 5. Move Function; use a Kotlin extension only for the right boundary

Move a function toward the data or behavior it naturally belongs to when doing so improves cohesion and protects an invariant. If a calculation determines whether an account may withdraw money, it usually belongs with the account's domain behavior, not in a display helper.

A formatter that reads a public immutable view can reasonably live outside the domain object. Kotlin extension functions can give such a helper call-site syntax like a member, but they do not actually modify the receiver class; extension resolution is static, and an extension cannot access the receiver's private members. Use extensions for presentation, mapping, and utilities—not to hide a rule that the type must enforce. [Kotlin extensions](https://kotlinlang.org/docs/extensions.html)

### 6. Replace Temp with Query—with a cost and stability check

A temporary value may be worth promoting to a query when it expresses a stable concept and multiple methods need the same rule. But a Kotlin computed property or function normally recomputes when called. Replacing a local value with a query can change performance, evaluation count, and even behavior if the computation is not pure.

Keep an ordinary local `val` when one calculation should happen once. Fowler’s [Replace Temp with Query](https://refactoring.com/catalog/replaceTempWithQuery.html) entry describes the structural move; the recomputation warning follows from the getter/function semantics in this example. Use a computed property for cheap, stable derived state. Caching introduces its own invalidation and lifetime rules; `by lazy` is not a universal performance fix. The distinction between `val` and a computed property is important: `val` means the reference cannot be reassigned, not that its getter is necessarily evaluated only once.

### 7. Decompose a Conditional

Name the condition and the meaningful branches when a decision has business meaning. Guard clauses can make exceptional cases visible before the ordinary path. Fowler’s [Decompose Conditional](https://refactoring.com/catalog/decomposeConditional.html) entry gives the corresponding catalog technique. Keep the decision in place if extracting it would scatter a simple rule across several files or obscure the relationship between the branches.

In the executable example, shipping logic validates weight before pricing and names the regional and express cases. The example is intentionally small: production pricing would likely need a versioned policy, currency rules, and boundary tests rather than more nested conditionals.

### 8. Replace Type Code with a Closed Type—or keep the `when`

A string such as `"email"` can be misspelled and may not carry the data required for that case. A sealed hierarchy makes a finite set of alternatives explicit, lets each variant carry the data it needs, and allows Kotlin to check an exhaustive `when`. Fowler catalogs [Replace Conditional with Polymorphism](https://refactoring.com/catalog/replaceConditionalWithPolymorphism.html) and [Replace Type Code with Subclasses](https://refactoring.com/catalog/replaceTypeCodeWithSubclasses.html) as related, distinct transformations. [Kotlin sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html)

This is valuable when the alternatives are truly closed and their data differs. It is not a reason to create a class for every label. If the set is open to plugins, a sealed hierarchy can make extension difficult; an interface plus an explicit registry may be a better boundary. If many operations need to switch over the same small closed set, a centralized `when` may be easier to navigate than methods on each subtype. Choose where the behavior belongs based on the change you expect.

### 9. Model absence honestly; use Null Object only for a real special case

Kotlin's nullable types and operators (`?.`, `?:`) make possible absence visible in a type. That is often the clearest model. A Null Object or a sealed `Guest`/`Registered` context can be useful when absence has stable domain behavior, such as a guest greeting. Fowler’s current catalog calls the related technique [Introduce Special Case](https://refactoring.com/catalog/introduceSpecialCase.html). [Kotlin null safety](https://kotlinlang.org/docs/null-safety.html)

Do not turn an unknown database record, authorization failure, or network error into a harmless guest object. Those are not the same state as “the caller is a guest.” A default value that conceals failure makes the code appear safer while losing information. Also avoid using Null Object just to remove a few `if` statements; the extra type and behavior need to improve the domain model.

### 10. Introduce a Factory Function when creation intent or validity matters

A named factory can make units, parsing, validation, or a choice among implementations explicit. In the example, `fromDegrees` states the coordinate units and rejects invalid ranges. Keep the constructor public when it is already clear and all values are valid; a factory that simply calls a constructor adds a hop without adding a contract. Fowler’s [Replace Constructor with Factory Function](https://refactoring.com/catalog/replaceConstructorWithFactoryFunction.html) entry discusses the transformation.

In Kotlin, a top-level function or a `companion object` function can act as a factory. `@JvmStatic` generates a Java-visible static bridge when Java call syntax is part of the API requirement; it is an interop decision, not a refactoring requirement. Kotlin's Java interop documentation describes the generated JVM signatures and relevant annotations. [Calling Kotlin from Java](https://kotlinlang.org/docs/java-to-kotlin-interop.html)

### 11. Replace a Loop with a Pipeline when the transformation reads more clearly

A sequence of `filter`, `map`, and `filterNot` can reveal a data transformation more clearly than a mutable accumulator. A collection pipeline is eager; a `Sequence` can defer intermediate work and may avoid temporary collections for large or short-circuiting chains. Laziness does not guarantee a speedup: it adds iterator overhead, and for small lists a direct collection pipeline or loop may be simpler. Fowler catalogs [Replace Loop with Pipeline](https://refactoring.com/catalog/replaceLoopWithPipeline.html); Kotlin documents both the lazy behavior and its potential overhead. [Kotlin sequences](https://kotlinlang.org/docs/sequences.html)

Preserve order and side-effect behavior. A pipeline is a poor fit when the loop has complex early exits, resource management, mutation, or several intertwined decisions. Do not turn a readable loop into a long chain merely to look functional.

### 12. Substitute Algorithm—and test tie-breaking

Replacing custom code with a standard library call can reduce the amount of code to maintain, but only if it preserves the contract. Fowler’s [Substitute Algorithm](https://refactoring.com/catalog/substituteAlgorithm.html) entry is the related transformation. In the earlier hand-written loop, the input list is scanned first, so `input.firstOrNull { it in preferred }` preserves input-order priority. A different, plausible rewrite—`preference.firstOrNull { it in input }`—makes the preference-list order win. If both `"Kent"` and `"Don"` are present, those two contracts return different names.

The lab includes both definitions of priority: “first preferred name present” and “first matching person in input order.” Choose one and test the tie. This is a small example of a broader rule: ordering, duplicate handling, stable sorting, error behavior, and complexity can all be part of observable behavior.

## Additional useful transformations

| Transformation | What it clarifies | Counterexample or caution |
|---|---|---|
| **Encapsulate a Collection** | A type controls valid updates and can return a defensive snapshot. | Kotlin's read-only `List` interface is not proof of deep immutability; callers may still hold a mutable alias. |
| **Split Variable** | Separate values with different meanings or lifetimes. | Do not split a value if the distinction is artificial and makes the flow harder to follow. |
| **Inline Function** | Remove a wrapper that contributes no name, contract, or extension point. | Keep a named function when its name explains intent, centralizes policy, or is a useful seam. |
| **Remove Dead Code** | Delete unreachable or unreferenced code after verifying its real consumers. | Search-based “unused” results can miss reflection, serialization, plugin lookup, generated code, scripts, or external clients. |
| **Change Function Declaration** | Rename, add/remove parameters, or reshape a signature coherently. | Public APIs, Java callers, reflection, binary compatibility, and serialized names may not be covered by local references. |

A collection boundary can make mutation rules explicit. The example returns a snapshot, so callers cannot mutate the internal list through the returned reference. It does not claim that the elements themselves are immutable.

## Runnable Kotlin/JVM lab

The following excerpts are also kept together in `RefactoringCatalogExamples.kt`. The file is built from the fenced Kotlin blocks in this note, in order, so the examples can be compiled and checked as a whole. The checks compare important boundaries and deliberately include a counterexample where changing an algorithm changes tie-breaking.

```kotlin
// 1. Extract Function: orchestration names the steps.
data class RefactorLine(val quantity: Int, val unitPriceCents: Long)

fun lineTotalCents(line: RefactorLine): Long {
    require(line.quantity >= 0) { "Quantity must not be negative" }
    require(line.unitPriceCents >= 0) { "Unit price must not be negative" }
    return Math.multiplyExact(line.quantity.toLong(), line.unitPriceCents)
}

fun invoiceTotalCents(lines: List<RefactorLine>): Long =
    lines.sumOf(::lineTotalCents)

// 2. Introduce Parameter Object: use one consistent half-open interval.
data class BillingPeriod(val start: LocalDate, val endExclusive: LocalDate) {
    init {
        require(!start.isAfter(endExclusive)) { "End must not precede start" }
    }

    operator fun contains(date: LocalDate): Boolean =
        !date.isBefore(start) && date.isBefore(endExclusive)

    fun overlaps(other: BillingPeriod): Boolean =
        start.isBefore(other.endExclusive) && other.start.isBefore(endExclusive)

    fun dayCount(): Long = ChronoUnit.DAYS.between(start, endExclusive)
}

// 3. Replace Magic Literal: name policy and its unit.
const val MAX_RETRY_ATTEMPTS = 3

fun mayRetry(completedAttempts: Int, failureIsRetryable: Boolean): Boolean =
    completedAttempts in 0 until MAX_RETRY_ATTEMPTS && failureIsRetryable

// 4. Move presentation logic to an extension without pretending it is a member.
data class ReceiptView(val orderId: String, val customerName: String, val totalCents: Long)

fun ReceiptView.formatForDisplay(): String =
    "Order " + orderId + " for " + customerName + ": " + totalCents + " cents"

// 5. Keep a one-time calculation local; expose a pure query when useful.
data class PriceLine(val quantity: Int, val unitPriceCents: Long)

fun PriceLine.subtotalCents(): Long {
    require(quantity >= 0 && unitPriceCents >= 0)
    return Math.multiplyExact(quantity.toLong(), unitPriceCents)
}

fun discountedTotalCents(line: PriceLine, discountBasisPoints: Int): Long {
    require(discountBasisPoints in 0..10_000)
    val subtotal = line.subtotalCents()
    val retainedBasisPoints = (10_000 - discountBasisPoints).toLong()
    return Math.multiplyExact(subtotal, retainedBasisPoints) / 10_000
}

// 6. Decompose a decision and make invalid input explicit.
data class ShippingRequest(val weightGrams: Int, val express: Boolean, val localRegion: Boolean)

fun shippingFeeCents(request: ShippingRequest): Long {
    require(request.weightGrams > 0) { "Weight must be positive" }
    val kilogramsRoundedUp = 1 + (request.weightGrams - 1) / 1_000
    return when {
        request.express && request.localRegion -> 700L + 120L * kilogramsRoundedUp
        request.express -> 1_000L + 200L * kilogramsRoundedUp
        request.localRegion -> 300L + 80L * kilogramsRoundedUp
        else -> 600L + 150L * kilogramsRoundedUp
    }
}

// 7. A closed type can carry variant-specific data and behavior.
sealed interface DeliveryPlan {
    fun quoteCents(weightGrams: Int): Long

    data object Pickup : DeliveryPlan {
        override fun quoteCents(weightGrams: Int): Long {
            require(weightGrams >= 0)
            return 0L
        }
    }

    data class Courier(val baseFeeCents: Long, val perKilogramCents: Long) : DeliveryPlan {
        init {
            require(baseFeeCents >= 0 && perKilogramCents >= 0)
        }

        override fun quoteCents(weightGrams: Int): Long {
            require(weightGrams > 0)
            val kilogramsRoundedUp = 1 + (weightGrams - 1) / 1_000
            val variableFee = Math.multiplyExact(perKilogramCents, kilogramsRoundedUp.toLong())
            return Math.addExact(baseFeeCents, variableFee)
        }
    }
}

fun deliveryLabel(plan: DeliveryPlan): String = when (plan) {
    DeliveryPlan.Pickup -> "pickup"
    is DeliveryPlan.Courier -> "courier"
}

// 8. Absence is a domain alternative only when the domain says so.
sealed interface Visitor {
    data object Guest : Visitor
    data class Registered(val displayName: String) : Visitor
}

fun greeting(visitor: Visitor): String = when (visitor) {
    Visitor.Guest -> "Welcome, guest."
    is Visitor.Registered -> "Welcome back, " + visitor.displayName + "."
}

// 9. Factory function makes units and validation visible.
class GeoCoordinate private constructor(val latitude: Double, val longitude: Double) {
    companion object {
        fun fromDegrees(latitude: Double, longitude: Double): GeoCoordinate {
            require(latitude.isFinite() && latitude in -90.0..90.0)
            require(longitude.isFinite() && longitude in -180.0..180.0)
            return GeoCoordinate(latitude, longitude)
        }

        fun fromRadians(latitude: Double, longitude: Double): GeoCoordinate =
            fromDegrees(Math.toDegrees(latitude), Math.toDegrees(longitude))
    }
}

// 10. Compare eager collection transforms with a lazy sequence.
data class DirectoryUser(val email: String, val active: Boolean)

fun activeEmails(users: List<DirectoryUser>): List<String> =
    users.filter { it.active }
        .map { it.email.trim().lowercase() }
        .filter { it.isNotEmpty() }

fun firstActiveEmail(users: List<DirectoryUser>): String? =
    users.asSequence()
        .filter { it.active }
        .map { it.email.trim().lowercase() }
        .firstOrNull { it.isNotEmpty() }

// 11. Preserve the explicitly chosen search priority.
fun firstPreferredPresent(input: List<String>, preference: List<String>): String? =
    preference.firstOrNull { it in input }

fun firstMatchingInput(input: List<String>, preference: Set<String>): String? =
    input.firstOrNull { it in preference }

// 12. Encapsulate mutation and return a defensive snapshot.
class Playlist(initialTracks: List<String>) {
    private val tracks = initialTracks.toMutableList()

    fun add(track: String) {
        require(track.isNotBlank())
        tracks.add(track)
    }

    fun snapshot(): List<String> = tracks.toList()
}
```

```kotlin
fun main() {
    check(renewalIsDue(RenewalAccount(true, LocalDate.parse("2026-04-01")), LocalDate.parse("2026-04-01")))
    check(!renewalIsDue(RenewalAccount(false, LocalDate.parse("2026-04-01")), LocalDate.parse("2026-04-01")))
    check(invoiceTotalCents(listOf(RefactorLine(2, 125), RefactorLine(1, 50))) == 300L)
    check(runCatching { lineTotalCents(RefactorLine(-1, 10)) }.isFailure)

    val april = BillingPeriod(LocalDate.parse("2026-04-01"), LocalDate.parse("2026-05-01"))
    val may = BillingPeriod(LocalDate.parse("2026-05-01"), LocalDate.parse("2026-06-01"))
    check(april.dayCount() == 30L)
    check(LocalDate.parse("2026-04-30") in april)
    check(LocalDate.parse("2026-05-01") !in april)
    check(!april.overlaps(may))
    check(runCatching { BillingPeriod(may.endExclusive, may.start) }.isFailure)

    check(mayRetry(0, true))
    check(mayRetry(2, true))
    check(!mayRetry(MAX_RETRY_ATTEMPTS, true))
    check(!mayRetry(-1, true))
    check(!mayRetry(0, false))
    check(ReceiptView("A-1", "Rin", 250).formatForDisplay() == "Order A-1 for Rin: 250 cents")

    check(discountedTotalCents(PriceLine(2, 500), 1_000) == 900L)
    check(shippingFeeCents(ShippingRequest(1_001, true, true)) == 940L)
    check(runCatching { shippingFeeCents(ShippingRequest(0, false, false)) }.isFailure)

    check(DeliveryPlan.Pickup.quoteCents(0) == 0L)
    check(DeliveryPlan.Courier(300, 100).quoteCents(1_001) == 500L)
    check(runCatching { DeliveryPlan.Courier(Long.MAX_VALUE, 1).quoteCents(1_001) }.isFailure)
    check(deliveryLabel(DeliveryPlan.Pickup) == "pickup")
    check(greeting(Visitor.Guest) == "Welcome, guest.")
    check(greeting(Visitor.Registered("Ari")) == "Welcome back, Ari.")

    check(GeoCoordinate.fromDegrees(37.7, -122.4).latitude == 37.7)
    check(kotlin.math.abs(GeoCoordinate.fromRadians(Math.PI / 2, 0.0).latitude - 90.0) < 1e-10)
    check(runCatching { GeoCoordinate.fromDegrees(91.0, 0.0) }.isFailure)

    val users = listOf(
        DirectoryUser(" SKIP@example.test ", false),
        DirectoryUser(" Keep@example.test ", true),
        DirectoryUser("  ", true)
    )
    check(activeEmails(users) == listOf("keep@example.test"))
    check(firstActiveEmail(users) == "keep@example.test")

    val input = listOf("Kent", "Don")
    val preference = listOf("Don", "John", "Kent")
    check(firstPreferredPresent(input, preference) == "Don")
    check(firstMatchingInput(input, preference.toSet()) == "Kent")

    val original = mutableListOf("one")
    val playlist = Playlist(original)
    original.add("outside mutation")
    val snapshot = playlist.snapshot()
    check(snapshot == listOf("one"))
    check(runCatching { (snapshot as MutableList<String>).add("mutated") }.isFailure)
    check(playlist.snapshot() == listOf("one"))

    println("Refactoring catalog lab passed 34 assertions")
}
```

## Apply transformations without turning them into a risk ranking

There is no universal ladder from “safe” to “dangerous.” A rename can break a serialized field name or a reflective lookup; a class extraction can be trivial when a compiler and tests reveal every use. Estimate the risk at the actual boundary: public API, persistent schema, network contract, concurrency, generated code, or unknown callers.

Use this sequence as a checklist, not as a claim that every change has the same risk:

```mermaid
flowchart LR
    A["Name the difficult future change"] --> B["Define what must stay observable"]
    B --> C{"Where is the pressure?"}
    C -->|"one local block"| D["Extract, rename, or decompose"]
    C -->|"data and behavior are split"| E["Move behavior or introduce a value object"]
    C -->|"closed set of variants"| F["Compare an exhaustive when with a sealed type"]
    C -->|"algorithm is hard to trust"| G["Substitute only after checking order and errors"]
    D --> H["Run checks and inspect the boundary"]
    E --> H
    F --> H
    G --> H
```

This order is deliberately different from a fixed four-level recipe. The right first step depends on how behavior can be observed. A mechanical IDE operation can update references, but it cannot know that an external client depends on a method name, that a database migration must be coordinated, or that a loop's order was a business rule. IntelliJ IDEA documents automated refactorings and previews; use the operation that matches the editor and keymap you have, and inspect its preview rather than relying on memorized shortcuts. [IntelliJ IDEA refactoring documentation](https://www.jetbrains.com/help/idea/refactoring-source-code.html)

## Common mistakes and counterexamples

- **“A method is over 20 lines, so extract it.”** Length is not a behavioral diagnosis. A compact but tangled decision may need a name; a longer linear algorithm may be clearer together.
- **“Repeated parameters must become a data class.”** Do it when they form a concept or contract. Do not bundle unrelated values merely to shorten a signature.
- **“Every repeated `when` should become polymorphism.”** If the alternatives are closed and operations are naturally centralized, an exhaustive `when` may make the whole decision easier to review. If extension is open, forcing a sealed hierarchy can be harmful.
- **“Replace all nulls with Null Objects.”** This can erase the distinction between absence, invalid state, lookup failure, and a legitimate default.
- **“A pipeline is more functional, therefore faster.”** Eager collection operators allocate intermediate collections; sequences trade those allocations for iterator machinery. Measure the relevant workload if performance matters.
- **“The standard-library algorithm is equivalent.”** It may change priority, duplicate handling, exception behavior, or stability. Write a test for the contract, not just the typical input.
- **“Green tests prove equivalence.”** Tests establish evidence over their inputs and oracles. Review untested boundaries and environment-dependent behavior.
- **“One commit per refactor is mandatory.”** Keep changes small and reviewable. The right checkpoint depends on the team's workflow; the important thing is that a structural change can be isolated from a product behavior change.

## Questions for review and practice

1. **What is the difference between extracting a variable and extracting a function?** A variable names one evaluated value in its current scope. A function names an operation and establishes a callable boundary. Choose based on meaning, reuse, dependency surface, and evaluation cost.
2. **When should formatting move to an extension, and when should a rule move into the class?** A formatter may read the public view and stay outside. A rule that protects the object's valid state or domain invariant belongs behind that object's boundary.
3. **Why can Replace Temp with Query change behavior?** It may recompute a value, call a dependency more often, observe changed state, or repeat side effects. Check purity, stability, and cost.
4. **When is a factory function useful?** When its name communicates units or intent, when it must validate, or when there are meaningful creation routes. Otherwise a plain constructor is simpler.
5. **What should be checked before deleting a function that appears unused?** Call sites across modules, reflection, serializers, generated code, plugins, scripts, Java callers, binary compatibility, and external API consumers.
6. **What happens when a search loop is rewritten as a collection operation?** State exactly which collection order wins, how duplicates are handled, and whether the operation short-circuits. The two final functions in the lab intentionally return different answers for one tied input.

## Where to go next

| Direction | Note | Why |
|---|---|---|
| Recognize pressure | [[code-smells]] | Treat smells as hypotheses and connect them to a real maintenance cost. |
| Work with uncertain behavior | [[legacy-code-strategies]] | Create characterization checks and seams before larger changes. |
| Guide design choices | [[clean-code]] | Discuss names, functions, boundaries, and trade-offs without turning heuristics into laws. |
| Connect refactoring to patterns | [[design-patterns-overview]] | Compare structural techniques with patterns that may emerge from repeated design pressure. |

## Sources and further reading

- Martin Fowler, [*Refactoring: Improving the Design of Existing Code*, second edition](https://martinfowler.com/books/refactoring.html). The author describes the small-step, behavior-preserving process and the book's examples.
- Martin Fowler, [online catalog of refactorings](https://refactoring.com/catalog/). Names and summaries vary by edition and catalog organization; this note does not assert a fixed total count.
- JetBrains, [Code Refactoring in IntelliJ IDEA](https://www.jetbrains.com/help/idea/refactoring-source-code.html). IDE operation and preview behavior; key bindings depend on the active keymap/version.
- Kotlin documentation: [data classes](https://kotlinlang.org/docs/data-classes.html), [sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html), [extensions](https://kotlinlang.org/docs/extensions.html), [null safety](https://kotlinlang.org/docs/null-safety.html), [sequences](https://kotlinlang.org/docs/sequences.html), [properties](https://kotlinlang.org/docs/properties.html), [functions](https://kotlinlang.org/docs/functions.html), and [calling Kotlin from Java](https://kotlinlang.org/docs/java-to-kotlin-interop.html). These support language and interop details, not the claim that a particular design is always preferable.
- William Opdyke, *Refactoring Object-Oriented Frameworks*, PhD dissertation, University of Illinois at Urbana–Champaign, 1992; bibliographic and historical reading, not a substitute for a modern transformation contract.

*Technical sources checked: 2026-11-06. The examples are standard-library teaching code, not a production pricing, date, delivery, or API design.*

