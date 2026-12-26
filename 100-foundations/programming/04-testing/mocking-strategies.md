---
title: "Test Doubles: Choosing Mocks, Stubs, Fakes, and Spies"
aliases:
  - "Mocking: стратегии подмены зависимостей в тестах"
created: 2026-02-19
modified: 2026-11-06
type: concept
lang: en
tags:
  - topic/programming
  - topic/testing
  - topic/kotlin
related:
  - "[[testing-fundamentals]]"
  - "[[tdd-practice]]"
  - "[[solid-principles]]"
  - "[[kotlin-testing]]"
  - "[[android-async-testing]]"
---

# Test doubles: choosing mocks, stubs, fakes, and spies

Suppose registering a member should send a welcome message. A test that contacts the real messaging provider may be slow, expensive, rate-limited, and nondeterministic. A test that never observes the messaging boundary can pass even when no message is sent. A test double gives the test a controlled substitute at that boundary—but the useful question is not “Which mocking library should I use?” It is “What behavior must this test establish, and what is the simplest dependable way to observe it?”

This chapter builds on [[testing-fundamentals]]: a test arranges a scenario, acts on the system under test, and checks an observable result. A double changes the environment around that system; it does not make a test correct by itself. The most maintainable tests usually replace only the boundary that would otherwise make the scenario nondeterministic or costly. They keep domain rules real, assert outcomes at the level the product promises, and avoid specifying incidental implementation details.

## The terms describe roles, not a quality ranking

Gerard Meszaros uses **test double** as the umbrella term for an object that stands in for a collaborator during a test. The familiar names describe different roles. Libraries sometimes blur those roles, so classify a test by what its substitute does and what the test verifies—not merely by the class name or framework API.

| Double | What it does | Typical reason to use it | What the test should inspect |
| --- | --- | --- | --- |
| **Dummy** | Fills a required parameter but is not used by the scenario. | An API requires a value irrelevant to this test. | No behavior of the dummy. |
| **Stub** | Returns preselected answers or exposes prearranged state. | Drive the system down a particular branch without a real dependency. | The system’s result or state change. |
| **Fake** | Implements a simplified working version of a dependency. | Exercise realistic collaboration without an external service. | The result, using the fake’s documented limits. |
| **Spy** | Records calls to an object that may still execute real behavior. | Observe a narrow interaction while retaining useful real behavior. | The interaction that is part of the contract. |
| **Mock** | Has expectations that the test verifies, often about calls and arguments. | A particular externally visible interaction is itself the behavior under test. | The expected call, arguments, count, or order when order matters. |

A stub and a mock are not distinguished by whether either can return values: a mock can be stubbed, and a framework may call several features “mocking.” The useful distinction is the test’s assertion style. A **state/result-oriented** test asks what value or state the operation produced. An **interaction-oriented** test asks whether a meaningful command was sent to a collaborator. Neither style is universally correct. Fowler’s discussion of “Mocks Aren’t Stubs” is a useful explanation of this difference; it is a design choice, not a reason to ban one category of double.

```mermaid
flowchart TD
    A[What makes this scenario hard to test?] --> B{Is there a real boundary to replace?}
    B -->|No| C[Keep the real collaborator]
    B -->|Yes: answers or state| D{Can a small in-memory implementation model it?}
    D -->|Yes| E[Use a fake when its limits are explicit]
    D -->|No, fixed answer is enough| F[Use a stub]
    B -->|Need to check an external command| G[Use a mock or a narrow spy]
    C --> H[Assert the product-visible result]
    E --> H
    F --> H
    G --> I[Assert only contract-relevant interaction]
```

### Start with the contract, not the double taxonomy

For the welcome-message example, there are at least two legitimate contracts:

1. “A member is registered, and the returned profile contains the normalized address.” The result is central. A fake repository and a stub clock keep the test deterministic; assert the returned profile and persisted state.
2. “When registration succeeds, a welcome message is sent to the normalized address.” The outgoing command is central. Assert that one message with the expected recipient and content is submitted. If the message is sent through a queue, the contract may be the queued command rather than a call to a particular internal helper.

