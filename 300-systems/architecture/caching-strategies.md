---
title: "Caching: Freshness, Invalidation, and Failure Recovery"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
type: concept
status: published
lang: en
tags:
  - topic/architecture
  - architecture/caching
  - architecture/performance
  - tools/redis
  - type/concept
  - level/intermediate
related:
  - "microservices-vs-monolith.md"
  - "api-design.md"
  - "../devops/observability.md"
  - "../networking/02-protocols/network-http-evolution.md"
prerequisites:
  - "api-design.md"
  - "../databases/databases-fundamentals-complete.md"
  - "../networking/02-protocols/network-http-evolution.md"
difficulty: 6
---

# Caching: Freshness, Invalidation, and Failure Recovery

A cache keeps a reusable result where a future request can obtain it more cheaply. That result might be a database page, a parsed template, a product response, or a model-generated answer. The benefit comes from avoiding work. The difficulty comes from deciding when the result is still the right one to reuse.

Imagine a product catalog. Serving yesterday's photograph may be acceptable; using yesterday's stock count to approve a purchase may oversell. The same cached object can therefore be suitable for a display and unsuitable for a decision. Before choosing Redis, a TTL, or a CDN rule, define the operation, its authority, its cache key, and its acceptable freshness. The storage mechanism follows that contract.

Read [Databases Fundamentals Complete](../databases/databases-fundamentals-complete.md) for authoritative state and transactions, [Api Design](api-design.md) for operation boundaries, and [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) for HTTP semantics. This chapter develops reuse, placement, update strategies, HTTP caching, invalidation, overload control, and verification. [Architecture Resilience Patterns](architecture-resilience-patterns.md) connects cache behavior to deadlines and failure budgets.

> **Review and executable evidence:**
> Reviewed October 29, 2026. The linked exercises include a bounded asynchronous Python cache, an owned Redis 8.10.3 server, and real browser HTTP-cache checks against a local fixture. They distinguish actual runtime observations from general protocol rules. They do not establish a shared CDN's behavior, a distributed lock's correctness, or a production performance target.

## What makes reuse worthwhile

![Caching patterns (cache-aside, write-through, write-behind) and Singleflight plus jitter stampede defense](../figures/caching-and-stampede-defense.png)

**Temporal locality** means recently used data is likely to be used again. **Spatial locality** concerns nearby data used together. A buffer pool exploits access patterns to pages; an application cache often exploits repeated requests for the same logical object. Neither principle requires that exactly 20% of keys receive 80% of traffic. Measure the workload's popularity and reuse distance instead of assuming a universal distribution.

A **hit** means a lookup found a usable retained entry; a **miss** means the request needs another path. A present but expired, unauthorized, or incompatible object is not a useful hit. **Invalidation** withdraws an entry because its meaning or validity changed. **Eviction** removes an entry to manage resources. **Expiration** ends a time-based eligibility period. They can all cause misses, but they describe different causes and operating decisions.

A cache can be slower than the work it replaces if the original is already cheap or if the cache adds network, serialization, and coordination overhead. A database query may hit a buffer pool rather than read disk; a remote in-memory server still requires a network exchange. Avoid universal latency tables that compare an ideal CPU access with an overloaded remote query and attribute the whole difference to “RAM versus disk.”

Suppose an illustrative cache lookup takes 2 ms, and an origin lookup adds 150 ms on a miss. With a 95% useful hit rate, a serial cache-aside path has mean latency `2 + 0.05 × 150 = 9.5 ms`, ignoring other work and queueing. Five percent of requests still take about 152 ms. The improved mean does not imply a 9.5 ms p99. At 1,000 requests per second, this idealized one-lookup model sends 50 origin reads per second, a twentyfold reduction from 1,000, only if refreshes, retries, and other traffic add no extra origin reads.

```python
from decimal import Decimal

requests_per_second = Decimal("1000")
hit_fraction = Decimal("0.95")
cache_ms, origin_extra_ms = Decimal("2"), Decimal("150")
assert requests_per_second * (1 - hit_fraction) == Decimal("50")
assert cache_ms + (1 - hit_fraction) * origin_extra_ms == Decimal("9.50")
```

