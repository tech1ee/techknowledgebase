---
title: "Rate Limiting: Policies, Algorithms, and Distributed Admission"
created: 2025-12-22
modified: 2026-10-28
type: deep-dive
status: published
confidence: high
lang: en
tags:
  - topic/architecture
  - rate-limiting
  - api
  - throttling
  - distributed
  - redis
  - type/deep-dive
  - level/intermediate
related:
  - "architecture-overview.md"
  - "architecture-resilience-patterns.md"
  - "../security/security-api-protection.md"
  - "distributed-systems-quorum-conflicts.md"
prerequisites:
  - "api-design.md"
  - "architecture-distributed-systems.md"
  - "caching-strategies.md"
reading_time: 55
difficulty: 6
---

# Rate Limiting: Policies, Algorithms, and Distributed Admission

An API offers both a cheap catalog read and a report that scans millions of rows. Giving every customer one hundred requests per minute does not give them equal resource usage: one report can cost more than hundreds of reads. A useful limiter begins with the resource and the contract being protected, then chooses how to measure and admit work.

Rate limiting controls how quickly work may start. It can protect capacity, allocate a commercial quota, slow credential guessing, or keep an application within a provider's allowance. Those goals need different identities, time scales, failure policies, and accounting. An algorithm is only one part of the design.

This chapter develops fixed and rolling windows, token buckets, and paced queues before examining shared Redis admission. It includes deterministic models and a real Redis exercise, with counterexamples for approximate windows, command races, script errors, state loss, and response encoding. [Architecture Resilience Patterns](architecture-resilience-patterns.md) explains how deadlines and retries interact with these controls; read [Api Design](api-design.md) for the surrounding HTTP contract and [Architecture Distributed Systems](architecture-distributed-systems.md) for failure and consistency boundaries.

## Define a policy before choosing a data structure

![Comparison of fixed window boundary spike, token bucket burst, and GCRA smooth pacing with atomic Redis Lua execution](../figures/rate-limiter-algorithms-comparison.png)

