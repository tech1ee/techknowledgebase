---
title: "DRY, KISS, and YAGNI: Choosing the Smallest Design That Fits"
aliases:
  - "DRY, KISS, YAGNI: мета-принципы проектирования"
created: 2026-02-19
modified: 2026-11-01
type: concept
status: published
tags:
  - topic/programming
  - topic/design
  - topic/kotlin
related:
  - "[[clean-code]]"
  - "[[solid-principles]]"
  - "[[code-smells]]"
  - "[[composition-vs-inheritance]]"
  - "[[coupling-cohesion]]"
prerequisites:
  - "[[code-explained-from-zero]]"
  - "[[clean-code]]"
  - "[[coupling-cohesion]]"
reading_time: 17
difficulty: 3
---

# DRY, KISS, and YAGNI: Choosing the Smallest Design That Fits

DRY, KISS, and YAGNI are useful questions to ask while code is changing. They are not laws, numerical quality scores, or a recipe to remove every repeated line. A team can apply all three well and still choose different designs, because requirements, risks, and ownership differ.

- **DRY** asks whether one fact or rule has several sources of truth.
- **KISS** asks whether the design is harder to understand or operate than its actual requirements demand.
- **YAGNI** asks whether a proposed capability solves a need the team has evidence for now.

The three overlap, but they inspect different costs. Repeating a stable business rule can make it drift. Extracting similar-looking code can hide two policies behind a complicated abstraction. Adding speculative extension points can increase the number of concepts every reader must learn before a second use exists. The goal is not “the fewest lines.” It is a design whose dependencies and choices are understandable, whose important knowledge has a clear owner, and whose complexity pays for a real requirement.

The examples in [[DesignHeuristicsExamples.kt|the runnable Kotlin module]] are small in-memory models. Its [checker](../../cs-fundamentals/examples/check_design_heuristics.py) compiles every published Kotlin excerpt with warnings as errors and checks representative behavior. The numeric examples use integer minor units and checked arithmetic where shown; they are teaching code, not a payment library or a performance benchmark.

```mermaid
flowchart LR
  requirement[Describe the change or need] --> knowledge[DRY: which fact must stay consistent?]
  requirement --> comprehension[KISS: what is the clearest working design?]
  requirement --> evidence[YAGNI: which capability is needed now?]
  knowledge --> decision[Choose an explicit, proportionate boundary]
  comprehension --> decision
  evidence --> decision
  decision --> feedback[Observe the next real change]
  feedback --> knowledge
```

## DRY: keep one authoritative source for a fact

Andrew Hunt and David Thomas use DRY for knowledge that should have one authoritative representation in a system. That definition is narrower and more useful than “never write the same code twice.” Two expressions can be identical while expressing separate rules. Conversely, one rule can be duplicated in different-looking code, configuration, documentation, tests, and database constraints.

Ask what the repeated parts mean before extracting them:

| Situation | Usually the important question | Likely direction |
|---|---|---|
| A tax rate is copied into several independent call sites | Do these places implement one tax policy? | Give the policy one explicit owner and let callers use it |
| Two fees both currently multiply by ten percent | Are they governed by one business decision or two? | Keep independent rules separate unless the owner says they change together |
| Similar parsing code appears at several API boundaries | Does each boundary have a distinct schema or invariant? | Share the stable transformation; keep boundary-specific validation visible |
| The same fact appears in code and a manually maintained runbook | Which artifact is authoritative, and can the other be generated or checked? | Make the source of truth explicit |

A single policy can be expressed once and reused without making callers depend on a generic “everything calculator”:

```kotlin
data class TaxPolicy(val basisPoints: Int) {
    init { require(basisPoints in 0..10_000) }
}

fun taxAmount(subtotalMinor: Long, policy: TaxPolicy): Long {
    require(subtotalMinor >= 0)
    return Math.multiplyExact(subtotalMinor, policy.basisPoints.toLong()) / 10_000L
}

fun orderTax(subtotalMinor: Long, policy: TaxPolicy) = taxAmount(subtotalMinor, policy)
fun invoiceTax(subtotalMinor: Long, policy: TaxPolicy) = taxAmount(subtotalMinor, policy)
```

Here `basisPoints` is the shared policy value: `850` means 8.5 percent. The two public functions can retain domain-specific names, while one function owns the arithmetic. The integer division truncates fractional minor units. Real tax calculations must define rounding and may depend on jurisdiction, date, exemptions, currency and audit requirements; this example deliberately handles none of those.