This arithmetic is a scenario, not a promised benchmark. A low-hit cache can still be valuable if its hits avoid unusually expensive work. A high-hit cache can still fail its purpose if the few misses overload an origin or its hits return forbidden data. Evaluate saved work, freshness, and tail behavior together.

## Place each cache at a named boundary

| Placement | Typical retained object | Boundary to understand |
|---|---|---|
| Browser/private HTTP cache | Responses and static assets | HTTP freshness, variants, browser profile and account changes |
| Shared proxy or CDN | Public or explicitly shareable representations | Shared-cache rules, key configuration, invalidation and origin identity |
| Process-local cache | Parsed objects and computed results | Per-process memory, duplicate copies, lifecycle and invalidation delivery |
| Remote application cache | Shared objects or query results | Network failures, serialization, tenant keys, eviction and update ordering |
| Database buffer pool / OS page cache | Pages and blocks | Engine/OS consistency and resource policy, not arbitrary response reuse |

CPU cache coherence and language memory visibility are another layer again. They do not implement application-level invalidation or a business freshness policy. [Jvm Memory Model](../../200-platforms/jvm/memory/jvm-memory-model.md) and [Concurrency Fundamentals](../../100-foundations/programming/06-paradigms/concurrency-fundamentals.md) connect shared-memory visibility to the synchronization a process-local cache may need.

These layers need not form a simple ladder in every application. A service worker can maintain an application-controlled cache distinct from the browser's HTTP cache. A database buffer pool is not the same thing as a generic query-result cache. An application that combines local and remote entries must describe how freshness and permission state survive each transfer.

An L1 local cache can reduce traffic to a hot remote key, but it creates an independent retained copy in every process. If L1 grants a fresh TTL whenever it reads a nearly expired L2 value, the old representation can live much longer than intended. Preserve the relevant source revision, observation time, or absolute freshness deadline rather than restart the freshness budget blindly at each layer. A TTL is a duration since a particular event; always name that event.

