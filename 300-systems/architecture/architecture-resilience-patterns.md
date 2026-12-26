---
title: "Resilience Patterns: Deadlines, Retry, Circuit Breakers, and Isolation"
created: 2025-12-22
modified: 2026-10-28
type: concept
status: published
confidence: high
lang: en
tags:
  - topic/architecture
  - resilience
  - fault-tolerance
  - circuit-breaker
  - patterns
  - type/concept
  - level/intermediate
related:
  - "architecture-overview.md"
  - "architecture-distributed-systems.md"
  - "architecture-rate-limiting.md"
  - "../../100-foundations/programming/05-error-handling/resilience-patterns.md"
  - "distributed-transactions-2pc-saga.md"
prerequisites:
  - "architecture-distributed-systems.md"
  - "api-design.md"
reading_time: 55
difficulty: 6
---

# Resilience Patterns: Deadlines, Retry, Circuit Breakers, and Isolation

A checkout request reaches the payment provider, the provider records the charge, and the response disappears. The caller sees a timeout. It must now decide whether to repeat the request, query the existing payment, return a pending state, or stop. A retry decorator alone cannot make that decision: the missing fact is whether the effect happened.

Resilience is the ability to preserve a useful service and its invariants while components fail or become slow. Sometimes that means recovering transparently. Sometimes the correct response is an explicit rejection, reduced functionality, or an unresolved operation that needs reconciliation. Fast incorrect answers do not meet that definition.

This chapter develops the mechanisms in the order needed to design a dependency boundary: identify the operation and failure, assign a time budget, decide whether repetition is safe, bound the resulting load, isolate resources, and define an honest outcome. [Resilience Patterns](../../100-foundations/programming/05-error-handling/resilience-patterns.md) implements the same reasoning with Kotlin coroutines, Ktor, and Resilience4j. The executable Python exercise here uses one event loop so that the state transitions and failure cases remain visible.

## Preparation and vocabulary

You should be able to follow an HTTP request, distinguish a process from a remote service, and read an asynchronous function. [Api Design](api-design.md) supplies the request/response contracts; [Architecture Distributed Systems](architecture-distributed-systems.md) explains partial failures and uncertain outcomes. Learn the ordinary error-handling rules in [Error Handling](../../100-foundations/programming/05-error-handling/error-handling.md) before treating every exception as a remote incident.

A **logical operation** is the caller's intention, such as reading a catalog entry. An **attempt** is one execution of its dependency call. Three attempts means the initial call plus at most two retries. A **deadline** is the point after which the operation is no longer useful. A **timeout** is an allowed duration for a particular activity. These distinctions determine the number of requests, the elapsed time, and the meaning of each metric.

A transient failure may disappear without changing the request, but the client rarely knows its duration in advance. A persistent configuration error can resemble a transient outage. **Failure classification** is therefore an explicit policy based on the dependency contract, rather than a promise inherent in an exception name. A cascading failure occurs when one failure increases pressure on other components until the affected area grows; Google's [account of cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) describes this positive feedback in production systems.

| Mechanism | Decision it makes | What it cannot establish |
|---|---|---|
| Deadline or timeout | How long local work remains useful | Whether an earlier remote write committed |
| Retry with backoff | Whether and when to make another attempt | Whether repetition is safe for the business effect |
| Circuit breaker | Whether recent dependency outcomes justify another admitted call | Whether the whole dependency is down or recovered |
| Bulkhead | How much of a particular resource one workload may occupy | Isolation of resources outside its boundary |
| Rate or retry budget | How much new work may start over an interval or allowance | How many slow operations remain in flight |
| Fallback | Which alternative result the product can truthfully provide | Completion of an unconfirmed payment or reservation |

## How a small failure spreads

Suppose a catalog service normally finishes in 50 milliseconds. At 200 requests per second, its average active work is roughly ten requests, using the steady-state relationship $L=\lambda W$. If response time rises to two seconds while the arrival rate remains 200 per second, the same relationship predicts about 400 active requests. Connection pools fill, waiting requests retain memory, and upstream requests begin to time out. Retries increase the arrival rate precisely when capacity has fallen.