Now compare shipping fees and service fees. Their arithmetic may happen to match today but the policy owners may change them independently:

```kotlin
fun shippingFee(subtotalMinor: Long): Long = subtotalMinor / 10L
fun serviceFee(subtotalMinor: Long): Long = subtotalMinor / 10L
```

Combining these into `tenPercentFee(kind, amount)` would make the shared percentage look like one piece of knowledge when there are actually two decisions. If a later rule changes shipping to 12 percent and service to 8 percent, the separate names already expose that independence. Identical code is evidence to inspect, not proof that two concepts should share one abstraction.

### Abstractions should follow a stable relationship

A premature abstraction often begins with duplicated lines. A new case then almost fits; flags, nullable parameters and special cases accumulate; the shared function becomes harder to reason about than the original code. Sandi Metz's essay on the wrong abstraction explores this failure mode; the short phrase “Duplication is far cheaper than the wrong abstraction” is a warning about that trade-off, not a measured cost law. Kent C. Dodds describes a related practice as **AHA: Avoid Hasty Abstractions**.

Before extracting, compare the callers and their change history:

1. Do they represent the same domain rule, or only the same current syntax?
2. Would they be expected to change together when the requirement changes?
3. Can the abstraction name its contract without exposing a collection of caller-specific flags?
4. Does it reduce the knowledge readers need, or merely move code to another file?
5. Is there already a boundary with an owner, such as a policy, parser, schema or shared component?

There is no universal “wait until the third copy” rule. A team may use a count as a prompt to review an abstraction, but two uses can already share a known invariant, and three similar blocks can still encode independent policies. Start from evidence about meaning and ownership rather than treating a repetition count as proof.

## KISS: prefer a comprehensible path through the design

“KISS” is a shorthand for keeping a system as simple as its real constraints allow. In this chapter it is a design heuristic, not a historical quotation or a claim that one metric defines simplicity. **Simple** does not mean shortest, cleverest, least abstract, or easiest for the author who already knows every hidden assumption.

A useful design makes the normal path and important failure cases easy to find. That may require an explicit type, a boundary, or a few extra lines. A compact function with six boolean switches can expose dozens of behavior combinations and leave callers guessing which combinations are valid. A slightly longer function with named cases may be easier to use correctly.

Kotlin's `when` expression is one tool for expressing a closed choice directly. Here the compiler can require the two response cases to be considered:

```kotlin
enum class ResponseClass { SUCCESS, CLIENT_ERROR, SERVER_ERROR }

fun responseClass(code: Int): ResponseClass = when (code) {
    in 200..299 -> ResponseClass.SUCCESS
    in 400..499 -> ResponseClass.CLIENT_ERROR
    else -> ResponseClass.SERVER_ERROR
}
```

The function documents its policy in one place. It still makes a simplifying assumption: every code outside the two listed ranges is classified as a server error. If the domain distinguishes redirects, rate limits, or unknown values, the type and mapping should express those requirements instead of pretending the example is universal.

Kotlin's data classes, null-safe operators, named arguments and standard collection functions can reduce ceremony. Language features do not decide whether a class is cohesive or whether a caller understands the result. `when` is exhaustive for suitable closed sets such as enums and sealed hierarchies; it does not make an open interface closed. Use language features to make a model clearer, not to claim that the language has solved the design question.

### Metrics can point to code worth reading; they cannot certify simplicity

A cyclomatic-complexity count summarizes control-flow branches under a particular counting method. Nesting, function length, parameter count and dependency count are also useful inspection signals. None measures the whole mental model, domain difficulty, operational risk, readability for a particular team, or correctness.

The current detekt documentation includes configurable complexity rules and explains their options. A repository may set a threshold in configuration and run the analyzer in CI. That gives the team a consistent warning mechanism; it does not turn the threshold into a universal “simple enough” boundary. A low score can describe an obscure one-line expression, while a higher score can reflect several legitimate business cases that deserve explicit handling.

When an analyzer reports a threshold, inspect the function's cases and contract. Consider naming branches, splitting independent policies, or documenting an invariant. Do not split code solely to satisfy a number if doing so hides the behavior across unrelated files. This connects to [[clean-code]] and [[coupling-cohesion]]: local readability, cohesion and dependency direction are related questions, but no single counter replaces judgment.

