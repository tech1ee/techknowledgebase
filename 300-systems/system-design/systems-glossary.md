---
title: "Systems Engineering & Distributed Systems Glossary (A–Z)"
created: 2026-12-26
modified: 2026-12-26
type: reference
status: published
lang: en
tags:
  - topic/system-design
  - topic/architecture
  - topic/distributed-systems
  - type/reference
  - level/beginner
prerequisites: []
related:
  - "system-design-moc.md"
  - "how-modern-internet-systems-work.md"
  - "../../400-ai-ml/ai-glossary.md"
primary_sources:
  - title: "Martin Kleppmann — Designing Data-Intensive Applications"
    url: "https://dataintensive.net/"
    accessed: "2026-12-26"
  - title: "Google SRE Book — Terminology & Concepts"
    url: "https://sre.google/sre-book/table-of-contents/"
    accessed: "2026-12-26"
  - title: "IETF RFC 9110 — HTTP Semantics"
    url: "https://www.rfc-editor.org/rfc/rfc9110"
    accessed: "2026-12-26"
---

# Systems Engineering & Distributed Systems Glossary (A–Z)

Plain-English definitions for the 95 foundational terms used across system design, distributed databases, cloud networking, reliability engineering, and security. Every entry explains *what it is in one glance*, *why engineers care*, and links straight to the chapter where it is unpacked in depth.