A test can check both, but do not add interaction assertions just because the framework makes them easy. A call count of one is valuable only when duplicate sends are a real failure. Exact call order is valuable only when order affects the contract. Otherwise, these assertions couple a test to the current implementation and can make a behavior-preserving refactor look like a regression.

## A small fake is often clearer than a scripted mock

The following Kotlin example uses the standard library only. The in-memory repository is a fake: it really stores members, but it does not claim to reproduce database transactions, locking, collation, or network failure. The clock is a stub because its fixed answer is all the scenario needs. These limitations are part of the test’s meaning.

```kotlin
import java.time.Instant

data class Member(val email: String, val createdAt: Instant)

interface MemberRepository {
    fun save(member: Member)
    fun findByEmail(email: String): Member?
}

class InMemoryMembers : MemberRepository {
    private val members = mutableMapOf<String, Member>()

    override fun save(member: Member) {
        members[member.email] = member
    }

    override fun findByEmail(email: String): Member? = members[email]
}

fun interface Clock {
    fun now(): Instant
}

class MemberService(
    private val members: MemberRepository,
    private val clock: Clock,
) {
    fun register(rawEmail: String): Member {
        val email = rawEmail.trim().lowercase()
        require(email.contains('@')) { "Email must contain @" }
        require(members.findByEmail(email) == null) { "Member already exists" }
        return Member(email, clock.now()).also(members::save)
    }
}

fun main() {
    val repository = InMemoryMembers()
    val fixedTime = Instant.parse("2026-01-02T03:04:05Z")
    val service = MemberService(repository, Clock { fixedTime })

    val created = service.register("  Ada@Example.COM  ")
    check(created.email == "ada@example.com")
    check(created.createdAt == fixedTime)
    check(repository.findByEmail("ada@example.com") == created)

    val duplicateRejected = runCatching {
        service.register("ADA@example.com")
    }.exceptionOrNull()
    check(duplicateRejected is IllegalArgumentException)
    check(repository.findByEmail("ada@example.com") == created)
    println("5 contract checks passed")
}
```

The checks cover normalization, deterministic time, persistence through the repository boundary, and duplicate rejection without corrupting the stored value. They do not prove that the production database enforces uniqueness under concurrent requests. That needs an integration test against the real persistence behavior, typically with a disposable database or a controlled environment. A fake provides fast feedback about service logic; it cannot validate semantics it does not implement.

Notice also the seam: `MemberService` receives its collaborators through its constructor. This is dependency injection in its simplest form. A large dependency-injection framework is not required to substitute a collaborator in a test; ordinary constructor parameters are enough. If code constructs a network client deep inside a method, the test becomes harder to isolate. That is a design signal to expose a meaningful boundary, not evidence that every object should become an interface.

## Choosing among the common approaches

### Use the real implementation when it is safe and deterministic

Value objects, pure functions, parsers, formatters, and small domain rules generally need no double. Replacing them can remove the very behavior the test is meant to exercise. An in-memory collection may also be simpler than a mocked collection if the scenario depends on realistic collection behavior.

A real collaborator is not always an all-or-nothing choice. A test may use the real domain service and fake its repository, or use the real repository against a temporary database while replacing only the remote payment gateway. Choose the narrowest boundary that makes the test repeatable and keeps the behavior under examination real.

### Use a stub for controlled answers

A stub is useful when the system needs a particular answer from a dependency: a clock returns a fixed instant; a repository returns “not found”; a pricing client returns a known quote. Prefer a few named answers that explain the scenario over a long script whose every step mirrors the implementation.

A stub can make a test pass while hiding a broken interaction. If “not found” is returned regardless of the requested key, a test might never detect that the service queried the wrong member. When the input to the dependency matters, use a fake that implements lookup semantics or verify the specific argument if that interaction is part of the contract.

### Use a fake when its model is small and honest

A fake has working behavior, often backed by memory. Examples include an in-memory repository, a deterministic scheduler, or a local filesystem abstraction. Fakes are valuable when repeated tests need realistic semantics and when writing expectations call by call would be cumbersome.