## YAGNI: defer capabilities that have no present requirement

**YAGNI** expands to “You Aren't Gonna Need It.” Martin Fowler describes it as an XP mantra that is also used more broadly in agile teams. Applied carefully, it discourages implementing a capability solely because it might someday be useful. It does not mean ignoring requirements that are already known, removing tests, refusing refactoring, or pretending future compatibility has no cost.

Suppose a screen currently needs names in alphabetical order. The standard library already provides that behavior:

```kotlin
fun alphabetize(names: List<String>): List<String> = names.sorted()
```

There is no present requirement for plugin-loaded comparators, locale-aware collation, multiple sorting strategies or runtime policy selection. Adding a generic strategy interface now creates another type and construction path to explain. If the product later requires locale-aware ordering, that requirement provides a reason to add a comparator or a more specific ordering policy. The new abstraction should then express the real behavior rather than the imagined list of all future behaviors.

This is not a rule to reject an interface whenever only one production implementation exists. An interface can already be justified by an external protocol, a domain-owned port, a test seam, independent release ownership or a security boundary. The question is whether the boundary solves a current design need and has a coherent contract, not how many classes implement it today.

Likewise, a planned future feature can be a real current requirement when an irreversible decision must be made now. Data retention, migration compatibility, public API versioning and regulatory constraints may make “we will handle it later” expensive or unsafe. YAGNI argues against speculative implementation; it does not excuse skipping risk analysis or delaying a known obligation.

```mermaid
flowchart TD
  repeated[Similar implementation appears] --> same{Same rule and same owner?}
  same -->|No| separate[Keep distinct names or policies]
  same -->|Yes| source[Identify the authoritative fact]
  source --> stable{Is the shared contract clear and stable?}
  stable -->|No| learn[Keep code local and learn from actual changes]
  stable -->|Yes| extract[Extract the smallest useful shared boundary]
  learn --> review[Revisit when requirements change]
  separate --> review
  extract --> review
```

## Resolve the tensions with the requirement in front of you

DRY, KISS and YAGNI do not literally contradict one another. They highlight different costs, and a particular design can trade one for another. A team should name the cost it is accepting rather than invoke an acronym as a veto.

| Tension | Example | A grounded response |
|---|---|---|
| DRY and KISS | One generic endpoint handler has many switches to combine flows that only look similar | Keep clear handlers; share only stable rules such as a validation contract |
| DRY and independent change | Shipping and service fees use the same formula today | Preserve distinct policies if their owners or change reasons differ |
| KISS and separation of responsibilities | A short operation needs validation, calculation, persistence and external delivery | Keep a straightforward orchestration path, but let distinct policies and side effects have owners where that improves change and testing |
| YAGNI and extension points | A design has one implementation and no current variation | Avoid an abstraction added only for hypothetical options; keep a seam when an existing boundary or risk needs it |
| YAGNI and future safety | A schema or public contract will be hard to change later | Make the known compatibility or safety decision now; do not invent unrelated future capabilities |

An abstraction can simplify the caller while making the whole system more complex. Conversely, a few repeated lines can be the clearest representation when the underlying concepts vary independently. Compare the reader-visible API, deployment and ownership boundaries, testability, and likely change—not the line count alone. [[solid-principles]] offers related design heuristics; it does not require one class per function or one interface per implementation.

## A small worked example: price only what the feature requires

Assume a checkout flow must total a list of lines and apply one configured tax policy. It does not yet support coupons, loyalty points, multiple payment providers or tax jurisdictions. The current requirement does require nonnegative quantities, valid rates and overflow-safe multiplication. Those are not speculative features; they are current input and arithmetic constraints.

```kotlin
data class CartLine(val unitPriceMinor: Long, val quantity: Int)

data class CheckoutTotal(val subtotalMinor: Long, val taxMinor: Long, val totalMinor: Long)

fun checkoutTotal(lines: List<CartLine>, policy: TaxPolicy): CheckoutTotal {
    val subtotal = lines.fold(0L) { sum, line ->
        require(line.unitPriceMinor >= 0 && line.quantity >= 0)
        Math.addExact(sum, Math.multiplyExact(line.unitPriceMinor, line.quantity.toLong()))
    }
    val tax = taxAmount(subtotal, policy)
    return CheckoutTotal(subtotal, tax, Math.addExact(subtotal, tax))
}
```