Jump to: [A](#a) · [B](#b) · [C](#c) · [D](#d) · [E](#e) · [F](#f) · [G](#g) · [H](#h) · [I](#i) · [J–L](#jl) · [M](#m) · [N–O](#no) · [P–Q](#pq) · [R](#r) · [S](#s) · [T](#t) · [U–Z](#uz)

---

## A

### ACID
Four properties of reliable relational database transactions: **Atomicity** (all writes succeed or none do), **Consistency** (invariants hold), **Isolation** (concurrent transactions do not corrupt each other), and **Durability** (committed data survives crashes). See [Transactions & ACID](../databases/databases-transactions-acid.md).

### Active-Active
A multi-region deployment where two or more geographic regions serve live read and write traffic simultaneously. Cuts user latency and survives regional outages, but forces you to handle cross-region replication lag and write conflicts. See [Multi-Region DR](../cloud/cloud-disaster-recovery.md) and [Blueprints Part 2](system-design-blueprints-part2.md#blueprint-10-multi-region-active-active-and-disaster-recovery).

### Adaptive Bitrate Streaming (ABR)
Splitting video into short segments (2–6 seconds) encoded at multiple resolutions and bitrates (e.g., 360p to 4K) so the player switches smoothly between qualities as network bandwidth fluctuates without rebuffering. See [Blueprints Part 2](system-design-blueprints-part2.md#blueprint-9-adaptive-video-streaming-and-upload-pipeline).

### Admission Control
Rejecting or shedding excess requests at the front door (with HTTP `429` or `503`) before queues fill up and ruin latency for everyone. See [Resilience Patterns](../architecture/architecture-resilience-patterns.md) and [Rate Limiting](../architecture/architecture-rate-limiting.md).

### Amdahl's Law
The formula bounding maximum speedup when only part of a workload can be parallelized: if fraction $s$ is strictly serial, speedup can never exceed $1/s$ no matter how many machines you add. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md#amdahls-law-and-universal-scalability).

### Anycast
A BGP network routing technique where many geographically distributed edge servers advertise the **exact same IP address**; internet routers automatically steer each user to the topologically nearest healthy PoP. Used by DNS roots, Cloudflare, AWS Global Accelerator, and CDNs. See [How Modern Internet Systems Work](how-modern-internet-systems-work.md#layer-1-dns-anycast-and-the-global-edge).

### API Gateway
The central reverse proxy sitting in front of backend services that enforces TLS termination, authentication, rate limiting, request routing, schema validation, and telemetry before forwarding requests downstream. See [Modern API Patterns](../architecture/api-modern-patterns.md).

### At-Least-Once Delivery
A messaging guarantee ensuring every message is delivered one or more times—never silently dropped, even after crashes—at the cost of possible duplicates that consumers must make safe via [Idempotency](#idempotency). See [Event-Driven Architecture](../architecture/event-driven-architecture.md).

### Availability (Nines)
The fraction of valid requests (or time) a service succeeds. `99.9%` allows ~8.77 hours of downtime per year; `99.99%` allows ~52.6 minutes. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md#availability-nines-and-error-budgets).

---

## B

### Back-of-the-Envelope Estimation
Rapid order-of-magnitude arithmetic (QPS, storage per year, RAM for hot caches, network bandwidth) performed before coding to rule out impossible designs and choose hardware tiers. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md).

### Backpressure
A flow-control signal sent upstream from a slow consumer or saturated queue telling producers to slow down, buffer, or shed load rather than running out of memory and crashing. See [Resilience Patterns](../architecture/architecture-resilience-patterns.md).

### Base62 Encoding
Representing unsigned integers using 62 URL-safe characters (`0–9`, `a–z`, `A–Z`). Seven Base62 characters encode $62^7 \approx 3.52 \times 10^{12}$ unique short links. See [Blueprints Part 1](system-design-blueprints-part1.md#blueprint-1-url-shortener-and-global-redirect-engine).

### Blast Radius
The maximum scope of users, regions, or data affected when a single bug, bad config push, or hardware failure occurs. Minimized via [Cell-Based Architecture](#cell-based-architecture) and canary rollouts. See [Cloud Disaster Recovery](../cloud/cloud-disaster-recovery.md).

### Bloom Filter
A compact probabilistic bit array that tells you with 100% certainty when a key is **not** in a file (preventing wasted disk reads in LSM-tree SSTables), with a small tunable false-positive rate. See [Database Internals](../databases/database-internals-complete.md).

### B+Tree (B-Plus Tree)
A self-balancing, page-oriented tree index used by PostgreSQL, MySQL InnoDB, and SQLite. Internal nodes hold separator keys; linked leaf pages store sorted records or pointers so point lookups take $O(\log_B N)$ disk pages and range scans walk leaves sequentially. See [Database Internals](../databases/database-internals-complete.md).

### Bulkhead
Isolating thread pools, connection pools, queues, or compute cells per tenant or dependency—like watertight compartments in a ship—so one degraded downstream service cannot exhaust resources for unrelated features. See [Resilience Patterns](../architecture/architecture-resilience-patterns.md).

---

## C

### Cache-Aside (Lazy Loading)
The application checks the cache first; on a miss, it reads the authoritative database, writes the value into the cache with a TTL, and returns it. Simple and resilient to cache failure, but cold keys pay a miss penalty and require [Cache Stampede](#cache-stampede-thundering-herd) protection. See [Caching Strategies](../architecture/caching-strategies.md).

### Cache Stampede (Thundering Herd)
A cascade where a popular cached key expires and thousands of concurrent requests miss simultaneously, hammering the origin database at once. Mitigated via request coalescing ([Singleflight](#singleflight-request-coalescing)), jittered TTLs, and probabilistic early expiration. See [Caching Strategies](../architecture/caching-strategies.md).

### CAP Theorem
Brewer's theorem (proved by Gilbert & Lynch): during a real network partition (`P`), a distributed data store must choose between **Linearizability** (`C`, refusing writes/reads on the minority side) and **Total Availability** (`A`, answering every non-failing node even if stale). When no partition exists, systems trade latency against consistency (PACELC). See [CAP & Consistency Models](../architecture/distributed-systems-cap-consistency.md).

### CDN (Content Delivery Network)
A globally distributed mesh of edge servers caching static assets, video segments, and cacheable API responses physically close to users, terminating TLS early and shielding origin servers from traffic spikes. See [How Modern Internet Systems Work](how-modern-internet-systems-work.md#layer-1-dns-anycast-and-the-global-edge).

### Cell-Based Architecture
Partitioning a large service into multiple independent, fixed-size stacks (**cells**), each serving a subset of tenants with its own compute, cache, and database, routed by a thin stateless cell router. Limits the [Blast Radius](#blast-radius) of bad deploys or noisy neighbors to one cell. See [Blueprints Part 2](system-design-blueprints-part2.md#blueprint-10-multi-region-active-active-and-disaster-recovery).

### Change Data Capture (CDC)
Streaming committed row changes directly out of a database's [Write-Ahead Log](#write-ahead-log-wal) (e.g., via Debezium + PostgreSQL logical replication) into Kafka or search indexes without dual-write races. See [Event-Driven Architecture](../architecture/event-driven-architecture.md).

### Circuit Breaker
A state machine (`Closed` → `Open` → `Half-Open`) around a remote dependency that trips open when error rates or timeouts spike, failing fast instead of letting thousands of threads hang until the caller crashes too. See [Resilience Patterns](../architecture/architecture-resilience-patterns.md).

### Consistent Hashing
Mapping both storage nodes and keys onto the same circular hash space (using multiple **virtual nodes** per physical machine) so adding or removing one shard moves only $\approx 1/N$ of keys instead of reshuffling the whole cluster. See [Replication & Sharding](../databases/databases-replication-sharding.md) and [consistent_hash_ring_lab.py](../examples/consistent_hash_ring_lab.py).

### Consensus
A protocol (such as [Raft](#raft) or Paxos) enabling a cluster of machines to agree on an ordered sequence of values or a single leader despite machine crashes and message delays, provided a majority quorum ($> N/2$) remains healthy. See [Consensus](../architecture/distributed-systems-consensus.md).

### Control Plane vs Data Plane
The **data plane** handles every live user request at high speed (routing packets, reading caches, serving queries). The **control plane** manages configuration, deployments, routing tables, and schema changes. Good systems isolate them so a control-plane outage never breaks live traffic. See [Cloud Disaster Recovery](../cloud/cloud-disaster-recovery.md).

### CQRS (Command Query Responsibility Segregation)
Separating the write model (optimized for strict invariants and transactions) from one or more derived read models (denormalized views, search indexes, or caches) kept in sync asynchronously. See [Event-Driven Architecture](../architecture/event-driven-architecture.md).

### CRDT (Conflict-Free Replicated Data Type)
A data structure (such as a G-Counter, OR-Set, or RGA sequence) whose merge operations are mathematically commutative, associative, and idempotent so replicas edited offline always converge identically without central locking. See [Quorums & Conflict Resolution](../architecture/distributed-systems-quorum-conflicts.md).

### Cursor Pagination (Keyset Pagination)
Paging through ordered results using an opaque pointer to the last seen sort key (`WHERE (created_at, id) < ($1, $2) LIMIT 20`) instead of `OFFSET N`. Stays fast at deep pages and avoids skipped or duplicated rows when new items arrive. See [REST Deep Dive](../architecture/api-rest-deep-dive.md).

---

## D

### Dead-Letter Queue (DLQ)
A quarantine queue where messages that repeatedly fail processing (poison pills, schema mismatches, persistent downstream bugs) are moved after bounded retries so they do not block healthy traffic. See [Event-Driven Architecture](../architecture/event-driven-architecture.md).

### Defense in Depth
Layering independent security controls (edge WAF, authentication, object-level authorization, encrypted transport, least-privilege IAM, network isolation, audit logs) so breaking one layer never hands over the whole system. See [Security Overview](../security/security-overview.md).

### Distributed Lock & Lease
A time-bounded claim on a shared resource stored in a consensus service (e.g., etcd or ZooKeeper). Because GC pauses or clock skew can expire a lease while the holder still thinks it owns it, distributed locks alone are unsafe without a [Fencing Token](#fencing-token). See [Consensus](../architecture/distributed-systems-consensus.md).

### DNS (Domain Name System)
The hierarchical distributed directory translating human domain names (like `api.example.com`) into IP addresses (A/AAAA records), cached at multiple TTL layers from browser to OS to recursive resolver. See [DNS and TLS](../networking/02-protocols/network-dns-tls.md).

### Double-Entry Ledger
An accounting data model where money is never overwritten in place; every financial movement writes balanced immutable debit and credit journal entries summing to zero, making every balance fully auditable. See [Blueprints Part 1](system-design-blueprints-part1.md#blueprint-5-double-entry-payment-ledger-and-checkout-engine).

### Dual-Write Problem
Updating two independent systems (for example, PostgreSQL and Kafka, or PostgreSQL and Redis) inside one request handler without a shared atomic transaction. A crash between step 1 and step 2 leaves the two stores permanently out of sync. Solved via the [Transactional Outbox](#transactional-outbox-pattern) or [CDC](#change-data-capture-cdc). See [Event-Driven Architecture](../architecture/event-driven-architecture.md).

---

## E

### Envelope Encryption
Encrypting data with a fast, per-object **Data Encryption Key (DEK)**, then encrypting only that DEK with a hardware-backed **Key Encryption Key (KEK)** inside Cloud KMS or an HSM. Makes key rotation fast and limits blast radius. See [Secrets Management](../security/security-secrets-management.md).

### Error Budget
The allowable failure margin implied by an [SLO](#slo--sli--sla) (for a `99.9%` monthly SLO, the error budget is `0.1%` failed requests). Teams spend error budget on releases and experiments; exhausting it freezes risky launches in favor of reliability work. See [Observability](../devops/observability.md).

### Eventual Consistency
A weak consistency guarantee stating that if no new writes occur, all replicas will *eventually* converge to the same state—without promising how soon or whether a user immediately sees their own write. See [CAP & Consistency Models](../architecture/distributed-systems-cap-consistency.md).

---

## F

### Fail-Closed vs Fail-Open
**Fail-closed** denies requests when a control dependency (auth, fraud check, payment lock) is unreachable—protecting safety over availability. **Fail-open** allows traffic through (often with local fallback limits) when a non-critical guard (like a global rate-limit Redis node) is unreachable—protecting availability. See [Rate Limiting](../architecture/architecture-rate-limiting.md).

### Fan-Out (Write vs Read)
Distributing a newly created post or event to recipients. **Fan-out-on-write (push)** pre-inserts into every follower's inbox/cache (fast reads, expensive for celebrities with 50M followers). **Fan-out-on-read (pull)** merges followed accounts at read time. Production social feeds use a **hybrid** of both. See [Blueprints Part 1](system-design-blueprints-part1.md#blueprint-4-social-news-feed-and-hybrid-fan-out-timeline).

### Fencing Token
A monotonically increasing number (such as a Raft term or consensus sequence ID) issued whenever a leader or lock holder acquires ownership. The storage layer rejects any write carrying a token lower than the highest token already seen, neutralizing zombie leaders after GC pauses. See [Consensus](../architecture/distributed-systems-consensus.md) and [outbox_idempotency_lab.py](../examples/outbox_idempotency_lab.py).

### Forward Proxy vs Reverse Proxy
A **forward proxy** sits in front of *clients* (hiding clients or filtering outbound traffic). A **reverse proxy** (Nginx, Envoy, Cloudflare, ALB) sits in front of *servers* (terminating TLS, load-balancing, caching, and shielding backend topology). See [How Modern Internet Systems Work](how-modern-internet-systems-work.md#layer-2-l4l7-load-balancers-and-api-gateways).

---

## G

### GCRA (Generic Cell Rate Algorithm)
A mathematically clean, memory-efficient leaky-bucket equivalent that stores a single timestamp—the **Theoretical Arrival Time (TAT)**—per subject to enforce smooth request pacing plus an exact configurable burst tolerance. See [Rate Limiting](../architecture/architecture-rate-limiting.md) and [rate_limiter_lab.py](../examples/rate_limiter_lab.py).

### GeoDNS / Latency-Based Routing
DNS routing that returns different regional IP addresses depending on the caller's approximate geographic location or measured network latency, steering users to their nearest healthy cloud region. See [Cloud Disaster Recovery](../cloud/cloud-disaster-recovery.md).

### gRPC
A high-performance RPC framework built on HTTP/2 and binary Protocol Buffers (`.proto` schemas). Supports unary calls and bidirectional streaming with built-in deadlines and code-generated typed clients—popular for internal service-to-service communication. See [gRPC Deep Dive](../architecture/api-grpc-deep-dive.md).

---

## H

### Head-of-Line (HoL) Blocking
A bottleneck where one delayed packet or slow request stalls unrelated data waiting behind it in the same queue or TCP stream. HTTP/2 fixes HTTP/1.1 HoL blocking at the application layer; HTTP/3 (QUIC over UDP) removes TCP-level HoL blocking across independent streams. See [HTTP Evolution](../networking/02-protocols/network-http-evolution.md).

### Hedged Requests
Sending a duplicate read request to a second healthy replica if the first replica has not replied within a tight threshold (such as the `p95` latency), cancelling whichever finishes second. Cuts tail latency dramatically when used only for idempotent reads and capped by a strict retry budget. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md#tail-latency-amplification).

### Hot Key / Hot Partition
A single key or shard receiving disproportionately huge traffic (e.g., a breaking-news tweet, flash-sale SKU, or celebrity profile), saturating one node even when the rest of the cluster is idle. Mitigated via local L1 caching, key salting/splitting, or read replicas. See [Replication & Sharding](../databases/databases-replication-sharding.md).

### Hybrid Logical Clock (HLC)
A timestamp combining physical wall-clock time with a logical counter so distributed nodes can establish causal ordering even when hardware clocks drift by milliseconds. See [Blueprints Part 1](system-design-blueprints-part1.md#blueprint-3-global-real-time-chat-and-messaging).

---

## I

### Idempotency
The property that executing an operation multiple times produces the same authoritative side effect as executing it once. For non-idempotent mutations like charging a card, clients send a unique `Idempotency-Key` stored atomically with the transaction result so network retries never double-charge. See [API Design](../architecture/api-design.md) and [outbox_idempotency_lab.py](../examples/outbox_idempotency_lab.py).

### Inverted Index
A mapping from every normalized term (word or token) to the sorted **postings list** of document IDs (and positions) containing that term. Powers full-text search engines like Elasticsearch, OpenSearch, and Lucene. See [Search Systems](../architecture/architecture-search-systems.md).

### Isolation Level
The degree to which concurrent database transactions are shielded from seeing each other's uncommitted or in-flight writes: `Read Committed`, `Repeatable Read / Snapshot Isolation`, and `Serializable`. See [Transactions & ACID](../databases/databases-transactions-acid.md).

---

## J–L

### Jitter (Exponential Backoff with Jitter)
Adding randomness to retry delays (`sleep = random(0, min(cap, base * 2^attempt))`) so thousands of clients disconnected by a brief outage do not wake up in synchronized waves and crush the recovering server. See [Resilience Patterns](../architecture/architecture-resilience-patterns.md).

### L4 vs L7 Load Balancing
**L4 (Transport)** load balancers (NLB, Maglev) route raw TCP/UDP flows using IP/port tuples at extreme throughput without inspecting payloads. **L7 (Application)** load balancers (Envoy, ALB, NGINX) terminate TLS and inspect HTTP paths, headers, and cookies to route, authenticate, or rate-limit requests. See [How Modern Internet Systems Work](how-modern-internet-systems-work.md#layer-2-l4l7-load-balancers-and-api-gateways).

### Latency vs Throughput
**Latency** is how long a single request takes (ms). **Throughput** is how many requests the system completes per unit time (QPS / RPS). Increasing batching or concurrency often raises throughput while *increasing* individual request latency once queues form. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md).

### Linearizability (Strong Consistency)
The strongest single-object consistency model: once a write completes, *every* subsequent read anywhere in the system sees that value (or a newer one), as if there were only one single copy of the data. See [CAP & Consistency Models](../architecture/distributed-systems-cap-consistency.md).

### Little's Law
The universal queueing identity $L = \lambda W$: average items in the system ($L$) equals arrival rate ($\lambda$) multiplied by average time spent in the system ($W$). Used to size thread pools, connection pools, and autoscaling headrooms. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md#littles-law-and-queueing-collapse).

### LSM-Tree (Log-Structured Merge-Tree)
A write-optimized storage engine (RocksDB, Cassandra, Pebble, ScyllaDB) that appends writes to a [WAL](#write-ahead-log-wal) and an in-memory **MemTable**, flushes immutable sorted **SSTables** sequentially to disk, and merges them in the background via compaction. See [Database Internals](../databases/database-internals-complete.md).

---

## M

### Materialized View
A precomputed query result persisted on disk (and refreshed incrementally or on schedule) so expensive joins and aggregations become cheap key lookups at read time. See [Database Design & Optimization](../databases/database-design-optimization.md).

### Modular Monolith
A single deployable application whose code and database schemas are strictly partitioned into well-encapsulated domain modules. Gives clean boundaries without the network latency, distributed transactions, and operational tax of premature microservices. See [Microservices vs Monolith](../architecture/microservices-vs-monolith.md).

### mTLS (Mutual TLS)
TLS where *both* server and client present cryptographically verified X.509 certificates (often issued automatically as short-lived SPIFFE/SVID identities by a service mesh). Standard for zero-trust east-west service authentication. See [Cloud Networking & Security](../cloud/cloud-networking-security.md).

### MVCC (Multi-Version Concurrency Control)
Keeping multiple timestamped versions of each row so readers read a consistent historical snapshot without blocking writers, and writers do not block readers. Used by PostgreSQL, MySQL InnoDB, and Spanner. See [Transactions & ACID](../databases/databases-transactions-acid.md).

---

## N–O

### N+1 Query Problem
Fetching $N$ parent records in 1 query and then firing $N$ separate queries in a loop to load each child record, exploding round-trip latency and DB load. Fixed with batching (`WHERE id = ANY(...)`), joins, or DataLoader. See [GraphQL Deep Dive](../architecture/api-graphql-deep-dive.md).

### OIDC Workload Identity Federation
Exchanging a short-lived signed cryptographic token from a runtime (Kubernetes ServiceAccount, GitHub Actions, AWS IAM role) for temporary cloud credentials—eliminating long-lived static API keys on disk. See [Secrets Management](../security/security-secrets-management.md).

### OpenTelemetry (OTel)
The vendor-neutral open standard and SDK for emitting correlated **distributed traces**, **metrics**, and **structured logs** across microservices, databases, and AI pipelines via W3C `traceparent` context propagation. See [Observability](../devops/observability.md).

### Optimistic vs Pessimistic Locking
**Pessimistic locking** (`SELECT ... FOR UPDATE`) acquires a row lock upfront assuming contention is high. **Optimistic concurrency control** reads a `version` column and writes with `WHERE id = $1 AND version = $2`, retrying only when a concurrent edit actually collided. See [Transactions & ACID](../databases/databases-transactions-acid.md).

### Origin Shield
An intermediate caching tier placed between dozens of global CDN edge PoPs and your backend origin so edge cache misses collapse into one upstream fetch instead of dozens. See [Blueprints Part 2](system-design-blueprints-part2.md#blueprint-9-adaptive-video-streaming-and-upload-pipeline).

---

## P–Q

### p50 / p95 / p99 Latency (Percentiles)
`p99 = 180 ms` means 99% of requests finished in 180 ms or less and the slowest 1% took longer. Averages hide severe user pain; systems engineers budget and alert on `p95` and `p99`. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md#tail-latency-amplification).

### Partitioning (Sharding)
Splitting a dataset horizontally across multiple machines by a **shard key** (hash, range, or directory) so storage and write throughput scale beyond one server's CPU, RAM, and disk limits. See [Replication & Sharding](../databases/databases-replication-sharding.md).

### Quorum ($W + R > N$)
In leaderless replication across $N$ replicas, requiring writes to succeed on $W$ nodes and reads to query $R$ nodes such that $W + R > N$ guarantees the read set and write set overlap on at least one replica (though edge cases like sloppy quorums or concurrent writes still require conflict resolution). See [Quorums & Conflict Resolution](../architecture/distributed-systems-quorum-conflicts.md).

### QUIC (HTTP/3)
A modern UDP-based transport protocol (RFC 9000) with built-in TLS 1.3 (1-RTT / 0-RTT handshakes), independent multiplexed streams (eliminating TCP head-of-line blocking), and connection migration when mobile phones switch from Wi-Fi to 5G. See [HTTP Evolution](../networking/02-protocols/network-http-evolution.md).

---

## R

### Raft
An understandable distributed [Consensus](#consensus) algorithm electing a single leader per monotonically increasing **term** and replicating an append-only state-machine log across a majority quorum. Used inside etcd, CockroachDB, TiKV, and Consul. See [Consensus](../architecture/distributed-systems-consensus.md).

### Rate Limiter
A guard controlling how fast a client, tenant, or IP may consume requests, bytes, or cost units using algorithms such as Token Bucket, [GCRA](#gcra-generic-cell-rate-algorithm), or Sliding Window Counter. See [Rate Limiting](../architecture/architecture-rate-limiting.md).

### Read-Your-Own-Writes Consistency
Guaranteeing that after a user updates their own profile or posts a comment, their immediate next read reflects that update—even when read replicas lag behind the primary (often solved by routing recent writers to primary or passing a commit LSN watermark). See [CAP & Consistency Models](../architecture/distributed-systems-cap-consistency.md).

### Replication Lag
The delay between a write committing on the primary database and becoming visible on an asynchronous read replica. Causes stale reads, ghost edits, and data loss during ungraceful failover if ignored. See [Replication & Sharding](../databases/databases-replication-sharding.md).

### Retry Storm
A self-inflicted DDoS where clients aggressively retry failing requests ($r$ retries = $r + 1$ attempts per hop) across multiple microservice layers, multiplying traffic by $(r + 1)^d$ at depth $d$ and keeping an overloaded dependency dead permanently. Prevented with capped retry budgets, backoff + [Jitter](#jitter-exponential-backoff-with-jitter), and retry-only-at-one-layer rules. See [Resilience Patterns](../architecture/architecture-resilience-patterns.md).

### RPO & RTO
**Recovery Point Objective (RPO):** maximum acceptable data loss measured in time (e.g., `RPO = 0` means synchronous replication; `RPO = 5 min` allows asynchronous snapshots). **Recovery Time Objective (RTO):** maximum acceptable time to restore service after an outage. See [Cloud Disaster Recovery](../cloud/cloud-disaster-recovery.md).

---

## S

### Saga Pattern
Coordinating a multi-service business workflow (e.g., Reserve Inventory → Charge Card → Book Shipment) as a sequence of local transactions paired with **compensating transactions** that undo prior steps if a later step fails—avoiding long-held distributed 2PC locks. See [Distributed Transactions: 2PC vs Saga](../architecture/distributed-transactions-2pc-saga.md).

### Singleflight (Request Coalescing)
Deduplicating simultaneous in-flight lookups for the exact same cache key inside a process so only **one** request queries the database while concurrent callers wait for and share that single result. See [Caching Strategies](../architecture/caching-strategies.md).

### SLO / SLI / SLA
**SLI (Indicator):** the measured ratio (e.g., `% of HTTP requests returning < 500 in < 200 ms`). **SLO (Objective):** the internal reliability target (e.g., `99.9%` over 28 days). **SLA (Agreement):** the legal contract with customers specifying penalties if a looser threshold is breached. See [Observability](../devops/observability.md).

### Snowflake ID
A 64-bit, roughly time-sortable distributed unique ID packing a millisecond timestamp, datacenter/worker ID, and per-millisecond sequence counter—avoiding central database auto-increment bottlenecks while preserving B+Tree index locality. See [Blueprints Part 1](system-design-blueprints-part1.md#blueprint-3-global-real-time-chat-and-messaging).

### Split-Brain
A catastrophic failure where a network partition tricks two database primaries or two cluster leaders into accepting divergent writes simultaneously, causing silent data corruption or loss when the partition heals. Prevented by majority quorums and [Fencing Tokens](#fencing-token). See [Consensus](../architecture/distributed-systems-consensus.md).

### SSE (Server-Sent Events)
A lightweight unidirectional HTTP streaming protocol (`text/event-stream`) where the server pushes live updates to clients over standard HTTP/2 or HTTP/3 with automatic browser reconnection and `Last-Event-ID` resume. See [Real-Time Protocols](../networking/02-protocols/network-realtime-protocols.md).

### Stateless vs Stateful Service
**Stateless** services store no session or durable state in local process memory so any instance behind a load balancer can serve any request and scale horizontally in seconds. **Stateful** services (databases, WebSocket chat gateways, Kafka brokers) hold local state or pinned connections and require careful draining, sharding, and failover. See [How Modern Internet Systems Work](how-modern-internet-systems-work.md#layer-3-stateless-services-and-stateful-edges).

---

## T

### Tail Latency Amplification
The statistical phenomenon where a single user page fanned out across $N$ parallel backend calls inherits the **slowest** of all $N$ calls: even if each service hits `p99` only 1% of the time, fanning out to 50 independent calls triggers a slow response on $1 - 0.99^{50} \approx 0.395$ (`39.5%`) of user requests. See [Framework & Capacity Estimation](system-design-framework-and-estimation.md#tail-latency-amplification).

### TLS 1.3
The modern cryptographic transport protocol (RFC 8446) securing HTTPS, gRPC, and service-to-service traffic with authenticated encryption, forward secrecy, and a streamlined **1-RTT** handshake (down from 2-RTT in TLS 1.2). See [HTTPS and TLS](../security/security-https-tls.md).

### Token Bucket
A classic rate-limiting algorithm where tokens refill at a steady rate $r$ up to a maximum bucket capacity $b$, allowing short controlled bursts up to $b$ while enforcing a long-term average rate of $r$. See [Rate Limiting](../architecture/architecture-rate-limiting.md).

### Transactional Outbox Pattern
Writing the business state change AND an outbound event row into an `outbox` table inside the **same local ACID database transaction**, then having a background relay or [CDC](#change-data-capture-cdc) worker publish events to the message broker—eliminating the [Dual-Write Problem](#dual-write-problem). See [Event-Driven Architecture](../architecture/event-driven-architecture.md) and [outbox_idempotency_lab.py](../examples/outbox_idempotency_lab.py).

### Two-Phase Commit (2PC)
An atomic commit protocol where a coordinator first asks all participants to `PREPARE` (write to disk and hold locks) and only then sends `COMMIT`. Guarantees atomicity across nodes, but blocks participants holding locks if the coordinator crashes mid-protocol. See [Distributed Transactions: 2PC vs Saga](../architecture/distributed-transactions-2pc-saga.md).

---

## U–Z

### Virtual Nodes (Vnodes)
Assigning each physical server dozens or hundreds of distinct positions on a [Consistent Hashing](#consistent-hashing) ring so key distribution stays even across heterogeneous hardware and node failure load spreads across the entire cluster instead of overwhelming one neighbor. See [consistent_hash_ring_lab.py](../examples/consistent_hash_ring_lab.py).

### WAF (Web Application Firewall)
An edge Layer-7 security filter inspecting HTTP traffic to block volumetric bots, SQL injection probes, credential stuffing, and malformed payloads before they reach origin compute. See [Cloud Networking & Security](../cloud/cloud-networking-security.md).

### WebSocket
A persistent, full-duplex TCP/HTTP-upgraded connection allowing client and server to push low-latency binary or text frames in both directions without repeated HTTP header overhead. Backbone of chat, live trading, and multiplayer collaboration. See [Real-Time Protocols](../networking/02-protocols/network-realtime-protocols.md).

### Write-Ahead Log (WAL)
An append-only sequential disk log written and flushed (`fsync`) *before* dirty data pages are modified in place. Turns random database writes into fast sequential I/O, guarantees crash durability, and powers replication and [CDC](#change-data-capture-cdc). See [Database Internals](../databases/database-internals-complete.md).

### Write-Through vs Write-Behind Cache
**Write-through** updates the cache and database synchronously together (fresh cache, higher write latency). **Write-behind (write-back)** acknowledges the write in cache immediately and flushes asynchronously to disk/DB (ultra-fast writes, risk of data loss on cache crash). See [Caching Strategies](../architecture/caching-strategies.md).

### Zero-Trust Architecture
A security model that never trusts a request merely because it arrived from inside a corporate VPC or private subnet; every call is explicitly authenticated, authorized per resource, encrypted (TLS/mTLS), and logged. See [Cloud Networking & Security](../cloud/cloud-networking-security.md).
