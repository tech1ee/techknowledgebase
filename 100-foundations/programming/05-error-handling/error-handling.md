---
title: "Error Handling: Exceptions, Results, and Recovery Boundaries"
created: 2026-02-19
modified: 2026-11-06
aliases:
  - "Обработка ошибок: от исключений до типизированных ошибок"
type: concept
tags:
  - topic/programming
  - topic/error-handling
  - topic/kotlin
related:
  - "[[resilience-patterns]]"
  - "[[solid-principles]]"
  - "[[kotlin-basics]]"
  - "[[kotlin-coroutines]]"
---

# Error Handling: Exceptions, Results, and Recovery Boundaries

Error handling decides what to do when an operation cannot complete as intended. The right response depends on why it failed, what the caller can meaningfully do, and which side effects may already have happened. A missing optional image, an invalid order, a timed-out database request, and a violated internal invariant are all “errors” in everyday speech, but they do not belong in one undifferentiated catch block.

Kotlin uses unchecked exceptions: the compiler does not require callers to catch or declare them. The language and standard library also provide nullable types and Result&lt;T&gt;, while sealed types can model domain-specific outcomes. Arrow adds abstractions such as Either and a Raise DSL. These choices make different contracts visible; none automatically guarantees that a caller responds correctly. This chapter develops those choices from the boundary inward. For timeouts, retries, circuit breakers, and bulkheads, continue to [[resilience-patterns]].

## Start with the kind of outcome

A helpful distinction is between **expected domain outcomes**, **operational failures**, and **defects or invariant violations**. This is not a hierarchy in which a class is always recoverable: the same I/O failure may be recoverable for an optional thumbnail and critical for payment authorization. Recovery is a policy decision at a particular boundary, informed by the operation and its side effects.

| Situation | Example | Useful representation | Boundary question |
|---|---|---|---|
| Expected domain outcome | User is absent; email is already registered | null, sealed outcome, or typed error | Is this normal, and does the caller need its reason? |
| Operational failure | File read fails; service times out | Narrowly caught exception, Result&lt;T&gt;, or typed infrastructure error | Can it be retried, deferred, or replaced safely? |
| Defect or broken invariant | Impossible state, violated internal assumption | Fail visibly; preserve diagnostic context | Which invariant broke, and how can more damage be prevented? |
| Process-level failure | Memory exhaustion, VM failure | Usually not a local recovery attempt | Can a supervisor safely restart the process or workload? |

“Fatal” is a consequence of context and recovery policy, not a fourth exception family that should always trigger process shutdown. A security incident may require rejecting a request, revoking a credential, isolating a workload, or escalating to an operator. An unconditional shutdown from a low-level helper can itself create a denial of service. Malformed data may be quarantined rather than crashing an entire service.

~~~mermaid
flowchart TD
    A[Operation cannot complete] --> B{What does this boundary know?}
    B -->|Expected domain outcome| C[Return an explicit domain outcome]
    B -->|Known operational exception| D[Translate narrowly; retry only if safe]
    B -->|Cancellation signal| E[Propagate cancellation]
    B -->|Unexpected defect or invariant breach| F[Fail visibly with safe diagnostic context]
    C --> G[Caller chooses user-visible behavior]
    D --> G
    F --> H[Monitoring and recovery policy]
~~~

## Exceptions: exceptional control transfer

An exception unwinds the current call stack until a matching handler is found. It is useful when an operation cannot continue normally and the current layer cannot make the decision. Catch it at a boundary that can take meaningful action: translate the failure, release or roll back a resource, return a documented response, retry a safe operation, or let a higher-level supervisor act.

