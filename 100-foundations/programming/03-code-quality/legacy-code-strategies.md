---
title: "Legacy code: changing a system safely"
created: 2026-02-19
modified: 2026-11-06
aliases:
  - "Legacy Code: стратегии работы с унаследованным кодом"
type: concept
tags:
  - topic/programming
  - topic/refactoring
  - topic/kotlin
related:
  - "[[code-smells]]"
  - "[[refactoring-catalog]]"
  - "[[clean-code]]"
  - "[[kotlin-interop]]"
  - "[[testing-fundamentals]]"
---

# Legacy code: changing a system safely

A program can be old and easy to change, or new and difficult to change. Michael Feathers popularized a useful working definition: legacy code is code that lacks the tests needed to change it safely. The key issue is not its age. It is how much you must learn and risk before you can make a small, verifiable change.[^feathers]

This definition is a lens, not a verdict that every untested line must be tested before anyone can touch it. A stable script may not justify a large test harness. A billing boundary, data migration, or widely used API usually deserves much stronger evidence. Begin with the change you need, its failure cost, and the behavior you can observe.

The safest path is usually to make the intended change visible, add enough checks to detect accidental behavior changes, and then improve one boundary at a time. Tests can preserve what the code does today; they do not automatically tell you whether that behavior is correct. A useful workflow keeps those two questions separate.

## Start with the change, not the age

Before editing, answer four questions:

- What behavior or contract must change?
- What existing behavior must remain the same?
- Where can that behavior be observed: a return value, persisted record, emitted message, file, or public response?
- What is the smallest testable boundary, and what production dependency makes it hard to reach?

Record uncertainty explicitly. If nobody can explain whether blank input should be accepted, a test that captures today’s blank-input result is a baseline, not a product requirement. Ask the relevant owner or inspect the API contract before deciding whether to preserve or change it.

```mermaid
flowchart TD
    A[Choose one requested change] --> B[Find observable behavior and risk]
    B --> C[Run existing checks or reproduce a baseline]
    C --> D{Can the target be tested at a useful boundary?}
    D -->|No| E[Introduce the smallest seam needed]
    D -->|Yes| F[Add a focused characterization check]
    E --> F
    F --> G[Make one behavior-preserving structural change]
    G --> H[Run checks and inspect the diff]
    H --> I{Was the desired change intentional and verified?}
    I -->|No| J[Investigate, reduce scope, or revert]
    I -->|Yes| K[Make the product change separately if required]
```

Feathers describes a practical change sequence: identify where the change belongs, find a place to test it, break a dependency if needed, add tests, then make the change and refactor. Use it as a guide, not a ceremony that every tiny edit must follow word for word. The useful idea is to establish a feedback point before widening the change.[^feathers]

## Characterization tests record behavior; they do not approve it

A **characterization test** makes an undocumented behavior repeatable. Run the code with representative inputs, observe a stable output, then encode that output as an assertion. The test can reveal surprising behavior: a blank label may become an empty string, an unknown status may fall through to a default, or a date boundary may be inclusive.

Keep three kinds of statement separate:

1. **Observed:** what the current version actually does for the tested input.
2. **Required:** what users, contracts, laws, or product rules say it must do.
3. **Chosen:** whether the change should preserve or alter the observed result.

This distinction prevents a common mistake: copying an accidental result into a test and later treating the test as proof that the behavior is desirable. When the current result is wrong, first use characterization to make the old behavior visible; then change the expected result in a deliberate behavior fix. It can be sensible to combine refactoring and a bug fix when the test makes the new behavior explicit, but separate commits or small steps often make review and rollback easier.

The runnable example below preserves a tiny formatter’s current behavior—including its blank-input result—then adds a new display operation without editing the original class. `check` is from the Kotlin standard library, so this example needs no test framework.

## Seams and test doubles

A **seam** is a place where behavior can be varied without editing the code at that point. The **enabling point** is where a particular behavior is selected. Feathers discusses object, link, and preprocessing seams; those are mechanisms, not interchangeable names for dependency injection.[^feathers]

