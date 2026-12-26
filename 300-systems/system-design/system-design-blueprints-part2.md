---
title: "System Design Blueprints — Part 2: Scale, Media, Search & Multi-Region Systems"
created: 2026-12-26
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/system-design
  - topic/architecture
  - topic/cloud
  - type/guide
  - level/advanced
prerequisites:
  - "system-design-blueprints-part1.md"
related:
  - "system-design-moc.md"
  - "systems-glossary.md"
  - "../cloud/cloud-disaster-recovery.md"
  - "../architecture/architecture-search-systems.md"
  - "../architecture/distributed-systems-consensus.md"
primary_sources:
  - title: "The Amazon Builders' Library — Avoiding overload in distributed systems by putting the smaller service in control"
    url: "https://aws.amazon.com/builders-library/avoiding-overload-in-distributed-systems-by-putting-the-smaller-service-in-control/"
    accessed: "2026-12-26"
  - title: "AWS Well-Architected — Reducing the Scope of Impact with Cell-Based Architecture"
    url: "https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html"
    accessed: "2026-12-26"
  - title: "IETF RFC 8216 — HTTP Live Streaming (HLS)"
    url: "https://www.rfc-editor.org/rfc/rfc8216"
    accessed: "2026-12-26"
  - title: "Temporal Documentation — Durable Execution Architecture"
    url: "https://docs.temporal.io/evaluate/understanding-temporal"
    accessed: "2026-12-26"
---

# System Design Blueprints — Part 2: Scale, Media, Search & Multi-Region Systems

Part 2 extends our architecture repertoire from request-response web apps into **long-running distributed workflows, multi-channel fan-out, sub-50 ms search, terabit media delivery, and multi-region survival**.