Concrete company examples need equally concrete sources. [Netflix's EVCache repository](https://raw.githubusercontent.com/Netflix/EVCache/master/README.md) describes a memcached/spymemcached-based system. Calling it Redis, or attributing an entire company's uptime to one caching layer without an incident report, teaches the wrong architecture. Use documented mechanisms and reproducible scenarios instead of unverifiable success stories.

## Capacity, admission, and replacement

A cache needs a resource bound independently of its freshness policy. Expiring data after an hour does not stop a million distinct requests from creating a million entries in a minute. Bound entries, bytes, or a measured weight; account for object overhead, serialization buffers, concurrent loads, and retained stale values. A key-count bound alone may poorly approximate memory when value sizes vary.

An ideal **LRU** cache evicts the least recently used retained item. A hash map plus linked recency order can implement the basic operations efficiently. **FIFO** evicts in insertion order without promoting a hit. **LFU** uses frequency information, often with aging or approximation so old popularity does not dominate indefinitely. Admission policies can refuse a new low-value item rather than evict a useful resident on every miss. Do not call LRU universally optimal or treat all implementations called LFU as the same algorithm.

The offline optimum knows future accesses and evicts an item whose next use is furthest away. It is useful as an analytical baseline, not an implementable prediction oracle. With the access trace `1,2,3,4,1,2,5,1,2,3,4,5`, FIFO has nine misses at capacity three and ten at capacity four: extra capacity makes this trace worse. The local policy exercise reproduces this Bélády-anomaly example. LRU keeps one recency order and retains a capacity-sized prefix; its inclusion property under this idealized model explains why increasing capacity does not create that FIFO behavior.

Real libraries can deliberately depart from pure LRU. [Caffeine's eviction guide](https://github.com/ben-manes/caffeine/wiki/Eviction) distinguishes size/weight and time policies; its [population guide](https://github.com/ben-manes/caffeine/wiki/Population) covers manual and loading interfaces. [Redis eviction documentation](https://redis.io/docs/latest/develop/reference/eviction/) describes sampled approximations and policy choices. Choose from measurements of hit value, workload churn, and operating cost rather than assume a textbook policy name precisely describes an implementation.

## Choose a read and write strategy without inventing atomicity

### Cache-aside and read-through

In **cache-aside**, application code checks the cache and loads from the authority on a miss. It then publishes the result for future requests. The application explicitly owns both the fallback and invalidation paths. In **read-through**, a loading abstraction owns the miss-to-origin step for its caller. This changes where the logic lives, not what freshness or distributed atomicity the result enjoys. [AWS caching patterns](https://docs.aws.amazon.com/whitepapers/latest/database-caching-strategies-using-redis/caching-patterns.html) and [Azure's cache-aside guidance](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside) describe these patterns and their tradeoffs.

A useful wrapper must distinguish absent entries from cached `null`, `false`, zero, or an empty collection. It must decide whether not-found is cacheable, how failures propagate, how loaders are bounded, and whether a caller can accept stale data. Deserializing arbitrary bytes should also be treated as a data-validation boundary. A generic `if (value)` check is not a reliable presence test across languages and cache APIs.

### Write-through and write-behind

In **write-through**, a layer updates its backing store as part of the write path. It can centralize update logic and improve the ordinary subsequent-read experience. It does not create an atomic transaction across an arbitrary cache and database. One write can succeed while the other fails; concurrent writers or delayed reads can still race. The acknowledgement and recovery protocol, not the name of the pattern, determine what the application may promise.

In **write-behind**, acknowledgement precedes later propagation to a backing store. If the only accepted copy is volatile memory, a failure can lose accepted work. A durable journal, replay protocol, ordering rules, and explicit recovery can provide a different contract. It is therefore inaccurate to define all write-behind as necessarily unrecoverable, or to declare any financial use safe merely because it is called write-through. Ask which durable authority accepted which operation, and what a retry or crash can duplicate or lose.

For an order, the authoritative conditional reservation should enforce stock and idempotency. A cached stock number can help display availability without authorizing the purchase. [Databases Transactions Acid](../databases/databases-transactions-acid.md) develops the invariant, while [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) addresses ambiguous outcomes and external effects. Avoid assigning consistency properties solely from a business label such as “banking” or “likes.”

## Invalidation is an ordering protocol

Deleting a cache entry after a database commit is useful, but it does not make every subsequent cache read current. Consider a loader that read revision 1 just before another transaction committed revision 2. The writer deletes the cache; the old loader then fills it with revision 1. The invalidation happened successfully, yet the next read can still return old data with a newly started TTL.

```mermaid
sequenceDiagram
    participant R as Slow reader
    participant D as Source database
    participant C as Cache
    participant W as Writer
    R->>D: Read revision 1
    D-->>R: Old value
    W->>D: Commit revision 2
    W->>C: Delete cached value
    R->>C: Fill cache with revision 1
    Note over R,C: Successful deletion did not prevent a later stale fill
```

A transactional outbox or durable change stream can make an invalidation intent recoverable after the source commit. It does not independently solve stale fills, repeated or reordered events, missed dependencies, or disconnected local readers. Redis [keyspace notifications](https://redis.io/docs/latest/develop/pubsub/keyspace-notifications/) use Pub/Sub and explicitly lose events while a subscriber is disconnected. They are not a durable change log. [Event Driven Architecture](event-driven-architecture.md) supplies the missing delivery and replay vocabulary.

Version-aware approaches can refuse a fill from an older observed generation or route reads through a source/version identity. The comparison and publication must be atomic within the store that enforces them. A generation marker that is evicted or resets after restart can invalidate the reasoning. Treat a missing marker as unknown rather than silently assume generation zero, and obtain a new trustworthy generation from an appropriate authority. Ordinary evictable cache memory is not a durable monotonic epoch service.

The [Redis fixture](examples/redis_cache_contract.py) checks publication against a generation marker in one Lua operation and refuses both a stale generation and a missing marker. This is a Redis-side gate, not a transaction with an external database. If source revision advances before its marker is updated, an application still has a visibility window. Stronger freshness requires a suitable authoritative read/version protocol; caches cannot invent knowledge they have not received.

Versioned keys also need a coherent way to choose the current version. Keeping `product:v1` and `product:v2` is helpful only if the reader knows which is valid for its operation. Reading a mutable version pointer and then a value can still encounter a concurrent update unless the protocol accounts for that possibility. Old-version garbage collection and cache-key cardinality also remain operating concerns.

### Dependency invalidation needs real identities

Updating a person's name may affect their profile, team-member lists, search results, and rendered pages. A pattern such as `team:*:members` is not automatically invalidated by substituting the person's ID for `*`; that position may represent a team ID. Maintain explicit dependency identities, tag/generation associations, or a bounded rebuild strategy. Regex-like key strings are documentation unless a real index or scan implements the intended relationship.

Bulk scanning and deleting keys is not a universal atomic invalidation mechanism. Scan semantics, concurrent mutation, cluster placement, and command cost matter. In [Redis Cluster](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/), related multi-key operations also need a supported slot arrangement; a hash tag can colocate related keys but may concentrate hot traffic. The local Redis checks do not run a cluster or certify a broad invalidation sweep.

## TTL, stale service, and bounded refresh work

A TTL bounds an entry's lifetime since insertion or refresh under a particular API. It is not automatically a bound on the age of its source data. A replica can already be old when the cache loads it. A delayed loader can start a new TTL for an old snapshot. Multiple layers can restart that lifetime. Preserve the source observation and freshness contract when a true staleness bound matters.

Even the value zero has API-specific meaning. [Memcached's protocol](https://docs.memcached.org/protocols/basic/) uses expiration zero for no scheduled expiry, and values beyond thirty days as absolute Unix times. Redis [`EXPIRE key 0`](https://redis.io/docs/latest/commands/expire/) deletes the key; an expiry-free `SET` and an application library's zero-duration entry follow different interfaces. “Always set TTL” and “TTL zero means eternal” are both too broad. Immutable, bounded retained data can be valid without a time-based refresh policy.

A **fresh** entry can be served immediately. A **stale but permitted** entry can be served within a declared extra window while refresh proceeds. At a **hard deadline**, the old entry is no longer acceptable. A failed refresh must not silently extend that deadline forever. RFC [5861](https://www.rfc-editor.org/rfc/rfc5861.html) defines HTTP stale extensions; an application cache needs its own equally explicit implementation and failure behavior.

```mermaid
flowchart LR
    A[Entry loaded with known observation] --> B[Fresh interval]
    B --> C[Optional bounded stale interval]
    C --> D[Hard expiry: refresh or fail]
    C --> E[One bounded refresh attempt]
    E -->|Success| F[Publish a new entry]
    E -->|Failure| C
    F --> B
```

A **stampede** occurs when many requests independently load the same missing or expired value. A local single-flight abstraction shares one in-progress load among waiters. It should also prevent one cancelled waiter from cancelling the work for everyone else, observe background exceptions, bound distinct-key origin loads, and clean up at shutdown. Per-key coalescing alone does not stop a million different missing keys from overwhelming an origin.

The [asynchronous model](examples/cache_lifecycle_lab.py) makes those rules executable. It has a fresh and hard-stale deadline, a bounded number of active loaders, an owned loader timeout, per-key/generation single-flight work, cancellation shielding for waiters, and refusal of a fill whose local generation was invalidated. Stale reads return promptly while one refresh proceeds; failed refreshes leave the original hard deadline unchanged. When an invalidated in-flight result reaches a waiting caller, the caller receives a `Superseded` outcome rather than stale success.

This model runs in one event loop with a monotonic clock and cooperative asynchronous loaders. It is not thread-safe, distributed, or a complete production cache: retained-entry memory and generation metadata are not capacity-bounded. Callers sharing a key must share its representation and loading policy; the first active loader supplies a coalesced result. A production implementation needs explicit admission/eviction and generation-lifecycle rules, not just an origin-concurrency cap. Blocking work or a loader that suppresses cancellation also needs separate containment; an asyncio deadline is not a process kill.

```python
import asyncio
from sys import path
path.insert(0, "300-systems/architecture/examples")
from cache_lifecycle_lab import Cache

async def example():
    cache = Cache(lambda: 0.0)
    calls = 0
    async def load():
        nonlocal calls
        calls += 1
        return None  # A deliberate negative result, not a missing cache entry.
    try:
        assert await cache.get("tenant-a:missing", load, ttl=5) is None
        assert await cache.get("tenant-a:missing", load, ttl=5) is None
        assert calls == 1
    finally:
        await cache.close()

asyncio.run(example())
```

The [24 tests](examples/test_cache_lifecycle_lab.py) exercise falsey values, exact expiration boundaries, coalesced waiters, cancellation, old fills, fresh generations, stale refreshes, failure deadlines, load rejection, timeout and shutdown behavior. They also reproduce FIFO/LRU traces, check scoped keys, and validate bounded jitter. The fixtures use synchronization events and an injected freshness clock; they are causal tests, not a timing-based performance benchmark.

## Leases help coordinate refreshes but do not fence old workers

A Redis `SET lease token NX PX duration` can admit one holder under that server's current state. Compare-and-delete release prevents an old holder from deleting a later holder's lease. It does not stop the old holder from resuming after its lease expires and writing elsewhere. Safe release and safe protected effects are different contracts.

The [Redis lock guidance](https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/) describes acquisition assumptions and release patterns. For cache refresh work, a late duplicate may be acceptable if publication is version-checked. For a consequential resource, the resource must enforce an appropriate fencing/version rule or another protocol. [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) develops that distinction. Do not describe the presence of a lock key as proof that only one process can ever finish work.

Lease acquisition and retry also need a deadline and an overload policy. Recursively sleeping and retrying without a bound can retain arbitrarily many requests while an origin or cache is unavailable. A stale response, explicit busy result, bounded wait, or controlled failure can be safer than an unbounded queue. A timed-out response also does not prove that the original loader stopped; handle its eventual publication deliberately.

## Jitter, negative caching, Bloom filters, and hot keys

TTL jitter spreads refresh times across different keys when many were populated together. It does not stop a thousand requests for one already-expired key from loading simultaneously; that needs coalescing or another coordination mechanism. Positive jitter can also exceed a chosen freshness budget. If a TTL is a hard maximum, sample within a range below that maximum rather than casually add twenty percent above it.

**Negative caching** retains a deliberate not-found result briefly so repeated misses need not repeat origin work. Keep it distinct from a transient error, permission denial, or malformed request. A new entity may remain invisible until its negative entry is invalidated or expires. Scope the key to the relevant tenant and authorization context, validate input early, bound cardinality, and rate-limit abuse. Repeated requests for different nonexistent IDs can otherwise consume both memory and origin capacity.

A Bloom filter can answer definitely absent relative to the set it represents, with possible false positives for membership. It does not know about a newly created object omitted from an out-of-date filter. To use a negative as an authoritative shortcut, the synchronization contract must preserve that property relative to the source. [Database Internals Complete](../databases/database-internals-complete.md) connects Bloom membership and allocation to storage behavior; an approximate filter's mathematical guarantees do not repair stale source synchronization.

A hot key can concentrate network, CPU, or shard traffic even with an excellent hit ratio. An L1 can reduce remote reads but multiplies copies and invalidation paths. Replicating a logical value under several keys may spread reads only if placement actually differs; it adds update and consistency work, and a common cluster hash tag can intentionally keep them on one slot. Measure the bottleneck before making more copies. Moving an operation to a local cache also changes its process and permission scope.

## Redis, Memcached, and library choices

[Redis](https://redis.io/docs/latest/develop/reference/eviction/) provides structures and operations useful beyond caching. Strings can hold serialized values; hashes can mutate selected fields; sets provide membership; sorted sets provide scored ordering; lists provide ordered insertion/removal. Data type selection should follow the operation. A hash may avoid rewriting an entire JSON object for one field, but it is not universally smaller or more correct. A set of permission names is not a complete authorization system merely because membership is fast.

A Redis `GET` miss is a null response rather than every falsey serialized value. [`SET`](https://redis.io/docs/latest/commands/set/) options control replacement and expiry, and a plain overwrite normally removes an existing TTL unless its preservation is requested. Do not split a correctness-critical value/expiry requirement into independent commands without considering a failure between them. [`Pipelining`](https://redis.io/docs/latest/develop/using-commands/pipelining/) reduces round-trip overhead; it does not turn commands into a rollback transaction. [`WATCH`/transactions](https://redis.io/docs/latest/develop/using-commands/transactions/) have specific optimistic and execution-error semantics.

The owned Redis fixture passes thirteen actual checks: missing versus serialized zero/null, expiry removal and preservation, zero-expiry deletion, actual expiry, watched-change refusal, stale/missing-generation publication refusal, pipeline error continuation, an expired-owner write, safe lease release, independent hash-field mutation, and hit/miss counter deltas. Its RESP2 adapter distinguishes an aborted null `EXEC` response from an empty successful array. TCP, persistence, replication, and cluster mode are disabled; temporary data is removed after the process exits.

[Memcached](https://docs.memcached.org/) is a different cache-oriented system with its own protocol, expiration, CAS, resource, and client behavior. It is not defined adequately by saying it is “slightly faster Redis,” and one benchmark cannot decide that relationship for every workload. Redis also offers deployments intended for authoritative durable workloads; calling all such deployments disposable caches would be equally misleading. The role and acknowledgement contract determine whether data can safely disappear.

Licensing and compatibility are versioned product facts. The current [Redis licensing page](https://redis.io/legal/licenses/) lists Redis 8 and subsequent releases under a choice of RSALv2, SSPLv1, or AGPLv3, while proprietary offerings have their own terms. “Redis 8 is AGPL-only” is inaccurate. [Valkey](https://raw.githubusercontent.com/valkey-io/valkey/unstable/README.md), [KeyDB](https://raw.githubusercontent.com/Snapchat/KeyDB/main/README.md), and [Dragonfly](https://raw.githubusercontent.com/dragonflydb/dragonfly/main/README.md) are separate projects whose current compatibility and licensing must be assessed for the intended deployment. Do not assume every Redis-compatible command, module, cluster client, or managed-service feature transfers unchanged.

## HTTP caching: representation reuse is a protocol

[HTTP caching, RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html), defines storage, freshness, validation, and shared-cache restrictions. The cache key includes the relevant request target/method and variant selection, not an application's vague concept of “the product page.” Response headers direct compliant HTTP caches; they are not a universal erasure mechanism for application storage, logs, downloaded files, or a service worker's independent cache logic.

| Response directive | Meaning relevant to a design |
|---|---|
| `max-age=60` | A freshness lifetime, evaluated with the response's age rather than a promise that the source never changed |
| `s-maxage=60` | A shared-cache freshness control distinct from the private-cache lifetime |
| `private` | Restricts storage by shared caches; does not define a distinct account namespace inside one browser profile |
| `no-cache` | Allows storage but requires successful validation before reuse, under its specified semantics |
| `no-store` | Directs compliant caches not to store the message; not a guarantee that all prior or non-cache copies are erased |
| `must-revalidate` | Constrains reuse once stale; not a requirement to contact the origin on every fresh hit |

[`immutable`, RFC 8246](https://www.rfc-editor.org/rfc/rfc8246.html), signals that a representation will not change during its freshness lifetime. It does not assign that lifetime or mean the resource can never change throughout history. A content-addressed asset URL with a long fresh lifetime is a good fit when the deployment publishes a new URL for new bytes. The HTML or manifest that points to the new URL needs its own update policy; a browser cannot discover a new asset name from an indefinitely old HTML page.

`Vary` names request headers used to select a representation. If language or another header changes the response, the cache must distinguish the corresponding variants. Omitting a relevant dimension can serve the wrong bytes; adding broad dimensions such as every cookie can reduce reuse and increase cardinality. Provider-specific CDN key settings can add their own rules. A cookie's presence or an `Authorization` request header must be evaluated with the RFC's shared-storage rules and explicit response directives, not a universal assumption that every authenticated response is uncacheable or shareable.

### Validators avoid transferring unchanged bodies

An ETag is an opaque validator for a representation; it need not be a cryptographic hash. For a conditional GET with `If-None-Match`, [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) defines comparison and response behavior. A successful not-modified condition can produce `304` without the representation body. The cache uses retained bytes and updates the appropriate metadata. Weak validation suitable for a GET is not interchangeable with the strong comparison required by an `If-Match` update precondition.

Validation saves transfer work but can still require an origin lookup or computation. A server should authenticate and authorize the operation before revealing a response or deciding a conditional result for protected content. A validator also belongs to the selected variant: a token that describes one user's private representation must not be blindly applied to another user's representation.

For a public catalog, a policy might deliberately permit shared caching for a short interval. For a sensitive account screen, `no-store` may be the appropriate policy, or a carefully implemented private revalidation scheme may be required. Do not infer safety solely from how often the content changes. A static private document can be highly sensitive; a rapidly changing public counter can tolerate stale display.

### Private does not mean separated by logged-in account

A browser profile can switch from Alice to Bob while retaining a fresh private response at the same URL. If its reuse key does not distinguish the identity, `private, max-age=300` can let the browser reuse Alice's bytes without contacting the server. The server cannot authorize a request it never receives. Prevent this through an appropriate no-storage or validated variant policy and a coherent account-switch/logout design; `private` alone supplies neither.

```mermaid
sequenceDiagram
    participant A as Browser profile
    participant C as Private HTTP cache
    participant S as Server fixture
    A->>S: GET profile with Alice cookie
    S-->>C: Alice bytes, private and fresh
    C-->>A: Alice profile
    A->>A: Switch cookie to Bob
    A->>C: GET same profile URL
    C-->>A: Fresh Alice bytes reused
    Note over A,S: No new origin request means no new server authorization
```

The [HTTP fixture](examples/cache_http_fixture.mjs) and [browser checks](examples/cache_http_check.js) reproduce this with unsigned test identity labels in a real isolated browser. They also verify that fresh public content avoids an origin hit, `no-cache` sends an ETag conditional, the browser combines a `304` with retained content, `no-store` fetches again, and `Vary` distinguishes header-selected bodies. A private revalidated cookie-varying fixture returns the changed test identity. These are protocol demonstrations rather than production authentication, CDN, or logout-certification tests.

HTTP stale extensions also need explicit bounds. `max-age=60, stale-while-revalidate=30` permits the documented stale behavior after freshness within that additional interval; it is not permission to serve arbitrarily old content after repeated refresh failures. `stale-if-error` has a different error-related purpose. Shared and private implementations can differ in support, so test the deployed path. Use the [browser caching guide](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching) alongside the RFC rather than infer every CDN capability from a browser observation.

## Key design, failure policy, and observability

A cache key must distinguish every input that can change the authorized representation: relevant tenant, principal or permission scope, resource/query, locale, projection/schema, and generation. A delimiter-concatenated string can collide when values contain the delimiter. The local exercise uses a structured encoding to demonstrate namespace distinctions, but a verified identity and permission epoch must come from a trusted authority. Adding an untrusted user-supplied tenant string does not enforce access control.

If the cache becomes unavailable, blindly sending all requests to the origin can turn a cache outage into a database outage. Classify whether each path may serve bounded stale data, perform a bounded origin read, degrade to a simpler answer, or fail closed. A cache that contains the only permission decision cannot be bypassed as casually as a cached product description. Separate optional acceleration from required state and apply [Architecture Rate Limiting](architecture-rate-limiting.md) and [Architecture Resilience Patterns](architecture-resilience-patterns.md) to the recovery path.

Track useful hit/miss rates by operation and layer, not just one global key counter. Report observation intervals, counter resets, request cardinality, bytes, eviction/expiry causes, active loaders, rejected loads, origin work, refresh failures, entry age, and end-to-end tail latency. Redis [`INFO`](https://redis.io/docs/latest/commands/info/) exposes useful server counters, but server lookups are not necessarily one-to-one with application requests. The Redis fixture verifies owned counter deltas, avoiding an average of unrelated cumulative ratios.

Capacity alerts should consider headroom for buffers, replicas, snapshots and maintenance under the selected deployment. A growing cache can evict an important generation marker or overwhelm memory before any application TTL expires. A high-hit cache can still serve stale results after lost invalidations. Observe the freshness and recovery contract directly, including a cold start, a hot-key expiry, an unavailable cache, and an interrupted invalidation consumer. There is no universal target of 95% hit rate, 70% memory, or a five-millisecond p99 that fits every workload.

## Reproduce the exercises and read the roots

Run `python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_cache_lifecycle_lab.py'` from the vault root for the model and policy tests. Run `python3 300-systems/architecture/examples/redis_cache_contract.py --redis-server /path/to/owned/redis-server` for the private Unix-socket checks. The Redis runner starts and stops its own process and removes its data; it does not connect to an existing server.

For the HTTP experiment, [the browser runner](examples/check_cache_http.py) starts its own loopback server and uniquely named Playwright CLI session, runs the checks, and closes both. Supply the local CLI wrapper path through `--playwright-cli`; the fixture uses Node's built-in HTTP module. Its nine checks exercise a real browser cache without external services or real identities. Repeated runs use new ports and sessions rather than reuse another task's cookies or cached state.

Peter Denning's [*The Working Set Model for Program Behavior* (1968)](https://doi.org/10.1145/363095.363141) is a root for thinking about locality and active working sets. Sleator and Tarjan's [*Amortized Efficiency of List Update and Paging Rules* (1985)](https://doi.org/10.1145/2786.2793) develops formal paging/list-update analysis under explicit models. The local policy traces illustrate the models directly; distinguish their assumptions from a production cache's admission and eviction behavior.

For system design, Kleppmann's *Designing Data-Intensive Applications* (2017) connects replicated derived state to consistency and failure, while Petrov's *Database Internals* (2019) provides storage and caching context. Read protocol and implementation documentation for current behavior. Continue with [Nosql Databases Complete](../databases/nosql-databases-complete.md) for actual Redis delivery and lease examples, [Aiml Databases Complete](../databases/aiml-databases-complete.md) for derived-index generations and evidence caches, and [Authentication Authorization](../security/authentication-authorization.md) for permission lifecycle. [Observability](../devops/observability.md) connects the measurements to operations.

<details>
<summary>A writer commits, deletes a cache entry, and returns success. Is the next cache value necessarily current?</summary>

No. A loader that read before the commit can fill old data after the delete. State the source-version/publication protocol and its failure windows; a successful deletion alone is insufficient.

</details>

<details>
<summary>Does TTL guarantee that the displayed source data is at most that old?</summary>

It constrains the entry's lifetime from a particular cache event. Delayed reads, stale replicas and repeated layer promotion can make the source older. A source-age guarantee requires a corresponding observation/version contract.

</details>

<details>
<summary>Why are safe lease release and fencing different?</summary>

Compare-and-delete prevents deleting another holder's lease. It does not stop an expired holder from writing to a resource that never checks its authority or version.

</details>

<details>
<summary>Can an outage fallback always bypass the cache?</summary>

Only if the operation's authority and origin-capacity policy permit it. A cache used as optional acceleration differs from required security or authoritative state. Test the degraded path under bounded load before relying on it.

</details>