| Seam kind | How behavior varies | Example and boundary |
|---|---|---|
| **Object seam** | A call dispatches through a replaceable object or virtual method | Supply a fake `MessageSink` to a service constructor. This is the most common seam in ordinary Kotlin/JVM application code. |
| **Link seam** | The linked implementation is selected by the build/link step | A native program may link a test implementation in place of a production module. A dependency-injection container is not itself a linker seam; it is usually runtime object wiring. |
| **Preprocessing seam** | A preprocessor selects source before compilation | C/C++ conditional compilation can select an implementation. Kotlin/JVM feature flags are normally runtime decisions, not preprocessing. |

A seam does not necessarily mean “add an interface.” The goal is to control an external effect or dependency at a useful test boundary. A function parameter, constructor parameter, package-visible function, adapter, or existing plugin point may already be enough. Adding a new abstraction that the test cannot actually use is not a seam.

When substituting dependencies, name the test double accurately. Fowler’s vocabulary distinguishes:[^test-double]

- **Dummy:** passed along to satisfy an argument, but never used.
- **Fake:** a working but simplified implementation, such as an in-memory store.
- **Stub:** supplies prepared answers to calls.
- **Spy:** records how it was called, often while supplying simple behavior.
- **Mock:** carries expectations about interactions that the test verifies.

Teams sometimes use “mock” as a generic word for all test doubles, but the distinctions help describe what the test actually relies on. Prefer an in-memory fake for a useful interaction through a real boundary; use an expectation-focused mock when a particular collaboration is itself the contract. Avoid asserting every incidental call, since that can make tests fail after harmless internal refactoring.

## Add new behavior beside fragile code

A **Sprout Method** or **Sprout Class** puts new, separately testable behavior in a small new unit and connects it to the existing path. This can reduce the amount of old code you must understand before shipping a narrow improvement. It is not a permanent exemption from cleaning up a tangled boundary: the new unit still needs a clear owner and contract.

Kotlin extension functions can sometimes provide a convenient adapter around an existing public API. They are top-level functions with receiver-style syntax, not actual members: they cannot access private state and dispatch statically. This technique is not unique to Kotlin, and it does not alter the legacy class. If the operation needs a true invariant-owning member, protected state, or virtual dispatch, an extension is the wrong substitute.[^extensions]

## Wrap behavior carefully

A wrapper can add timing, logging, authorization, metrics, or compatibility around an existing call. Make the order and failure contract explicit:

- Does the wrapper call the old operation exactly once?
- Does a failure propagate, translate, or get suppressed?
- Can the observation callback itself fail and mask the original error?
- Are retries safe for this operation, or could they repeat a write?
- Does the wrapper preserve return values, exceptions, cancellation, and resource cleanup?

The Kotlin lab includes a minimal timing wrapper to demonstrate `try/finally` around success and failure. It deliberately makes no performance claim. Wrapping a side effect is not automatically safe: retrying a payment or sending a second email because logging failed can create a second real-world action.

## Choose a migration shape that matches the boundary

There are several related but different incremental techniques:

| Technique | Typical scope | Main move | Useful when | Watch for |
|---|---|---|---|---|
| **Sprout Method/Class** | One change inside a hard-to-test unit | Add new logic beside the old path and route a small part through it | The requested feature can be isolated behind a narrow call | New code can inherit bad assumptions or create a permanent duplicate path |
| **Branch by Abstraction** | A shared module or service used by many callers | Put an abstraction between callers and the existing implementation, migrate callers/implementations gradually, then remove the old side | The dependency is widely used and the change can be released in stages | A branch can persist indefinitely; keep the abstraction stable and plan the old implementation’s removal |
| **Strangler Fig** | A system or capability boundary | Route selected requests or capabilities through a facade to old or new implementations, then retire the old path | A system can be replaced capability by capability at a real boundary | Routing alone does not solve data ownership, consistency, identity, or rollback |
| **File-by-file language migration** | Source-level Java/Kotlin boundary in one build | Convert or author compatible units while both languages coexist | Build configuration and public JVM signatures allow a gradual transition | Nullability, overloads, generics, reflection, generated code, and serialization still need verification |

