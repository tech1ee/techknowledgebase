---
title: "System Design Blueprints — Part 1: Core Web, Real-Time & Financial Systems"
created: 2026-12-26
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/system-design
  - topic/architecture
  - topic/distributed-systems
  - type/guide
  - level/advanced
prerequisites:
  - "how-modern-internet-systems-work.md"
  - "system-design-framework-and-estimation.md"
related:
  - "system-design-blueprints-part2.md"
  - "system-design-moc.md"
  - "systems-glossary.md"
  - "../architecture/caching-strategies.md"
  - "../architecture/architecture-rate-limiting.md"
  - "../architecture/event-driven-architecture.md"
primary_sources:
  - title: "Stripe Engineering — Designing Robust and Predictable APIs with Idempotency"
    url: "https://stripe.com/blog/idempotency"
    accessed: "2026-12-26"
  - title: "Discord Engineering — How Discord Stores Trillions of Messages"
    url: "https://discord.com/blog/how-discord-stores-trillions-of-messages"
    accessed: "2026-12-26"
  - title: "Martin Kleppmann — Designing Data-Intensive Applications (Chapter 1: Twitter Fan-Out)"
    url: "https://dataintensive.net/"
    accessed: "2026-12-26"
  - title: "IETF RFC 9110 — HTTP Redirection Status Codes (301 vs 302)"
    url: "https://www.rfc-editor.org/rfc/rfc9110#name-redirection-3xx"
    accessed: "2026-12-26"
---

# System Design Blueprints — Part 1: Core Web, Real-Time & Financial Systems

Real system design skill comes from synthesizing protocols, storage engines, caches, queues, and failure semantics into complete architectures. Each blueprint below follows our exact [6-step framework](system-design-framework-and-estimation.md)—stating concrete scale numbers, data models, request flows, hard bottlenecks, and failure modes with zero hand-waving.