Little's law describes averages in an appropriate stable system; it does not guarantee stability, predict a tail percentile, or imply that a queue can absorb arbitrary overload. Once arrivals exceed sustainable completions, an unbounded queue grows. Adding a longer timeout can postpone visible errors while increasing the amount of work waiting to fail. [Google's overload chapter](https://sre.google/sre-book/handling-overload/) connects admission control, queueing, and retry budgets to this problem.

Failure domains also share resources. Separate HTTP connection pools still share an event loop, process memory, DNS, CPU, and perhaps a database. A blocking function on the event-loop thread can delay unrelated requests even when each dependency has a semaphore. A process boundary isolates some failures more strongly, but processes can still compete for the same machine or quota. Draw the actual resource boundary before claiming isolation.

### Availability arithmetic and its assumptions

If a request requires every one of $n$ components to be available, and their availability events are independent under a common definition, the probability that all are available is:

$$
A=\prod_{i=1}^{n}p_i.
$$

For thirty independent required components each at 99.9%, $0.999^{30}\approx0.97043$. Applying that fraction to a 30-day month gives approximately **21.3 hours**, not eleven hours, outside the all-components-available state. This is a calculation under the model, not a measured outage forecast. Shared infrastructure invalidates independence, optional dependencies invalidate the all-required assumption, and user-visible latency or correctness can fail even when every process is running.

Fallback may remove an optional dependency from the success requirement. Isolation may prevent one failure from spreading. Neither creates capacity or repairs a failed database. Define success at the user boundary, including permitted degradation, before using an availability number to evaluate a design.

## Give the operation one time budget

A request may wait for an admission permit, acquire a connection, resolve DNS, perform TLS, send bytes, receive headers, stream a body, and sleep between retries. A per-socket timeout may cover only part of that work. For example, [HTTPX documents separate connect, read, write, and pool timeouts](https://www.python-httpx.org/advanced/timeouts/); its read timeout bounds the wait for a chunk, rather than the duration of an arbitrarily long response stream. It also has defaults, so the absence of an explicit argument does not prove a call waits forever.

Start with the caller's remaining end-to-end budget. Reserve time for response construction, cleanup, and any required reconciliation. An attempt receives at most the smaller of its configured limit and the useful remaining budget. Admission waits and backoff consume that same budget. Resetting a five-second timeout for every attempt does not bound a three-attempt operation to five seconds.

```mermaid
sequenceDiagram
    participant C as Caller
    participant R as Retry controller
    participant D as Dependency
    C->>R: Start with one deadline
    R->>D: Attempt 1 within remaining time
    D-->>R: Classified transient failure
    Note over R: Backoff consumes the same budget
    R->>D: Attempt 2 with less time remaining
    D-->>R: Result or timeout
    R-->>C: Finish before useful budget expires
```

Use a monotonic clock for elapsed time within one process. Wall clocks can jump when corrected. A monotonic timestamp from one machine is not a transferable deadline on another machine. Across a protocol boundary, use its documented deadline/remaining-budget mechanism, account for transit and clock assumptions, and avoid allowing each hop to restart a fresh full budget. The gRPC discussion in [Api Grpc Deep Dive](api-grpc-deep-dive.md) develops that distinction.

### Choose a timeout from a policy and a measurement

A timeout trades unnecessary abandonment against the resources spent waiting. Choose an acceptable false-timeout rate and examine the corresponding latency distribution for the actual path. The [AWS Builders' Library](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) gives 0.1% and the downstream p99.9 as an illustrative starting point, with adjustments for network latency and tightly clustered distributions. It does not prescribe `p99 × 1.5` for every service.

Measure cold connections, TLS handshakes, warm pooled calls, payload sizes, and the client geography that matters. A histogram measured only after pool acquisition excludes queueing that the user still experiences. A timeout tuned during light load can trigger a retry storm under a modest latency shift. Deploy it with a way to observe both timely results and abandoned work, and revisit it after the dependency or traffic changes.

An interactive screen and a background export have different useful budgets. A long export may use a durable asynchronous job and a status endpoint instead of holding one request open. That changes the lifecycle: acceptance, execution, and eventual result become separate contracts, as explained in [Event Driven Architecture](event-driven-architecture.md).

### Cancellation is cooperation, and effects survive it

A local timeout asks local work to stop. It does not roll back a remote transaction or retract bytes already sent. The server can commit before noticing a disconnected client. A worker thread may keep running after the awaiting task is cancelled. Cleanup can itself take time; Python's [`asyncio.wait_for` documentation](https://docs.python.org/3/library/asyncio-task.html) explicitly describes waiting for cancellation to complete, which can exceed the requested timeout.

Preserve caller cancellation through retry and fallback code. In Python, `asyncio.CancelledError` derives from `BaseException`; catching `Exception` currently avoids it, but catching `BaseException` requires rethrowing after local bookkeeping. In Kotlin, cancellation is an exception routinely caught by a broad `catch (Exception)`, so the implementation must explicitly preserve it. A timeout scope should translate only the timeout it owns, rather than relabel an outer deadline or an application-raised error.

The lab tests an operation that appends an effect before suspending. Its attempt timeout occurs, and the effect remains. That small counterexample explains why payment recovery belongs to the durable receipt and reconciliation mechanisms in [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md), rather than to timeout configuration.

## Retry only a repeatable, useful operation

Retry requires three independent decisions: repetition must preserve the intended effect, the failure must plausibly improve, and the caller must still have time and load budget. Failure of any condition ends automatic repetition. A programming error, rejected permission, or invalid input normally needs a different action, such as repairing the request or refreshing credentials according to the authentication protocol.

HTTP method semantics help but do not replace the API contract. [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) defines idempotence in terms of the intended effect of repeated identical requests. A GET should not initiate a charge; a PUT may be idempotent while returning a different response on a repeat. A POST can support safe repetition through an explicit operation identifier and server-side receipt. The receipt must bind that identifier to the same intent and handle in-progress and completed states. Merely generating a new idempotency key for every attempt defeats deduplication.

A body also has to be replayable. A consumed stream, expired signature, or one-shot upload cannot necessarily be resent. The client must release or close failed response bodies before another attempt so it does not exhaust its own pool. A dependency adapter is responsible for these protocol details; a generic retry loop cannot infer them from `ConnectionError`.

| Observation | Possible next action | Required reasoning |
|---|---|---|
| Connection failed before request transmission is established | Retry within budget | Verify what the client can actually know about transmission |
| Read timeout after sending a write | Reconcile or repeat with the same durable operation identity | The effect may already exist |
| 429 or 503 with `Retry-After` | Defer if the operation and budget permit | Honor server guidance and avoid immediate overload |
| 400 or permission rejection | Return an actionable failure | Repeating identical input normally changes nothing |
| 409 from a version precondition | Read current state and recompute if the product permits | This is a new decision, not a blind repeat of stale intent |
| 500, 502, or 504 | Apply the dependency-specific policy | Status alone establishes neither transience nor effect safety |

Do not turn this table into a universal status whitelist. A 404 may be expected during a documented propagation interval; it can also be a permanent typo. A 500 may repeat deterministically. A token refresh is a separate authenticated operation with its own failure rules. Explain the reason for a retry in logs and metrics, rather than treating every unsuccessful response as evidence for another attempt.

### Backoff and jitter

Let $k=0$ denote the wait after the first failed attempt. With base delay $b$ and cap $c$, the exponential bound is $u_k=\min(c,b2^k)$. Full jitter samples a delay uniformly from $[0,u_k]$. Equal jitter samples from $[u_k/2,u_k]$. A common decorrelated variant uses the previous delay to choose the next bound. These are different policies, not interchangeable names for adding any random value.

| Failed attempt | Exponential bound for `b=1 s`, `c=8 s` | Full-jitter interval |
|---|---:|---|
| First | 1 s | 0–1 s |
| Second | 2 s | 0–2 s |
| Third | 4 s | 0–4 s |
| Fourth and later | 8 s | 0–8 s |

Jitter spreads a synchronized wave across time; it does not guarantee uniform fleet traffic in every short interval. Full jitter may produce a very short wait, which is why attempt limits and retry budgets still matter. The [AWS jitter experiments](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) compare work and completion time under a particular contention model. They support using randomized backoff, not a claim that it is universally optimal for every queue or workload. Ethernet's historical collision backoff is a useful analogy, but it does not establish an optimal application retry policy.

`Retry-After` may contain a delay in seconds or an HTTP date. Parse it according to the protocol and choose a policy that does not retry earlier than the server permits. If the delay exceeds the remaining deadline, finish or schedule a separate durable operation; sleeping past the caller's deadline is not useful retry. HTTP-date interpretation also needs wall-clock handling, distinct from the monotonic clock used to measure local elapsed time. [RFC 9110 §10.2.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3) and [RFC 6585 §4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) define the relevant guidance.

### Bound retries across requests and layers

If each of five layers allows three **attempts**, a failed request can generate $3^5=243$ calls at the deepest layer, assuming every attempt reaches it and no deadline or rejection stops the tree. If each of two layers allows three **retries**, each allows four attempts, giving up to sixteen deepest calls. Always state which count the configuration uses. Real overlap, cancellation, and earlier failures change the observed count, so the product is a worst-case model under its assumptions.

Choose a retry owner with enough context to repeat the operation safely. The highest layer may have that context, but can also repeat expensive earlier work. A lower adapter may know that a connection failed before any request was transmitted. Inventory retries in SDKs, proxies, service meshes, database drivers, and application code so their combined behavior is intentional. “Retry only at the top” is too broad to replace that inspection.

A per-request attempt limit still permits every request in a fleet to retry. Add a shared retry budget, such as a bounded ratio of retries to original requests or a token bucket. Google's [overload guidance](https://sre.google/sre-book/handling-overload/) discusses both request and client budgets. Define whether the budget is per process, dependency, tenant, region, or fleet; multiplying a local allowance by the replica count changes the total permitted work.

A fixed cap also creates a steady retry rate during a persistent failure. The cap prevents delay growth, not indefinite traffic. Finite attempts, deadlines, and budgets terminate that traffic. A background job that retries tomorrow needs durable scheduling, expiration, deduplication, and an operator-visible terminal state, not an endless loop in the request handler.

## Circuit breakers make an admission decision

A circuit breaker uses recent observations to reject calls that are unlikely to be useful. **Closed** means normal admission with observation. **Open** means immediate rejection. **Half-open** permits a limited recovery sample. The electrical analogy describes the state names, but software breakers use policies and imperfect evidence rather than measuring a physical current threshold.

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: Classified failure threshold reached
    Open --> HalfOpen: Cooldown elapsed and one probe admitted
    HalfOpen --> Closed: Probe succeeds
    HalfOpen --> Open: Probe fails or is abandoned
    Open --> Open: Reject during cooldown
    HalfOpen --> HalfOpen: Reject extra concurrent probes
```

Opening a circuit does not cancel calls already in flight unless a separate mechanism does so. A breaker is also not a concurrency limit: many calls can enter while it is closed. The [Resilience4j documentation](https://resilience4j.readme.io/docs/circuitbreaker) makes that distinction and describes count-based and time-based windows, minimum observations, slow-call thresholds, and configurable half-open permits.

### Define what counts before choosing a threshold

A consecutive-failure counter resets on success. A count-based sliding window measures the latest outcomes, including successes. A time-based window expires observations by time. A cumulative list of failure timestamps that never expires is none of those window policies. Calling it a “last sixty seconds” threshold does not make old failures disappear.

For a rate threshold, define the denominator and minimum number of calls. Two failures in two calls and two failures in ten thousand calls have different meanings. Very low traffic may not supply enough samples to justify an estimate; a minimum sample avoids reacting to one event but can also delay opening. Slow-call measurements need a named duration boundary. Count a dependency timeout deliberately, while excluding local admission rejection, caller cancellation, invalid requests, and open-circuit rejection where those provide no new evidence about dependency health.

The original operation's business importance does not supply a universal threshold. A payment may require stronger correctness, but opening after three failures could prevent healthy customers from paying. A recommendation service may tolerate a simpler fallback, but a high threshold could still exhaust the frontend. Select settings from traffic volume, failure cost, recovery capacity, and measured resource use. Test the settings at low traffic as well as peak load.

### Half-open recovery needs ownership

When the cooldown expires, a concurrent implementation must atomically reserve a limited number of probes. Merely changing the state to half-open and letting all waiting calls proceed recreates the traffic wave. A successful sample is evidence about that sample, not statistical proof that the dependency can absorb the full fleet. Gradual traffic restoration or adaptive concurrency may still be appropriate.

Calls can finish in a different order from admission. Suppose call A starts while closed, call B fails and opens the breaker, then A succeeds. An unconditional `onSuccess → closed` lets an old result undo a newer protection decision. The teaching implementation attaches a state generation to each admitted call; outcomes from older generations cannot alter the new state. A production library may use a different documented policy, but that race must have a deliberate answer.

A cancelled half-open probe also needs to release its permission. Otherwise the breaker can remain half-open forever. The Python exercise conservatively reopens after an abandoned probe, while the tested Resilience4j Kotlin extension releases the permission without recording cancellation as a dependency failure. Both are explicit policies; do not assume custom code and a library have identical semantics.

Scope a breaker to a meaningful failure domain. One global breaker can let a failing tenant or endpoint deny healthy work elsewhere. One breaker per unbounded user ID creates state and metric-cardinality problems. Start with a bounded dependency/operation grouping, then use evidence to refine it. Separate replicas with independent breakers can also probe at the same time, so local probe limits are not a fleet-wide recovery gate.

## Bulkheads, queues, and rate limits control different resources

A bulkhead reserves or limits a resource so one workload cannot consume all of it. Examples include concurrent HTTP attempts, worker threads for blocking code, database connections, and memory budgets for large responses. Separate process or container limits can isolate additional resources. Each boundary has a cost: reserved capacity may sit idle, and too many small pools can prevent useful sharing.

A semaphore limits simultaneous permit holders across suspension. It does not automatically bound the number of tasks waiting for a permit. Ten active requests and a million waiting tasks still create a memory problem. Choose immediate rejection, a bounded queue, or a waiting policy with a deadline and an upper bound on queued work. Queue length and queue age both matter: a queue can contain work that has already lost its value.

| Control | Unit | Example failure it addresses |
|---|---|---|
| Concurrent-attempt limit | In-flight attempts | Slow requests occupying connections |
| Logical-operation limit | Operations including retry sleep | Too many retained caller states |
| Rate limit | Starts per interval, often with burst allowance | Excess arrival rate or quota use |
| Bounded queue | Waiting jobs and their age | Unbounded buffering under a burst |
| Separate blocking executor | Threads assigned to a dependency | A blocking client occupying a shared pool |

A rate limit can be applied by a caller to respect a provider quota or by a server to protect admission. A concurrency limit can protect either side. Their distinction is the resource and unit being controlled, rather than a universal “bulkhead protects caller, rate limiter protects callee” rule. With 100 starts per second and ten-second calls, a rate limit alone can permit roughly a thousand active calls under a stable model.

Releasing a permit during backoff increases the capacity available to other attempts, but requires a separate bound on the number of logical operations and timers. Holding it across retries bounds those operation states but can leave permits idle while sleeping. A thread-pool boundary additionally needs to account for work that continues after an awaiting coroutine is cancelled. A semaphore around a thread call cannot reclaim a thread that ignores interruption.

Kotlin dispatcher parallelism is a related but different control. `limitedParallelism(1)` permits one execution segment at a time, but several coroutines can enter, suspend, and remain in flight. It is not a mutex and does not limit whole suspended HTTP calls to one. The [official dispatcher API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-coroutine-dispatcher/limited-parallelism.html) documents this explicitly; [Resilience Patterns](../../100-foundations/programming/05-error-handling/resilience-patterns.md) includes an executed counterexample.

## Composition changes what the mechanisms observe

There is no universal decorator order. Read the nesting as a function call graph and state the observation unit. With `retry(breaker(attempt))`, the breaker observes each admitted attempt and can stop the retry sequence by opening; the retry classifier must not retry the open-circuit rejection. With `breaker(retry(attempt))`, the breaker observes the final logical outcome after retries. Three failed attempts produce one failed breaker observation in that second arrangement.

```mermaid
flowchart LR
    A[One logical operation] --> L[Operation admission limit]
    L --> R[Retry controller with one deadline]
    R --> B[Breaker admission for this attempt]
    B --> T[Owned attempt timeout]
    T --> D[Dependency call]
    D --> O[Classified attempt outcome]
    O --> R
    R --> F[Final result or permitted fallback]
```

This diagram chooses attempt-level breaker observation and holds an operation permit through backoff. The attempt timeout must be inside the breaker observation if a locally timed-out attempt should count as a dependency failure. Put the timeout outside and the breaker may observe only cancellation. The Python composition translates its own attempt timeout before reporting to the breaker; an outer caller deadline still propagates as cancellation through that boundary.

Half-open probes deserve particular care. Wrapping a multi-attempt retry loop inside one probe means one probe can send several dependency requests. A semaphore outside that arrangement counts one logical operation, rather than each request. Trace a fully failed invocation and a cancelled invocation through the exact nesting before declaring a stack safe. The lab executes both breaker orderings to show their different counts.

## Runnable Python boundary

The complete [resilience lab](examples/resilience_lab.py) contains a classified failure type, a finite shared retry allowance, one overall deadline, per-attempt timeout ownership, an immediate-rejection bulkhead, and a breaker with a single probe and generation checks. It deliberately uses one `asyncio` event loop: admission updates do not suspend, and the objects are not thread-safe or shared across processes. Its breaker uses consecutive classified failures, rather than pretending to implement a sliding window.

Run this from the vault root:

```bash
python3 -m unittest discover -s 300-systems/architecture/examples -p test_resilience_lab.py -v
```

The following complete example runs after placing `300-systems/architecture/examples` on `PYTHONPATH`. The injected operation fails once and then returns catalog data, so repetition is safe under this fixture's read contract.

```python
import asyncio
from resilience_lab import (
    Bulkhead, CircuitBreaker, DependencyFailure, RetryBudget,
    read_with_isolation,
)

async def main():
    loop = asyncio.get_running_loop()
    breaker = CircuitBreaker(threshold=2, cooldown=10, clock=loop.time)
    attempts = []

    async def read_catalog(number):
        attempts.append(number)
        if number == 1:
            raise DependencyFailure("temporary catalog failure")
        return {"sku": "book-7", "available": True}

    result = await read_with_isolation(
        read_catalog, bulkhead=Bulkhead(2), breaker=breaker,
        budget=RetryBudget(2),
    )
    assert result["sku"] == "book-7"
    assert attempts == [1, 2]
    assert breaker.state == "closed"

asyncio.run(main())
```

The fixture does not open an HTTP connection or certify an external payment adapter. The shared allowance has no refill policy; it demonstrates that extra attempts consume a separate budget while the first attempt can still run. The bulkhead rejects immediately and has no hidden queue. The suite tests deadline exhaustion, retry safety, external cancellation, half-open contention, cancellation cleanup, stale completions, and a side effect that survives timeout. Those behavioral checks are more useful than merely asserting that a decorator was called.

For a real client, reuse an appropriately scoped connection pool, classify its actual exception types, consume or close response bodies, and carry the operation identity across attempts. The original examples caught built-in exceptions while calling a library with its own hierarchy; such a mismatch can silently disable the intended retry policy. Verify the adapter with its real client and a controlled server before relying on it.

## Fallback must preserve the meaning of the result

A fallback is a product contract. A catalog page can omit recommendations while retaining authoritative product details. A read-only dashboard can display a snapshot with its collection time. An authorization check may require refusal when its authority is unavailable. A payment screen must not manufacture “paid” from a cached success belonging to another attempt.

Represent data provenance and freshness where they change the user's decision. A cached exchange rate may be acceptable for an approximate display and unacceptable for executing a trade. An empty recommendation list can be an acceptable reduced view, but an empty account balance is not a substitute for “balance unavailable.” A falsey value such as zero or an empty collection is also not necessarily a cache miss; use an explicit presence check and schema.

A pending response is truthful only if the system has a durable operation to track or clearly reports that the outcome remains unknown. Returning `{"status":"pending"}` from a catch block does not enqueue anything. If the promise is “we will process this later,” persist the intent atomically with the acceptance receipt, expose status, and define expiration and reconciliation. [Api Rest Deep Dive](api-rest-deep-dive.md) and [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) show the required boundaries.

Fallback consumes capacity too. Sending all traffic to a secondary provider can overload it or exceed a commercial quota. Reading the database directly when a cache fails can create a stampede. A fallback that shares the same region, credentials, or network path may fail for the same reason. Give the alternative its own deadline, admission policy, and failure classification, and test it at the expected degraded load.

For a composite page, distinguish required and optional data. Start optional calls concurrently only within explicit budgets; return a structured unavailable state for failed optional sections and preserve caller cancellation. Catch only the dependency failures that the product permits degrading. Catching every exception can hide invalid data, programming defects, or authorization errors behind a misleading default.

## Observe the protection as well as the dependency

Measure user-visible operation outcomes separately from dependency attempts. A single successful operation with two failed attempts should contribute one operation success and two failed attempts. Record fallback use separately so an HTTP 200 does not hide loss of functionality. Distinguish deadline exhaustion, open-circuit rejection, bulkhead rejection, retry-budget exhaustion, and a dependency response failure.

Useful measurements include attempt duration, operation duration, queue wait, active permits, queue age, retry attempts by bounded reason, breaker transitions, probe outcomes, and the age of fallback data. Use a bounded dependency/operation label set; raw URLs, user IDs, exception messages, and idempotency keys can create unbounded cardinality or expose sensitive data. A mean duration does not establish a p99, and an empty sample should not be reported as 100% success. [Databases Monitoring Security](../databases/databases-monitoring-security.md) develops those measurement distinctions for database diagnostics.

An open circuit is often a protective symptom rather than an incident by itself. Alert on user impact, sustained loss of a required capability, or recovery failing beyond the operating objective. A brief opening on an optional recommendation endpoint need not page the same way as a prolonged inability to accept orders. Traces should show the operation, its attempts, and the final degraded or failed outcome without logging secrets or entire payloads.

## Test a failure hypothesis, then test recovery

Begin with deterministic tests: a known transient failure, a permanent rejection, an ambiguous write, a saturated permit, cancellation during backoff, and two concurrent half-open candidates. Use synchronization events rather than hoping a sleep produces the desired ordering. Advance a fake clock where the behavior concerns elapsed time rather than actual I/O. Then exercise the real adapter, connection pool, and protocol against a controlled dependency.

A chaos experiment adds a specific fault to examine a system hypothesis. The [Principles of Chaos Engineering](https://principlesofchaos.org/) describe measurable steady state, a hypothesis, representative disturbances, and attempts to disprove that hypothesis, with a constrained blast radius. Killing a process without a baseline or a recovery observation is an outage injection, not evidence that the system met its intended behavior.

For example: “When the optional recommendation service stalls, catalog reads retain their latency objective, show recommendations as unavailable, and recover within the agreed interval after the stall ends.” Measure the unaffected path and the degraded path, define abort conditions, and verify recovery without a restart. Start with an owned test environment and expand only under an authorized operating procedure. Replica loss, slow responses, packet loss, expired credentials, and corrupted data exercise different paths; one successful experiment does not certify all of them.

Netflix's Hystrix remains useful historical reading, but its [official repository](https://github.com/Netflix/Hystrix) states that it is in maintenance mode and no longer under active development. It should not be introduced as the first production resilience library or as the source of every modern technique. Historical outage anecdotes also cannot prove a current architecture's resilience. Evaluate current libraries by the state, cancellation, concurrency, and observability behavior you actually need.

## Design review and exercises

Before implementing a mechanism, write the dependency's useful outcome, authoritative effect identity, caller deadline, retry owner, attempt count, resource limit, and permitted fallback. Derive the failure tests from those statements. A small service with a clear deadline and bounded concurrency may need less machinery than a universal five-layer wrapper; each extra mechanism adds state and recovery behavior that must be understood.

1. A request has 900 ms left, needs 100 ms to assemble its response, and a provider asks for a two-second `Retry-After`. Explain why another synchronous attempt is inappropriate, and define the response or durable scheduling contract.
2. Draw both `retry(breaker(call))` and `breaker(retry(call))`. For three failed attempts, count breaker observations and explain whether an open-circuit rejection can be retried by your classifier.
3. Add ten concurrent recovery callers to the lab. Prove that only one probe enters, cancel it, and show the state can recover later. Then allow an old closed-state call to finish after a new opening and explain the generation check.
4. Compare a ten-permit semaphore with ten requests per second when each request lasts five seconds. Identify the resource each control bounds and add a finite queue policy.
5. Design a fallback for recommendations, account balances, and an uncertain charge. State freshness and authority requirements for each rather than using the same default result.
6. Trace cancellation through a client that delegates blocking work to a thread. Explain which local resources are released and which work can continue, then propose a test that observes the actual thread or server.

<details>
<summary>Why can the lab reject a third retry-controller iteration without making a third dependency call?</summary>

The attempt-level breaker opened after the first two classified failures. The next iteration reaches breaker admission and is rejected locally. Count retry-controller iterations, admitted dependency attempts, and user operations separately.

</details>

<details>
<summary>Does a successful half-open probe prove the dependency can handle normal traffic?</summary>

It proves that the admitted sample succeeded under its conditions. It does not establish fleet-wide capacity, eliminate shared failures, or justify an instantaneous traffic surge.

</details>

<details>
<summary>Why is immediate rejection sometimes better than a long queue?</summary>

A queue retains work and consumes the caller's remaining budget. When the service cannot complete that work before it loses value, early rejection preserves resources for useful operations and exposes an actionable outcome.

</details>

## Reading path and sources

Michael T. Nygard's [*Release It!*, second edition](https://pragprog.com/titles/mnee2/release-it-second-edition/) provides the broader stability-pattern vocabulary and design context. Read it after understanding partial failures, then compare its patterns with the exact semantics of the client library you deploy. It is a design book, not a source for today's dependency versions.

The [AWS Builders' Library chapter on timeouts, retries, and jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) connects timeout selection, side effects, layered amplification, and retry budgets. Marc Brooker's [jitter analysis](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) supplies a concrete contention experiment. The two Google SRE chapters on [overload](https://sre.google/sre-book/handling-overload/) and [cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) explain the capacity feedback that makes these client policies consequential.

Use [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) for HTTP semantics, [Python's asynchronous task documentation](https://docs.python.org/3/library/asyncio-task.html) for cancellation ownership, [Resilience4j's breaker documentation](https://resilience4j.readme.io/docs/circuitbreaker) for its concrete observation windows and admission policy, and Microsoft's [bulkhead pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead) for resource partitioning tradeoffs. Their scopes differ; none replaces the operation's business contract.

Continue with [Architecture Rate Limiting](architecture-rate-limiting.md) to study arrival budgets, [Caching Strategies](caching-strategies.md) for freshness and stampede control, and [Observability](../devops/observability.md) for detecting impact. [Event Driven Architecture](event-driven-architecture.md) supplies durable asynchronous alternatives, while [Resilience Patterns](../../100-foundations/programming/05-error-handling/resilience-patterns.md) turns cancellation and resource ownership into Kotlin code. Technical claims and library behavior were checked on **October 28, 2026**; the linked executable evidence records the actual runtimes.