Fowler describes Branch by Abstraction as a gradual technique that allows regular releases while a large change is in progress. The name is credited there to Paul Hammant.[^branch-abstraction] Fowler’s Strangler Fig metaphor describes replacing a system around its boundaries over time; it does not promise that any specific router or percentage rollout makes a migration safe.[^strangler]

```mermaid
flowchart LR
    C[Client] --> F[Stable boundary or router]
    F --> O[Existing implementation]
    F --> N[New implementation]
    O -->|migrate one capability at a time| N
    N --> V[Verify behavior, data and operations]
    V --> R[Remove old path when no longer needed]
```

A rollout switch is one possible enabling point, not the entire migration plan. Decide which requests or tenants are eligible, how state is read and written during coexistence, which implementation owns each record, what metrics detect divergence, and how to disable or roll back the new path. Define removal criteria and an owner for the flag; temporary switches become permanent complexity when nobody retires them.

### Be especially careful with “parallel run”

Running old and new code on the same request can help compare **pure, read-only** results. It is dangerous when both paths mutate state or cause external effects. Never shadow-execute a payment, send duplicate email, write twice, or perform non-idempotent work merely to compare implementations. A comparison strategy needs an explicit safe read model, isolated test data, idempotency or deduplication guarantees, observability, and a decision about which result is authoritative. “Return the old result” does not undo a side effect already performed by the new path.

For data migrations, plan compatibility in both directions when rollback may run old code against newly written data. A code switch cannot reverse a schema migration or reconcile inconsistent records by itself. Treat schema evolution, backfill, dual-read/dual-write, reconciliation, and cutover as separate steps with measurable invariants.

## Java and Kotlin in one codebase

Kotlin and Java share the JVM ecosystem and can call one another in supported project configurations. Mixed-language support is not unique to Kotlin, and interop does not guarantee identical APIs or behavior. Build plugins and module boundaries determine which sources compile together; check the current build setup before deciding conversion order.[^gradle-mixed]

Do not add every `@Jvm*` annotation just because a Kotlin declaration might be called from Java. Use them when a concrete Java-facing signature requires it. For example, `@JvmStatic` generates a static entry point for a companion/object function, `@JvmOverloads` can generate overloads for defaulted parameters, and `@JvmField` exposes a backing field. Each changes the Java-visible shape, so check source and binary compatibility for published APIs.[^calling-kotlin]

A Kotlin `typealias` does not convert a raw map or create a distinct runtime type. Use a real adapter function that validates and maps external data into the new model, and keep the old boundary until all callers have migrated. When Java/Kotlin interop touches reflection, annotations, serialization, nullability, or generated APIs, test those exact boundaries rather than assuming a compiler conversion preserves them.

There is no universal safe order such as “tests, then models, then services, then UI.” Choose a vertical slice whose public boundary can be tested and deployed. Before each conversion, identify Java callers, Kotlin callers, generated code, serialization, nullability assumptions, build tasks, and ABI expectations. Make one narrow conversion, compile both languages, run tests at the boundary, and inspect the generated/public API when it matters.

## Refactor, replace, or leave it alone?

A rewrite trades the old implementation for a new one. It also reopens questions that years of operation may have answered implicitly: edge cases, data shape, user expectations, operational procedures, and downstream contracts. Brooks’s “second-system effect” is a reason to watch for accumulated scope, not a theorem that rewrites always fail.[^brooks]

Use a decision based on evidence and economics:

- **Leave it alone** when it is stable, low-risk, and outside the requested change. Untouched code is not automatically a liability.
- **Refactor in place** when behavior is needed, the next change is known, and a test boundary can be established at reasonable cost.
- **Replace incrementally** when parts can coexist behind a stable boundary and data/operations can be reconciled.
- **Rewrite a bounded component** when its contract and data are understood, the replacement can be validated against real cases, and the team can afford cutover and rollback work.

Tests need not cover every line before work begins. They should protect the behavior and risk touched by this change. A pure utility with a clear contract may be easy to replace; a small-looking module with undocumented persistence side effects may not be. Size is not the deciding factor.

