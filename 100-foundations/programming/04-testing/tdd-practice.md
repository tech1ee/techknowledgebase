---
title: "Test-Driven Development: Red, Green, Refactor"
aliases:
  - "TDD: разработка через тестирование"
created: 2026-02-19
modified: 2026-11-06
type: concept
lang: en
tags:
  - topic/programming
  - topic/testing
  - topic/tdd
  - topic/kotlin
related:
  - "[[testing-fundamentals]]"
  - "[[mocking-strategies]]"
  - "[[solid-principles]]"
  - "[[kotlin-testing]]"
---

# Test-Driven Development: Red, Green, Refactor

“Write a test before the code” sounds like a testing rule. The deeper purpose of test-driven development (TDD) is to make the next design decision small and observable. A test states how a caller should be able to use a piece of software; the implementation answers that example; later examples expose where the design or behavior is incomplete.

TDD is a development feedback loop, not a guarantee that the tests are correct, the design is good, or the product has no defects. Its value depends on the examples you choose, the quality of the assertions, and the risks your tests do not cover. This chapter assumes you know the arrange–act–assert structure from [[testing-fundamentals]]. It connects to [[mocking-strategies]] when a collaborator makes a test slow or nondeterministic, but you do not need a mocking library to practice TDD.

## The cycle is a loop of questions

1. **Red:** choose one behavior and write an example that should fail for that behavior. The failure should tell you what contract is missing.
2. **Green:** make the smallest change that makes the example pass while keeping the relevant existing regression checks green.
3. **Refactor:** improve names, structure, or duplication without intentionally changing the behavior. Run the checks again.
4. **Repeat:** choose the next example that distinguishes a correct implementation from a plausible incorrect one.

```mermaid
flowchart TD
    A[Choose one observable behavior] --> B[Write the smallest useful test]
    B --> C{Does it fail for the expected reason?}
    C -->|No| B
    C -->|Yes| D[Make the smallest implementation change]
    D --> E{Targeted checks pass?}
    E -->|No| D
    E -->|Yes| F{Is there a worthwhile behavior-preserving cleanup?}
    F -->|Yes| G[Refactor]
    G --> H[Run checks again]
    H --> I[Choose the next example]
    F -->|No| I
    I --> B
```

A compiler error can be a useful first red signal when the test introduces a new type or method. It does not yet show that the intended behavior is wrong: the program has not reached the assertion. Once the test compiles, prefer a failure at the contract you meant to specify. If the test passes before the change, investigate whether the test ran, whether its assertion distinguishes the old behavior, and whether an existing implementation already satisfies it.

“Smallest” describes the next feedback step, not the final quality target. A hard-coded answer can help demonstrate a new example in a deliberately isolated kata, but it is not a general production-design rule. Add examples that force the implementation to represent the required behavior; then refactor when there is a real improvement to make. Do not preserve a fake implementation just because one test once accepted it.

## A worked example: a stack contract

A stack is useful because its behavior is compact and easy to observe. The first example asks whether a new stack is empty:

```kotlin
@Test
fun newStackStartsEmpty() {
    val stack = Stack<Int>()
    assertTrue(stack.isEmpty())
    assertEquals(0, stack.size)
}
```

In the companion lab, a deliberately incorrect, but compilable, first implementation returns `false` from `isEmpty()`. Running this test produces an assertion failure (`Expected value to be true`), which is a meaningful red result. The correct implementation uses an `ArrayDeque` and the same test turns green. That distinction matters: a missing test class proves only that the code does not compile; this test demonstrates a behavioral mismatch.

The next examples extend the contract: pushing makes the stack nonempty and increases its size; popping returns values in last-in, first-out order; peeking observes without removing; popping or peeking an empty stack fails in a documented way. The complete runnable project below carries all of these behaviors, plus a nullable-element counterexample. The exception is a contract choice for this lab, not a rule every stack must follow.

The example uses Kotlin’s standard-library `ArrayDeque`, which supports adding and removing at either end. Using `addLast`/`removeLast` expresses the chosen stack end directly. A `List` would also work for a simple stack; data-structure choice should follow the required operations and constraints rather than a claim that one collection is always faster.

