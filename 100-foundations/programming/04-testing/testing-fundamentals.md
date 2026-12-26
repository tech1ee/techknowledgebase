---
title: "Testing Fundamentals: Boundaries, Feedback, and Test Design"
created: 2026-02-19
modified: 2026-11-06
aliases:
  - "Основы тестирования: пирамида, типы и организация тестов"
type: concept
tags:
  - topic/programming
  - topic/testing
  - topic/kotlin
related:
  - "[[tdd-practice]]"
  - "[[mocking-strategies]]"
  - "[[solid-principles]]"
  - "[[kotlin-testing]]"
  - "[[android-testing]]"
---

# Testing Fundamentals: Boundaries, Feedback, and Test Design

Software testing is a way to gather evidence about behavior. A test can show that a particular observation failed for a particular input and environment. A passing test increases confidence in the behaviors it actually exercises and checks; it does not prove that the system has no defects. This distinction matters because testing is not a ritual or a percentage target. It is a deliberate choice about which risks to reduce, at what boundary, and at what cost.

This chapter starts with the question “what promise should a test protect?” It then develops a practical portfolio of tests, from small deterministic checks to tests that cross process and user-interface boundaries. Examples use Kotlin and JUnit, but the reasoning applies across languages. If you are new to writing behavior-first tests, begin with [[tdd-practice]]; for choosing between fakes, stubs, and mocks, continue to [[mocking-strategies]].

## 1. What a test can tell you

A useful test has three parts:

1. **A defined context** — input, initial state, and relevant environment.
2. **An action** — the operation or interaction being examined.
3. **An observable claim** — a result, state change, emitted event, or externally visible effect.

For example, “the checkout test passed” is not a complete description. “With an in-stock item priced at 2,500 cents and a valid address, submitting checkout creates one order with that total” says what was exercised and what was observed.

Verification and validation describe different questions, although organizations sometimes use the words differently. In the common distinction, **verification** asks whether implementation conforms to specified requirements; **validation** asks whether the resulting product serves the user’s actual need. Automated tests can support both, but a suite of passing unit tests cannot establish that the product solves the right problem. That requires product evidence such as user observation, usability work, and operational feedback as well.

A familiar warning is that testing can reveal defects without establishing their absence. That is not a “fundamental theorem of testing.” Testing can find a counterexample to a property; a finite set of passing cases cannot establish an unrestricted universal claim. Formal verification can prove properties under explicit assumptions and models, but even then the assumptions and model boundaries matter.

### A test is a claim, not a line counter

Consider a function that divides two integers. This test executes the normal path:

```kotlin
@Test
fun `division returns quotient`() {
    assertEquals(5, divide(10, 2))
}
```