## A compact working checklist

Before the change, capture the requested behavior, affected callers, current observable results, and highest-impact risk. Add a seam only if necessary to observe or vary a dependency. During the change, keep compatibility explicit, avoid duplicate side effects, and prefer one reversible step. Afterward, run focused and broader checks, compare logs/data where appropriate, verify rollback conditions, and remove temporary flags or old paths when the migration is complete.

<details>
<summary>1. Does a characterization test prove that existing behavior is correct?</summary>

No. It documents what the selected inputs currently produce. Compare that observation with the requirement before deciding to preserve it. Tests that encode an accidental result can be deliberately changed when fixing a behavior defect.
</details>

<details>
<summary>2. Is dependency injection the same as a link seam?</summary>

No. A link seam varies the linked implementation at build/link time. Constructor injection typically selects or supplies an object at runtime. Both can provide a useful test boundary, but their mechanisms and consequences differ.
</details>

<details>
<summary>3. Is a Kotlin extension a method added to a legacy class?</summary>

No. It has receiver-style syntax but is a top-level function with static dispatch. It can adapt a public API from another file; it cannot access private state or override a member.
</details>

<details>
<summary>4. Is it safe to run both old and new implementations to compare every result?</summary>

Only when the comparison cannot create duplicate side effects, or when writes are made safe with an explicitly tested idempotency/deduplication design. Read-only or pure computations are easier to shadow. For mutations, define a separate validation strategy.
</details>

<details>
<summary>5. Should Java-to-Kotlin migrations always start with tests or leaf files?</summary>

No. Those can be useful candidates, not universal rules. Choose a slice based on dependency direction, API exposure, runtime risk, and testability; compile mixed sources and verify the exact public contract.
</details>

## Further reading

