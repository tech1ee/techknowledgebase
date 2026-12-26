---
title: "Resilience in Kotlin: Cancellation, Retry, Ktor, and Resilience4j"
created: 2026-02-19
modified: 2026-10-28
type: guide
status: published
lang: en
difficulty: 6
tags:
  - topic/programming
  - topic/resilience
  - topic/kotlin
  - type/guide
related:
  - "[[error-handling]]"
  - "[[kotlin-coroutines]]"
  - "[[android-networking]]"
  - "[[android-repository-pattern]]"
  - "[[architecture-rate-limiting]]"
prerequisites:
  - "[[architecture-resilience-patterns]]"
  - "[[kotlin-coroutines]]"
---

# Resilience in Kotlin: Cancellation, Retry, Ktor, and Resilience4j

A coroutine that loses its caller should normally stop. A retry loop that catches its cancellation and starts another HTTP request violates that lifecycle, even if the code eventually returns a cached value. Kotlin resilience code must preserve structured concurrency while managing deadlines, permits, and dependency failures.

This guide implements the reasoning in [[architecture-resilience-patterns]]. Read that chapter for retry safety, circuit-breaker policies, layered amplification, and resource boundaries. Here the central question is what the Kotlin code actually owns: the timeout it created, the permit it acquired, the attempt it sent, and the data state it can truthfully publish.

The [complete runnable exercise](examples/kotlin-resilience-lab/src/main/kotlin/ResilienceLab.kt) uses Kotlin **2.4.21**, kotlinx.coroutines **1.11.0**, Resilience4j **2.4.0**, and Ktor **3.6.0**, compiled for JDK **17** with Gradle **9.0.0**. These are the tested versions on October 28, 2026. Maven metadata also advertises prerelease Kotlin versions; the exercise pins a stable release rather than treating the metadata's `latest` field as an upgrade instruction. Its [build file](examples/kotlin-resilience-lab/build.gradle.kts) and dependency lock make the chosen graph inspectable.

## Cancellation belongs to the caller

`CancellationException` signals a coroutine lifecycle decision. It can arise from the parent being cancelled, a timeout scope, or explicit cancellation. A broad `catch (Exception)` or `runCatching` can capture it. If the code consumes that result and continues with fallback or retry, the caller's cancellation may be delayed or obscured. Catch cancellation first and rethrow it when handling ordinary dependency errors.

```kotlin
import java.io.IOException
import kotlinx.coroutines.CancellationException

suspend fun <T> withCachedRead(
    fetch: suspend () -> T,
    cached: suspend () -> T,
): T = try {
    fetch()
} catch (e: CancellationException) {
    throw e
} catch (e: IOException) {
    cached()
}
```

This helper permits a cache fallback for an I/O failure; it does not declare every exception recoverable. The cache still needs an authority and freshness policy, and the operation needs an outer time budget. A malformed response, permission rejection, or programmer error may require a different outcome. In the exercise, cancellation checks demonstrate that no second attempt starts after a suspended read is cancelled.