Kotlin’s exception guide describes Kotlin exceptions as unchecked. Java distinguishes checked exception classes during compile-time checking; Kotlin does not require the same catch-or-declare treatment. A Java method called from Kotlin can still throw, but the compiler will not force a Kotlin caller to handle it ([Kotlin exception guide](https://kotlinlang.org/docs/exceptions.html); [Java Language Specification, Exceptions](https://docs.oracle.com/javase/specs/jls/se25/html/jls-11.html)).

### Catch the failure you can handle

Prefer catching a specific exception at the boundary that understands it. Do not catch Throwable just to convert every failure into a normal value: that can capture OutOfMemoryError, StackOverflowError, and coroutine cancellation as if they were ordinary domain outcomes. Catching Exception is broader than catching a named I/O or parsing failure and needs a clear rationale.

~~~kotlin
// src/main/kotlin/IoBoundary.kt
import java.io.IOException
import java.nio.file.Files
import java.nio.file.Path
import java.util.concurrent.CancellationException

fun readText(path: Path): Result<String> =
    try {
        Result.success(Files.readString(path))
    } catch (error: IOException) {
        Result.failure(error)
    }

suspend fun <Value> catchingIoPreservingCancellation(
    block: suspend () -> Value,
): Result<Value> = try {
    Result.success(block())
} catch (cancelled: CancellationException) {
    throw cancelled
} catch (io: IOException) {
    Result.failure(io)
}
~~~

This represents an IOException as failure while leaving unrelated programming errors visible. It still does not decide what a caller should do with a missing file versus a permission failure. If that distinction matters, translate it at a layer with enough context. Do not attach secrets, tokens, full request bodies, or personal data to exception messages and logs.

Use finally for cleanup that must happen whether the operation succeeds or fails. For Closeable resources, Kotlin’s use usually expresses the lifecycle more safely. Cleanup must not hide the original failure; if closing can also fail, define a suppression or reporting policy.

### Preconditions are not the same as input validation

Kotlin provides require, check, requireNotNull, checkNotNull, and error:

- require(condition) indicates an invalid caller argument; it throws IllegalArgumentException.
- check(condition) indicates an operation invalid for the object’s current state; it throws IllegalStateException.
- requireNotNull and checkNotNull perform corresponding null checks and return a non-null value.
- error(message) throws IllegalStateException, often for a state that should be impossible after prior validation.

These are not user-input reporting APIs. An HTTP or form boundary may need to return structured validation feedback instead of throwing on the first field. Collecting independent field errors can be friendlier; before a database write or irreversible effect, rejecting invalid state early is usually safer.

**Illustrative contract:** require that the requested amount is positive (an input rule), then check that the account is open (a state invariant) before debiting it. A real transfer also needs transactionality, currency and precision rules, concurrency control, authorization, and a clear failure model. These two checks alone are not a safe payment implementation.

### Keep sealed when-expressions exhaustive

Kotlin’s sealed types let an expression handle a closed set of variants. If a when-expression is exhaustive and omits else, adding a subtype prompts the compiler to require another branch. Adding else removes that protection because the fallback handles future variants too.

An exhaustive when-expression over a sealed type omits else when future variants should be caught at compile time. The complete RegistrationTest.kt example below demonstrates this: adding a new Outcome variant requires a new branch in that test expression.

Exhaustiveness does not force every caller to inspect a returned value. A caller can ignore it or combine several variants. The benefit is narrower: when code must produce an expression for every alternative, the compiler can check that the when covers the sealed hierarchy.

## Represent expected failure in the return type

Sometimes failure is ordinary domain behavior, not an exceptional condition. A username may already be taken; a search may return no match. Choose a return type that conveys what callers need to know.

### Nullable results

Use T? when the only relevant distinction is “a value may be absent” and absence is expected. An optional avatar URL is a good example. A null result from findUser is less suitable if callers must distinguish “not found” from “access denied,” “database unavailable,” or “malformed identifier.” Do not collapse distinct outcomes into null and make every caller guess.

### Kotlin Result&lt;T&gt;

The standard-library Result&lt;T&gt; represents success with T or failure with a Throwable. Its generic parameter does **not** encode a domain-specific error type such as UserNotFound. It is useful when adapting an API that throws or when the failure is naturally an exception. It is not a checked-exception mechanism: callers can still ignore it ([Kotlin Result API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-result/)).

The fold operation accepts one function for success and one for failure, then combines the branches into a caller-chosen result type. Keep raw exception messages internal; convert them to a safe public response at an outer boundary.

runCatching { ... } is concise, but the standard library defines it to catch any Throwable. That behavior can be too broad. Use it only when converting every throwable from the block is intended, or write a try/catch for the specific failures relevant to the operation. In suspend code, do not accidentally turn cancellation into an ordinary Result.failure ([runCatching API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/run-catching.html)).

### Sealed outcomes and typed errors

When callers need to distinguish a finite set of expected outcomes, make that set explicit. A project type should not reuse the standard-library name Result, and it should not mix unrelated UI lifecycle states such as Loading with the result of one synchronous operation.

The lab defines this small covariant sum type. Success carries a value and Rejected carries a domain-specific failure:

~~~kotlin
// src/main/kotlin/Outcome.kt
sealed interface Outcome<out Value, out Failure> {
    data class Success<Value>(val value: Value) : Outcome<Value, Nothing>
    data class Rejected<Failure>(val reason: Failure) : Outcome<Nothing, Failure>
}
~~~

~~~kotlin
// src/main/kotlin/Registration.kt
sealed interface RegistrationFailure {
    data object InvalidEmail : RegistrationFailure
    data object AddressAlreadyUsed : RegistrationFailure
}

data class Account(val normalizedEmail: String)

fun register(email: String, existingEmails: Set<String>): Outcome<Account, RegistrationFailure> {
    val normalized = email.trim().lowercase()
    if (!normalized.contains("@")) {
        return Outcome.Rejected(RegistrationFailure.InvalidEmail)
    }
    if (normalized in existingEmails) {
        return Outcome.Rejected(RegistrationFailure.AddressAlreadyUsed)
    }
    return Outcome.Success(Account(normalized))
}
~~~

This example does not validate the full email standard or provide race-safe uniqueness. It illustrates a domain contract: invalid format and duplicate address are distinct outcomes. Persistent storage must still enforce uniqueness atomically because two requests can pass an earlier check concurrently. The full tests run in [the companion lab](error-handling-lab/README.txt).

The tests exercise each domain outcome and use a sealed when without an else branch:

~~~kotlin
// src/test/kotlin/RegistrationTest.kt
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertIs

class RegistrationTest {
    @Test
    fun invalidAddressIsADomainOutcome() {
        assertEquals(
            Outcome.Rejected(RegistrationFailure.InvalidEmail),
            register("not-an-address", emptySet()),
        )
    }

    @Test
    fun duplicateAddressIsDistinctFromInvalidInput() {
        assertEquals(
            Outcome.Rejected(RegistrationFailure.AddressAlreadyUsed),
            register("ada@example.test", setOf("ada@example.test")),
        )
    }

    @Test
    fun acceptedAddressIsNormalized() {
        val result = register(" Ada@Example.Test ", emptySet())
        assertEquals(Outcome.Success(Account("ada@example.test")), result)
    }

    @Test
    fun sealedWhenMapsEveryOutcome() {
        val result = register("ada@example.test", emptySet())
        val message = when (result) {
            is Outcome.Success -> "accepted: " + result.value.normalizedEmail
            is Outcome.Rejected -> "rejected: " + result.reason
        }
        assertIs<Outcome.Success<Account>>(result)
        assertEquals("accepted: ada@example.test", message)
    }
}
~~~

Arrow’s Either&lt;E, A&gt; provides a typed left-or-right result, and its Raise/either builder supports short-circuiting typed errors. This can reduce nested branching in multi-step domain logic. It is an external library choice, not a Kotlin language feature; team familiarity, dependency policy, and interoperability matter. The [Arrow typed-errors guide](https://arrow-kt.io/learn/typed-errors/working-with-typed-errors/) explains its current model. Arrow Either and Kotlin Result&lt;T&gt; have different error channels: one carries a caller-chosen E, the other a Throwable.

### Translate errors at boundaries

A lower layer should preserve the information it knows; an outer layer can translate it into the vocabulary of its caller. A repository might distinguish a missing record from an I/O failure, while an HTTP handler maps those outcomes to protocol responses and a safe body. Avoid returning database messages, stack traces, SQL text, or internal URLs to clients.

A sealed when-expression can make typed mappings exhaustive. A default branch may be appropriate when a protocol must tolerate unknown future values, but it also hides new cases from compile-time review. Choose intentionally and document the compatibility contract.

## Cancellation is not an ordinary failure

Structured concurrency treats cancellation as a signal that work should stop because its parent, caller, timeout, or owner no longer needs it. Kotlin coroutines use CancellationException for this signal. A broad runCatching around suspend work catches it because runCatching captures any Throwable. Returning cancellation as a normal value may let the caller continue work after cancellation.

If a suspend boundary genuinely needs to convert ordinary exceptions into Result, rethrow cancellation first and narrow the rest to failures it can interpret:

The complete implementation is the companion project’s IoBoundary.kt shown above. It catches only IOException and rethrows CancellationException unchanged; the tests below exercise both behaviors.

Coroutine builders differ in how failures are observed and propagated. In a normal coroutineScope, a child failure cancels its parent and sibling work. async also stores its own result for await, but under a regular parent its failure still participates in parent cancellation. Under supervisorScope or SupervisorJob, child failures do not cancel sibling children; the failing launch still needs an uncaught-exception policy, while a failing async is observed through its Deferred, usually await. A CoroutineExceptionHandler is a last-resort handler when there is no normal propagation path; it does not replace local recovery or awaiting Deferred results. Parent cancellation still cancels its supervisor and children. See the official [coroutine exception guide](https://kotlinlang.org/docs/exception-handling.html), [SupervisorJob API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-supervisor-job.html), and [CoroutineExceptionHandler API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-coroutine-exception-handler/).

The lab uses runBlocking only as a test harness. It verifies that an IOException becomes a failure and that the same cancellation object is rethrown:

~~~kotlin
// src/test/kotlin/IoBoundaryTest.kt
import java.io.IOException
import java.nio.file.Files
import java.util.concurrent.CancellationException
import kotlinx.coroutines.runBlocking
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertSame
import kotlin.test.assertIs

class IoBoundaryTest {
    private fun assertIsIOException(error: Throwable?) {
        assertIs<IOException>(error)
    }

    @Test
    fun existingFileReturnsText() {
        val path = Files.createTempFile("error-lab", ".txt")
        try {
            Files.writeString(path, "hello")
            assertEquals(Result.success("hello"), readText(path))
        } finally {
            Files.deleteIfExists(path)
        }
    }

    @Test
    fun missingFileIsAnIOExceptionFailure() {
        val path = Files.createTempDirectory("error-lab").resolve("missing.txt")
        try {
            val result = readText(path)
            assertIs<IOException>(result.exceptionOrNull())
        } finally {
            Files.deleteIfExists(path.parent)
        }
    }

    @Test
    fun suspendBoundaryRethrowsCancellationInsteadOfReturningFailure() = runBlocking {
        val signal = CancellationException("caller no longer needs this work")
        val thrown = assertFailsWith<CancellationException> {
            catchingIoPreservingCancellation<String> { throw signal }
        }
        assertSame(signal, thrown)
    }
}
~~~

## Fail early, but choose the right policy

Validate untrusted data at the boundary where it enters, before expensive work or side effects. This prevents avoidable partial work and makes errors easier to localize. But fail-fast is not synonymous with “throw on the first invalid field.” A form may validate several independent fields and return all their messages; a transaction should reject invalid state before committing changes.

Guard clauses can make preconditions clear and reduce nesting. They should state a real contract, not turn normal alternatives into exceptions. If “item absent” is normal lookup behavior, return a nullable or typed outcome rather than throwing and catching just to branch.

## Retry, fallback, and partial side effects

A timeout does not prove that a remote operation did not happen. If a client times out while creating an order, the server may have committed it before the response was lost. Blindly retrying can duplicate the order. Retry only failures plausibly transient, bound attempts by a deadline or budget, use backoff and jitter where appropriate, and make the operation idempotent or protect it with an idempotency key. Do not retry validation errors, authentication failures, deterministic parsing failures, or programmer defects as though they were temporary. Retries can amplify an overloaded dependency; pair them with load-shedding or circuit-breaking policy where justified. See [[resilience-patterns]] and the [Arrow circuit-breaker guide](https://arrow-kt.io/learn/resilience/circuitbreaker/).

Fallbacks are domain choices too. Stale cached data may be appropriate for an image or catalog listing, but misleading for an account balance or access-control decision. State what may be stale and when the system must fail closed. For multi-step operations, define how completed effects are compensated, deduplicated, or reconciled; converting an exception into a value does not undo work already performed.

## Common mistakes

### Catching everything

A catch (Exception) that returns null or a generic success-looking default erases distinctions among expected absence, infrastructure failure, and a defect. Catch only what the layer can handle, attach safe context, and let the rest propagate.

### Swallowing failure

An empty catch leaves the caller believing an operation may have succeeded. If an operation is optional, return an explicit outcome and record the fallback. If it is not optional, rethrow or return a failure the caller must understand. Logging alone is not recovery.

### Using exceptions for ordinary branching

If “item absent” is normal behavior, use an explicit absence or outcome representation. Stack unwinding is useful for exceptional transfer; it obscures a routine branch.

### Returning internal diagnostics

A raw exception message can disclose paths, SQL, hostnames, credentials, or customer data. Log structured, redacted diagnostics with a request ID and return a stable safe error code or message. Logs are also a data-exposure surface.

## A compact decision process

When designing an API or catch block, ask:

1. Is this an ordinary domain alternative or an unexpected failure?
2. Does the caller need the reason, or is simple absence enough?
3. Which layer has enough information and authority to recover?
4. Could an external side effect have happened before the failure was observed?
5. Is retry safe and bounded for this operation?
6. Could catching this exception swallow cancellation or a process-level failure?
7. What can safely be returned, and what must be redacted from logs?
8. Would an exhaustive sealed when help callers notice new domain cases?

The goal is not to eliminate exceptions or force every operation into a custom sum type. It is to preserve meaningful distinctions until the layer that can make a responsible decision.

## Check your understanding

<details>
<summary>When is null better than Result&lt;T&gt;?</summary>

When the only relevant contract is that a value may be absent and callers do not need the reason. If callers must distinguish “not found” from “unavailable” or “not authorized,” use a typed outcome or an error channel that preserves that distinction.
</details>

<details>
<summary>What does Kotlin’s standard Result&lt;T&gt; carry?</summary>

It carries a success value or a Throwable failure. It does not encode a domain-specific error type in its generic argument and does not force callers to inspect the returned value.
</details>

<details>
<summary>Why can runCatching interfere with cancellation?</summary>

It catches any Throwable, which includes CancellationException. If code converts cancellation into an ordinary failure result, work may continue along a path that was supposed to stop. Rethrow cancellation before handling other exceptions.
</details>

<details>
<summary>Does async prevent a child failure from cancelling siblings?</summary>

Not by itself. Under a regular parent scope, a failing child can cancel its parent and sibling work even though async also stores the exception in its Deferred for await. A supervisor changes sibling-failure propagation; the application still needs to observe the Deferred or handle an uncaught launch failure.
</details>

<details>
<summary>Why is a timeout not always safe to retry?</summary>

The operation may have completed remotely even though its response was lost. A retry can duplicate a side effect unless the operation is idempotent or protected by deduplication. Retry only within a bounded policy for failures and operations where retry is safe.
</details>

## Further learning

| If you want to… | Continue with… | Why |
|---|---|---|
| Add retries and circuit breakers | [[resilience-patterns]] | Choose failure budgets and recovery policy at service boundaries |
| Understand cancellation and scopes | [[kotlin-coroutines]] | Learn coroutine lifecycle and structured concurrency |
| Make dependencies point toward policy | [[solid-principles]] | Connect error translation to dependency boundaries |
| See Android UI-state choices | [[android-clean-architecture]] | Relate domain outcomes to application and presentation layers |
| Review the programming map | [[programming-overview]] | Locate error handling among other programming topics |
| Run the examples | [the companion Kotlin lab](error-handling-lab/README.txt) | Compile and execute typed outcomes, narrow exception capture, and cancellation tests |

## Sources and further reading

- [Kotlin: Exception and error handling](https://kotlinlang.org/docs/exceptions.html) — unchecked exception model, throwing, catching, and finally.
- [Kotlin standard-library Result](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-result/) and [runCatching](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/run-catching.html) — current API semantics.
- [Kotlin KEEP: Result type](https://github.com/Kotlin/KEEP/blob/master/proposals/stdlib/result.md) — design proposal and historical restrictions; current API docs take precedence.
- [Java Language Specification, Chapter 11: Exceptions](https://docs.oracle.com/javase/specs/jls/se25/html/jls-11.html) — Java exception categories and compile-time checking.
- [Kotlin: Coroutine exception handling](https://kotlinlang.org/docs/exception-handling.html), [SupervisorJob](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-supervisor-job.html), and [CoroutineExceptionHandler](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-coroutine-exception-handler/) — propagation, supervision, cancellation, and uncaught handling.
- [Arrow: Working with typed errors](https://arrow-kt.io/learn/typed-errors/working-with-typed-errors/) — typed logical failures and Raise/Either concepts.
- [Arrow: Circuit breaker](https://arrow-kt.io/learn/resilience/circuitbreaker/) — one resilience mechanism; its policy must fit the service.
- [Scott Wlaschin: Railway Oriented Programming](https://fsharpforfunandprofit.com/rop/) — an author’s metaphor for composing computations with success and failure paths.
- Goodenough, J. B. “Exception Handling: Issues and a Proposed Notation.” *Communications of the ACM*, 18(12), 1975; Wadler, P. “Monads for Functional Programming,” 1995 — further reading only; claims here do not depend on unretrieved full text.

---

*Last substantively reviewed: 2026-11-06.*