- Michael C. Feathers, [*Working Effectively with Legacy Code*](https://www.informit.com/store/working-effectively-with-legacy-code-9780131177055) (Prentice Hall, 2004) — characterization, seams, dependency breaking, and safe change. The publisher listing supports the bibliographic details; this chapter does not quote the book text.[^feathers]
- Martin Fowler, [Strangler Fig](https://martinfowler.com/bliki/StranglerFigApplication.html) — gradual replacement around a system boundary.[^strangler]
- Martin Fowler, [Branch by Abstraction](https://martinfowler.com/bliki/BranchByAbstraction.html) — staged migration behind a shared abstraction.[^branch-abstraction]
- Martin Fowler, [Test Double](https://martinfowler.com/bliki/TestDouble.html) — vocabulary for dummy, fake, stub, spy, and mock.[^test-double]
- [Kotlin: Calling Kotlin from Java](https://kotlinlang.org/docs/java-to-kotlin-interop.html), [Calling Java from Kotlin](https://kotlinlang.org/docs/java-interop.html), and [Gradle project configuration](https://kotlinlang.org/docs/gradle-configure-project.html) — current interop/build details.[^calling-kotlin][^gradle-mixed]
- [[code-smells]] — design signals to investigate; [[refactoring-catalog]] — behavior-preserving transformations; [[testing-fundamentals]] — test boundaries and evidence.

[^feathers]: Feathers’s 2004 book is the primary bibliography for the seam/characterization framework and its change algorithm. The chapter paraphrases the ideas and does not attribute a verbatim quote or claim that tests are the only measure of code quality.
[^test-double]: Fowler summarizes the vocabulary from Gerard Meszaros’s xUnit test-pattern work. Teams vary in how strictly they use these names.
[^strangler]: Fowler’s article recounts the metaphor and describes incremental replacement. It does not say a router, feature flag, or percentage rollout alone guarantees data correctness or availability.
[^branch-abstraction]: Fowler describes the staged abstraction technique and credits Paul Hammant with introducing its name; the technique is not a specific Kotlin/JVM feature.
[^calling-kotlin]: Kotlin’s current Java-interop guide specifies the Java-visible behavior of static functions, overload generation, and fields. Add annotations to satisfy a concrete API requirement rather than mechanically.
[^gradle-mixed]: Kotlin’s Gradle guidance documents mixed-source configuration and version-sensitive build requirements. Compatibility depends on the actual Kotlin/Gradle/AGP/JDK combination.
[^extensions]: Kotlin extension functions use receiver syntax but are resolved statically and do not add members to the receiver class.
[^brooks]: Fred Brooks discusses the second-system effect in *The Mythical Man-Month*. It is a planning caution about scope accumulation, not empirical proof that all rewrites fail.

## Runnable Kotlin/JVM example

The following self-contained lab captures observed behavior, adds an object seam, demonstrates a small Sprout-style extension, wraps an operation while preserving thrown failures, routes a read through old or new implementations, and exposes a deliberately shaped Java-facing API. The `main` function contains twelve deterministic checks.

```kotlin
class LegacyLabelFormatter {
    fun format(raw: String?): String =
        if (raw == null) "unknown" else raw.trim().replace('_', ' ')
}

fun LegacyLabelFormatter.formatForDisplay(raw: String?): String =
    format(raw).ifBlank { "(unnamed)" }

fun interface MessageSink {
    fun send(message: String)
}

class NotificationService(private val sink: MessageSink) {
    fun notifyUser(name: String) = sink.send("Hello, $name")
}

fun <T> observed(block: () -> T, record: (Boolean) -> Unit): T {
    var succeeded = false
    try {
        return block().also { succeeded = true }
    } finally {
        record(succeeded)
    }
}

fun interface ProfileReader {
    fun lookup(id: String): String?
}

class RoutedProfileReader(
    private val legacy: ProfileReader,
    private val modern: ProfileReader,
    private val useModern: (String) -> Boolean
) : ProfileReader {
    override fun lookup(id: String): String? =
        if (useModern(id)) modern.lookup(id) else legacy.lookup(id)
}

class KotlinFacade @JvmOverloads constructor(
    val prefix: String,
    val punctuation: String = "!"
) {
    companion object {
        @JvmStatic fun version(): String = "v1"
        @JvmField val defaultPrefix: String = "Hello"
    }

    @JvmOverloads
    fun greet(name: String, ending: String = punctuation): String =
        "$prefix, $name$ending"
}

fun main() {
    val legacy = LegacyLabelFormatter()
    check(legacy.format(null) == "unknown")
    check(legacy.format("  Ada  ") == "Ada")
    check(legacy.format("   ") == "") // observed baseline, not a product requirement
    check(legacy.formatForDisplay("   ") == "(unnamed)")

    val messages = mutableListOf<String>()
    val service = NotificationService(MessageSink(messages::add))
    service.notifyUser("Ada")
    check(messages == listOf("Hello, Ada"))

    var outcome: Boolean? = null
    check(observed({ 7 }, { outcome = it }) == 7)
    check(outcome == true)
    check(runCatching { observed<Int>({ error("expected") }, { outcome = it }) }.isFailure)
    check(outcome == false)

    val route = RoutedProfileReader(
        legacy = ProfileReader { "old:$it" },
        modern = ProfileReader { "new:$it" },
        useModern = { it.startsWith("m-") }
    )
    check(route.lookup("l-1") == "old:l-1")
    check(route.lookup("m-1") == "new:m-1")
    check(KotlinFacade("Welcome").greet("Ada") == "Welcome, Ada!")
    println("Kotlin legacy-code examples passed 12 assertions")
}
```

The companion Java client below checks the actual Java signatures produced by the Kotlin compiler. The `@Jvm*` annotations are included because this example deliberately requires a static call, an overload, and a field—not because every mixed-language project needs all three.

```java
public class LegacyJavaClient {
    public static void main(String[] args) {
        if (!"v1".equals(KotlinFacade.version())) throw new AssertionError();
        if (!"Hello".equals(KotlinFacade.defaultPrefix)) throw new AssertionError();
        if (!"Welcome, Mina!".equals(new KotlinFacade("Welcome").greet("Mina"))) {
            throw new AssertionError();
        }
        System.out.println("Java/Kotlin interop checks passed");
    }
}
```