It says nothing about what should happen when the divisor is zero, whether integer truncation is intended, or what the API promises for negative operands. A report showing that every line ran can help locate unexecuted code, but it cannot tell whether the assertions would catch a wrong result. That is why **coverage is an observation about execution, not a score for correctness**. JaCoCo, for example, reports instruction, branch, line, method, and complexity counters; each counter answers a bounded question about what ran. It does not measure whether the test’s assertion is meaningful ([JaCoCo counter definitions](https://www.jacoco.org/jacoco/trunk/doc/counters.html)).

A useful counterexample is a test that calls `user.save()` and then merely asserts that the returned object is not null. It may execute the entire save path while failing to check persistence, uniqueness, or error behavior. A better test names one contract and checks the corresponding observable effect.

## 2. Choose a boundary before choosing a label

Terms such as *unit*, *integration*, *component*, *system*, and *end-to-end* are not universally standardized. Teams should define them by stating which parts are real and which boundaries are crossed. A “unit” might be one pure function, a domain object, or a cohesive module. It need not always be one class isolated from every collaborator. Likewise, an integration test may connect a repository to a real database, or it may test a pair of modules without starting a full application.

| Useful boundary | Typical question | What is real? | What can the result establish? |
|---|---|---|---|
| **Function/domain test** | Does this rule produce the specified result at ordinary and boundary inputs? | The code under test; usually no network or database | The checked rule for the supplied cases or generated properties |
| **Component test** | Does this component coordinate its collaborators correctly? | The component; collaborators may be fakes or controlled adapters | The component contract under the supplied collaborator behavior |
| **Integration test** | Do selected parts work together through their actual boundary? | The actual integration being tested, such as SQL against PostgreSQL | Compatibility and behavior across that boundary in the test environment |
| **System/UI test** | Can a representative user journey complete through the deployed composition? | More of the application, often including UI, service, and storage | The selected journey across those assembled parts |

The distinction is about the **boundary crossed**, not how many assertions a test contains. A test involving two classes may still be a narrow unit test; a single assertion can exercise many services and a live database. Clear naming makes the suite understandable even when team terminology differs.

### A practical portfolio, not a required shape

The “test pyramid” is a helpful design heuristic: keep many fast, focused checks near the code, add tests across important integration boundaries, and retain a smaller set of user-visible journeys. It is not a prescription to maintain a fixed ratio such as 70/20/10. Architecture, risk, infrastructure, and feedback latency determine the right portfolio.

```mermaid
flowchart LR
    S["Static checks<br/>types, formatting, lint"] --> U["Focused behavior tests<br/>fast feedback"]
    U --> I["Boundary and integration tests<br/>real adapters where valuable"]
    I --> E["A few critical system journeys<br/>UI, service, deployment path"]
    S -. "cheap feedback" .-> U
    U -. "more environment and coordination" .-> I
    I -. "broad coverage, higher setup cost" .-> E
```

The arrows describe a common increase in setup and coordination, not an exact runtime law. Some integration tests with an in-memory adapter are cheap; a poorly isolated unit test can be slow or flaky. Measure the suite you have. For a frontend application, Kent C. Dodds’s **Testing Trophy** emphasizes integration tests that exercise behavior through public interfaces. It is a practitioner’s model and argument, not an empirical rule that every frontend should follow. Fowler compares multiple “test shapes” and makes the same important point: these are trade-offs and metaphors, not competing laws ([Fowler, *On the Diverse and Fantastical Shapes of Testing*](https://martinfowler.com/articles/2021-test-shapes.html); [Dodds, *The Testing Trophy*](https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications)).

Use the portfolio to ask: Which defect would each layer catch? How long does it take to learn that the change is wrong? What does the test require to run locally and in CI? A diagram cannot answer those questions for a particular system; observation can.

### Static checks are useful, but they are not behavior tests

A compiler, type checker, formatter, linter, dependency scanner, and static analyzer can catch classes of mistakes without executing a test scenario. They complement behavioral tests. A type checker may reject an invalid state that a test would otherwise need to construct; a unit test may verify a business rule that the type system does not express. Neither tool replaces the other.

## 3. Design tests around behavior

A test should usually survive an internal refactor that preserves the public contract. Prefer a test that checks “the returned items are sorted by timestamp” over one that verifies “the implementation called `sortedBy`.” The first checks a result users or callers depend on; the second couples the test to one implementation choice.

This does not mean interaction tests are always wrong. An interaction can itself be the contract: for example, a payment adapter must not be called after authorization has failed, or a notification must be published once after an order commits. The question is whether the interaction matters externally or is merely an internal step.

### Arrange, Act, Assert

The **Arrange–Act–Assert (AAA)** pattern makes a test’s story visible. **Given–When–Then (GWT)** expresses a similar structure in behavior-oriented language. Neither is a formal test standard, and strict visual separation is not mandatory when it obscures the scenario. Keep setup small enough that the reason for the test remains obvious.

```kotlin
// src/test/kotlin/PricingTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

class PricingTest {
    @Test
    fun `a 20 percent discount reduces 100 dollars to 80 dollars`() {
        val listPrice = Money(cents = 10_000)
        val discount = Percent(20)

        val result = discountedPrice(listPrice, discount)

        assertEquals(Money(cents = 8_000), result)
    }

    @Test
    fun `half-up policy rounds a half cent upward`() {
        assertEquals(Money(cents = 1), discountedPrice(Money(1), Percent(50)))
        assertEquals(Money(cents = 2), discountedPrice(Money(3), Percent(50)))
    }

    @Test
    fun `zero and full discounts define the boundaries`() {
        assertEquals(Money(12_345), discountedPrice(Money(12_345), Percent(0)))
        assertEquals(Money(0), discountedPrice(Money(12_345), Percent(100)))
    }

    @Test
    fun `invalid input is rejected at construction`() {
        assertFailsWith<IllegalArgumentException> { Money(-1) }
        assertFailsWith<IllegalArgumentException> { Percent(-1) }
        assertFailsWith<IllegalArgumentException> { Percent(101) }
    }
}
```

Names should explain the behavior and relevant condition. Backtick names are supported by Kotlin and JUnit; `should ... when ...` is one readable convention, not a required grammar. Avoid names such as `test1`, `works`, or a method name that leaves the scenario unstated. A name is useful when it helps diagnose a failure without opening the test body.

### Example tests and property tests answer different questions

An **example-based test** gives concrete inputs and expected outcomes. It is particularly good for named requirements, regressions, and carefully selected boundary cases. A **property-based test** generates many inputs and checks a general relation. It can explore a wider input space, but the property still has to be correct and informative. A thousand repetitions of a weak assertion do not create strong evidence.

This is the lab’s actual property test. Kotest generates the listed number of values for each property; explicit example tests remain because generated data alone may not exercise a domain-significant boundary such as a half-cent rounding case.

```kotlin
// src/test/kotlin/PricingPropertiesTest.kt
import io.kotest.core.spec.style.FunSpec
import io.kotest.property.Arb
import io.kotest.property.arbitrary.int
import io.kotest.property.arbitrary.long
import io.kotest.property.checkAll
import kotlin.test.assertTrue

class PricingPropertiesTest : FunSpec({
    test("a valid discount keeps a non-negative price within its original range") {
        checkAll(1_000, Arb.long(0L..MAX_SAFE_PRICE_CENTS), Arb.int(0..100)) { cents, rate ->
            val original = Money(cents)
            val result = discountedPrice(original, Percent(rate))
            assertTrue(result.cents in 0L..original.cents)
        }
    }

    test("increasing the discount does not increase the final price") {
        checkAll(
            1_000,
            Arb.long(0L..MAX_SAFE_PRICE_CENTS),
            Arb.int(0..100),
            Arb.int(0..100),
        ) { cents, first, second ->
            val lower = minOf(first, second)
            val higher = maxOf(first, second)
            assertTrue(
                discountedPrice(Money(cents), Percent(lower)).cents >=
                    discountedPrice(Money(cents), Percent(higher)).cents,
            )
        }
    }
})

private const val MAX_SAFE_PRICE_CENTS = 9_000_000_000_000_000_000L
```

For discounting, useful explicit examples include 0%, 100%, and an invalid percentage. A possible property is that, for a nonnegative price and a percentage from 0 through 100, the discounted amount is no greater than the original. That property alone does not prove the rounding policy, so retain exact examples for important rounding boundaries too. The small runnable project in [the companion lab](testing-fundamentals-lab/README.txt) shows examples and a generated property using current JUnit and Kotest APIs.

### Money and numeric boundaries

Binary floating-point values cannot exactly represent many decimal fractions. A test that compares prices such as `89.99` using `Double` and a convenient tolerance can conceal a rounding defect or a wrong currency policy. For simple fixed-scale currencies, integer minor units (for example, cents) make the representation explicit. For variable scales, exchange rates, or accounting rules, use a decimal type and define rounding mode, scale, and when rounding occurs. “Use cents” is not universal: some currencies have different minor-unit conventions, and some calculations require more precision than a minor unit before settlement.

The lab uses cents and a deliberately documented **half-up-to-the-nearest-cent** policy. The policy is part of the example’s contract, not a claim that it fits every jurisdiction or financial domain.

Here is the implementation the test exercises. `Money` and `Percent` reject invalid states at construction; `discountedPrice` states the rounding mode explicitly. A real payment product would also need currency, tax, scale, overflow, and jurisdiction-specific rules.

```kotlin
// src/main/kotlin/Pricing.kt
import java.math.BigDecimal
import java.math.RoundingMode

data class Money(val cents: Long) {
    init {
        require(cents >= 0) { "This example accepts non-negative prices" }
    }
}

@JvmInline
value class Percent(val value: Int) {
    init {
        require(value in 0..100) { "Percent must be between 0 and 100" }
    }
}

/** Rounds the discounted amount half-up to the nearest cent. */
fun discountedPrice(price: Money, discount: Percent): Money {
    val factor = BigDecimal.valueOf((100 - discount.value).toLong())
    val discountedCents = BigDecimal.valueOf(price.cents)
        .multiply(factor)
        .divide(BigDecimal.valueOf(100), 0, RoundingMode.HALF_UP)
        .longValueExact()
    return Money(discountedCents)
}

interface UserRepository {
    fun findName(id: String): String?
}

class UserGreeting(private val repository: UserRepository) {
    fun greeting(id: String): String? = repository.findName(id)?.let { "Hello, $it" }
}

class FakeUserRepository(private val names: Map<String, String>) : UserRepository {
    override fun findName(id: String): String? = names[id]
}
```

A fake makes the component’s two outcomes easy to see without pretending to verify a database. The test names the component boundary and checks the returned behavior; the fake is simple enough to inspect. The lab’s full `UserGreetingTest.kt` also checks the missing-user case.

```kotlin
// src/test/kotlin/UserGreetingTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class UserGreetingTest {
    @Test
    fun `component greets a name returned by its repository`() {
        val component = UserGreeting(FakeUserRepository(mapOf("u-1" to "Ada")))

        assertEquals("Hello, Ada", component.greeting("u-1"))
    }

    @Test
    fun `component returns null when the repository has no user`() {
        val component = UserGreeting(FakeUserRepository(emptyMap()))

        assertNull(component.greeting("missing"))
    }
}
```

## 4. Test doubles and controlled collaborators

When a component depends on storage, time, a remote service, or randomness, replace a dependency only when doing so improves control or isolates a boundary you are not trying to test. Common test doubles include:

- A **stub** returns predetermined answers.
- A **fake** is a lightweight working implementation, such as an in-memory repository. It has behavior, and that behavior may differ from production.
- A **mock** records or constrains interactions for a specific assertion.
- A **spy** observes calls to an existing object, sometimes while retaining its real behavior.

These names are often used loosely. State the practical choice rather than arguing about taxonomy. Excessive mocking can cause tests to pass while real adapters disagree with the imagined mock behavior. A fake database is especially not proof that production SQL, isolation, constraints, or migrations work. Keep at least some tests against the real boundary when that boundary is a meaningful risk. The separate [[mocking-strategies]] chapter compares when each choice helps and when it creates coupling.

### Deterministic tests

A test should not depend on wall-clock timing, random unseeded data, an unspecified execution order, or a remote service that changes independently. Inject a clock, seed a generator, use unique temporary data, and make cleanup explicit. These techniques make a failure reproducible. They do not make the production system deterministic; they make the *test’s conditions* understandable.

When a test depends on an external service by design, record which service and configuration it uses, isolate test data, set clear timeouts, and distinguish a product failure from an unavailable dependency. A retry can be appropriate for transient infrastructure, but silently retrying every failed test can hide a real intermittent defect. Preserve first-failure evidence and monitor retry counts.

## 5. Integration and system tests

Integration tests should exercise the real boundary whose compatibility matters. For persistence, this often means running the actual database engine or a compatible managed test instance, applying migrations, then checking behavior through the repository or application API. A substitute may be quicker but fail to reproduce SQL dialect differences, transaction behavior, or constraints.

For Kotlin/JVM services, Testcontainers can provision disposable dependencies when Docker-compatible infrastructure is available; the current [Spring Boot Testcontainers documentation](https://docs.spring.io/spring-boot/reference/testing/testcontainers.html) describes supported patterns. A complete test must still align the container version, schema/migrations, connection configuration, cleanup, and test lifecycle. A code fragment that names `PostgreSQLContainer` is not automatically a working integration test.

Android tests have distinct execution environments. [Local tests](https://developer.android.com/training/testing/local-tests) run on the development machine and suit code that does not require the Android framework runtime. [Instrumented tests](https://developer.android.com/training/testing/instrumented-tests) run on an Android device or emulator. Room documents testing DAOs with an in-memory database ([Room database tests](https://developer.android.com/training/data-storage/room/testing-db)); Jetpack Compose tests find UI elements through semantics and exercise user-visible behavior ([Compose testing](https://developer.android.com/develop/ui/compose/testing)). These sources describe tools and boundaries; they do not imply that every Android app needs the same exact split. See [[android-testing]] for Android-specific setup and lifecycle details.

System or end-to-end tests should cover a small set of high-value user journeys: for example, a user can sign in, submit an order, and see the resulting confirmation. They are broad by design, so their failures can be harder to localize. Put edge-case permutations and detailed business-rule matrices closer to the relevant logic when those tests give faster and clearer feedback. “Test it at the lowest possible level” is only a heuristic: if a defect can occur at a boundary, at least one test should cross that boundary.

## 6. Fixtures, isolation, and lifecycle

A fixture is the state and data needed for a scenario. A factory can reduce repetition, but defaults should not hide important facts. If changing a default silently changes many tests, the factory has become an implicit shared fixture rather than a clarity aid.

Prefer a fresh mutable fake for each test unless shared state is itself the behavior under examination. Setup and cleanup hooks such as JUnit’s `@BeforeEach` and `@AfterEach` help manage lifecycle; they are not automatic isolation if they reuse a shared database, static object, or external account. Keep a test’s significant input visible near its assertion.

Useful test-data guidance:

- Name builders by domain role (`validOrder`, `expiredSession`) instead of generic `defaultObject` when the role conveys intent.
- Make exceptional fields explicit in the test that uses them.
- Use fixed clocks and stable identifiers; avoid dependence on the machine’s locale or time zone.
- Clean up resources even when assertions fail.
- Test order independence by running tests in randomized order when the framework supports it.

## 7. What to test—and what not to reach for first

Prioritize observable behavior and risk:

- Business rules, permission decisions, calculations, and state transitions.
- Empty, minimum, maximum, invalid, duplicate, and boundary inputs that matter to the contract.
- Error behavior and recovery paths, not only successful cases.
- Regressions: first make the defect reproducible, then fix it and retain the regression test.
- Interactions at important boundaries, such as transaction, serialization, authorization, and external API behavior.

Usually do not test a private helper directly just because it exists. If it matters, its effect should normally be observable through the owning public behavior; if it is complex enough to deserve independent tests, it may deserve a clearer module boundary. But “never test private methods” is too absolute: legacy constraints, language visibility, or a focused algorithm can justify a different choice. Prefer testing stable contracts, and refactor when internal tests obstruct safe change.

Trivial data holders and generated accessors may need no dedicated test when they contain no behavior. Configuration still needs verification when a wrong value can break startup, security, or deployment. Third-party libraries are not your test target, but your integration with them is. These are prioritization rules, not categorical exemptions.

## 8. Coverage, mutation testing, and confidence

Coverage can show unexecuted lines or branches and help locate gaps. It cannot tell whether a test checks the right result, whether an untested path is important, or whether the product meets a user need. A universal “80% minimum” or “90% for every payment path” has no meaning without context, denominator, tooling, and risk policy. If a team chooses a threshold, document the metric and treat it as a prompt for review rather than a proof of quality.

Mutation testing changes a program in small ways—such as reversing a comparison—and checks whether tests detect those changes. A surviving mutation may reveal a missing assertion, but it can also be equivalent to the original behavior or outside the tested contract. Mutation scores are another diagnostic, not a universal quality score. Use them selectively where missing a defect is costly and results are actionable.

Confidence comes from a coherent body of evidence: review, static analysis, focused tests, integration checks, production telemetry, and feedback from users. Testing is one layer in the larger delivery and operations process; for platform delivery see [[android-ci-cd]], and for system behavior after release see [[observability]] and [[network-observability]].

## 9. Flaky tests and test theater

A **flaky test** produces different outcomes without a relevant product change. Common causes include timing races, hidden shared state, order dependence, unbounded network calls, non-deterministic data, and a mismatch between test and production environments. Investigate the source before adding retries. Retries with logging can be a temporary diagnostic; a retry policy that turns red failures green without recording them conceals information.

A **brittle test** fails after an internal change even though the promised behavior remains the same. A test that checks a collection’s incidental order is brittle if order is not part of the contract. If order *is* a contract, asserting it is correct. The remedy is not to delete assertions but to clarify which behavior callers rely on.

**Test theater** includes tests that always pass, assert only non-nullity, mock the entire system into agreement, or rerun an empty test suite while reporting success. A useful counterexample is a test that verifies a service calls `repository.save()` but never checks what was saved or whether the real database constraint works. Replace it with one observable contract test and an integration test for the relevant persistence boundary.

## 10. A review checklist

Before adding a test, ask:

1. What user or caller promise, risk, or regression is this test about?
2. What input and initial state make the scenario specific?
3. Which boundary must be real for this test to provide evidence?
4. What should fail if behavior is wrong? Does the assertion distinguish correct from incorrect behavior?
5. Can the test run repeatably, and is setup/cleanup visible?
6. Would a future internal refactor that preserves the contract leave this test intact?
7. Is there already a test at this boundary, and what distinct risk would the new one cover?

If the answer is vague, improve the scenario before adding more tests. The goal is not the largest test suite; it is a suite whose evidence is fast enough, relevant enough, and understandable enough to guide changes.

## Check your understanding

<details>
<summary>Why is a passing test suite not proof that software has no bugs?</summary>

A suite checks selected observations for selected inputs, environments, and assumptions. Passing establishes only that those checks did not detect a violation. It does not cover every possible execution or establish that the requirement itself is correct. Formal proofs can establish stronger claims only relative to explicit models and assumptions.
</details>

<details>
<summary>Must a project keep a fixed 70/20/10 test ratio?</summary>

No. The pyramid is a heuristic about feedback cost and risk distribution. The right portfolio depends on architecture, failure modes, runtime, and maintenance cost. Measure the actual suite and explain the boundary each layer protects.
</details>

<details>
<summary>Why can a test with full line coverage still be weak?</summary>

Execution is not the same as checking. If the test runs the code but its assertion would also pass for an incorrect result, it supplies little evidence. Coverage tools report execution counters, not the semantic strength of assertions.
</details>

<details>
<summary>When is a mock preferable to a fake or a real dependency?</summary>

Use a mock when a particular interaction is itself part of the contract and the assertion remains stable. Use a fake when lightweight stateful behavior is useful, while remembering it can diverge from production. Use the real boundary when compatibility is the risk—for example, when SQL behavior or a schema migration must be checked.
</details>

<details>
<summary>What should make an end-to-end test worth its cost?</summary>

It should cover a high-value user journey whose assembled behavior matters. Keep the set focused enough that setup, runtime, and failure diagnosis remain manageable; exercise large edge-case matrices at more focused boundaries when possible.
</details>

## Further learning

| If you want to… | Continue with… | Why |
|---|---|---|
| Practice Red–Green–Refactor | [[tdd-practice]] | Build tests and implementation in small feedback cycles |
| Choose and use test doubles | [[mocking-strategies]] | Compare fakes, stubs, mocks, and interaction assertions |
| Run the examples | [the companion Kotlin/JUnit lab](testing-fundamentals-lab/README.txt) | Compile and execute the chapter’s money and repository examples |
| Test Android applications | [[android-testing]] | Device, framework, Room, and UI test boundaries |
| Improve code structure for change | [[solid-principles]] | Connect dependency boundaries to testability |
| Return to the programming map | [[programming-overview]] | See how testing fits into the wider learning path |

## Sources and further reading

- [Fowler, *The Practical Test Pyramid*](https://martinfowler.com/articles/practical-test-pyramid.html) and [*On the Diverse and Fantastical Shapes of Testing*](https://martinfowler.com/articles/2021-test-shapes.html) — practitioner models and trade-offs, not fixed ratios.
- [Dodds, *The Testing Trophy and Testing Classifications*](https://kentcdodds.com/blog/the-testing-trophy-and-testing-classifications) — an author’s model and rationale, particularly for frontend applications.
- [JUnit 6.1.3 User Guide](https://docs.junit.org/6.1.3/overview.html) — current versioned test framework documentation used by the lab.
- [Kotest Framework documentation](https://kotest.io/docs/framework/testing-styles.html) and [property testing](https://kotest.io/docs/proptest/property-based-testing.html) — styles and generated properties.
- [JaCoCo: Counters](https://www.jacoco.org/jacoco/trunk/doc/counters.html) — definitions of the reported coverage counters.
- [Android: Local tests](https://developer.android.com/training/testing/local-tests), [instrumented tests](https://developer.android.com/training/testing/instrumented-tests), [Room database testing](https://developer.android.com/training/data-storage/room/testing-db), and [Compose testing](https://developer.android.com/develop/ui/compose/testing) — platform-specific boundaries and supported approaches.
- [Spring Boot: Testcontainers](https://docs.spring.io/spring-boot/reference/testing/testcontainers.html) — integration testing with managed containers.
- Beck, Kent, *Test-Driven Development: By Example*. Addison-Wesley, 2002 — further reading on the feedback cycle; this chapter does not claim to reproduce or independently verify the book’s full text.

---

*Last substantively reviewed: 2026-11-06.*