*(Run the local boundary-spike simulation in [rate_limiter_lab.py](../examples/rate_limiter_lab.py) and see the end-to-end production design in [System Design Blueprint 2](../system-design/system-design-blueprints-part1.md#blueprint-2-distributed-rate-limiter-and-api-abuse-guard).)*

A policy identifies the **subject**, **operation group**, **cost unit**, **allowance**, **time model**, and **enforcement scope**. “One hundred requests” is incomplete until the reader knows whose requests, which operations, whether rejected attempts count, and where the count is authoritative. A **quota** commonly describes a larger allowance, such as monthly export units. A **burst** is the work that can be admitted over a short interval beyond the sustained rate.

For a public read API, a policy might admit a burst of twenty units per authenticated account and refill ten units per second, with reports costing five units each. A login defense might count attempted authentication by account and a coarser network signal, including failures. A billing budget might reserve a maximum cost before dispatch and reconcile measured usage afterward. These are distinct contracts even if all three use counters.

| Policy question | Why its answer changes the implementation |
|---|---|
| Who is the subject? | IP addresses, accounts, API credentials, and tenants have different trust and fairness properties |
| What counts? | Admitted work, all attempts, completed work, and successful effects are different events |
| What is the cost unit? | Requests, bytes, CPU estimates, generation tokens, and money are not interchangeable |
| What time interval applies? | A fixed calendar window, any rolling interval, and a refill envelope permit different bursts |
| Where is it enforced? | One process, a region, and a whole account across regions need different coordination |
| What happens when the authority fails? | Fail-open, fail-closed, and a bounded local allowance have different consequences |

Admission usually charges a unit before the expensive work starts. If only successful completions consume quota, concurrent operations may all enter before any is charged. Reserving allowance avoids that gap, but now the design needs a policy for cancellation, partial effects, reservation expiry, and refunds. Do not refund automatically on a timeout if the provider may already have performed the work.

### Identity is part of the security boundary

Use the authenticated subject for account-level quotas. An API key can identify a credential, but rotating or creating credentials must not silently grant a new account-wide budget. An untrusted request header is not proof of identity. When using forwarded client addresses behind a proxy, accept forwarding metadata only from the verified proxy chain; otherwise a caller can choose a new apparent address on every request.

An IP limit can be useful before authentication, but it can group an office or mobile carrier behind one address and fail to group an attacker with many addresses. Combine coarse network protection with account, credential, and operation policies where justified. Hashing a subject for storage can reduce raw identifier exposure, but does not authenticate it or remove the need to control key cardinality.

Internal callers can overload a dependency through a bug, a batch job, or retries. Webhook receivers need admission and durable acceptance boundaries too; a queue does not supply unlimited storage. Health checks should be cheap, isolated, and intentionally budgeted so they remain useful without becoming an unbounded path. CDNs and network defenses protect different resources from an application limiter. There is no blanket exemption based only on “internal,” “webhook,” or “static.”

## Separate arrival rate, concurrency, and queueing

A rate limit bounds starts over time. A concurrency limit bounds active work. A queue limit bounds waiting work. At a stable rate of one hundred starts per second and an average duration of five seconds, Little's law suggests roughly five hundred active operations. The same arrival rate with ten-millisecond operations has a very different concurrency cost. The relationship concerns averages under its assumptions, not tail latency or permission to overload a queue.

A per-subject rate limit also does not bound the aggregate if the number of subjects grows. Ten thousand accounts each within their allowance can still exceed the fleet's capacity. Use aggregate admission, operation priorities, and measured load shedding alongside individual policies. If expensive reports and checkout share the same workers, separate their resources or scheduling priority rather than hoping equal request counts make the system fair.

```mermaid
flowchart LR
    I[Verified subject and operation] --> R[Rate or quota admission]
    R -->|Admitted| C[Concurrency admission]
    R -->|Denied| D[Explicit rejection and retry guidance]
    C -->|Capacity available| W[Execute useful work]
    C -->|No capacity| Q[Bounded queue]
    Q -->|Before deadline| W
    Q -->|Full or expired| D
```

This is one arrangement, not a mandatory middleware order. A cheap coarse network limit can precede expensive authentication, while account policies require authenticated context. A queue might sit before or after quota reservation depending on what admission promises. Trace which state is consumed when a later control rejects work, and define whether that state should be returned.

## Fixed windows count named intervals

For a window width $W$, a fixed-window counter uses an index such as $\lfloor t/W\rfloor$. It admits at most $L$ unit requests in each named interval. The implementation needs a consistent window origin and one atomic decision/update for a shared subject. On advancing to a new interval, the old count no longer applies.

The boundary consequence is easy to demonstrate. A limit of three per sixty-second window can admit three requests at time 59.9 and three more at time 60.0. Six requests start within a tenth of a second while both fixed windows remain valid. That is a property of the contract, not a race condition. If the requirement is three in **any** sixty-second interval, choose another algorithm.

A fixed window can be appropriate for a documented calendar quota or a simple coarse safeguard. Calling it unsafe for every important API misses the point: it is exact for its fixed-window contract, while permitting a boundary burst. A high burst may still require a separate concurrency or short-term rate control.

## An exact rolling log stores admitted events

Choose the rolling interval precisely. The models use $(t-W,t]$: an event exactly $W$ time units old expires. Remove older accepted timestamps, count the retained events, and append the candidate only if the count is below the limit. Duplicate timestamps remain separate events because simultaneous requests can be distinct.

For an accepted-work policy, rejected attempts do not enter the log. Otherwise a continuous stream of denied requests can keep extending the state and change when a client becomes eligible. Counting every attempt can be a valid abuse policy, but it must be named as such and use bounded storage. These two meanings should not be mixed accidentally inside a generic “rate limiter.”

```python
from rate_limit_models import FixedWindow, SlidingLog

fixed = FixedWindow(limit=3, window=60)
rolling = SlidingLog(limit=3, window=60)
for _ in range(3):
    assert fixed.admit(59.9).allowed
    assert rolling.admit(59.9).allowed
assert fixed.admit(60).allowed
assert not rolling.admit(60).allowed
assert rolling.admit(119.9).allowed
```

This complete example runs with `300-systems/architecture/examples` on `PYTHONPATH`. Its explicit times make the boundary reproducible without sleeping. The [model implementation](examples/rate_limit_models.py) represents one policy key and one owner. A deployed service needs a bounded key lifecycle, synchronization, and an authoritative clock appropriate to its scope.

An accepted-only unit log retains at most $L$ live events per key, rather than one event for every rejected arrival. Across $K$ active subjects, that can still be $O(KL)$ state. A deque provides cheap append/expiry in a local ordered stream. A Redis sorted set supports score-based pruning and membership, but insertion and removal costs differ from a local deque. “Exact log” does not mean free memory or constant work for every operation.

On denial, the oldest retained accepted event determines the earliest possible release for a unit request under this one policy. Other requests may consume that release before the caller returns, so `retry_after` is guidance rather than a reserved future slot. Weighted events require cumulative cost accounting, not merely counting the number of timestamps.

## Two-window weighting is an approximation

A compact rolling estimate combines the current fixed-window count $C$ with the previous count $P$. If a fraction $f$ of the current window has elapsed, it estimates:

$$
\widehat{N}=C+(1-f)P.
$$

The weighting assumes a distribution of events within the previous window that the two counters do not record. At time 90 with sixty-second windows, one hundred previous-window requests at time 59 are all still in $(30,90]$, but the estimate counts fifty. A limiter checking `estimate + 1 <= 100` can admit fifty more at time 90, leaving 150 actual events in the rolling interval.

If those same one hundred events occurred at time 1, none remains at time 90, yet the estimate still contributes fifty. The same compact state can therefore undercount or overcount different histories. The [tests](examples/test_rate_limit_models.py) execute both cases. Checking the **candidate cost** matters too: an estimate of 0.5 under a limit of one does not permit adding a full unit while retaining the estimate-based limit.

Cloudflare's [published counting design](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/) reported a 0.003% misclassification rate in its analyzed traffic and an average count difference of 6%. Those are observations about a workload and implementation, not a universal error bound or proof that adversarial bursts have negligible error. Keep the empirical result separate from the algorithm's guarantee.

Use the approximation when its compact state and operational cost fit an explicitly permitted error policy. For a hard contractual rolling limit, a counterexample matters more than a favorable average. Conversely, an exact rolling log may be unnecessary when the actual requirement is a burst-and-refill envelope. Choose the contract before ranking algorithms as more or less accurate.

## Token buckets separate burst capacity from refill rate

A token bucket has capacity $B$, refill rate $r$, current tokens $T$, and a last update time. Before a decision at $t$, refill to:

$$
T\leftarrow\min(B,T+r(t-t_{\mathrm{last}})).
$$

A request costing $c$ is admitted only if $T\ge c$, after which $c$ is deducted. With an initially full bucket, accepted cost over an interval is bounded by the available starting burst plus refill, giving the familiar envelope $B+r\Delta t$ under the model's time and atomicity assumptions. Long-run admitted rate is bounded above by $r$; it need not equal $r$ when demand is lower.

A capacity of twenty is twenty **cost units**, not twenty requests per second. With a refill of ten units per second, a full bucket can admit twenty units immediately and more as tokens arrive. It is not a strict “at most ten in every one-second interval” policy. [RFC 3290's token/leaky-bucket discussion](https://www.rfc-editor.org/rfc/rfc3290.html#appendix-A) provides the networking model behind this distinction without establishing a universal algorithm for application APIs.

For a denied cost that fits within capacity, the earliest refill delay is:

$$
d=\frac{c-T}{r}.
$$

If $c>B$, waiting will never make the request fit. Reject that impossible cost or route it through a different policy, rather than returning a finite wait. Validate positive rate, capacity, and cost, and reject nonfinite values. Preserve fractional refill so frequent denied checks do not throw away progress.

```python
from rate_limit_models import TokenBucket

bucket = TokenBucket(rate=2, capacity=3)
assert bucket.admit(0, cost=2).allowed
assert not bucket.admit(0, cost=2).allowed
assert bucket.admit(0.25, cost=2).retry_after == 0.25
assert bucket.admit(0.5, cost=2).allowed
```

The deterministic model uses rational arithmetic so its envelope checks are not obscured by binary floating-point rounding. The Redis exercise below uses bounded floating-point values and documents that scope. A hard financial allowance may require integer or fixed-point units and stronger durable accounting; a request-protection bucket should not silently become a billing ledger.

For AI generation, request count alone can miss token cost, output length, and accelerator occupancy. Reserve a bounded estimate before starting, enforce a maximum output budget, and reconcile actual usage according to the commercial contract. A timed-out generation can still consume provider resources. [Ai Cost Optimization](../../400-ai-ml/05-production/ai-cost-optimization.md) connects those units to accepted task outcomes, while [Architecture Resilience Patterns](architecture-resilience-patterns.md) explains why a retry consumes new work budget.

## Leaky buckets and paced queues need precise meanings

The term **leaky bucket** is used for related but different mechanisms: a meter that tracks accumulated work and a shaper that queues work for paced release. State which meaning applies. A shaper can reserve starts at least $1/r$ apart, with finite waiting capacity and a maximum useful wait. It does not guarantee that handlers complete at that exact rate.

A single worker that executes a handler and then sleeps for $1/r$ spaces starts by the **handler duration plus the sleep**, so it can run more slowly than the nominal rate. A scheduler that launches work at the reserved times needs a separate active-work bound. Under slow handlers, pacing starts alone still allows active work to accumulate.

The model's `StartShaper` reserves start times and bounds future waiting reservations. A job whose start time has passed no longer counts as waiting, even if its handler remains active. At rate two per second, two waiting slots, and ten seconds maximum wait, a burst reserves starts at 0, 0.5, and 1; the fourth request is rejected. The first reservation starts immediately and does not occupy a waiting slot.

The original asynchronous queue example could create several workers before its `processing` flag was set inside the scheduled task. Those workers could drain the same queue concurrently. A handler exception could also leave the state stuck. A real worker needs explicit ownership established before scheduling, task tracking, cancellation cleanup, terminal error handling, and durable acceptance if work must survive process death. The planning model makes none of those delivery promises.

NGINX's [`limit_req` module](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html) is useful concrete reading for burst allowance, delayed processing, and `nodelay` behavior. Its options define a particular admission/shaping policy; the phrase “leaky bucket” alone does not tell a reader whether requests are queued, rejected, or allowed through a burst.

## Distributed admission needs an authority or bounded rights

Three replicas each enforcing a local burst of one hundred can admit three hundred. Sticky routing may keep one subject on one replica during normal operation, but failover, key migration, and restarts still change its state. Local limits are useful as local safeguards; they are not automatically account-wide quotas.

One shared owner can serialize decisions for a subject. Redis scripts can implement that decision cheaply for keys on the same instance. A different design can preallocate disjoint admission rights: if three regions hold two, two, and one unit, they can admit at most five in total without consulting one another, as long as ownership and transfer remain safe. A region that exhausts its rights must reject or coordinate for more. [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) explains this bounded-rights approach and its costs.

It is therefore too broad to say that any exact limit is impossible during a partition “because CAP.” The actual question is which subjects, time/refill rules, availability requirements, and rights are allowed. Independent replicas that both spend the same remaining global unit cannot promise a strict shared budget. Preallocated rights preserve a bound while restricting where unused capacity can be spent. Live global borrowing and dynamic refill require additional coordination.

```mermaid
flowchart LR
    A[Replica A] --> S[Shared decision owner for a subject]
    B[Replica B] --> S
    C[Replica C] --> S
    S --> D[Read state, decide, and debit atomically]
    D --> R[Return admission or denial]
```

Atomic local execution and durable global authority are separate properties. Redis replication is [asynchronous by default](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/); its documentation warns that `WAIT` does not turn the deployment into a strongly consistent CP system, and acknowledged writes can still be lost in some failovers. A lost debit can admit work again. Eviction, manual deletion, or restoring an old snapshot can have the same accounting consequence.

For strict irreversible budgets, evaluate the authoritative durable ledger, reservation identity, failure protocol, and recovery behavior. For overload protection, a small bounded overshoot may be acceptable, but derive that bound and its failure assumptions. An unexplained “5–10% overshoot is the standard compromise” is not a design or a guarantee.

## Redis: keep the decision and mutation together

`GET`, application-side comparison, then `SET` can lose admissions: two callers read zero under a limit of one, both decide to admit, and both write one. The final counter says one even though two callers proceeded. Atomicity must cover the **decision and debit**, rather than merely the individual commands.

Pipelining reduces network round trips; it does not inherently supply isolation or branching. A client can add transactions: the current [redis-py source](https://github.com/redis/redis-py/blob/master/redis/client.py) defines `pipeline(transaction=True)` by default. The original Python example therefore could not be diagnosed simply as “pipeline is non-atomic.” Its transactional command list still appended every request unconditionally and only made the allow/deny decision afterward in Python. Transactional execution does not fix that policy error.

For a sorted-set rolling log, the member must distinguish actual events. Using the timestamp string as both member and score merges distinct requests that happen to share a timestamp. A stable request identity can be appropriate if duplicate admission decisions should be deduplicated, but that requires an explicit trusted identity and receipt contract. Generating arbitrary fresh UUIDs records separate attempts; accepting attacker-chosen duplicate IDs without checking intent can let them reuse one admission improperly.

### What a Lua script guarantees

Redis [script execution](https://redis.io/docs/latest/develop/programmability/eval-intro/) prevents another command from interleaving during that script on its executing server. Keep it short: a long script blocks unrelated work there. All shared keys needed for one atomic decision must be accessible under the deployment's key-placement rules. In Redis Cluster, multi-key operations generally require [the same hash slot](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/); a cross-tenant global key and many tenant keys do not become colocated automatically.

A script error does **not** roll back writes it already performed. The exercise sets a key and then invokes an invalid command; the error returns while the key remains written. Redis [transaction documentation](https://redis.io/docs/latest/develop/using-commands/transactions/) likewise distinguishes execution isolation from rollback. Validate arguments, policy compatibility, key type, and computed bounds before writes wherever possible, and keep the remaining mutation path simple.

The complete [token-bucket script](examples/token_bucket.lua) uses the server's `TIME`, reads one hash, checks the policy, refills, decides, and stores state in one execution. It validates positive finite inputs, rejects a cost larger than capacity, and limits its numeric and refill horizon to the documented exercise domain. Existing malformed state and changed policy parameters produce an error instead of silently resetting a full bucket. A production policy migration must reconcile old state or deliberately document a reset.

The time source removes disagreement between application clocks, but server wall time can still jump. The script freezes refill when the stored time is ahead of the current server time; a forward jump can refill up to capacity. A monotonic process clock is useful for local models, but cannot simply be persisted as a timestamp and compared across arbitrary hosts or restarts. Clock behavior remains part of a strict time-based contract.

### TTL is a policy decision

Deleting an idle bucket is safe for the model only after even an empty bucket could have filled completely. The script sets an idle TTL at least as long as `capacity / rate`, with a one-second minimum for the fixture. Expiring it earlier would recreate full capacity before the policy permits. Extending the idle TTL during denied checks can retain hot abuse keys longer; it does not grant extra tokens.

TTL does not protect against early eviction, administrative deletion, or restored old state. The real test deletes an exhausted bucket and proves that the next call receives a new full burst. Capacity planning, eviction policy, key cardinality, retention, and failure behavior are therefore part of enforcement. Raw untrusted identifiers can create many keys even when each key's allowance is small.

### RESP result types can change the answer

Under RESP2, returning a Lua floating-point number directly converts it to an integer in the result. The exercise evaluates `{0.5, 1.75}` and receives `[0, 1]`. A fractional wait can thus become zero if the adapter assumes ordinary numbers preserve decimals. The [Redis protocol reference](https://redis.io/docs/latest/develop/reference/protocol-spec/) explains response types; the script returns decimal strings for tokens and wait time so the fixture can parse the fractions explicitly.

The boolean admission flag remains an integer. A live adapter must validate result shape and units and avoid treating a malformed response as permission. If it exposes `Retry-After` in whole seconds, round a positive delay upward rather than truncating it to zero. For an integer quota ledger, choose a representation whose arithmetic and serialization preserve the required bound.

## Run the actual Redis contract

The [Redis contract runner](examples/redis_rate_contract.py) accepts an explicit `redis-server` executable, creates a private temporary directory and Unix socket, disables TCP and persistence for the disposable fixture, then stops only its owned process. It uses a small RESP2 fixture client, so no package installation or access to an existing Redis service is required.

```bash
python3 300-systems/architecture/examples/redis_rate_contract.py --redis-server /path/to/redis-server
```

The recorded run built Redis **8.10.3** from its official source archive and passed **16 checks**. They cover burst admission, fractional response preservation, RESP2 truncation, full-refill TTL, invalid cost/nonfinite rejection, weighted debit, changed policy, corrupt state, backwards-time handling, concurrent admission, the separate-command race, lack of rollback after a script error, repeated debit without a receipt, state-loss reset, and safe idle expiry. Eighty concurrent candidates compete for a burst of twenty-five on one key; exactly twenty-five are admitted under the fixture's very slow refill.

This exercises one local Redis authority and its script semantics. It does not test replication, Sentinel, Cluster, persistence, eviction under memory pressure, failover, production latency, or a deployed HTTP adapter. The direct `DEL` counterexample demonstrates the effect of lost state without pretending to simulate all those causes. The source archive hash and runtime output are retained in the audit evidence.

The script has no idempotent admission receipt. Repeating an admission after losing its response can consume another unit; the test demonstrates that too. Business-effect idempotency is a separate contract. Depending on policy, repeated attempts may intentionally consume units, but the client must not assume a transport retry is free. If exact retryable admission is required, bind a stable identifier to subject, policy, and cost and retain the decision for the relevant lifetime.

## HTTP responses and client adaptation

[HTTP 429](https://www.rfc-editor.org/rfc/rfc6585.html#section-4) indicates that the user has sent too many requests in a given amount of time. Its response should explain the condition and **may** include `Retry-After`; the field is not mandatory on every 429. Include useful guidance when it can be calculated, and document whether it refers to this policy's next possible admission or another restriction. General service unavailability can require a different response, such as 503, rather than attributing every overload or authority failure to a user's quota.

```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
Retry-After: 2
Cache-Control: private, no-store

{"error":"rate_limit_exceeded","policy":"catalog-read","retry_after_seconds":2}
```

This is an illustrative application response, not a universal required schema. `Retry-After` accepts delay-seconds or an HTTP date under [RFC 9110 §10.2.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3). A client should respect that lower bound, add an appropriate retry policy, and stop when its deadline or repeatability contract disallows another attempt. A server need not grant the next request just because the client waited: another request or a different quota may consume capacity.

Legacy `X-RateLimit-*` fields are application conventions with provider-specific semantics. In particular, “reset” can mean an epoch time, a duration, a fixed-window boundary, or something else in different APIs. Define names, units, and scope explicitly rather than calling all such fields mandatory or standardized.

As checked on **October 28, 2026**, the [IETF RateLimit header-field work](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/) is **Internet-Draft `draft-ietf-httpapi-ratelimit-headers-11`**, not a published RFC. That draft describes `RateLimit-Policy` and `RateLimit`, including multiple policies, and explicitly says advertised availability does not guarantee a later request's success. If adopting it, pin the intended draft behavior and check implementation interoperability; do not copy an older draft's field names while claiming the current specification.

Apply admission before expensive execution, with a cheap bound on the authority call itself. In an asynchronous HTTP service, a synchronous Redis round trip on the event-loop thread can delay unrelated requests. Choose an appropriate asynchronous adapter or bounded blocking bridge and test its cancellation and pool behavior. The earlier commented FastAPI wrapper was not an executed integration and is replaced here with the tested boundary plus the adapter responsibilities.

## Failure policy, hierarchy, and costs

If the shared authority is unavailable, fail-open preserves admission availability but may allow unbounded work under an attack. Fail-closed protects the budget but can deny useful service. A local emergency allowance preserves some operation while changing the aggregate bound; one hundred local units on each of ten replicas can permit a thousand. Pick the behavior per operation and document the bound, rather than declaring local fallback universally correct.

A limiter call can also time out after the debit committed. An immediate retry may charge again; treating the timeout as denial may consume capacity without executing useful work. Decide whether conservative overcharging is acceptable, whether a decision receipt is needed, and how recovery reconciles reservations. Those choices connect rate limiting to the uncertain-outcome reasoning in [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md).

Hierarchical policies might include account, credential, endpoint, concurrent-operation, and fleet limits. Charging the first bucket and then failing the second can consume allowance for rejected work. That may be intentional, but if admission promises all-or-none reservation, the hierarchy needs an atomic compatible placement or a reservation/compensation protocol. Independent reads of several counters do not establish that their combined decision was valid at one instant.

Cost-aware limits also need trustworthy cost estimation. A client-supplied “cost=1” field cannot price its own expensive report. Derive cost from verified parameters or reserve a server-calculated upper bound. Large jobs whose cost exceeds bucket capacity need a different queue or commercial quota, not an infinite retry hint. Unknown output size, database fan-out, and model-generation length need execution bounds in addition to request admission.

### Read real provider documentation as a contract

Stripe's [current rate-limit documentation](https://docs.stripe.com/rate-limits) distinguishes global rate, endpoint rate, global concurrency, endpoint concurrency, and resource-specific restrictions, with `Stripe-Rate-Limited-Reason` identifying several categories. It also documents 429 `lock_timeout` cases that do not mean the ordinary rate limiter rejected the request. This is concrete evidence that status alone is insufficient classification.

The historical [Stripe engineering article](https://stripe.com/blog/rate-limiters) explains several protection layers, including fleet and worker load shedding. Use it for architectural reasoning, then consult current API documentation for active limits and account-specific exceptions. A historical sandbox number should not be presented as every account's current default. Similar caution applies to claiming that a named provider universally uses one bucket algorithm for every endpoint.

## Verification and operational learning

The [sixteen model tests](examples/test_rate_limit_models.py) cover fixed-window boundary bursts, exact rolling expiration, duplicate timestamps, denied-work accounting, weighted-window under/overcount, candidate-cost checks, gaps, fractional/weighted bucket debit, idle capacity, invalid values, backwards time, bounded shaping, and independent versus disjoint budgets. Token-envelope checks enumerate all **1,024 five-step arrival histories** with zero through three candidates at each step and compare every discrete subinterval against the envelope.

Run the complete architecture examples from the vault root:

```bash
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_*.py' -v
```

Operational measurements should distinguish original requests, admission checks, admitted cost, rejected cost, queued work, authority latency/errors, and emergency-policy use. Track bounded policy and operation labels, not raw account IDs or URLs in every metric. Measure the downstream resource and user latency alongside rejection counts; fewer 429s is not automatically better if the service is then overloaded.

Test the policy under bursts at window boundaries, many subjects, expensive operations, clock changes, authority timeouts, and configuration changes. Test recovery too: restarting a limiter, restoring old state, adding replicas, or changing capacity can grant new allowance. Shadow evaluation can reveal who would be rejected before enforcement, but the shadow result is not itself a capacity guarantee. Load tests should use an owned environment and a declared resource budget.

## Exercises and reading path

1. State a contract for “one hundred per minute” as a fixed window, an exact rolling interval, and a token bucket. Give a request history that one admits and another rejects.
2. Reproduce the weighted-window example with all previous requests at time 59, then at time 1. Explain why two counters cannot reconstruct both exact histories at time 90.
3. Give a report a cost greater than bucket capacity. Decide whether to reject it, split the work, or route it through a durable job policy, and explain the resulting acceptance promise.
4. Lose the response after a Redis admission. Compare an attempt-charging policy with a stable decision receipt, including the receipt's subject, intent, and expiration.
5. Allocate five rights across three regions and partition them. Explain how the bound survives, where unused capacity can become stranded, and why live borrowing needs an ownership protocol.
6. Combine account and endpoint quotas. Trace what happens when the first debit succeeds and the second rejects; decide whether rejected work should remain charged.
7. Design a login policy for users behind a shared carrier address. Explain how pre-authentication signals, account limits, and global attack protection interact without treating an IP address as a person.

<details>
<summary>Does a Redis Lua script make a quota globally exact through failover?</summary>

It makes the local decision noninterleaving on the executing authority. Replication, durable state, policy ownership, and recovery determine whether a debit survives and whether another authority can spend the same allowance.

</details>

<details>
<summary>Why can an exact rolling log retain only admitted requests?</summary>

For an accepted-work policy, denial does not consume allowance. Retaining denied attempts changes the policy and can keep moving its effective release time. An abuse-attempt counter can intentionally use different accounting, with its own bounded state.

</details>

<details>
<summary>Why is an advertised remaining count not a reservation?</summary>

Other callers and other policies can change admission before the next request arrives. A reserved future right requires a separate protocol and ownership contract.

</details>

Read [RFC 3290 Appendix A](https://www.rfc-editor.org/rfc/rfc3290.html#appendix-A) for the token/leaky-bucket foundations, then compare the exact policy of a concrete implementation such as [NGINX `limit_req`](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html). Read the [Cloudflare counting article](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/) as a measured approximation case study. Redis's [script](https://redis.io/docs/latest/develop/programmability/eval-intro/), [transaction](https://redis.io/docs/latest/develop/using-commands/transactions/), [replication](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/), and [cluster](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/) documentation supply separate execution and failure contracts.

Continue with [Security Api Protection](../security/security-api-protection.md) and [Network Security Fundamentals](../networking/04-operations/network-security-fundamentals.md) for protection at other layers, [Event Driven Architecture](event-driven-architecture.md) for durable buffering, [Performance Optimization](performance-optimization.md) for capacity evidence, and [Architecture Resilience Patterns](architecture-resilience-patterns.md) for useful retry behavior after rejection. Rate limiting complements those mechanisms; its success is measured by preserved capacity and truthful service behavior under the stated contract.