Keep the fake’s limits visible. An in-memory map is not “equivalent to PostgreSQL”: it may not model constraints, isolation, ordering, null behavior, or failure modes. Name it explicitly (`InMemoryMembers`), document the behavior it models, and pair it with integration tests for production-specific guarantees.

### Use a mock when the interaction is the behavior

A mock is appropriate when a command leaving the unit is itself important: publish one event, charge an account once, send a message to the intended recipient, or avoid calling a destructive operation on invalid input. Mock the boundary whose behavior matters; do not mock every object touched along the way.

If a test asserts several internal calls, ask whether the product contract really requires them. A refactor that replaces two internal calls with one may preserve behavior. Tests that fail solely because of that change are checking the call choreography, not necessarily the result users depend on.

### Use a spy sparingly

A spy observes calls while retaining some real behavior. This can help when a legacy boundary is difficult to replace or when a narrow interaction must be observed without reimplementing the collaborator. But spies can be surprising: real methods may run, partial stubbing can interact with real state, and framework-specific spy behavior matters. If the test needs full control over behavior, prefer an explicit fake or mock rather than a spy that accidentally reaches a database or network.

## Kotlin with MockK: a focused example

The library example below tests the outgoing-message contract. MockK supports regular and suspending functions, argument capture, object mocking, and verification. Use these capabilities only where they make the contract clearer. Versioned library behavior can change, so this runnable example uses the pinned dependency versions shown here; consult the [MockK documentation](https://mockk.io/) and the project’s [published Maven metadata](https://repo.maven.apache.org/maven2/io/mockk/mockk/maven-metadata.xml) before changing them.

```kotlin
// build.gradle.kts
plugins {
    kotlin("jvm") version "2.3.21"
}

repositories { mavenCentral() }

dependencies {
    testImplementation("io.mockk:mockk:1.14.11")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.11.0")
}

tasks.register<JavaExec>("runStandardLibraryExamples") {
    dependsOn(tasks.testClasses)
    classpath = sourceSets["test"].runtimeClasspath
    mainClass.set("MockingStrategiesExamplesKt")
}

tasks.register<JavaExec>("runMockingStrategiesExamples") {
    dependsOn(tasks.testClasses)
    classpath = sourceSets["test"].runtimeClasspath
    mainClass.set("MockKStrategiesExamplesKt")
}
```

This source is a standalone executable lab, not a JUnit test class. The companion [Gradle lab project](mocking-strategies-lab/) contains this exact source in `src/test/kotlin/MockKStrategiesExamples.kt`; run `gradle --project-dir mocking-strategies-lab runStandardLibraryExamples runMockingStrategiesExamples`. The lab contains the standard-library example as a second source. The assertions use `check`, so a failed result or interaction stops the program with an exception.

```kotlin
import io.mockk.*
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest

interface MessageGateway {
    suspend fun send(recipient: String, body: String)
}

interface ProfileRepository {
    suspend fun find(id: String): String?
}

class WelcomeService(
    private val profiles: ProfileRepository,
    private val gateway: MessageGateway,
) {
    suspend fun welcome(id: String): Boolean {
        val address = profiles.find(id) ?: return false
        gateway.send(address, "Welcome")
        return true
    }
}

class Mailer(private val gateway: MessageGateway) {
    suspend fun send(recipient: String, body: String) = gateway.send(recipient, body)
}

class Counter {
    var value = 0
    fun increment() { value += 1 }
}

object RuntimeIdentity {
    fun current(): String = "production"
}

class MockingStrategiesExamples {
    fun controlledAnswer() = runTest {
        val profiles = mockk<ProfileRepository>()
        val gateway = mockk<MessageGateway>()
        coEvery { profiles.find("member-7") } returns "ada@example.test"
        coEvery { gateway.send(any(), any()) } just Runs

        val welcomed = WelcomeService(profiles, gateway).welcome("member-7")

        check(welcomed)
        coVerify(exactly = 1) { gateway.send("ada@example.test", "Welcome") }
        confirmVerified(gateway)
    }

    fun captureTheCommand() = runTest {
        val gateway = mockk<MessageGateway>()
        val sent = slot<String>()
        coEvery { gateway.send(capture(sent), any()) } just Runs

        Mailer(gateway).send("ada@example.test", "Welcome")

        check(sent.captured == "ada@example.test")
        coVerify(exactly = 1) { gateway.send(any(), "Welcome") }
        confirmVerified(gateway)
    }

    fun relaxOnlyAUnitEffect() = runTest {
        val gateway = mockk<MessageGateway>(relaxUnitFun = true)
        gateway.send("ada@example.test", "Welcome")
        coVerify(exactly = 1) { gateway.send("ada@example.test", "Welcome") }
        confirmVerified(gateway)
    }

    fun spyRetainsRealBehavior() {
        val original = Counter()
        val spy = spyk(original)
        spy.increment()
        check(spy.value == 1)
        verify(exactly = 1) { spy.increment() }
    }

    fun objectMockHasAScopedLifetime() {
        check(RuntimeIdentity.current() == "production")
        mockkObject(RuntimeIdentity) {
            every { RuntimeIdentity.current() } returns "test"
            check(RuntimeIdentity.current() == "test")
            verify(exactly = 1) { RuntimeIdentity.current() }
        }
        check(RuntimeIdentity.current() == "production")
    }

    @OptIn(ExperimentalCoroutinesApi::class)
    fun coroutineDelayUsesVirtualTime() = runTest {
        val gateway = mockk<MessageGateway>()
        coEvery { gateway.send(any(), any()) } coAnswers { delay(1_000) }

        val sending = launch { gateway.send("ada@example.test", "Welcome") }
        advanceUntilIdle()
        sending.join()

        check(testScheduler.currentTime == 1_000L)
        coVerify(exactly = 1) { gateway.send("ada@example.test", "Welcome") }
        confirmVerified(gateway)
    }
}

fun main() {
    val examples = MockingStrategiesExamples()
    examples.controlledAnswer()
    examples.captureTheCommand()
    examples.relaxOnlyAUnitEffect()
    examples.spyRetainsRealBehavior()
    examples.objectMockHasAScopedLifetime()
    examples.coroutineDelayUsesVirtualTime()
    println("6 MockK scenarios passed")
}
```

There are six scenarios: a controlled answer, captured command, relaxed `Unit` effect, spy, scoped object mock, and virtual-time coroutine. The test checks one external command with exact arguments; it does not verify every internal call to `ProfileRepository.find`, because the result and outgoing command are enough for the contract being demonstrated. Adding `coVerify { profiles.find(...) }` would be reasonable if querying that exact identifier were itself an important boundary contract.

`relaxUnitFun = true` relaxes `Unit`-returning functions; it does not supply sensible values for arbitrary return types. A broad relaxed mock can conceal an unstubbed call; MockK also documents that relaxed generic return types can fail with a class-cast error. Prefer explicit stubs when a returned value affects the scenario. If an unstubbed interaction would indicate a bug, a strict mock is often safer.

MockK’s `spyk(original)` creates a spy using the original object’s state; it should not be treated as a transparent wrapper around the same identity. A spy normally calls real behavior unless a method is explicitly stubbed. Avoid a spy when the real behavior could perform an external side effect. Mocking singleton objects is scoped in the example so the original behavior is restored even if the test block exits exceptionally; global or static mocking can affect other code in the same JVM, so keep such scopes narrow and do not run conflicting tests concurrently without checking the framework’s behavior.

## Coroutines: virtual time has a boundary

`runTest` provides a controlled coroutine test scope and scheduler. Delays scheduled on dispatchers using that test scheduler can advance virtually, allowing tests to exercise timeouts and retry delays without waiting in real time. The `advanceUntilIdle()` call in the example advances tasks known to the scheduler until it has no work to run. It does not fast-forward arbitrary blocking calls, real network requests, or work launched onto an unrelated dispatcher. Inject a test dispatcher or scheduler where appropriate, and make the production boundary replaceable when the test must control it.

The [kotlinx.coroutines test guide](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/) documents `runTest`, `TestScope`, scheduler sharing, and virtual-time controls. A test that calls `delay` on an unrelated dispatcher may still wait in real time. That is not a flaky scheduler; it means the work is outside the scheduler being controlled.

## Failure modes and better alternatives

### Over-specified interaction tests

A test that asserts every collaborator call and its exact order can be coupled to a private choreography. Before adding an assertion, state the failure it would detect in product terms. “A second charge must never be submitted” is a clear contract. “The validator is called before the mapper” may only describe today’s implementation.

### Doubles that lie about production behavior

A fake is useful only for the behavior it models. An in-memory repository may not reproduce uniqueness under concurrent writes. A fake HTTP client may not reproduce DNS failures or TLS negotiation. Keep unit tests fast, but add a small number of integration or contract tests at the boundary where those production semantics matter. This is a testing-pyramid decision; it is not a mandate to avoid real dependencies in every test.

### Hidden defaults and relaxed mocks

A relaxed mock can reduce boilerplate when ignored calls return `Unit`. It can also make a test pass with an unexpected interaction or provide a meaningless default. Stub only what the scenario depends on, and verify behavior only when that interaction matters. If a test needs a long list of stubs, consider whether a fake or a smaller unit gives the scenario a clearer model.

### Mocking static functions and singletons as routine design

Static and object mocking can isolate legacy code, but it introduces process-wide or class-level state that requires cleanup and careful test isolation. Prefer injecting a clock, identifier generator, environment reader, or client where it forms a real boundary. Do not add an interface solely to mock a pure function; ordinary parameters or a small wrapper may be clearer.

### Assertions on private implementation

A private helper is not usually a contract. Test through the public operation that depends on it, so the suite remains useful when internals change. If a method is hard to test except by reaching into private state, revisit the responsibility boundary and the observable behavior before weakening encapsulation.

## A practical decision procedure

1. **Name the behavior under test.** Write one sentence in terms of a result or externally visible command.
2. **Keep deterministic production code real.** Replace only a boundary that introduces cost, nondeterminism, isolation risk, or unavailable infrastructure.
3. **Choose the simplest double that models the scenario.** Use a fixed answer for a stub, working in-memory semantics for a fake, and expectations for a mock when the interaction is the contract.
4. **Assert at the contract boundary.** Prefer returned values and state changes unless an outgoing command is itself important. Capture an argument only when its contents affect the contract.
5. **Check the production-specific guarantee elsewhere.** Use integration or contract tests for database, broker, filesystem, or provider behavior that an in-memory double cannot establish.
6. **Review the cost of the setup.** Several layers of scripted answers may signal a test that is too broad or a unit with too many responsibilities. There is no universal mock-count threshold; judge whether the scenario remains understandable and stable under behavior-preserving refactoring.

This connects naturally to [[tdd-practice]]: the chosen test seam shapes the feedback loop, while the assertion defines what the test protects. It also connects to [[solid-principles]] and [[concept-dependency-injection]]: explicit boundaries make substitution possible, but adding abstractions without a real variation or test seam can make design harder rather than better. For coroutine-specific testing in Android, continue with [[android-async-testing]].

## Sources and further reading

- [MockK documentation](https://mockk.io/) — stubbing, verification, coroutine support, relaxed mocks, spies, object and static mocking, and argument capture. Version-specific behavior should be checked against the version used by the project.
- [MockK Maven metadata](https://repo.maven.apache.org/maven2/io/mockk/mockk/maven-metadata.xml) — published artifact versions. The example pins a version so that its dependency declaration is reproducible; it is not a claim that one version is best for every project.
- [Gerard Meszaros, “Test Double”](https://martinfowler.com/bliki/TestDouble.html) — the umbrella terminology and common categories.
- [Martin Fowler, “Mocks Aren’t Stubs”](https://martinfowler.com/articles/mocksArentStubs.html) — state/result-oriented and interaction-oriented verification styles.
- [kotlinx.coroutines test API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/) — `runTest`, test scopes, schedulers, and virtual-time behavior.

The source material was checked on 2026-11-06. Framework versions and APIs can change; treat the dependency pins as an executable example and verify them against the project's current Kotlin/JVM toolchain before adopting them.
