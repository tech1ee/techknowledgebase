---
title: "How Modern Internet Systems Work: From One Tap to Disk"
created: 2026-12-26
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/system-design
  - topic/architecture
  - topic/networking
  - type/guide
  - level/beginner
prerequisites: []
related:
  - "system-design-moc.md"
  - "system-design-framework-and-estimation.md"
  - "systems-glossary.md"
  - "../networking/01-fundamentals/networking-overview.md"
  - "../architecture/caching-strategies.md"
  - "../databases/database-internals-complete.md"
primary_sources:
  - title: "IETF RFC 9110 — HTTP Semantics"
    url: "https://www.rfc-editor.org/rfc/rfc9110"
    accessed: "2026-12-26"
  - title: "IETF RFC 8446 — The Transport Layer Security (TLS) Protocol Version 1.3"
    url: "https://www.rfc-editor.org/rfc/rfc8446"
    accessed: "2026-12-26"
  - title: "IETF RFC 9000 — QUIC: A UDP-Based Multiplexed and Secure Transport"
    url: "https://www.rfc-editor.org/rfc/rfc9000"
    accessed: "2026-12-26"
  - title: "Cloudflare Learning Center — What is Anycast?"
    url: "https://www.cloudflare.com/learning/cdn/glossary/anycast-network/"
    accessed: "2026-12-26"
  - title: "The Amazon Builders' Library — Load Balancing & Shuffle Sharding"
    url: "https://aws.amazon.com/builders-library/"
    accessed: "2026-12-26"
---

# How Modern Internet Systems Work: From One Tap to Disk

Every time you tap **Checkout**, send a message in WhatsApp, or load your feed in an app, your request traverses seven distinct infrastructure layers—DNS, Anycast edge routing, TLS encryption, load balancers, stateless application servers, in-memory caches, and durable storage engines—all inside **100 to 300 milliseconds**. Understanding what happens at each hop turns system design from vague box-drawing into clear engineering cause and effect.

Before studying consensus protocols or database sharding, trace **one single concrete request** end-to-end: a user in Berlin tapping **"Pay \$49"** on a mobile app whose backend runs in Frankfurt (`eu-central-1`).

![End-to-end internet request lifecycle from user device through DNS, CDN, load balancers, stateless services, storage, and observability](../figures/internet-request-lifecycle.png)

---

## Layer 1: DNS, Anycast, and the Global Edge

Your phone only knows the human name `api.shop.example`, not a network address. Before a single byte of your checkout payload leaves the device, four things happen:

1. **Name resolution ([DNS](systems-glossary.md#dns-domain-name-system)):** The app checks the OS DNS cache. On a miss, a recursive resolver (your ISP, Cloudflare `1.1.1.1`, or Google `8.8.8.8`) resolves `api.shop.example` to an IP address and caches it for the record's **TTL** (typically 60–300 seconds).
2. **Nearest-edge steering ([Anycast](systems-glossary.md#anycast)):** Large edge providers advertise the *same* IP prefix from 300+ Points of Presence (PoPs) worldwide via BGP. Internet routers automatically route the Berlin user to the Berlin or Frankfurt edge PoP—cutting physical fiber distance from 150 ms cross-ocean to under 10 ms.
3. **Transport & encryption ([TLS 1.3](systems-glossary.md#tls-13) / [QUIC](systems-glossary.md#quic-http3)):** Over TCP + TLS 1.3, connection setup takes **2 round trips** (1 RTT for TCP SYN/SYN-ACK + 1 RTT for TLS 1.3 handshake). Over HTTP/3 (QUIC on UDP), transport and TLS 1.3 combine into **1 RTT** (or **0 RTT** on a resumed session) and survive Wi-Fi-to-5G switches cleanly.
4. **Edge filtering ([CDN](systems-glossary.md#cdn-content-delivery-network) & [WAF](systems-glossary.md#waf-web-application-firewall)):** Static images, JS bundles, and cacheable public catalog JSON are served directly from edge RAM/NVMe without touching your cloud region. Mutating requests like `POST /v1/orders` pass through the WAF (blocking malformed payloads and volumetric bot floods) and travel over a persistent, pre-warmed private backbone tunnel into your cloud VPC.

*Deep dives:* [DNS and TLS](../networking/02-protocols/network-dns-tls.md) · [HTTP Evolution](../networking/02-protocols/network-http-evolution.md) · [Cloud Networking & Security](../cloud/cloud-networking-security.md)

---

## Layer 2: L4/L7 Load Balancers and API Gateways

Inside the Frankfurt cloud region, traffic never hits one server directly. A single server can crash, restart during a deploy, or run out of CPU.

1. **L4 Load Balancer (TCP/UDP level):** High-throughput packet forwarders (AWS NLB, Google Cloud Maglev, HAProxy in TCP mode) hash the connection 5-tuple (`src_ip, src_port, dst_ip, dst_port, proto`) to distribute millions of concurrent connections evenly across a fleet of L7 proxies without parsing HTTP bodies.
2. **L7 Reverse Proxy & [API Gateway](systems-glossary.md#api-gateway) (Envoy, AWS ALB, Kong):** Inspects HTTP headers, path, and auth tokens to perform four cross-cutting jobs once, cleanly, before business code runs:
   - **Authentication:** Verifies the JWT signature (via cached JWKS keys) or session cookie and attaches a verified `principal_id` header while stripping any client-spoofed internal headers.
   - **[Rate Limiting](systems-glossary.md#rate-limiter):** Checks the per-user and per-endpoint allowance (e.g., max 10 checkout attempts per minute) to stop abuse and runaway client loops.
   - **Routing & Canary Splitting:** Sends `POST /v1/orders` to the `orders-service` pool, optionally shifting 2% of traffic to a canary release.
   - **Trace Injection:** Generates or propagates a W3C `traceparent` header so every downstream log, database query, and queue message links into one distributed trace.

*Deep dives:* [Modern API Patterns](../architecture/api-modern-patterns.md) · [Rate Limiting](../architecture/architecture-rate-limiting.md)

---

## Layer 3: Stateless Services and Stateful Edges

The gateway forwards `POST /v1/orders` (with header `Idempotency-Key: ord_9f2a...`) to any healthy instance of `orders-service`.

- **Why [Stateless](systems-glossary.md#stateless-vs-stateful-service) wins for API tiers:** `orders-service` stores *zero* durable user data in process RAM. If traffic jumps 5x during a holiday sale, Kubernetes or Cloud Run spawns 40 identical replicas in seconds; if a host dies mid-request, the client retries cleanly against another instance.
- **When services must be Stateful:** Persistent real-time connections (WebSocket chat servers, multiplayer game servers, streaming engines) hold live socket state in memory. They require connection registries, graceful draining during deploys, and heartbeat-based reconnects.
- **Authorization happens *inside* the service boundary:** Even after the gateway validates *who* the caller is (authentication), `orders-service` checks *whether* that user owns the cart and has permission to spend that balance (object-level authorization — [OWASP API1](../security/security-api-protection.md)).

*Deep dives:* [Microservices vs Modular Monolith](../architecture/microservices-vs-monolith.md) · [API Design](../architecture/api-design.md)

---

## Layer 4: Caches and Authoritative Storage

Now `orders-service` reads product prices and records the order. Here lies the single most important boundary in system design: **derived cache vs authoritative state**.

| Tier | Typical Latency (Same Region) | Role in the Checkout Request | Can You Lose It Without Losing Money? |
|---|---:|---|---|
| **L1 Process RAM** | `< 0.05 ms` | Static feature flags, JWKS public keys | Yes — rebuilt on startup |
| **L2 Distributed Cache (Redis/Valkey)** | `0.5 – 2 ms` | Hot product display metadata, rate-limit counters, sessions | Yes — repopulated from DB (protect origin against stampedes) |
| **Authoritative Relational DB (PostgreSQL)** | `2 – 15 ms` | Order record, idempotency key, double-entry ledger, outbox event | **No** — must survive crashes via [WAL](systems-glossary.md#write-ahead-log-wal) + synchronous standby |
| **Object Storage (S3 / GCS)** | `15 – 80 ms` | Receipts PDFs, product images, video segments, immutable backups | **No** — replicated across availability zones |

**What happens on disk during `COMMIT`:** PostgreSQL does **not** wait to scatter random updates across dozens of 8 KiB heap and [B+Tree](systems-glossary.md#btree-b-plus-tree) pages before replying. Instead, it appends the transaction's redo records sequentially to the **[Write-Ahead Log (WAL)](systems-glossary.md#write-ahead-log-wal)**, flushes (`fsync`) the WAL to NVMe (and replicates it to a synchronous standby in another Availability Zone), and immediately returns `COMMIT OK`. Dirty pages flush asynchronously in the background.

*Deep dives:* [Caching Strategies](../architecture/caching-strategies.md) · [Database Internals](../databases/database-internals-complete.md) · [Transactions & ACID](../databases/databases-transactions-acid.md)

---

## Layer 5: Asynchronous Queues and Background Workers

Should the user wait in front of a spinner while your system generates a PDF invoice, sends a confirmation email, updates the search index, and notifies the warehouse? **No.**

1. Inside the *exact same* PostgreSQL transaction that saves the order, `orders-service` inserts one row into an `outbox_events` table (`OrderCreated`). This eliminates the [Dual-Write Problem](systems-glossary.md#dual-write-problem).
2. `orders-service` immediately returns `201 Created` to the Berlin user in **~88 ms total**.
3. A background [CDC](systems-glossary.md#change-data-capture-cdc) relay streams the committed `outbox_events` row into a partitioned event log (Kafka / Pub/Sub / SQS).
4. Independent consumer workers pick up `OrderCreated` at their own pace:
   - `email-worker` sends the receipt (using an idempotency key so retries never spam duplicate emails).
   - `warehouse-worker` dispatches fulfillment.
   - `analytics-worker` writes to the data warehouse.
   - If `email-worker` fails 5 times due to an external provider outage, the message moves to a [Dead-Letter Queue (DLQ)](systems-glossary.md#dead-letter-queue-dlq) without slowing down checkout by a single millisecond.

*Deep dives:* [Event-Driven Architecture](../architecture/event-driven-architecture.md) · [Distributed Transactions: 2PC vs Saga](../architecture/distributed-transactions-2pc-saga.md)

---

## Layer 6: Realistic Hardware & Network Latency Numbers (2026)

Every systems engineer keeps rough physical orders of magnitude in mind so impossible architectures jump off the page immediately. Speed of light in fiber (~200,000 km/s) sets a hard physics floor that faster CPUs can never eliminate.

| Operation | Typical Order of Magnitude | Engineering Implication |
|---|---:|---|
| L1 / L2 CPU cache reference | `1 – 5 ns` | Free compared to any I/O |
| Main memory (DRAM) random read | `~80 – 100 ns` | ~10 million random reads/sec per core |
| Local NVMe SSD random 4 KiB read | `20 – 100 us` (`0.02 – 0.1 ms`) | ~1,000x slower than DRAM, ~100x faster than legacy HDD |
| Same-AZ datacenter network round trip | `0.2 – 0.5 ms` | Cheap enough for internal RPCs, expensive inside an `N+1` loop |
| Cross-AZ round trip (same region) | `0.8 – 2.0 ms` | Synchronous multi-AZ replication adds ~1–2 ms per commit |
| Same-region Redis / Valkey `GET` | `0.5 – 2.0 ms` | Fast, but 100 serial Redis calls still cost 100+ ms (pipeline them!) |
| Same-region indexed SQL query | `2 – 15 ms` | Dominated by query plan, lock waits, and connection pool queueing |
| Cross-continent fiber RTT (US East ↔ Europe) | `70 – 90 ms` | Never run chatty synchronous RPCs across continents |
| Trans-Pacific fiber RTT (US West ↔ Tokyo/Singapore) | `110 – 180 ms` | Push static/read workloads to regional edge PoPs |

**Mental latency budget check for our Berlin → Frankfurt checkout (`POST /v1/orders`):**

| Hop | Budget |
|---|---:|
| Berlin device ↔ Frankfurt Edge (reused TLS 1.3 / QUIC connection) | `18 ms` |
| Edge WAF → L4/L7 LB → API Gateway (JWT verify + Redis rate limit) | `8 ms` |
| `orders-service` validation + 1 batched Redis read | `5 ms` |
| PostgreSQL primary write + WAL `fsync` + sync multi-AZ replica ack | `12 ms` |
| Payment gateway authorization call (external HTTPS) | `40 ms` |
| Serialization + response return | `5 ms` |
| **Total end-to-end latency** | **~88 ms** |

Notice immediately where 45% of the latency lives: the synchronous external payment call. Optimizing JSON parsing from `0.4 ms` to `0.1 ms` barely moves the needle; reusing keep-alive TLS pools to the payment provider or moving non-critical work to the outbox saves tens of milliseconds.

---

## Where This Simplified Model Breaks

Real production incidents rarely happen on the happy path; they happen in the cracks between layers:

- **Hidden synchronous chains:** Calling 6 microservices serially—each making 2 DB calls—quietly turns a clean 50 ms budget into a fragile 400 ms tail.
- **Connection pool exhaustion:** A 200-replica stateless service with a 20-connection pool each opens **4,000 PostgreSQL connections**, crushing DB memory and context-switching unless pooled through PgBouncer or RDS Proxy.
- **Retry storms:** If the mobile app retries 3 times (4 total attempts), the gateway retries 3 times, and `orders-service` retries 3 times, a brief 2-second DB hiccup multiplies traffic by $4^3 = 64\times$.
- **Partial failure ambiguity:** If the network drops *after* the payment provider charges the card but *before* the HTTP `200` returns, you do not know whether the charge succeeded until you reconcile using the `Idempotency-Key`.

---

## Check Your Understanding

<details>
<summary>1. Why does a single user checkout use an outbox table instead of publishing directly to Kafka right after PostgreSQL commits?</summary>

Publishing to PostgreSQL and Kafka in two separate calls creates the **Dual-Write Problem**: if the application container crashes right after PostgreSQL commits (or Kafka is momentarily unreachable), the order exists in the database with no event ever published—so the customer paid but never gets an email or shipment. Writing both the order and the `outbox_events` row inside one ACID PostgreSQL transaction makes them strictly atomic; a background CDC/outbox worker retries publishing until Kafka acknowledges it.

</details>

<details>
<summary>2. A developer notices a product page takes 650 ms and finds the page makes 40 sequential Redis lookups for recommendation metadata. Why is "Redis is in-memory" not saving them?</summary>

Even when Redis executes each command in `0.05 ms`, every sequential round trip pays network + kernel syscall latency (`~1–2 ms` in-region, worse under load) plus client serialization. `40` sequential calls at `1.5 ms` each already spend `60 ms` minimum—and if any single call hits tail latency or contention, latency stacks linearly. Batching into a single `MGET` or Redis pipeline collapses 40 network round trips into 1.

</details>

<details>
<summary>3. If your primary PostgreSQL database is in Frankfurt and users in Tokyo see 240 ms load times on product pages, will upgrading the Frankfurt CPU from 16 to 64 cores fix their latency?</summary>

No. Even along the ~9,300 km great-circle path between Tokyo and Frankfurt, light in fiber (~200,000 km/s) sets a ~93 ms theoretical round-trip floor—and real submarine/terrestrial cable routes typically exceed 200 ms before Frankfurt even starts executing SQL. Cutting Tokyo read latency requires moving read paths closer to users via CDN edge caching for public catalog data or regional read replicas—not bigger CPUs in Frankfurt.

</details>

---

## Sources & Further Reading

- **[IETF RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)** — Authoritative specification of HTTP methods, idempotency, caching headers, and status codes.
- **[IETF RFC 8446 — TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446)** & **[RFC 9000 — QUIC](https://www.rfc-editor.org/rfc/rfc9000)** — Why modern encrypted handshakes take 1 RTT and how HTTP/3 avoids TCP head-of-line blocking.
- **[Cloudflare — What is Anycast?](https://www.cloudflare.com/learning/cdn/glossary/anycast-network/)** — Clear visual walkthrough of BGP edge routing and DDoS absorption.
- **[Martin Kleppmann — Designing Data-Intensive Applications](https://dataintensive.net/)** — The foundational textbook on storage engines, replication, partitioning, and stream processing.
- **[The Amazon Builders' Library](https://aws.amazon.com/builders-library/)** — Production articles by senior AWS engineers on timeouts, retries with jitter, load shedding, and cell architectures.

**Next chapter:** [System Design Framework & Capacity Estimation](system-design-framework-and-estimation.md) — learn how to turn any open-ended product prompt into crisp numbers, architecture choices, and bottleneck proofs.