This keeps the known tax rate in one policy value (DRY), uses a visible calculation path (KISS), and does not introduce unrequested discount or payment extension systems (YAGNI). The small model still has explicit validity and overflow behavior. It is not production tax or money guidance: real systems must account for currency, rounding, jurisdiction, tax dates, discounts, refunds and audit requirements.

If the next requirement adds coupons, implement that requirement and identify which existing rule it shares. If multiple tax jurisdictions become real, make jurisdiction selection and policy ownership explicit. Do not pre-build a universal pricing framework based only on the possibility that either feature may arrive.

## Kotlin features are options, not replacements for design patterns

A language feature can make a small design direct, but it does not prove that a larger pattern is unnecessary. Choose based on which axis must vary and who owns it:

| Need in the present design | A direct Kotlin option to consider | What it does not automatically replace |
|---|---|---|
| A closed set of domain outcomes with exhaustive handling | `sealed interface` or `sealed class` with `when` | An open plugin model or a design where new variants must ship independently |
| One operation with a small parameterized behavior | A function or lambda | A strategy object with state, lifecycle, several operations or independent ownership |
| A simple immutable value with named fields | A `data class` and named constructor arguments | A staged builder, validation protocol or complex resource lifecycle |
| A single language-level singleton within its runtime scope | An `object` declaration | A replaceable scoped service or a test-controlled lifecycle |
| Convenience logic on a type | An extension function | Dynamic dispatch, a new member, or access to the receiver's private state |
| A stream with coroutine semantics | `Flow` or a hot-flow type when its lifecycle fits | A generic observer protocol with different delivery guarantees |
| A wrapper that adds behavior | Delegation or an explicit decorator | Every decorator; extensions and delegation have different dispatch and lifetime behavior |

A visitor may be appropriate when new operations are added more often than the closed set of element types, or when the element hierarchy is controlled separately. A sealed hierarchy can be clearer when variants are closed and callers should handle them exhaustively. Neither is “over-engineering” by pattern name alone. Likewise, builders, factories and interfaces may clarify construction or ownership once those requirements exist.

## A practical review sequence

When a change request arrives, work through these questions in order:

1. **State the current requirement.** What observable behavior must change, and which constraints are already known?
2. **Trace the knowledge.** Is a rule, schema, value or mapping manually defined in several places? Are two same-looking expressions actually separate business decisions?
3. **Find the owner.** Which module or team is responsible for the fact and its compatibility contract?
4. **Choose the smallest clear design.** Share a stable invariant; keep independent policies named; avoid a generic framework without a present reason.
5. **Preserve real safety and correctness.** Validate inputs, failures, privacy and security needs even when their implementation adds code.
6. **Test the behavior at its boundary.** Confirm the change and representative failures; use static-analysis findings as prompts, not proof.
7. **Review the next real change.** If the design becomes hard to extend or repeated knowledge drifts, refactor with evidence. DRY and YAGNI permit refactoring; KISS may require a clearer abstraction.

This sequence applies to configuration and process as well as code. A duplicated operational instruction may be a knowledge-drift risk. A repeated command in two independently owned runbooks may be safer than a shared script no one can deploy or version. Ownership and failure cost belong in the decision.

## Check your understanding

> [!question]- Two functions each multiply by ten percent. Is that automatically a DRY violation?
> No. First identify whether they implement one shared policy or separate decisions with independent owners and change paths. Identical expressions alone do not establish shared knowledge.

> [!question]- A tax rate is repeated in three services, but each service has a different class layout. What would you inspect?
> Determine whether the rate is one domain fact, where it is authorized, how it varies by region and time, and whether each service should consume the same policy source. Do not extract unrelated service logic just because the numeric value matches.

> [!question]- A sort operation currently has one use and one required ordering. Does YAGNI forbid an interface?
> No. It asks what present requirement the interface satisfies. A plugin boundary, independent owner, lifecycle or testing requirement may already justify it; speculative options alone may not.

> [!question]- What does a detekt complexity warning establish?
> It establishes that the configured rule counted a threshold condition. It invites inspection of branches, nesting and design; it does not prove a function is unreadable or that extracting code will improve it.

