---
title: "Advanced Network Troubleshooting"
created: 2025-12-26
modified: 2026-10-30
type: tutorial
status: published
tags:
  - topic/networking
  - troubleshooting
  - debugging
  - production
  - type/tutorial
  - level/advanced
related:
  - "network-debugging-basics.md"
  - "network-tools-reference.md"
  - "network-tcpdump-wireshark.md"
  - "network-observability.md"
  - "../../devops/observability.md"
  - "../../databases/database-design-optimization.md"
  - "../../architecture/architecture-resilience-patterns.md"
  - "../../devops/devops-incident-management.md"
prerequisites:
  - "network-debugging-basics.md"
  - "network-tcpdump-wireshark.md"
  - "../01-fundamentals/network-transport-layer.md"
reading_time: 40
difficulty: 7
lang: en
---

# Advanced Network Troubleshooting

A service returns intermittent gateway timeouts. Its database has spare connections, CPU utilization is low, and a request from the operator's laptop succeeds. None of those observations explains why a particular caller failed. The missing evidence may be a queue inside one application process, an origin selected by one proxy, a cached address, or a connection that outlived a deployment change. Advanced troubleshooting begins when a plausible description of the symptom stops being a sufficient explanation.

This chapter builds on [Network Debugging Basics](network-debugging-basics.md) and [Network Tcpdump Wireshark](network-tcpdump-wireshark.md). The earlier chapters establish command interpretation and capture boundaries. Here the task is to connect several observation points, choose a comparison that distinguishes competing explanations, and repair the mechanism without shifting the problem elsewhere. The worked exercise uses a real private PostgreSQL cluster and a real client pool: a request waits even while its database session is idle, whereas a different request waits on a lock that the database can identify.

## 1. Describe the failed operation and its population

Record the operation a caller attempted, the expected result, and the observed failure. Include method and route, relevant payload size, caller runtime, deadline, destination name and address family, and the interval. A report that “the network is slow” leaves too many different operations mixed together. A report that “new uploads over one mobile carrier exceed the body deadline after TLS succeeds” already suggests useful comparisons.

Next establish the population. Does the failure affect one endpoint, one deployment version, one availability zone, one destination address, or every path? Compare successful and failed operations using the same dimensions. A health endpoint may avoid authentication, body upload, database access, and the connection pool used by the failing operation. Its success establishes that endpoint's behavior, not the success of every request handled by the process.

A baseline must match the question. Compare the same route, client class, request size, and percentile over comparable load and deployment conditions. A global p99 can change because traffic composition changed even when each subgroup is stable. Conversely, a global average can hide one failing backend. Histogram aggregation and quantile calculations also depend on bucket boundaries and the selected population; averaging per-instance p99 values does not produce the fleet's p99. [Prometheus histogram guidance](https://prometheus.io/docs/practices/histograms/).