**Blueprints in Part 1:**
1. [URL Shortener and Global Redirect Engine](#blueprint-1-url-shortener-and-global-redirect-engine) — read-heavy `100:1` caching, collision-free ID generation, analytics decoupling
2. [Distributed Rate Limiter and API Abuse Guard](#blueprint-2-distributed-rate-limiter-and-api-abuse-guard) — Token Bucket / GCRA, atomic Redis Lua, local+global hybrid, fail-open vs fail-closed
3. [Global Real-Time Chat and Messaging (WhatsApp / Slack Scale)](#blueprint-3-global-real-time-chat-and-messaging) — stateful WebSocket gateways, Snowflake/HLC ordering, presence, offline sync
4. [Social News Feed and Hybrid Fan-Out Timeline](#blueprint-4-social-news-feed-and-hybrid-fan-out-timeline) — push vs pull celebrity hybrid, cursor pagination, cache invalidation
5. [Double-Entry Payment Ledger and Checkout Engine](#blueprint-5-double-entry-payment-ledger-and-checkout-engine) — immutable accounting, idempotency keys, transactional outbox, fencing tokens

*(Continue with 5 additional scale blueprints—Job Scheduler, Notifications, Search/Typeahead, Video Streaming, and Multi-Region Active-Active—in [Blueprints Part 2](system-design-blueprints-part2.md).)*

---

## Blueprint 1: URL Shortener and Global Redirect Engine

### 1. Requirements & Capacity Math
- **Core flows:** `POST /v1/links` creates a 7-character short link (optional custom alias & expiry); `GET /{code}` redirects in `< 30 ms` `p99` globally; async click analytics.
- **Scale assumptions:** `100M` new URLs/month (`~38 writes/sec` avg, `~200 writes/sec` peak); `100:1` read-to-write ratio → **`3,800 reads/sec` avg, `~20,000 reads/sec` peak**.
- **5-year storage:** $6 \times 10^9$ links $\times 500\text{ B} \approx 3\text{ TB}$ raw (`~13.5–18 TB` with 3x replication and 1.5x–2x index/WAL overhead).
- **Real bottleneck:** Global read latency and viral hot-link spikes (one Super Bowl link taking 80% of all clicks for 10 minutes), *not* raw write throughput.

### 2. API & Data Model
- **HTTP redirect choice (`301` vs `302`):** Use `301 Moved Permanently` only when you want browsers/CDNs to cache the redirect forever and minimize origin load (you lose accurate click counts). Use `302 Found` (or `307`) when you need server-side click analytics, link disabling, or A/B destination updates.
- **Key generation without central lock contention:** Pre-allocate non-overlapping 64-bit integer ranges (e.g., blocks of `100,000` IDs from a lightweight allocator table or etcd) to each stateless write node; encode each counter with [Base62](systems-glossary.md#base62-encoding) (plus an optional Feistel/bijective permutation so sequential links are not trivially enumerable). Seven Base62 characters hold $62^7 \approx 3.52 \times 10^{12}$ unique links—nearly 3,000 years at 100M/month—with **zero** collision retries.
- **Table schema (partitioned by `short_code` hash):**
  `links(short_code PK, long_url, creator_id, created_at, expires_at, status)`

### 3. Architecture & Hot-Link Defense

```mermaid
flowchart LR
    C["Client"] --> Edge["CDN / Edge KV Cache"]
    Edge -->|Cache Miss| GW["L7 LB & Redirect Service"]
    GW --> R["Redis Cluster (Hot 20% Links)"]
    GW -->|Redis Miss| DB[("Sharded SQL / DynamoDB")]
    GW -.->|Async Fire-and-Forget| K["Kafka Click Stream"]
    K --> OLAP[("ClickHouse / OLAP Analytics")]
```

- **Multi-tier caching:** Edge CDN / Workers KV absorbs viral links in `< 10 ms`. Regional Redis caches the 24-hour hot working set (`~20%` of daily reads $\approx 33\text{ GB}$ raw payload, `~60 GB` RAM including Redis key/pointer overhead) with [Singleflight](systems-glossary.md#singleflight-request-coalescing) so a viral cache miss hits the DB once instead of 10,000 times.
- **Negative caching:** Cache `404` misses briefly (e.g., 30–60s) or place a [Bloom Filter](systems-glossary.md#bloom-filter) in front of the DB so random brute-force scanners cannot penetrate straight to storage.
- **Abuse & security:** Reject `javascript:`, `data:`, and private RFC 1918 redirect targets; asynchronously scan destinations against malware/phishing blocklists so malicious links can be disabled via `status = 'blocked'` + cache purge.

---

## Blueprint 2: Distributed Rate Limiter and API Abuse Guard

### 1. Requirements & Capacity Math
- **Core goal:** Enforce per-tenant, per-API-key, and per-IP quotas across 50 stateless API gateway nodes with `< 3 ms` `p99` added latency.
- **Scale:** `200,000` total API requests/sec across `10M` active keys. State per key in [GCRA](systems-glossary.md#gcra-generic-cell-rate-algorithm) or [Token Bucket](systems-glossary.md#token-bucket) is just `~32–64 bytes` → `~640 MB` total working memory (easily fits in a small sharded Redis/Valkey cluster!).
- **Real bottleneck:** Avoiding read-modify-write race conditions across distributed gateways *without* adding multiple network round trips per request.

![Comparison of fixed window boundary spike, token bucket burst, and GCRA smooth pacing with atomic Redis Lua execution](../figures/rate-limiter-algorithms-comparison.png)

### 2. Algorithm Selection & Atomic Execution
- **Never use naive Fixed Window counters for strict limits:** As shown in the figure above (and proven in [rate_limiter_lab.py](../examples/rate_limiter_lab.py)), a client sending `N` requests at `t = 59.9s` and `N` more at `t = 60.1s` pushes **$2N$ requests in 0.2 seconds**.
- **Choose Token Bucket or GCRA:**
  - **Token Bucket** stores `(tokens, last_refill_ts)` — allows controlled bursts up to bucket capacity `B` while enforcing steady rate `R`.
  - **GCRA** stores **one single timestamp** (`TAT`, Theoretical Arrival Time) per key — mathematically equivalent to leaky bucket with burst tolerance, minimal RAM, zero background refill timers.
- **Atomicity in Redis:** Never run `GET` in the app, calculate, and send `SET` — two gateways racing simultaneously will both read `tokens = 1` and both admit the request. Execute the check-and-decrement inside a single **Redis Lua script** (or Valkey function) using Redis server `TIME` (or monotonic millisecond clocks passed with bounded skew) so the operation runs atomically in one RTT.
- **Scaling past 1M QPS (Local + Global Hybrid):** For ultra-high-rate keys, each gateway requests small token leases (e.g., 50 tokens at a time) or syncs local counters asynchronously every 100–250 ms—trading tiny bounded overshoot (~2–5%) for sub-millisecond local checks.

### 3. Failure Mode: Fail-Open vs Fail-Closed
- **Public read / commercial tier API:** **Fail-open** with a conservative **in-process local fallback limiter** if Redis becomes unreachable, so a Redis outage does not take down the whole API.
- **Login brute-force, OTP SMS, or expensive AI/billing endpoints:** **Fail-closed** (or enforce strict minimal local cap) so an attacker cannot trigger a cache outage to bypass cost or credential guards.
- Return `Retry-After` alongside the emerging IETF draft `RateLimit` and `RateLimit-Policy` headers ([draft-ietf-httpapi-ratelimit-headers](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/)) with HTTP `429 Too Many Requests`.

*Hands-on lab:* Run `python3 300-systems/examples/rate_limiter_lab.py` and review [Rate Limiting](../architecture/architecture-rate-limiting.md).

---

## Blueprint 3: Global Real-Time Chat and Messaging

### 1. Requirements & Capacity Math
- **Core flows:** 1:1 and group chat (up to 500 members), delivery & read receipts, online presence, full multi-device history sync, end-to-end encryption (E2EE) compatible.
- **Scale:** `100M DAU`, `20M` peak concurrent online users, `50B` messages/day (`~580K writes/sec` avg, **`~2M writes/sec` peak**). Average message payload `200 bytes` → `10 TB/day`, `~3.6 PB/year`.
- **Real bottleneck:** Managing `20M` persistent **stateful** connections (at `~100K` sockets per tuned Linux gateway = `~200` WebSocket gateway hosts) AND surviving `2M writes/sec` append-heavy storage without B+Tree page-split stalls.

![Left: Stateful WebSocket chat gateway routing and partitioned message storage; Right: Hybrid social feed fan-out-on-write vs celebrity fan-out-on-read](../figures/chat-and-feed-fanout-architecture.png)

### 2. Ordering, Storage, and Delivery Flow
- **Message ordering:** Never trust client device clocks (phones drift by minutes or hours). Assign each message a server-generated 64-bit **[Snowflake ID](systems-glossary.md#snowflake-id)** or per-channel monotonic sequence number (`channel_id, message_seq`) backed by a [Hybrid Logical Clock](systems-glossary.md#hybrid-logical-clock-hlc). Clients deduplicate retries using a client-generated `client_msg_id` (UUIDv7).
- **Storage engine choice ([LSM-Tree](systems-glossary.md#lsm-tree-log-structured-merge-tree)):** Write-heavy, append-mostly chat workloads fit partitioned wide-column LSM stores (ScyllaDB / Cassandra, as documented by Discord) with partition key `(channel_id, bucket_day)` and clustering key `message_id DESC`. Adding `bucket_day` (e.g., 10-day buckets) bounds partition size so active mega-channels never grow unbounded partitions!
- **Live delivery flow (Alice → Bob):**
  1. Alice's phone sends message over persistent [WebSocket](systems-glossary.md#websocket) to `WS-Gateway-A`.
  2. `Chat-Service` persists the message to the channel partition and returns `SENT (server_msg_id)` to Alice.
  3. `Chat-Service` looks up Bob's active gateway in the **Session Registry** (Redis/consistent-hashed router: `user:bob -> WS-Gateway-B`).
  4. If online, `Chat-Service` pushes via internal gRPC / Redis Pub-Sub / NATS to `WS-Gateway-B` → Bob's socket; Bob ACKs receipt (`DELIVERED`).
  5. If offline, `Chat-Service` enqueues an async push notification (APNs / FCM) and stores nothing extra—when Bob reconnects, his device calls `GET /sync?after_seq=...` to catch up cleanly across all devices.
- **Presence scaling:** Do *not* broadcast online/offline heartbeats to all 500 friends every 10 seconds! Use lazy subscription (fetch presence only for visible conversations in the active viewport) + 30–60s debounced heartbeats so flaky subway elevators do not flap status constantly.

---

## Blueprint 4: Social News Feed and Hybrid Fan-Out Timeline

### 1. Requirements & Capacity Math
- **Core flows:** Users publish posts (text + media), follow other accounts, and load a ranked/chronological home timeline in `< 150 ms` `p99`.
- **Scale:** `100M DAU`, `50M` new posts/day (`~600 writes/sec` avg, `3K/sec` peak), `1B` feed reads/day (`~11.5K QPS` avg, **`50K QPS` peak**). Active users follow up to ~500 accounts; top 0.01% celebrities have **10M–100M followers**.
- **Real bottleneck:** The **celebrity fan-out asymmetry**.

### 2. Why Pure Push and Pure Pull Both Fail — The Hybrid Solution
- **Pure Fan-Out-on-Write (Push):** When any user posts, a worker pushes `post_id` into every follower's Redis sorted set (`ZADD feed:{follower_id} ts post_id`, capped at last 500 IDs). Feed reads take `< 5 ms` (`ZRANGE ... REV` + hydrate post objects). *Catastrophic failure:* When a celebrity with `50M` followers posts, writing `50M` Redis entries clogs the worker queue for minutes and creates huge feed lag!
- **Pure Fan-Out-on-Read (Pull):** Reading a feed queries the recent posts of all 500 followed accounts and merges them live. *Catastrophic failure:* `50K QPS` $\times$ hundreds of DB lookups melts the database and breaches the `150 ms` `p99` budget.
- **Production Hybrid Architecture (right panel of the diagram above):**
  1. **Normal authors (`< 50K` followers):** **Push** asynchronously via Kafka workers into active followers' Redis feed caches (skip inactive users who haven't opened the app in 14+ days; rebuild lazily if they return).
  2. **High-fan-out celebrities (`>= 50K` followers):** Do **not** push to followers! Store only in the celebrity's own `author_posts:{celebrity_id}` cache.
  3. **At read time:** Fetch the user's pre-materialized Redis timeline (~200 candidate IDs) **plus** pull recent posts from the handful (typically 3–15) of celebrities that user follows, merge, run the lightweight ranking/dedup pass, hydrate post metadata & media CDN URLs, and return a **[Cursor Pagination](systems-glossary.md#cursor-pagination-keyset-pagination)** token.

---

## Blueprint 5: Double-Entry Payment Ledger and Checkout Engine

### 1. Requirements & Core Invariants
- **Hard invariants (zero tolerance for violations):**
  1. **Zero double charges:** Retrying a checkout request after a client timeout must *never* charge the customer twice.
  2. **Conservation of money:** Every financial movement writes balanced immutable debits and credits summing strictly to zero (`SUM(debits) == SUM(credits)`). Balances are *never* blindly overwritten with `SET balance = balance - 49`.
  3. **Auditability & crash recovery:** Every state transition (`PENDING -> AUTHORIZED -> CAPTURED / FAILED`) survives process crashes, duplicate webhooks, and stale leader retries.

![Double-entry payment ledger with idempotency lock, transactional outbox, CDC relay, idempotent consumer, and fencing token protection](../figures/outbox-saga-idempotency-flow.png)

### 2. Data Model & Exact Execution Protocol
- **Core tables (PostgreSQL, `SERIALIZABLE` or row-locked `READ COMMITTED` + constraints):**
  - `idempotency_keys(merchant_id, key, request_hash, status, response_json, created_at, PRIMARY KEY (merchant_id, key))`
  - `ledger_entries(entry_id PK, tx_id, account_id, direction CHECK('DEBIT','CREDIT'), amount_cents > 0, currency, created_at)` — append-only, immutable!
  - `outbox_events(event_id PK, aggregate_id, event_type, payload_json, created_at)`
- **Step-by-step zero-double-charge flow:**
  1. Client generates a UUID `Idempotency-Key` before tapping Pay and sends it on the initial call and every retry.
  2. Inside Transaction 1, `Payment-Service` inserts `(merchant_id, key, request_hash, status='IN_PROGRESS')` against the composite `PRIMARY KEY (merchant_id, key)`. If the key already exists for that merchant:
     - Same payload & `COMPLETED` → return the stored `response_json` immediately without calling the card processor again.
     - Different payload (`request_hash` mismatch) → return `422 Unprocessable Entity` (client bug reusing a key for a different order).
     - Still `IN_PROGRESS` → return `409 Conflict` (`Retry-After: 1`).
  3. `Payment-Service` calls the external PSP (Stripe/Adyen) passing the **same** `Idempotency-Key` upstream.
  4. Inside Transaction 2, upon PSP response, `Payment-Service` atomically writes the balanced double-entry rows (`DEBIT customer_clearing 4900`, `CREDIT merchant_payable 4750`, `CREDIT platform_fee 150`), updates `idempotency_keys` to `COMPLETED`, and inserts a `PaymentCaptured` row into `outbox_events`.
  5. **What if the network drops at Step 3 (Ambiguous Outcome)?** Never blindly mark failed or refund! A background **Reconciliation Worker** (acquiring a lease with a monotonic **[Fencing Token](systems-glossary.md#fencing-token)** so zombie workers cannot overwrite newer state) polls the PSP's status endpoint by `Idempotency-Key` and reconciles against daily PSP settlement files.

*Hands-on lab:* Run `python3 300-systems/examples/outbox_idempotency_lab.py` to test double-entry balance checks, duplicate retry replay, outbox atomic publishing, and stale-leader fencing token rejection locally.

---

## Sources & Further Reading

- **[Stripe Engineering — Designing Robust and Predictable APIs with Idempotency](https://stripe.com/blog/idempotency)** — Production blueprint for atomic idempotency keys, request fingerprinting, and recovery points.
- **[Discord Engineering — How Discord Stores Trillions of Messages](https://discord.com/blog/how-discord-stores-trillions-of-messages)** — Real-world migration from MongoDB to Cassandra to ScyllaDB with request coalescing and bucketed partitions.
- **[Martin Kleppmann — Designing Data-Intensive Applications (1st ed.)](https://dataintensive.net/)** — Chapter 1 (hybrid social fan-out) and Chapters 7–11 (transactions, fencing tokens, outbox/CDC).

**Next chapter:** [System Design Blueprints — Part 2](system-design-blueprints-part2.md) covers Distributed Job Schedulers, Notification Pipelines, Search/Typeahead, Adaptive Video Streaming, and Multi-Region Active-Active DR.