Cancellation is cooperative. Suspending cancellable calls normally check it, but a tight CPU loop must periodically call `ensureActive()` or `yield()`, and an arbitrary blocking library may ignore it. `Dispatchers.IO` moves blocking work away from a CPU dispatcher; it does not make the underlying call interruptible or retract a remote write. Use client-native cancellation, appropriate blocking-call adapters, and tests of the actual client. The current [official cancellation guide](https://kotlinlang.org/docs/coroutines-cancellation.html) explains these lifecycle rules.

Cleanup must release owned resources. Prefer `use`, `try/finally`, and `withPermit` so acquisition and release remain connected. If cleanup itself suspends after cancellation, a small explicitly bounded `NonCancellable` section can be appropriate for required cleanup, but wrapping the whole failed operation in it defeats cancellation. Even successful cleanup cannot undo a charge that the remote system already committed.

## Separate an attempt timeout from an outer deadline

Use an outer timeout for the entire useful operation, including admission and backoff. A smaller timeout can limit each attempt. The attempt wrapper should translate only its own expiration into a retryable read failure. Translating every `TimeoutCancellationException` can accidentally turn the caller's expired deadline into another attempt.

The lab uses `withTimeoutOrNull` to handle its own timeout while allowing an outer cancellation to propagate. A wrapper object distinguishes “the block completed with a null value” from “this timeout expired.” Without that wrapper, a generic function returning `T?` can mistake a legitimate null for a timeout.

```kotlin
import java.io.IOException
import kotlinx.coroutines.withTimeoutOrNull

class ReadAttemptTimeout : IOException("read attempt timed out")
private data class Completed<T>(val value: T)

suspend fun <T> readAttempt(
    timeoutMillis: Long,
    block: suspend () -> T,
): T {
    require(timeoutMillis > 0)
    val result = withTimeoutOrNull(timeoutMillis) { Completed(block()) }
    if (result == null) throw ReadAttemptTimeout()
    return result.value
}
```

This is a policy for a repeatable read. It must not be used to imply that a timed-out payment failed to charge. The test appends an effect before suspending, then expires the local timeout; the effect is still present. Use the stable operation identity and reconciliation described in [[distributed-transactions-2pc-saga]] when the outcome of a write is unknown.

A timeout can race with a block's return. Acquire resources inside a scope that also releases them, rather than returning a resource from a timed block and assuming the caller will always receive it. The [coroutine timeout APIs](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/with-timeout-or-null.html) should be read with their resource-ownership behavior in mind.

## A bounded retry loop that preserves cancellation

The following function repeats only `IOException`, which is the fixture's explicit transient-read classification. A real adapter should map the HTTP client's actual failures and status policy into a domain-specific type; `IOException` is too broad to establish that every real network failure is transient. `maxAttempts` includes the initial call. Invalid counts are rejected before invoking the operation.

```kotlin
import java.io.IOException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlin.random.Random

suspend fun <T> retryRead(
    maxAttempts: Int,
    baseDelayMillis: Long = 20,
    maxDelayMillis: Long = 1000,
    sample: (Long) -> Long = { bound ->
        (Random.nextDouble() * bound).toLong()
    },
    block: suspend (Int) -> T,
): T {
    require(maxAttempts > 0 && baseDelayMillis > 0 && maxDelayMillis > 0)
    var bound = minOf(baseDelayMillis, maxDelayMillis)
    for (attempt in 1..maxAttempts) {
        currentCoroutineContext().ensureActive()
        try {
            return block(attempt)
        } catch (e: CancellationException) {
            throw e
        } catch (e: IOException) {
            if (attempt == maxAttempts) throw e
            val wait = sample(bound)
            require(wait in 0..bound)
            delay(wait)
            bound = if (bound >= maxDelayMillis - bound) {
                maxDelayMillis
            } else {
                bound * 2
            }
        }
    }
    error("unreachable")
}
```

The bound doubles with saturation, avoiding `Long` multiplication overflow. Sampling between zero and the bound implements a millisecond full-jitter policy; the injected sampler makes tests deterministic. A zero sampled delay is possible, so the finite attempt count still matters. The function does not sleep after the last failure. It deliberately leaves shared retry budgets, HTTP-date parsing, and durable scheduling to a larger boundary.

Wrap the complete sequence in `withTimeout`, then apply `readAttempt` within each attempt. The outer deadline includes the waits between failures. The lab's virtual-time test gives a sequence fifteen milliseconds overall with ten-millisecond waits; it starts two attempts and then cancels during the next wait. Resetting a fifteen-millisecond budget for each attempt would have a different result.

When a provider supplies `Retry-After`, an adapter must respect that guidance and compare it with the remaining deadline. A date header requires a wall-clock interpretation, while local elapsed time uses a monotonic clock. If the requested delay exceeds the useful budget, return an honest outcome or schedule a separate durable job. Do not silently replace the server's delay with a shorter jitter value.

## Limit suspended work with a semaphore

A semaphore permit can remain held while the coroutine is suspended in an HTTP call. That makes it suitable for bounding in-flight operations. `withPermit` releases the permit on normal completion, failure, and cancellation. The official [Semaphore API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/) documents permit acquisition and cancellation behavior.

```kotlin
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit

class ReadBoundary(private val permits: Semaphore = Semaphore(8)) {
    suspend fun <T> execute(block: suspend () -> T): T =
        permits.withPermit { block() }
}
```

This example bounds permit holders. It does not bound the number of suspended waiters or their memory. Use an outer deadline for waiting and execution, plus a bounded upstream queue or an immediate-admission policy when waiting work must be capped. A queue timeout protects elapsed time; a queue-capacity limit protects retained work. Both can be necessary.

Holding the permit around an entire retry loop bounds logical operations and their state, including sleeping operations. Holding it around each attempt allows others to use capacity during backoff, but the number of logical operations and timers then needs another bound. Choose the unit deliberately. Separate permits for catalog and reporting traffic can prevent reporting from occupying every catalog slot, but they still share CPU, memory, and the underlying HTTP engine unless those are separately isolated.

### `limitedParallelism` is an execution view

`Dispatchers.Default.limitedParallelism(1)` allows one execution segment at a time through that dispatcher view. When a coroutine suspends, another can enter. Three requests can therefore all be in flight while the dispatcher executes only one segment at once. The [official documentation](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-coroutine-dispatcher/limited-parallelism.html) explicitly warns that this mechanism is not a mutex.

```mermaid
sequenceDiagram
    participant L as One dispatcher execution lane
    participant A as Coroutine A
    participant B as Coroutine B
    L->>A: Execute until suspension
    A-->>L: Suspend waiting for response
    L->>B: Execute until suspension
    B-->>L: Suspend waiting for response
    Note over A,B: Both operations remain in flight
```

The exercise starts three coroutines on a one-lane dispatcher view and holds each at a suspension point. All three enter before any is released. That is a deterministic counterexample to using this dispatcher setting as an HTTP concurrency limit. Use `Semaphore` for a whole suspended critical section and `Mutex` for mutual exclusion of the appropriate shared-state operation.

A limited dispatcher view reuses underlying threads; it does not allocate a private fixed thread pool or guarantee a particular thread identity. `Dispatchers.IO` also has documented elasticity for its limited-parallelism views. Use these controls to manage execution scheduling and blocking-work parallelism, then inspect any additional resource limits you need. They are not process or memory isolation.

## Use a tested breaker implementation

A breaker needs atomic admission, bounded half-open permits, outcome classification, and a policy for calls that finish after state changes. The original hand-written Kotlin example changed to half-open without reserving a probe, allowing every concurrent caller through; any later success could also reset a newer open state. A production library avoids making this chapter's reader implement those races before learning the policy.

The lab uses Resilience4j's circuit breaker with explicit `minimumNumberOfCalls`, a two-call sliding window, and one permitted half-open call. These small values make behavior observable; they are not recommended production defaults. The failure classifier records `IOException`. The [breaker documentation](https://resilience4j.readme.io/docs/circuitbreaker) explains windows, minimum sample counts, slow calls, and permissions.

The relevant configuration in the runnable source is:

```kotlin
import io.github.resilience4j.circuitbreaker.CircuitBreaker
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig
import java.io.IOException
import java.time.Duration

fun newReadBreaker(name: String): CircuitBreaker = CircuitBreaker.of(
    name,
    CircuitBreakerConfig.custom()
        .slidingWindowSize(2)
        .minimumNumberOfCalls(2)
        .failureRateThreshold(50f)
        .permittedNumberOfCallsInHalfOpenState(1)
        .waitDurationInOpenState(Duration.ofSeconds(30))
        .recordExceptions(IOException::class.java)
        .build(),
)
```

The Kotlin `executeSuspendFunction` extension in the tested **2.4.0** source treats coroutine cancellation specially: it releases the permission without recording the cancellation as a failure when its cancellation predicate applies. The [tagged implementation](https://github.com/resilience4j/resilience4j/blob/v2.4.0/resilience4j-kotlin/src/main/kotlin/io/github/resilience4j/kotlin/circuitbreaker/CircuitBreaker.kt) is more precise evidence for this behavior than a generic breaker diagram. The lab cancels a half-open probe and proves another call can use the released permission and close the breaker.

A locally owned timeout can be translated to `ReadAttemptTimeout` inside breaker observation when it should count as a dependency read failure. Parent cancellation should retain its lifecycle meaning. Do not select the extension that records all cancellation as errors merely to inflate failure statistics; first decide which event the metric and admission policy are intended to represent.

### Nesting determines the observation unit

With retry outside the breaker, each admitted attempt is observed separately. In the exercise, two failures open the breaker; the third retry-controller iteration is rejected by `CallNotPermittedException` without another dependency invocation. The retry policy handles only `IOException`, so it does not retry that local rejection.

With the breaker outside retry, all three attempts run before one exhausted logical operation is reported as a breaker failure. With a minimum of two observations, the breaker remains closed after that one operation. The two nestings implement different policies, and both can be useful. The claim that retry “must be inside” while also claiming that every attempt then counts separately reverses the call graph.

Resilience4j's [Kotlin integration guide](https://resilience4j.readme.io/docs/getting-started-4) documents suspend-function extensions for the supported modules. Some examples on that documentation page still use old repository or dependency syntax, so the lab's pinned build and compiled source establish the working setup. `mavenCentral()` supplies this exercise; copying a historical `jCenter()` example is unnecessary.

## Configure Ktor at the HTTP boundary

Ktor's [retry plugin](https://ktor.io/docs/client-request-retry.html) distinguishes retries from attempts: `maxRetries = 2` allows up to three sends. The default client does not automatically retry requests for this plugin's policy. Configure the response and exception predicates explicitly, then inspect other layers such as the engine, proxy, or server that may have their own repetition behavior.

The fixture deliberately retries only GET responses with status 503. It installs `HttpRequestRetry` before `HttpTimeout`, following the documented order for timeout-aware retry configuration. Its zero delay is for a deterministic MockEngine exercise; a live client needs a bounded randomized delay and server guidance.

```kotlin
import io.ktor.client.HttpClient
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.plugins.HttpRequestRetry
import io.ktor.client.plugins.HttpTimeout
import io.ktor.http.HttpMethod
import io.ktor.http.HttpStatusCode

fun fixtureClient(engine: MockEngine): HttpClient = HttpClient(engine) {
    install(HttpRequestRetry) {
        maxRetries = 2
        retryIf { request, response ->
            request.method == HttpMethod.Get &&
                response.status == HttpStatusCode.ServiceUnavailable
        }
        retryOnExceptionIf { _, _ -> false }
        delayMillis { 0 }
    }
    install(HttpTimeout) { requestTimeoutMillis = 500 }
}
```

The lab receives two 503 responses and then success, asserting three sends. It then sends a POST under the same policy and asserts that one 503 produces one send. MockEngine verifies plugin control flow without using the network; it does not establish connection reuse, DNS, TLS, or cancellation at a real server. Add an owned server exercise before making those adapter-specific claims.

Ktor's [timeout documentation](https://ktor.io/docs/client-timeout.html) distinguishes request duration, connection establishment, and the interval between socket data packets. Supported timeout types vary by engine and platform. An outer coroutine deadline should cover the complete logical operation; a socket timeout alone does not bound a response that keeps delivering occasional data. A retry loop also needs to account for request-body replay and response cleanup.

### OkHttp requires response and request ownership

An application interceptor that calls `chain.proceed` more than once must close each discarded response body before the next call. It must also understand whether the request body can be sent again. The [official interceptor guide](https://github.com/square/okhttp/blob/master/docs/features/interceptors.md) describes application versus network interceptors and repeated `proceed` calls. Those contracts matter more than wrapping every 5xx response in `Thread.sleep`.

The original interceptor closed its last 5xx response and could then throw a generic exception because no I/O exception had been recorded. That discards useful final HTTP evidence. It also treated arbitrary writes as retryable and occupied the executing thread while waiting. Prefer a scoped policy at the repository/client boundary; if an interceptor is necessary, define final-response ownership, cancellation checks, replayable bodies, delay limits, and interaction with OkHttp's own connection recovery. This guide does not introduce an untested replacement interceptor.

## A token bucket controls starts over time

A token bucket permits a burst up to its capacity and refills at a rate. A bucket with capacity ten and refill rate ten tokens per second can admit ten starts immediately, then more as time passes. It does not mean “at most ten starts in every possible one-second interval.” Nor does it limit the number of slow calls that remain active.

The runnable source includes a JVM-local `TokenBucket` with a synchronized, immediate `tryAcquire(nowSeconds)` operation. It preserves fractional refill progress, caps tokens at capacity, and rejects a backwards clock. Pass elapsed seconds from a monotonic origin consistently; do not mix epoch milliseconds and elapsed seconds. The tests show that a rejected acquisition halfway to the next token does not discard that fractional progress.

The original recursive waiter reset its refill origin and could lose remainder time; unbounded waiting also retained callers. An immediate admission decision keeps waiting and deadline policy outside the bucket. For a queued limiter, use an iterative cancellable wait and bounded queue, account for fairness, and test contention. A per-process bucket resets on restart and multiplies its allowance across replicas; it is not a distributed quota authority. [[architecture-rate-limiting]] develops those algorithms and placement choices.

## Offline-first reads need data and freshness state

A local database can be the observable source of truth for a mobile screen while network refresh updates it. That does not mean the local snapshot is globally current. Keep the snapshot's refresh time and refresh outcome visible so cached data, fresh empty data, and unavailable data remain distinguishable. Google's [offline-first data-layer guide](https://developer.android.com/topic/architecture/data-layer/offline-first) explains local/network sources and queued synchronization in that architecture.

```mermaid
flowchart LR
    U[UI observes stored snapshot and refresh status] --> L[Local store stream]
    R[Refresh owner] --> N[Fetch network snapshot]
    N -->|Success| T[Replace in one store transaction]
    T --> L
    N -->|I/O failure| S[Report unavailable and retain snapshot]
    N -->|Cancellation| C[Propagate and release refresh ownership]
```

The exercise's `ArticleRepository` exposes a `StateFlow<Snapshot?>` and a separate refresh status. An I/O failure preserves the previous snapshot and reports unavailability. A successful empty list replaces old content and receives a new refresh time; an empty result is a valid state, not automatically a cache miss. Cancellation preserves the snapshot and propagates rather than becoming a silent offline success.

Its `ArticleStore.replace` interface requires atomic replacement. The fake store used in the exercise proves repository behavior, not Room transaction semantics. A Room adapter should implement deletion/replacement and metadata changes in one transaction, with a schema and migration policy appropriate to the data. `dao.replaceAll` is not a built-in guarantee just because a method has that name. The repository assumes one refresh owner; production callers must coalesce or serialize refreshes so an older response cannot overwrite a newer one.

For offline writes, persist the user's intent, a stable operation ID, retry state, and reconciliation information. A process-local coroutine cannot promise eventual delivery after process death. Decide how concurrent edits conflict, whether a server rejection removes or marks the local mutation, and how the UI represents pending or failed synchronization. See [[android-repository-pattern]] and [[event-driven-architecture]] for the broader state lifecycle.

## Run and inspect the evidence

The source contains its executable checks so readers can modify one policy and see the behavioral consequence. Copy the exercise directory to a disposable build location if you want generated Gradle files outside the vault, then run:

```bash
gradle -p 100-foundations/programming/05-error-handling/examples/kotlin-resilience-lab --no-daemon run
```

The checked version passes **23 named checks**. They cover capped delay and attempt count, invalid configuration, nonretryable defects, parent cancellation, timeout effects and nullable results, an outer deadline, backoff within the total budget, semaphore holder/waiter cancellation, the dispatcher counterexample, token-bucket burst/fraction/clock behavior, both breaker orderings, half-open contention and cancellation, offline refresh outcomes, and Ktor GET/POST policy.

Coroutine-time tests use `kotlinx-coroutines-test` to control delay deterministically. The dispatcher counterexample uses an actual limited dispatcher and synchronization gates. Resilience4j's breaker is the real library; its test explicitly transitions to half-open to exercise permissions without waiting thirty real seconds. Ktor uses MockEngine. No real payment, production HTTP server, Room database, Android device, or fleet quota was exercised.

The dependency lock pins resolved versions, while the tested runtime remains part of the evidence. Updating a version means rerunning the relevant contracts, especially cancellation and plugin behavior; compilation alone does not prove the policies still mean the same thing. Keep telemetry for operation outcomes, attempts, rejections, fallback age, and refresh state rather than reporting every cached display as a fresh network success.

## Exercises and next connections

1. Change the retry classifier to catch all exceptions. Cancel a suspended operation and explain which test detects the lifecycle violation. Restore the narrow policy.
2. Remove the `Completed` wrapper and return nullable data. Construct a successful null result and show why timeout and success become ambiguous.
3. Put the semaphore around each attempt, then around the whole retry sequence. Describe which state is bounded in each case and what additional queue limit is needed.
4. Change breaker nesting and predict the number of actual dependency invocations before running the test. Distinguish an attempted admission from a sent request.
5. Extend the store fixture with two refreshes that finish out of order. Add a serialized refresh owner or generation rule and verify that the newer snapshot remains authoritative.
6. Add a real owned HTTP server for your selected Ktor engine. Observe server-side work after caller cancellation, release response resources, and document what the test actually establishes.

> [!question]- Why can three suspended calls exist on `limitedParallelism(1)`?
> The limit controls simultaneous execution through that dispatcher view. Suspension releases the execution lane while the operation remains in flight. A semaphore is the appropriate mechanism when the whole suspended section must count against a capacity limit.

> [!question]- Is a coroutine timeout a safe reason to retry a charge?
> It establishes local expiration. The remote charge may already exist. Repeat only under the provider's operation-identity contract or reconcile the existing operation.

Continue with [[kotlin-coroutines]] for structured concurrency and dispatcher behavior, [[android-networking]] for client engines and adapters, [[android-repository-pattern]] for persistent data ownership, and [[architecture-rate-limiting]] for budgets across processes. [Arrow's retry schedules](https://arrow-kt.io/learn/resilience/retry-and-repeat/) provide another useful policy model; evaluate their cancellation and timing behavior against the same contracts instead of assuming library choice resolves business semantics.