### Run the Kotlin/JVM lab

The [companion Gradle project](tdd-practice-lab/) contains the exact implementation and tests. It uses JUnit for the example-based contract tests and Kotest for two additional properties. The versions are pinned so the sample can be reproduced; the wrapper also verifies Gradle’s official distribution checksum. These are not a universal compatibility recommendation. [Gradle 9.0 supports JVM 17 through 24 to run](https://docs.gradle.org/9.0.0/userguide/compatibility.html); the lab was validated with Oracle JDK 17. If the default JVM on your machine is outside that range, set `JAVA_HOME` to a supported JDK before running the wrapper. Check the official compatibility matrix when changing versions:

```kotlin
// build.gradle.kts
plugins {
    kotlin("jvm") version "2.3.21"
}

repositories {
    mavenCentral()
}

dependencies {
    testImplementation(kotlin("test-junit5"))
    testImplementation("org.junit.jupiter:junit-jupiter:6.1.3")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher:6.1.3")
    testImplementation("io.kotest:kotest-runner-junit5:6.2.6")
    testImplementation("io.kotest:kotest-property:6.2.6")
}

tasks.test {
    useJUnitPlatform()
}
```

From the vault root, run `100-foundations/programming/04-testing/tdd-practice-lab/gradlew -p 100-foundations/programming/04-testing/tdd-practice-lab test`. The tests are ordinary executable specifications; they do not prove that every imaginable input or production environment is correct.

The final implementation is:

```kotlin
// src/main/kotlin/Stack.kt
class StackUnderflowException : NoSuchElementException("Stack is empty")

class Stack<T> {
    private val elements = ArrayDeque<T>()

    val size: Int
        get() = elements.size

    fun isEmpty(): Boolean = elements.isEmpty()

    fun push(element: T) {
        elements.addLast(element)
    }

    fun pop(): T {
        if (elements.isEmpty()) throw StackUnderflowException()
        return elements.removeLast()
    }

    fun peek(): T {
        if (elements.isEmpty()) throw StackUnderflowException()
        return elements.last()
    }
}
```

The test suite exercises the observable contract rather than checking which collection implementation the stack uses:

```kotlin
// src/test/kotlin/StackTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class StackTest {
    @Test
    fun newStackStartsEmpty() {
        val stack = Stack<Int>()
        assertTrue(stack.isEmpty())
        assertEquals(0, stack.size)
    }

    @Test
    fun pushingChangesStateAndSize() {
        val stack = Stack<Int>()
        stack.push(42)
        assertFalse(stack.isEmpty())
        assertEquals(1, stack.size)
    }

    @Test
    fun popReturnsValuesInLastInFirstOutOrder() {
        val stack = Stack<Int>()
        stack.push(1)
        stack.push(2)
        stack.push(3)

        assertEquals(3, stack.pop())
        assertEquals(2, stack.pop())
        assertEquals(1, stack.pop())
        assertTrue(stack.isEmpty())
    }

    @Test
    fun peekDoesNotRemoveTheTopValue() {
        val stack = Stack<Int>()
        stack.push(42)

        assertEquals(42, stack.peek())
        assertEquals(1, stack.size)
        assertEquals(42, stack.pop())
    }

    @Test
    fun popAndPeekOnAnEmptyStackFailWithTheDocumentedException() {
        val stack = Stack<Int>()
        assertFailsWith<StackUnderflowException> { stack.pop() }
        assertFailsWith<StackUnderflowException> { stack.peek() }
    }

    @Test
    fun nullableValuesAreNotConfusedWithAnEmptyStack() {
        val stack = Stack<String?>()
        stack.push(null)

        assertEquals(1, stack.size)
        assertNull(stack.peek())
        assertNull(stack.pop())
        assertTrue(stack.isEmpty())
    }
}
```

The last test is a counterexample to a tempting shortcut: `removeLastOrNull() ?: throw ...` would treat a stored `null` as if the deque were empty when `T` is nullable. Checking `isEmpty()` before removal preserves the distinction between “no element” and “an element whose value is null.” This is why examples should include the type and boundary cases implied by the API, not only the happy path.

## TDD and property-based testing answer different questions

Example-based tests specify selected inputs and outcomes. Property-based tests describe a relation that should hold across many generated inputs. Property testing can be practiced test-first, but it is not itself the Red–Green–Refactor process and it does not replace carefully chosen boundary examples.

The second lab uses integer cents and an explicit rounding policy. The upper bound keeps multiplication within `Long`; a real checkout must instead follow its currency, tax, and rounding rules. One property checks that a valid percentage never produces a negative price or a price above the original. Another checks monotonicity: increasing the discount percentage must not increase the result.

```kotlin
// src/main/kotlin/Discount.kt
const val MAX_PRICE_CENTS: Long = Long.MAX_VALUE / 100

fun discountedPriceCents(priceCents: Long, percentage: Int): Long {
    require(priceCents in 0L..MAX_PRICE_CENTS) { "Price is outside the safe multiplication range" }
    require(percentage in 0..100) { "Percentage must be between 0 and 100" }
    return priceCents * (100L - percentage) / 100L
}
```

```kotlin
// src/test/kotlin/DiscountPropertiesTest.kt
import io.kotest.core.spec.style.FunSpec
import io.kotest.property.Arb
import io.kotest.property.arbitrary.int
import io.kotest.property.arbitrary.long
import io.kotest.property.checkAll
import kotlin.test.assertTrue

class DiscountPropertiesTest : FunSpec({
    test("a valid percentage keeps the discounted price within the original range") {
        checkAll(1_000, Arb.long(0L..MAX_PRICE_CENTS), Arb.int(0..100)) { price, percentage ->
            val discounted = discountedPriceCents(price, percentage)
            assertTrue(discounted in 0L..price)
        }
    }

    test("a larger discount percentage never raises the resulting price") {
        checkAll(
            1_000,
            Arb.long(0L..MAX_PRICE_CENTS),
            Arb.int(0..100),
            Arb.int(0..100),
        ) { price, firstPercentage, secondPercentage ->
            val smallerPercentage = minOf(firstPercentage, secondPercentage)
            val largerPercentage = maxOf(firstPercentage, secondPercentage)
            assertTrue(
                discountedPriceCents(price, smallerPercentage) >=
                    discountedPriceCents(price, largerPercentage),
            )
        }
    }
})
```

Kotest runs 1,000 cases per `checkAll` here because the example requests that count. A generated run samples values; it does not promise that every possible value or a particular boundary appears. Keep explicit tests for important boundaries such as 0% and 100%. Property frameworks can shrink a failing input to a smaller counterexample; when a property fails, preserve the reported seed and case so the failure can be reproduced. See the [Kotest property-testing guide](https://kotest.io/docs/proptest/property-based-testing.html) and [test functions reference](https://kotest.io/docs/proptest/property-test-functions.html).

## Two common starting styles, not two incompatible doctrines

**Inside-out** work begins with a small rule or domain object and grows toward its callers. **Outside-in** work begins with an important caller-visible scenario and introduces collaborators as the test reveals a need for them. These labels are useful shorthand, but teams mix them. They do not imply that every class must be mocked or that one path always produces a better design.

| Starting pressure | A useful first move | Risk to watch |
| --- | --- | --- |
| A well-understood algorithm or domain rule | Start with a focused example at the rule’s public boundary. | Building lower-level helpers before any caller needs them. |
| An API or workflow whose caller contract is the main uncertainty | Start with a scenario that names the observable response or command. | Fixing an internal architecture too early through expectations on every call. |
| An external system with costly or nondeterministic behavior | Replace a narrow boundary with a fake, stub, or mock as appropriate. | Treating a fake as evidence for database, broker, or provider behavior it does not model. |
| A design that is still unclear | Use a disposable spike or prototype to learn, then write tests for the behavior worth keeping. | Keeping exploratory code as if it were a verified specification. |

Martin Fowler’s discussion of [mocks and stubs](https://martinfowler.com/articles/mocksArentStubs.html) distinguishes state-based and behavior-based verification; the [Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html) is one way to think about feedback cost across test levels. These are design aids, not fixed ratios. A test written first can steer a public API, but it cannot decide product requirements that nobody has clarified.

TDD also differs from behavior-driven development (BDD). BDD emphasizes examples and shared language for behavior; a framework’s `BehaviorSpec` or `Given/When/Then` syntax is only a way to organize tests. Using that syntax alone does not make requirements collaborative or tests behavior-focused.

## When the loop helps—and when to change the feedback method

TDD is especially useful when a behavior can be stated precisely and a quick test gives meaningful feedback: parsers, algorithms, validation, state transitions, calculations, and domain rules. It is also helpful when an API is easier to judge by writing a real caller before implementation.

For a visual layout, a one-off data migration, a new framework integration, or a workflow whose requirements are unsettled, a unit-test-first loop may not be the fastest way to learn. Prototype, inspect the real system, or run an integration experiment; then preserve the knowledge with the tests that fit the risk. UI tests, contract tests, property checks, fuzzing, security review, and manual exploration answer different questions. TDD is a way to build in small steps, not a complete assurance strategy.

A high-risk payment or security boundary needs strong verification, but “write tests first” is not by itself a security or correctness proof. Use tests alongside threat analysis, independent review, invariant checks, and integration evidence appropriate to the failure modes.

## Failure modes and corrections

### A red test that does not test the intended behavior

A compile failure can help design a missing API. A skipped test, an assertion that cannot distinguish outcomes, or a failure caused by unrelated setup is not useful evidence about the feature. Read the first failing assertion and ask whether it would fail for a plausible incorrect implementation.

### A large scenario with several unrelated reasons to fail

One test need not contain exactly one assertion. It should have one coherent behavior and an understandable failure. Split a test when one change could break unrelated contracts or when the setup hides which behavior matters; keep related invariants together when they describe one result.

### Testing private methods or call choreography

Prefer the public behavior that depends on the helper. Verify interactions when an outgoing command is itself part of the contract; otherwise, implementation-level call counts can make a behavior-preserving refactor look broken. See [[mocking-strategies]] for a fuller choice of doubles and assertions.

### Making every collaborator replaceable

Difficulty isolating a test can reveal hidden time, I/O, global state, or too many responsibilities. It is a clue to investigate, not proof that the class violates a design principle. Constructor injection is one seam; a fake, a narrow function parameter, an integration test, or no abstraction at all may fit better. Do not add an interface solely because a mocking library can mock it.

### Treating speed as permission to ignore production semantics

A fake repository can validate service decisions but cannot prove SQL constraints or concurrent transaction behavior. Add integration or contract tests at the production boundary for semantics the fake omits. Avoid broad mocking that gives a false sense of coverage.

### Waiting in real time for a clock-related test

`Thread.sleep` makes a test slower and timing-sensitive. Inject a clock or scheduler so the test can advance time deterministically. A test double for time should preserve the behavior that the scenario is intended to check, not merely make the test pass immediately.

### Refactoring while the tests are red

A red suite gives ambiguous feedback about a cleanup. First restore the behavior under test; then refactor with relevant checks green. If the change intentionally alters behavior, update the specification rather than labeling that change “refactoring.”

## What TDD can reveal about design

A test is a small client of the API. Awkward setup may reveal that a dependency is hidden, a responsibility is broad, or the observable contract is unclear. That is useful pressure, not a diagnostic theorem. Some systems are hard to isolate because their real boundary is a database, device, clock, or framework; the right answer can be an integration test rather than another layer of mocks.

Dependency injection can make a meaningful boundary replaceable, but TDD does not require an interface for every class. Keep deterministic value objects and pure rules real. Use the narrowest seam that makes the scenario controlled. Evaluate abstractions by whether they clarify real change, ownership, or behavior—not by whether a unit test can substitute them.

TDD also does not automatically enforce SOLID, short functions, or a particular architecture. Tests can pressure a design toward a caller-friendly API; developers still need to judge cohesion, coupling, runtime behavior, and maintenance costs. Follow [[solid-principles]] as a set of trade-offs, not as a scorecard imposed by a test.

## Pairing variation: ping-pong TDD

In a pair, one developer writes a small failing test and the other makes it pass; then the roles switch for the next example. The format can keep tests concrete and share context, especially for unfamiliar code. It is an optional pairing technique, not a required TDD ritual. Agree on the behavior and failure reason first; rotate or stop the exercise if the handoff adds more cost than feedback.

## What empirical studies can—and cannot—tell us

Study results depend on participants, task, comparison process, test effort, and how quality or productivity is measured. Do not turn a percentage from one project into a forecast for another team.

- Nagappan and colleagues’ 2008 study covered four industrial teams—three at Microsoft and one at IBM. Its abstract reports 40–90% lower pre-release defect density than similar comparison projects and a subjectively reported 15–35% increase in initial development time. Those figures describe those four case studies; they are not universal TDD effects.
- Rafique and Mišić’s 2013 meta-analysis reviewed 27 studies. Its abstract reports a small positive average effect on external quality and little or no discernible productivity effect overall, with subgroup results varying by context and test effort. The spread of study designs limits how precisely any one team’s result can be predicted.
- Erdogmuş and colleagues’ controlled experiment involved undergraduate participants. Its abstract reports that the test-first group wrote more tests; within the experiment, participants who wrote more tests tended to be more productive. That result should not be generalized into “TDD always makes professional teams faster.”

These sources do not establish that TDD is always better than another workflow, that more tests necessarily cause better design, or that a green suite proves absence of defects. They support a narrower conclusion: test-first development has measurable effects in some settings, and those effects vary. See the primary papers by [Nagappan et al.](https://doi.org/10.1007/s10664-008-9062-z), [Rafique and Mišić](https://doi.org/10.1109/TSE.2012.28), and [Erdogmuş et al.](https://doi.org/10.1109/TSE.2005.37).

## Check your understanding

1. **A test fails because a class is missing. Is that a useful red result?** It can be a useful API-design signal, but it does not yet show that the intended behavior is wrong. Once the test compiles, prefer an assertion failure tied to that behavior.
2. **Does every green step require a refactor?** No. Refactor when there is a worthwhile behavior-preserving improvement. Do not invent an abstraction or change code just to complete a ritual.
3. **Does TDD replace integration testing?** No. Unit-level fakes cannot establish database, network, operating-system, or provider-specific semantics.
4. **Does a property test try every input?** No. It checks a finite set of generated examples against a general property. Add explicit boundary cases and preserve the seed/counterexample for reproduction.
5. **Are classicist and mockist TDD mutually exclusive?** No. They describe different starting and verification tendencies. A project can use result-oriented domain tests and interaction tests at external command boundaries.

## Further reading and related topics

- Kent Beck, *Test-Driven Development: By Example* (2002): an influential book-length presentation of the Red–Green–Refactor workflow.
- Steve Freeman and Nat Pryce, *Growing Object-Oriented Software, Guided by Tests* (2009): an outside-in style that grows an application from caller-visible behavior.
- Robert C. Martin, [“The Three Laws of TDD”](http://butunclebob.com/ArticleS.UncleBob.TheThreeRulesOfTdd): one deliberately strict practitioner formulation; read it as a technique, not a universal empirical law.
- [JUnit 6 User Guide](https://docs.junit.org/6.1.3/overview.html) and [Kotlin’s JVM/JUnit guide](https://kotlinlang.org/docs/jvm-test-using-junit.html): framework and build integration.
- [Kotest testing styles](https://kotest.io/docs/framework/testing-styles.html), [property testing](https://kotest.io/docs/proptest/property-based-testing.html), and [property test functions](https://kotest.io/docs/proptest/property-test-functions.html): current spec styles, generators, `forAll`, and `checkAll`.
- [[testing-fundamentals]] for test levels and organization; [[mocking-strategies]] for choosing doubles; [[refactoring-catalog]] for behavior-preserving changes after green; [[kotlin-testing]] for Kotlin-specific APIs.

The source material was checked on 2026-11-06. Framework versions change; check the linked documentation and the project’s Kotlin/JVM compatibility before adopting the sample versions.