Preserve a concise incident timeline while investigating. Distinguish when the system changed, when the first failure occurred, when it was detected, and when a mitigation took effect. A dashboard annotation and an error spike are a correlation; they become stronger evidence when a mechanism and a controlled contrast connect them. [Google SRE troubleshooting](https://sre.google/sre-book/effective-troubleshooting/) and [incident management](https://sre.google/sre-book/managing-incidents/) provide the broader operational method.

## 2. Reconstruct the path before dividing it

Draw the path of the actual operation. A common request passes through a client resolver and proxy, an edge service, an application instance, a client-side database pool, and a database session. Each stage can queue work, enforce a deadline, or create a new connection. A trace ID can connect application observations, but transport endpoint pairs change when a proxy terminates one connection and opens another.

```mermaid
flowchart LR
    C[Caller and deadline] --> E[Edge or gateway]
    E --> A[Selected application process]
    A --> Q[Client-side pool queue]
    Q --> S[Borrowed database session]
    S --> L[Query execution or lock wait]
    Q -. No server query yet .-> M[Driver queue metrics]
    L -. Server-visible work .-> D[Database activity and blockers]
```

Dividing a path is useful when a comparison preserves the properties that matter. It is not a literal binary search with a guaranteed fifty-percent reduction in possible causes. The topology can branch, observations can be incomplete, and bypassing a component can change several variables at once. Success from localhost does not prove a network fault; that request can use a different Host header, certificate identity, credential, route, or application handler.

Similarly, a direct-origin request succeeding while the public route fails narrows the investigation only after comparing those differences. Preserve the intended URL hostname and its TLS verification while deliberately changing address selection. Check whether the direct request also bypasses authorization, caching, protocol translation, or load-dependent routing. The owned `curl --resolve` contrasts in [Network Tools Reference](network-tools-reference.md) demonstrate how hostname identity differs from the chosen IP address.

A useful hypothesis predicts an observation that a competing hypothesis would not. “The proxy is broken” is too broad. “Only the proxy instance using origin address B times out, and B's application process is waiting for pool leases” names a testable path and a mechanism. Seek evidence at that boundary, then repeat the original operation after a controlled change.

## 3. Separate deadlines, idle timers, and cancellation

A caller's end-to-end deadline covers the time it is willing to spend on the operation. Connection establishment, pool acquisition, TLS negotiation, response-header arrival, and body reads can have separate timers. Some timers bound an entire stage; others bound an interval of inactivity. A long operation that keeps sending small amounts of data may survive an idle timer while exceeding the caller's overall budget.

For Nginx, `proxy_connect_timeout` concerns establishing the upstream connection. `proxy_read_timeout` is measured between successive reads from the upstream, rather than across the whole response. Its value is therefore not an application deadline. Proxy request/response buffering also changes when bytes reach the next participant. Use the directive's exact semantics before attributing a timeout or changing it. [Nginx proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html).

Write down a budget using a common clock in the component that owns it. A request with 800 ms remaining cannot safely start a new pool wait of 1,000 ms and then a query wait of another 1,000 ms merely because both local settings appear reasonable. Propagate remaining budget where the runtime supports it and account for cleanup and response transfer. The deadline helper and I/O contrasts in [Network Transport Layer](../01-fundamentals/network-transport-layer.md) show why repeated relative read timeouts differ from one absolute deadline.

A caller timing out does not establish that the server stopped. The server may still be computing, waiting, or committing an effect. Cancellation is another protocol action whose delivery and interpretation need evidence. A retry after an ambiguous timeout can repeat an effect unless the application has an appropriate idempotency or reconciliation contract. Increasing a timeout may reduce one visible error while increasing occupied resources and queue length. [AWS Builders' Library on timeouts and retries](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/), [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md).

## 4. Diagnose a gateway response at the component that emitted it

HTTP status codes describe response semantics. They are not a universal lookup table for the failing process. Identify which component emitted the response, whether it forwarded an origin response, which upstream attempt it selected, and whether it had already sent response headers downstream. [HTTP semantics, RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html).

| Response | Protocol meaning relevant here | Evidence that narrows the cause |
|---|---|---|
| 502 Bad Gateway | A gateway or proxy received an invalid response from an upstream server | Upstream connection/response details, reset or parse failure, selected endpoint, proxy implementation's mapping |
| 503 Service Unavailable | The server is temporarily unable to handle the request, such as overload or maintenance | Response emitter, admission or capacity state, maintenance policy, origin response, Retry-After when provided |
| 504 Gateway Timeout | A gateway or proxy did not receive a timely response from an upstream needed to complete the request | Which stage timed out, that attempt's timing, upstream activity, and deadline/idle-timer settings |

An origin application can return 503 itself. A gateway can generate 503 because of its own routing or availability policy. A 502 can follow an upstream refusal or reset under a particular implementation, but it does not prove that the application process crashed. An endpoint can listen on a different address, a policy can reject the connection, or the configured endpoint can be wrong. Match the implementation's error detail to the observed attempt.

For Nginx, log selected upstream addresses and upstream statuses alongside request identifiers and upstream connection/header/response timing variables. One client request can produce several upstream attempts; read the resulting values as an attempt sequence rather than assuming every field is a single duration from one backend. `proxy_next_upstream` and its retry controls are policy, and retrying an operation with effects requires additional care. Consult the [upstream module variables](https://nginx.org/en/docs/http/ngx_http_upstream_module.html) and [proxy retry documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html).

Generic connection counters do not replace upstream health and request evidence. Nginx's core request variables and a gateway's access-log fields have defined scopes; use those definitions rather than treating a status endpoint as a complete map of backend health. Envoy's response flags and response-code details can provide more discrimination than the numeric status alone, but those fields must also be interpreted in the running version. [Nginx core variables](https://nginx.org/en/docs/http/ngx_http_core_module.html), [Envoy access-log reference](https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/access_log/usage) and [response-code details](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/response_code_details).

A failure after a successful response header is a different case. Once 200 has been sent to a client, a proxy generally cannot replace that same response's status with 504. The client may instead receive a truncated body or a read deadline. The executed CLI contrasts in [Network Tools Reference](network-tools-reference.md) include HTTP 200 combined with a body-length error or timeout. A status-only success dashboard can miss this failure population.

## 5. Find which queue owns the wait

An application can wait before opening a socket, before obtaining a pooled connection, inside a server accept queue, while a query executes, or while a database lock blocks that query. These waits have different owners and observations. Low database CPU and spare connection slots do not establish that the application's pool has an available lease.

A pool belongs to its process or runtime instance. Its maximum is not automatically the database's maximum. A connection can exist on the server while being checked out and unavailable to another borrower. If application code holds that lease while performing unrelated work, the database session can be idle even as callers wait for “a database connection.” The queue is in the client process, so there is no queued SQL statement for the database to display. [node-postgres pool API](https://node-postgres.com/apis/pool) and [pooling guidance](https://node-postgres.com/features/pooling).

### A real pool-wait counterexample

The [private PostgreSQL exercise](../examples/advanced_diagnosis_postgres.py) starts a newly created cluster, runs the [Node driver contract](../examples/advanced_pool_contract.cjs), and removes the cluster afterward. It accepts an explicit installed `pg` module; it does not connect to an existing database. The recorded execution uses PostgreSQL 17.11, Node 25.4.0, and `pg` 8.23.1 over a private Unix-domain socket. This isolates pool and database semantics without pretending to test an external TCP path.

The pool has maximum size one. Its first caller borrows a connection and retains the lease after a query finishes. A second caller asks for a lease. The driver reports one waiting borrower and one total connection, while a separate observer sees that connection as `idle`, waiting on `ClientRead`. The pool's idle count is zero: “idle” in the database and “idle in the pool” describe different resources.

| Observation point | Recorded state | What it establishes |
|---|---|---|
| Driver pool | total 1, available idle 0, waiting borrower 1 | Its one lease is unavailable to another caller |
| PostgreSQL | one pool session, state `idle`, wait type `Client` | That session is waiting for its client to send another command |
| Second borrow attempt | driver timeout, no PostgreSQL SQLSTATE | This attempt expired while acquiring the client-side resource |
| After first caller releases | a new query returns 7 | Releasing the held lease restores work in this controlled case |

The example is small enough to expose the boundary, not a pool-sizing benchmark. In a real application, inspect checkout age, acquisition latency, queue length, and the code path that owns each checked-out connection. Release leases in a reliable cleanup path, keep transaction ownership explicit, and avoid retaining a connection across unrelated external calls. A query timeout and a pool-acquisition timeout have different scopes even if both reach the caller as an exception. The [client API](https://node-postgres.com/apis/client) defines the driver's individual settings.

### A server-visible lock wait

The same exercise then holds an uncommitted row update on one session. A second session attempts an update of that row. PostgreSQL reports the waiting session as `active` with wait type `Lock`, and `pg_blocking_pids()` identifies the held transaction's session. The blocker is `idle in transaction`: it is not executing a query, but its uncommitted transaction still matters.

The fixture cancels only the PID returned by its own waiting session. The blocked statement returns SQLSTATE `57014`; its explicit transaction then rejects another query with `25P02` until rollback. A separate configured `statement_timeout` also produces `57014`. Thus the SQLSTATE identifies a class of cancellation, while the message and operation context distinguish these controlled causes. This exercise does not authorize canceling sessions in an existing service. [PostgreSQL activity statistics](https://www.postgresql.org/docs/17/monitoring-stats.html), [lock view](https://www.postgresql.org/docs/17/view-pg-locks.html). PostgreSQL also documents the [statement timer](https://www.postgresql.org/docs/17/runtime-config-client.html), [cancellation signal](https://www.postgresql.org/docs/17/functions-admin.html#FUNCTIONS-ADMIN-SIGNAL), and [SQLSTATE classes](https://www.postgresql.org/docs/17/errcodes-appendix.html) used here.

### Queries that preserve the distinction

These two queries are executed from the [source SQL file](../examples/advanced-diagnosis-queries.sql) against the private cluster:

```sql
SELECT name, setting, unit
FROM pg_settings
WHERE name IN ('max_connections', 'superuser_reserved_connections', 'reserved_connections')
ORDER BY name;

SELECT pid, application_name, state, wait_event_type, wait_event,
       clock_timestamp() - query_start AS observed_query_age,
       pg_blocking_pids(pid) AS blocking_pids
FROM pg_stat_activity
WHERE datname = current_database() AND backend_type = 'client backend'
ORDER BY pid;
```

`pg_settings` stores the value in `setting`; it does not create a column named after every setting. Read configuration context and reservations before treating the declared maximum as available application capacity. Activity visibility depends on privileges. Also inspect `state` before interpreting query age: for an idle session, `query_start` refers to its last query rather than a query currently consuming CPU. A transaction's age and a lock wait answer different questions. [Settings view](https://www.postgresql.org/docs/17/view-pg-settings.html), [connection settings](https://www.postgresql.org/docs/17/runtime-config-connection.html).

```mermaid
flowchart TD
    W[Caller reports database wait] --> P{Lease acquired?}
    P -->|No| Q[Inspect process pool queue and checkout owners]
    P -->|Yes| S{Query reached server?}
    S -->|No evidence yet| C[Check client transport and dispatch context]
    S -->|Yes| A[Read state and wait event together]
    A --> L[Lock wait: inspect blocking graph]
    A --> R[Other wait or execution: inspect that resource]
```

## 6. Treat pool size and retries as capacity decisions

Increasing a pool may help one bottleneck and overload the next component. Larger concurrency can increase database contention and query duration, which holds connections longer and creates more queueing. HikariCP's guidance separates acquisition timeout, connection lifetime, and leak-detection diagnostics; its sizing discussion also explains why more connections can reduce throughput. Its property names and defaults belong to that library and version, not every application's framework configuration. [HikariCP documentation](https://raw.githubusercontent.com/brettwooldridge/HikariCP/dev/README.md), [pool-sizing discussion](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing).

Count independent pools across processes and deployment overlap. This planning example uses supplied limits; it does not recommend twelve connections for a real workload:

```python
replicas = 8
pools_per_replica = 2
per_pool_max = 12
other_sessions = 20
application_allocation = 240
normal = replicas * pools_per_replica * per_pool_max + other_sessions
rollout_peak = (replicas + replicas) * pools_per_replica * per_pool_max + other_sessions
assert normal == 212 and normal <= application_allocation
assert rollout_peak == 404 and rollout_peak > application_allocation
print(normal, rollout_peak)
```

The ordinary deployment fits the declared allocation, while full old/new overlap does not. Real rollout surge limits, background workers, failover, reserved access, and connection proxies change the calculation. Use the actual topology and then measure service time under the intended concurrency. The same reasoning connects to [Database Design Optimization](../../databases/database-design-optimization.md) and [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md).

For a stable admitted workload, average occupied connections can be related to throughput and average hold time. One hundred operations per second holding a connection for an average of 0.05 seconds correspond to five occupied connections on average. This does not set a safe maximum: bursts, variation, slow tails, transactions, and downstream capacity still matter. Mixing a peak arrival rate with a p99 latency does not turn the average relationship into a tail guarantee.

Retry policy also consumes capacity. Several independently retrying layers can multiply attempts and prolong an incident. Bound total work and remaining deadline, classify which outcomes are retryable, and preserve effect identity where required. Jitter reduces synchronized retry timing; it does not create database capacity or make a non-idempotent operation safe. Admission control and deliberate rejection can protect recovery better than accepting an unbounded queue. [Google SRE on overload](https://sre.google/sre-book/handling-overload/), [AWS retry guidance](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/).

## 7. Test MTU hypotheses without treating silence as proof

Path MTU concerns the largest packet that can traverse a path under the relevant protocol and encapsulation. A small request succeeding while a larger transfer stalls is compatible with an MTU problem, but also with body limits, buffering, application work, or a different selected path. First preserve those variables, then seek packet-size and ICMP evidence. IPv4 and IPv6 have different fragmentation behavior. [IPv4 PMTUD](https://www.rfc-editor.org/rfc/rfc1191.html), [IPv6 PMTUD](https://www.rfc-editor.org/rfc/rfc8201.html).

For ordinary IPv4 without options, a 1,472-byte ICMP echo payload plus 20 bytes of IP header and 8 bytes of ICMP header totals a 1,500-byte IP packet. For ordinary IPv6, the corresponding payload is 1,452 bytes before extension headers. These sizes concern IP packets, not an Ethernet frame's total size. Linux iputils patterns for an explicitly selected owned destination are:

```bash
: "${OWNED_V4:?Set your controlled IPv4 destination}"
: "${OWNED_V6:?Set your controlled IPv6 destination}"
ping -4 -n -M do -s 1472 -c 3 "$OWNED_V4"
ping -6 -n -M do -s 1452 -c 3 "$OWNED_V6"
```

These are source-reviewed diagnostic patterns, not probes performed against an external destination for this chapter. A failure or silence can reflect filtering, endpoint policy, congestion, or routing as well as packet size. A local “message too long” and a received ICMP Packet Too Big provide different evidence. `tracepath` can help examine discovered PMTU, subject to its probe path and response visibility. [iputils ping source manual](https://raw.githubusercontent.com/iputils/iputils/master/doc/ping.xml), [tracepath source manual](https://raw.githubusercontent.com/iputils/iputils/master/doc/tracepath.xml).

Encapsulation reduces the inner packet budget by the headers actually added. For a declared 1,500-byte underlay IP MTU, an outer IPv4 header, UDP, VXLAN, and an inner Ethernet header add 50 bytes around the inner IP packet, giving a 1,450-byte inner IP budget under those assumptions. Outer IPv6 adds another 20 bytes. VLAN tags or additional encapsulation change the result. [VXLAN’s encapsulation](https://www.rfc-editor.org/rfc/rfc7348.html) supplies those header boundaries. Fixed lists such as “every VPN uses 1,400” conceal the assumptions; WireGuard's own tooling also derives an MTU when none is specified. [wg-quick manual](https://git.zx2c4.com/wireguard-tools/about/src/man/wg-quick.8).

The earlier owned Linux exercise in [Network Ip Routing](../01-fundamentals/network-ip-routing.md) checks IPv4 DF/fragmentation and IPv6 Packet Too Big behavior across constrained namespace links. That is actual dataplane evidence with a declared topology, not a public-path measurement. Packetization-layer discovery can use transport feedback rather than depending only on ICMP; distinguish TCP's mechanism from datagram transport discovery. Kernel `tcp_mtu_probing` is a scoped control with documented modes, not a universal repair to apply before diagnosis. [TCP PLPMTUD](https://www.rfc-editor.org/rfc/rfc4821.html), [datagram PLPMTUD](https://www.rfc-editor.org/rfc/rfc8899.html), [Linux IP sysctls](https://docs.kernel.org/networking/ip-sysctl.html).

## 8. Preserve resolver and TLS identity while investigating

A DNS lookup is a request to a particular resolver through a particular client path. A public resolver returning a different answer can reflect split DNS, geography, policy, or a cache difference. It does not by itself establish that the application's configured resolver is faulty. Browsers, runtimes, local stubs, proxies, and encrypted resolver clients can also bypass the path used by a separate `dig` invocation.

Inspect the response code, answer and authority sections, and the resolver used. Empty `dig +short` output does not distinguish NXDOMAIN, an existing name with no requested type, or every failure. For a negative response carrying the relevant SOA, RFC 2308 derives the negative caching TTL from the minimum of the SOA record's TTL and its MINIMUM field. The last integer of a separately queried SOA is not a complete explanation of every cache lifetime. Serve-stale behavior can add another explicit policy boundary. [Negative caching](https://www.rfc-editor.org/rfc/rfc2308.html), [serve-stale specification](https://www.rfc-editor.org/rfc/rfc8767.html).

During a migration, lowering an authoritative TTL does not shorten an older answer already cached elsewhere. Test the actual client's resolution and connection reuse before blaming propagation. Isolating or restarting an owned test process can create a useful cold comparison; globally flushing host caches changes other workloads and does not control every browser or remote resolver cache. The real DNS contrasts and current resolver guidance in [Network Dns Tls](../02-protocols/network-dns-tls.md) provide a more precise starting point.

For TLS, preserve destination identity while changing address selection. A Host header alone does not provide the expected TLS SNI or certificate identity when the URL uses an IP address. Separate trust-chain failure, hostname mismatch, protocol negotiation, and connection failure using the client's verification result and exact configuration. A broad handshake alert is not a unique cipher diagnosis, and installing a new trusted root or weakening verification is not an evidence-gathering step. [Network Tools Reference](network-tools-reference.md) includes owned name/trust contrasts; [Network Tcpdump Wireshark](network-tcpdump-wireshark.md) explains why TLS 1.3 protects certificate handshake messages from a passive observer without secrets.

## 9. Investigate intermittent failures as a sampling problem

Group events by the variables that could select a different mechanism: destination address, application build, process, zone, caller network, connection age, cache state, request size, and deadline. Keep successful operations in the dataset so that the comparison has a denominator. A failure aligned with a scheduled job is a useful hypothesis; it still needs a resource or dependency mechanism that explains the affected operations.

A hundred successful probes do not establish a zero failure probability. Under a specific model of independent trials with a constant failure probability, observing zero failures in `n` trials gives this exact one-sided 95% upper bound:

```python
n = 100
alpha = 0.05
upper = 1 - alpha ** (1 / n)
assert 0.029 < upper < 0.030
print(f"Model-based upper bound: {upper:.2%}")
```

The result is about 2.95%, not a promise of reliability. Connection reuse, affinity, correlated outages, and a changing deployment violate the simple independent-trial model. A health probe on a warm connection may never sample the DNS or setup path that fails for new users. Extend the observation window or stratify the sampling when those are the relevant failure modes; do not simply increase the number on an unrepresentative probe loop.

Distributed traces can connect queueing and downstream work when context is propagated and spans cover those stages. Inspect sampling, missing instrumentation, and clock context before treating an absent span as proof that an operation did not run. Trace identifiers support correlation; they do not authenticate business identity. Avoid recording credentials or sensitive payloads as diagnostic attributes. [OpenTelemetry context propagation](https://opentelemetry.io/docs/concepts/context-propagation/), [Observability](../../devops/observability.md).

Aggregate TCP counters and intermediate-hop probe loss are additional observations with their own populations. A rise in retransmitted segments warrants a scoped investigation, but a global counter ratio does not identify a failing connection or a universal “bad above one percent” threshold. Routers can rate-limit responses to probes while forwarding application traffic normally. Correlate endpoint symptoms and packet sequence evidence before assigning a fault to a hop. The counterexamples and capture semantics in [Network Tcpdump Wireshark](network-tcpdump-wireshark.md) establish the necessary caution.

## 10. Mitigate, verify, and write the mechanism

During impact, choose a mitigation with a clear target and a way to assess it. Reducing admission can protect a saturated dependency. Removing one demonstrably bad backend can help when the remaining capacity and selection behavior are understood. Increasing a timeout, pool, or socket buffer can move the queue or delay the error rather than remove the cause. Treat those settings as changes to a model, then verify the original operation and its load population.

```mermaid
flowchart LR
    O[Scoped failed operation] --> H[Competing explanations]
    H --> T[Controlled observation]
    T --> M[Mechanism supported by evidence]
    M --> F[Targeted mitigation or fix]
    F --> V[Retest original operation and affected population]
    V --> K[Retain evidence and prevention checks]
```

A useful incident account explains what selected the failing path, which resource or state prevented progress, why existing controls did not prevent the impact, and why the change restores the required behavior. Preserve facts separately from inferred causes and unresolved questions. Several contributing conditions can matter; stopping after one convenient “root cause” can miss the mechanism that will recur. [Google SRE postmortem guidance](https://sre.google/sre-book/postmortem-culture/), [Devops Incident Management](../../devops/devops-incident-management.md).

For the exercise, the pool-wait explanation is concrete: a caller retains the only lease after its query finishes; the server is idle but the driver cannot lend that lease to another caller; the borrow deadline expires; releasing the lease restores work. The lock-wait explanation is different: an uncommitted transaction holds a conflicting row update, a second server session waits on that transaction, and the database exposes the blocker. Identical user-facing “database timeout” labels would conceal that difference.

The [execution record](../../../900-system/_audits/advanced-diagnosis-checks-2026-10-30.json) separates the 21 native driver/database checks from the two executed arithmetic examples and from source-reviewed proxy, DNS, PMTU, and operational guidance. The SQL fence matches the executed file. No external probe, production session cancellation, host cache flush, or host tuning is part of the exercise. To reproduce it from this directory with PostgreSQL and Node available, pass your explicit installed `pg` module:

```bash
: "${NODE_PG_MODULE:?Set the absolute installed node_modules/pg path}"
python3 ../examples/advanced_diagnosis_postgres.py --node-pg "$NODE_PG_MODULE"
```

For a longer reading path, Chris Jones's [*Effective Troubleshooting*](https://sre.google/sre-book/effective-troubleshooting/) develops the experimental method in Google's *Site Reliability Engineering*. John Lunney and Sue Lueder's [*Postmortem Culture: Learning from Failure*](https://sre.google/sre-book/postmortem-culture/) connects incident evidence to organizational learning. Read those accounts alongside the versioned protocol, proxy, driver, and database documentation cited here when an implementation detail becomes decisive.

Before proceeding, explain why a database session can be idle while its pool has no idle lease, why a successful direct-origin request may fail to isolate a gateway, and why an ICMP timeout does not identify an MTU fault. Then choose the next discriminating observation for each case. Continue into [Network Observability](network-observability.md) and [Network Performance Optimization](network-performance-optimization.md) to connect incident evidence with long-term measurements; those chapters retain their own individual review status.