**Blueprints in Part 2:**
6. [Distributed Job Scheduler and Reliable Workflow Engine](#blueprint-6-distributed-job-scheduler-and-reliable-workflow-engine) — lease claiming, fencing tokens, DAG retries, durable execution
7. [Multi-Channel Notification and Alerting Pipeline](#blueprint-7-multi-channel-notification-and-alerting-pipeline) — priority lanes, rate/fatigue caps, provider failover, dedup
8. [Low-Latency Search and Typeahead Autocomplete](#blueprint-8-low-latency-search-and-typeahead-autocomplete) — Trie/FST vs inverted index, sharding, freshness vs throughput
9. [Adaptive Video Streaming and Upload Pipeline (YouTube / Netflix Scale)](#blueprint-9-adaptive-video-streaming-and-upload-pipeline) — chunked uploads, DAG transcoding, HLS/DASH ABR, origin shields
10. [Multi-Region Active-Active and Disaster Recovery](#blueprint-10-multi-region-active-active-and-disaster-recovery) — cell isolation, RPO/RTO budgets, split-brain prevention

---

## Blueprint 6: Distributed Job Scheduler and Reliable Workflow Engine

### 1. Requirements & Capacity Math
- **Core flows:** Schedule one-shot delayed jobs (`run_at`), recurring cron jobs, and multi-step DAG workflows (e.g., billing renewals, video encoding, AI agent batch jobs) with at-least-once execution, retries, and visibility into failures.
- **Scale:** `10M` active recurring schedules, `100K` job executions/sec at top-of-the-hour cron spikes (`00:00:00 UTC` thundering herd!), sub-second schedule drift `p99`.
- **Real bottleneck:** Preventing **cron-minute stampedes** and **zombie workers** (a worker whose heartbeat froze during a GC pause executing the same job concurrently with its replacement).

### 2. Time-Bucketed Partitioning & Lease Claiming

```mermaid
flowchart LR
    API["Schedule API"] --> DB[("Time-Bucketed Jobs DB<br/>PK: (shard, run_minute)")]
    Poller["Partitioned Dispatchers"] -->|Claim Batch + Lease| DB
    Poller --> Q["Partitioned Queue (Kafka / SQS)"]
    Q --> W["Stateless Workers"]
    W -->|Heartbeat + Fencing Token| DB
    W -->|Exhausted Retries| DLQ["Dead-Letter Queue & Alerts"]
```

- **Why `SELECT ... WHERE run_at <= NOW()` melts at scale:** Scanning a single table sorted only by `run_at` creates a hot index edge and lock contention across dispatchers. Partition schedules into `(shard_id, run_bucket_minute)` buckets (e.g., 64 shards per minute) and assign shards to dispatchers via consistent hashing or lease ownership.
- **Safe atomic claiming:** In SQL (PostgreSQL), dispatchers claim due work without blocking each other using `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 100`, immediately setting `status = 'LEASED'`, `lease_expires_at = NOW() + 60s`, and incrementing a monotonic `attempt_epoch` (**[Fencing Token](systems-glossary.md#fencing-token)**).
- **Jittering cron storms:** Add deterministic hash-based jitter (`hash(job_id) % 55s`) for non-exact recurring jobs so 5 million daily billing jobs do not all ignite at `00:00:00.000`.
- **Long-running DAGs (Durable Execution):** For multi-step workflows that sleep for days or call unreliable APIs (like Temporal), persist an append-only **workflow history event log** per execution. If a worker crashes on step 4 of 6, a fresh worker loads the persisted event history from the workflow service and replays it deterministically to rebuild in-memory state—skipping already-recorded results of steps 1–3—and resumes cleanly at step 4.

---

## Blueprint 7: Multi-Channel Notification and Alerting Pipeline

### 1. Requirements & Capacity Math
- **Core flows:** Deliver transactional OTP codes (`< 2s` `p99`), account security alerts, and bulk marketing campaigns across Push (APNs/FCM), SMS (Twilio/Vonage), Email (SES/Postmark), and In-App feeds.
- **Scale:** `500M` notifications/day (`~5.8K/sec` avg, `~100K/sec` during flash-sale or breaking-news campaigns).
- **Real bottleneck:** **Priority inversion**—if a 20M-user marketing blast sits ahead of 2FA login OTP codes in the same queue, users get locked out of their accounts for 30 minutes!

### 2. Priority Lanes, Fatigue Caps, and Provider Failover
1. **Strict Priority Queue Isolation ([Bulkheads](systems-glossary.md#bulkhead)):** Never mix transactional and marketing traffic in one topic. Maintain dedicated Kafka topics / queues and dedicated worker pools for:
   - `P0 Critical` (2FA OTP, fraud alerts, password resets — `< 2s` SLO)
   - `P1 Transactional` (order receipts, chat pushes — `< 15s` SLO)
   - `P2 Bulk / Marketing` (digest emails, promos — throttled, pausable)
2. **Pre-send Policy Gate (before hitting paid SMS/Email APIs):**
   - **Deduplication:** Reject duplicate `notification_id` keys within a 24h Redis/DB window so upstream retries never double-text a customer.
   - **User Preferences & Quiet Hours:** Respect opt-outs, channel preferences, and local timezone quiet hours (bypassed only for `P0` security alerts).
   - **Per-user Fatigue Cap:** Sliding-window counter capping non-critical pushes (e.g., max 3 marketing pushes/day) to protect retention and avoid Apple/Google throttling.
3. **Multi-Provider Circuit Breaker:** Wrap SMS and email vendors behind a unified adapter with live delivery-rate telemetry (`delivery receipts / sent`). If SMS Provider A's success rate drops below 92% in a country code, automatically shift traffic to Provider B.

---

## Blueprint 8: Low-Latency Search and Typeahead Autocomplete

### 1. Requirements & Capacity Math
- **Core flows:** As a user types `sys...` in a search box, return top-10 ranked suggestions in **`< 50 ms` `p99`** on every keystroke; on Enter, run full-text + filtered ranking across `100M` documents in `< 150 ms`.
- **Scale:** `50M DAU`, `5` searches/day, `6` keystrokes per search → `1.5B` typeahead calls/day (`~17K QPS` avg, **`80K QPS` peak**).
- **Real bottleneck:** Keystroke fan-out load and keeping prefix lookups inside single-digit milliseconds without re-sorting millions of candidates per keystroke.

### 2. Two Distinct Data Structures for Two Distinct Jobs
- **Typeahead Autocomplete (Prefix → Top-K Queries):**
  - Store a memory-resident **Trie** or **Finite State Transducer (FST)** where every prefix node pre-caches its **Top-10 highest-scored completions** (so looking up `"sys"` is an $O(L)$ pointer walk of 3 characters with **zero** subtree scanning!).
  - **Offline refresh pipeline:** Do *not* mutate the live serving trie on every single user search! Aggregate query logs hourly/daily with exponential time decay (so trending queries rise smoothly), rebuild the immutable trie snapshot offline, and atomically hot-swap it into RAM across edge/regional read replicas.
  - **Client-side relief:** Debounce keystrokes (`100–150 ms`), cache prefix results locally in the browser/app, and leverage CDN caching for popular 1–3 character prefixes (`a`–`zzz`).
- **Full-Text Search (Enter Key → Ranked Documents):**
  - Partition an **[Inverted Index](systems-glossary.md#inverted-index)** (OpenSearch / Elasticsearch / Vespa) by document hash across shards.
  - Route queries through a coordinator using **BM25** lexical scoring + optional dense vector hybrid retrieval ([Retrieval & RAG Foundations](../../400-ai-ml/02-core-skills/retrieval-and-rag-foundations.md)), pre-filtering tenant/category ACLs *before* scoring, and using `search_after` cursor pagination instead of deep `from/size` offsets.
  - Keep near-real-time freshness (`1–5s`) by streaming DB updates via [CDC](systems-glossary.md#change-data-capture-cdc) → Kafka → bulk index writers, cleanly decoupled from primary OLTP writes.

---

## Blueprint 9: Adaptive Video Streaming and Upload Pipeline

### 1. Requirements & Capacity Math
- **Core flows:** Creators upload raw video files up to 20 GB; viewers globally stream smoothly across 4G phones and 4K TVs with `< 2s` startup time and minimal rebuffering.
- **Scale:** `500K` uploads/day (average `300 MB` raw = `150 TB/day` ingress); `50M` concurrent evening viewers averaging `5 Mbps` = **`250 Tbps` global egress**!
- **Real bottleneck:** Egress bandwidth (250 Tbps cannot leave any single cloud region) and CPU/GPU transcoding cost across codecs (`H.264`, `HEVC`, `AV1`) and resolutions.

### 2. Chunked Upload, DAG Transcoding, and Multi-Tier CDN

```mermaid
flowchart LR
    Creator["Creator App"] -->|Direct Signed Chunk Upload| Raw[("Object Storage Raw")]
    Raw -->|Event| DAG["DAG Transcode Workers<br/>Split -> Encode Ladder -> Package"]
    DAG --> Enc[("Object Storage HLS/DASH")]
    Enc --> Shield["CDN Origin Shield"]
    Shield --> Edge["Global Edge PoPs / ISP Open-Connect"]
    Edge -->|ABR 2-6s Segments| Viewer["Video Player"]
```

- **Upload path (never proxy 20 GB through API servers!):**
  1. API returns a short-lived **pre-signed multipart upload URL** directly to Object Storage (S3/GCS).
  2. Client splits the file into `8–16 MB` chunks with SHA-256 checksums, uploading in parallel with resumable retry on flaky Wi-Fi.
- **Parallel DAG Transcoding Pipeline:**
  1. **GOP Split:** Split the uploaded video at keyframe boundaries into independent 4-second chunks so a 60-minute 4K video encodes across 90 parallel workers in ~2 minutes instead of 2 hours on one box.
  2. **ABR Ladder & Codecs:** Encode popular videos into a full [Adaptive Bitrate](systems-glossary.md#adaptive-bitrate-streaming-abr) ladder (`360p` to `4K`, `H.264` + `AV1`) and package into **HLS** (RFC 8216) / **MPEG-DASH** manifests (`.m3u8` / `.mpd`) + short immutable `.m4s` segments. For long-tail videos with `< 50` views, encode only `360p`/`720p` upfront and encode `4K/AV1` lazily *only if* view velocity crosses a threshold—cutting compute spend by 60%+.
- **Playback path:**
  - Immutable `.m4s` segment filenames include a content hash (`Cache-Control: public, max-age=31536000, immutable`).
  - Global **CDN Edge PoPs** (plus ISP-embedded edge appliances like Netflix Open Connect for mega-scale) serve >95% of bytes locally.
  - A regional **[Origin Shield](systems-glossary.md#origin-shield)** collapses cache misses from 200 edge PoPs into a single fetch from Object Storage, eliminating origin egress bills and thundering herds.

---

## Blueprint 10: Multi-Region Active-Active and Disaster Recovery

### 1. Requirements & Core Realities
- **Core goal:** Survive the complete loss of an entire cloud region (power, DNS control plane, bad global config push, or submarine fiber cut) while meeting strict **[RPO & RTO](systems-glossary.md#rpo--rto)** targets and keeping global user latency under `100 ms`.
- **Hard truth:** Simply deploying the same service into `us-east-1` and `eu-central-1` with a shared global database or shared global config pipeline does **not** make you resilient—one corrupt config push or schema migration still kills both regions simultaneously!

![Cell-based architecture isolating blast radius inside each region with global traffic routing, active-active vs active-passive data tiers, and RPO/RTO boundaries](../figures/multi-region-cell-failover.png)

### 2. Blast-Radius Isolation via Cells + Explicit Consistency Tiers
1. **[Cell-Based Architecture](systems-glossary.md#cell-based-architecture):** Inside every region, partition tenants into independent, fixed-size **cells** (e.g., 10,000 accounts per cell), each owning its own compute, cache, queue, and database shard. Deploy code and config changes to **1 canary cell first**, verify metrics, then roll out wave by wave across cells and regions. A bad release hurts at most 1% of users instead of 100%.
2. **Keep the Thin Routing Layer Rock-Solid (Data Plane Isolation):** Place a stateless, ultra-simple **Global Traffic Manager / Cell Router** (Anycast / GeoDNS + signed tenant-to-cell mapping cached locally) in front. Never let the data plane depend synchronously on the control plane!
3. **Match Replication Strategy to Each Data Tier (never one-size-fits-all):**

| Data Tier | Strategy | Typical RPO / RTO | Example |
|---|---|---|---|
| **Static assets, catalogs, sessions** | Async multi-region replication + regional cache | `RPO ~1–5s` / `RTO < 30s` | Product pages, user preferences |
| **User-owned regional state (home-region pinned)** | Primary in user's home region (e.g., EU users pinned to Frankfurt for GDPR + low latency) + async cross-region standby | `RPO ~1–10s` / `RTO ~1–5 min` | Chats, SaaS workspaces, CRM records |
| **Global financial / inventory invariants** | Globally distributed consensus SQL (Cloud Spanner / CockroachDB / Aurora DSQL) or regional primary with explicit failover fencing | **`RPO = 0`** / `RTO < 60s` | Payment ledger, seat inventory, auth credentials |

4. **Preventing Split-Brain on Failover:** Before promoting Region B's async database replica to primary during a Region A blackout, **fence off Region A first** (drain BGP/DNS ingress, revoke Region A writer credentials/leases) so a "recovered" Region A cannot silently accept conflicting writes alongside Region B.
5. **Untested DR Is Not DR:** Run scheduled quarterly **region evacuation drills** (shifting 100% of live traffic out of a region for 30 minutes) to expose hidden cross-region dependencies, cold caches, and auto-scaling quota limits *before* a real disaster hits.

---

## Check Your Understanding

<details>
<summary>1. In the Notification Pipeline (Blueprint 7), why can a single FIFO queue cause login failures during a holiday email campaign, even if workers auto-scale?</summary>

A single FIFO queue suffers from **head-of-line priority inversion**: millions of queued marketing messages sit ahead of real-time 2FA login OTP codes. Even with autoscaling (which takes 30–120 seconds to boot pods and often hits downstream provider rate limits), `P0` login OTPs wait behind `P2` marketing traffic and expire before reaching users. Dedicated `P0 / P1 / P2` topics and isolated worker pools prevent bulk workloads from ever delaying critical alerts.

</details>

<details>
<summary>2. Why does a high-scale video platform encode long-tail uploads into 360p/720p first and defer 4K/AV1 encoding until views rise?</summary>

Most user-generated videos receive very few views, yet `4K` and `AV1` encoding consumes an order of magnitude more CPU/GPU time and storage than `720p H.264`. Tiered, view-triggered encoding gives every upload fast publish-to-playback time while concentrating expensive high-bitrate transcoding strictly on the small fraction of videos driving >90% of global watch hours.

</details>

---

## Sources & Further Reading

- **[AWS Well-Architected — Reducing the Scope of Impact with Cell-Based Architecture](https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html)** — Canonical reference on cell sizing, thin routing layers, and wave-based blast-radius control.
- **[Temporal — Understanding Durable Execution](https://docs.temporal.io/evaluate/understanding-temporal)** — Clear explanation of deterministic event-history replay for crash-proof long-running workflows.
- **[IETF RFC 8216 — HTTP Live Streaming (HLS)](https://www.rfc-editor.org/rfc/rfc8216)** — Official playlist and segmented adaptive streaming specification.
- **[AI System Design Blueprints](../../400-ai-ml/05-production/ai-system-design-blueprints.md)** — See how these exact patterns apply to RAG, coding agents, real-time voice AI, and GPU clusters.

**Next step:** Explore [Cloud Disaster Recovery](../cloud/cloud-disaster-recovery.md) or run the interactive Python labs in [System Design MOC](system-design-moc.md#runnable-local-labs-300-systemsexamples).