> [!question]- A future schema migration will be costly if deferred. Is planning it now YAGNI?
> No. A known compatibility or safety constraint is a current requirement even if deployment happens later. YAGNI is not an excuse to ignore foreseeable irreversible decisions supported by evidence.

> [!question]- When is a third similar block still not a shared abstraction?
> When the blocks encode policies that change independently, or a common API would need caller-specific flags and hidden modes. Repetition count is a prompt to inspect meaning, not an automatic extraction threshold.

> [!question]- Which is simpler: one short generic function or three explicit handlers?
> It depends on what callers must understand and which behaviors change together. Compare the complete contract and change path rather than source-line count.

> [!question]- How can tests and refactoring fit YAGNI?
> Tests protect behavior the current system must preserve. Refactoring may reduce the cost of a current requirement. YAGNI discourages speculative capability, not verification or improving an existing design.

## Related chapters and sources

| Resource | Why it belongs here |
|---|---|
| [[clean-code]] | Names, readable functions and context-sensitive cleanup practices |
| [[coupling-cohesion]] | Trace knowledge, ownership and real change paths before extracting a shared boundary |
| [[solid-principles]] | Related design heuristics with different trade-offs; not a command to abstract every operation |
| [[composition-vs-inheritance]] | Compare collaborator boundaries and reuse when a real variation appears |
| [[code-smells]] | Use repeated conditions, growing parameter sets and scattered rules as diagnostic signals |
| [Frederick Brooks, *No Silver Bullet: Essence and Accidents of Software Engineering* (UNC technical report, 1986)](https://www.cs.unc.edu/techreports/86-020.pdf) | Author's original distinction between essential software work and accidental implementation difficulty; the chapter does not imply that every design cost is accidental |
| [Andrew Hunt and David Thomas, *The Pragmatic Programmer*, 20th anniversary edition (publisher record)](https://pragprog.com/titles/tpp20/the-pragmatic-programmer-20th-anniversary-edition/) | Bibliographic/publisher record for the book associated with DRY; the current publisher page was checked for identity, not treated as a full-book passage |
| [Martin Fowler, “Yagni”](https://martinfowler.com/bliki/Yagni.html) | Author's description of the XP mantra and its broader use |
| [Sandi Metz, “The Wrong Abstraction”](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction) | Author's discussion of the cost of abstractions that force independent cases together |
| [Kent C. Dodds, “AHA Programming”](https://kentcdodds.com/blog/aha-programming) | Author's framing of “Avoid Hasty Abstractions”; a heuristic rather than a fixed duplication count |
| [Kent Beck, *Extreme Programming Explained: Embrace Change* (Pearson record)](https://www.pearson.com/en-us/subject-catalog/p/extreme-programming-explained-embrace-change/P200000003361/9780321278654) | Publisher record for the XP book; no unverified quotation or quantitative claim is attributed to it |
| [detekt complexity rules](https://detekt.dev/docs/rules/complexity/) and [configuration guide](https://detekt.dev/docs/introduction/configurations/) | Current analyzer rule descriptions and configurable thresholds; findings are not a universal measure of design quality |
| [Kotlin idioms](https://kotlinlang.org/docs/idioms.html) and [coding conventions](https://kotlinlang.org/docs/coding-conventions.html) | Official language guidance for idiomatic Kotlin; examples still need to fit local contracts |
| [Kotlin data classes](https://kotlinlang.org/docs/data-classes.html) and [sealed classes and interfaces](https://kotlinlang.org/docs/sealed-classes.html) | Official language rules used by the companion examples; see also the current Kotlin documentation linked from [[coupling-cohesion]] |

**Source limits.** The UNC file is the author's technical report, not a claim that software complexity divides neatly into only two measurable quantities. The publisher pages establish book identity and edition details, not full-text access. Fowler, Metz and Dodds are cited for the scope of their own authored posts; no project-wide percentage, universal abstraction threshold, or mandatory three-use rule is inferred. Current detekt and Kotlin documentation was retrieved locally and checked for the specific rule and language claims made above. Failed attempts to reach a dedicated Fowler Rule of Three page and an older Ron Jeffries YAGNI route are retained in the audit, but neither is cited as evidence.

---

*English translation and substantive technical review completed 2026-11-01. Seven Kotlin excerpts, local assertions, source retrieval and diagram evidence are scoped in the accompanying audit; these checks do not certify a universal design score.*
