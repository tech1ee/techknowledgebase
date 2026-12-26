---
title: "System Design Framework & Back-of-the-Envelope Estimation"
created: 2026-12-26
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/system-design
  - topic/architecture
  - topic/performance
  - type/guide
  - level/intermediate
prerequisites:
  - "how-modern-internet-systems-work.md"
related:
  - "system-design-moc.md"
  - "systems-glossary.md"
  - "system-design-blueprints-part1.md"
  - "../architecture/performance-optimization.md"
  - "../architecture/architecture-resilience-patterns.md"
primary_sources:
  - title: "Jeffrey Dean & Luiz André Barroso — The Tail at Scale (CACM 2013)"
    url: "https://research.google/pubs/the-tail-at-scale/"
    accessed: "2026-12-26"
  - title: "Google SRE Book — Service Level Objectives & Load Balancing"
    url: "https://sre.google/sre-book/service-level-objectives/"
    accessed: "2026-12-26"
  - title: "Neil J. Gunther — The Universal Scalability Law"
    url: "https://www.perfdynamics.com/Manifesto/USLscalability.html"
    accessed: "2026-12-26"
  - title: "Martin Kleppmann — Designing Data-Intensive Applications (Chapter 1)"
    url: "https://dataintensive.net/"
    accessed: "2026-12-26"
---

# System Design Framework & Back-of-the-Envelope Estimation

A good system design starts with **constraints and arithmetic**, not with dropping Kafka and Kubernetes onto a whiteboard. Five minutes of back-of-the-envelope math tells you immediately whether your entire dataset fits on one 128 GB PostgreSQL server or demands 40 sharded nodes, and whether your bottleneck is disk IOPS, network bandwidth, tail latency, or lock contention.

This chapter gives you a repeatable **6-step design framework**, the exact formulas behind capacity sizing, and the queueing/tail-latency laws that explain why systems collapse suddenly at 85% utilization.

---

## The Repeatable 6-Step System Design Framework

Whether you are writing an RFC for production or working through a 45-minute Staff interview, follow the same disciplined progression so you never over-engineer or skip critical invariants:

```mermaid
flowchart LR
    S1["1. Clarify Scope & Invariants"] --> S2["2. Capacity & Bottleneck Math"]
    S2 --> S3["3. API & Data Model"]
    S3 --> S4["4. High-Level Architecture"]
    S4 --> S5["5. Deep Dive on Real Bottlenecks"]
    S5 --> S6["6. Failure Modes, Security & Ops"]
```

| Step | Time Share | Concrete Deliverable | Classic Mistake to Avoid |
|---|---:|---|---|
| **1. Scope & Non-Functional Requirements** | 10% | Top 3–4 user flows, consistency model (strong vs eventual), latency SLO (`p99`), availability target, durability (`RPO`/`RTO`), read/write ratio | Designing for 1 billion users when the prompt is an internal B2B workflow—or ignoring strong consistency for payments |
| **2. Capacity & Bottleneck Math** | 10% | Average & peak QPS, 5-year storage size, hot working-set RAM, ingress/egress Mbps, **one sentence naming the real bottleneck** | Computing 10 numbers and never using them to pick an architecture |
| **3. API Contracts & Data Model** | 15% | Endpoint signatures, pagination cursor, `Idempotency-Key`, primary keys, shard key, indexes | Designing tables *after* drawing boxes and discovering your shard key forces scatter-gather queries |
| **4. High-Level Architecture** | 20% | End-to-end read path and write path tracing a single request from edge to disk and back | Drawing arrows with no clear data ownership or missing the write/read split |
| **5. Deep Dive on Hard Problems** | 30% | Solving the 2–3 hardest domain bottlenecks (hot keys, celebrity fan-out, double-charge safety, replication lag, search freshness) | Spending 15 minutes explaining generic JWT login instead of the core system challenge |
| **6. Failures, Security & Operability** | 15% | What breaks if cache, DB primary, or a region dies; load shedding; multi-tenant authz; key metrics & alerts | Ending at the happy path with no failover or observability story |

---

## Back-of-the-Envelope Math Cheat Sheet

Memorize four tiny conversion anchors so you can compute orders of magnitude cleanly in your head:

| Anchor | Exact Value | Fast Mental Approximation |
|---|---:|---:|
| Seconds per day | `86,400` | `~10^5` (`86.4K`, or `100K` for quick bounds) |
| Seconds per month (30 days) | `2,592,000` | `~2.5 x 10^6` |
| Seconds per year | `31,536,000` | `~3.15 x 10^7` |
| Useful traffic shortcut | `1M requests / day` | `~11.6 QPS` average (`~35–60 QPS` peak) |
| Useful storage shortcut | `1M rows x 1 KB` | `1 GB` (`1B rows x 1 KB = 1 TB`) |

### The 5 Calculations Every Design Needs

1. **Average and Peak QPS:**
   $$\mathrm{QPS}_{\mathrm{avg}} = \frac{\mathrm{DAU} \times \text{actions per user per day}}{86400}, \qquad \mathrm{QPS}_{\mathrm{peak}} \approx 3 \text{ to } 5 \times \mathrm{QPS}_{\mathrm{avg}}$$
   *(Flash-sale, sports, or breaking-news workloads can spike `10x–50x`; always state your peak multiplier explicitly.)*

2. **Read vs Write QPS Split:**
   A `100:1` read-heavy workload (URL shortener, product catalog, social feed) is solved primarily by **caching, CDN, and read replicas**. A `1:1` or write-heavy workload (telemetry, chat, payment ledger, IoT) demands **partitioned write paths, LSM-trees or sharded primaries, and asynchronous ingestion**.

3. **5-Year Raw + Replicated Storage:**
   $$\text{Storage}_{\mathrm{total}} = \text{Writes/sec} \times \text{bytes/record} \times 3.15 \times 10^7 \times \text{years} \times \text{replication factor} \times \text{index overhead}$$
   *(Include `1.5x–2x` for B+Tree indexes + WAL + free space headroom, and `3x` if storing 3 replicas across AZs.)*

4. **Hot Working-Set RAM (Cache Sizing):**
   You rarely cache 100% of 5-year history. Estimate the **active working set** (for example, the last 24 hours of active records or top 20% hot items) and verify whether it fits in one 64 GB Redis node or requires a sharded cluster.

5. **Network Bandwidth (Ingress / Egress):**
   $$\text{Bandwidth (Mbps)} = \mathrm{QPS}_{\mathrm{peak}} \times \text{payload bytes} \times 8 / 10^6$$
   A single modern 10 Gbps NIC saturates around ~1,100 MB/s of payload after framing overhead. Video, image, and large JSON feeds hit egress bottlenecks long before CPU saturates—which immediately proves why a [CDN](systems-glossary.md#cdn-content-delivery-network) is mandatory.

<details>
<summary>Worked Example: Sizing a 50M-DAU Social App in 60 Seconds</summary>

Suppose **50M DAU**, each user loads their feed **10 times/day** (20 posts/feed, 1 KB JSON metadata + 200 KB average image) and publishes **0.2 posts/day**:

- **Write QPS:** $50 \times 10^6 \times 0.2 / 86400 \approx 116$ posts/sec average, $\approx 500$ posts/sec peak. *One well-tuned PostgreSQL primary handles 500 writes/sec comfortably—storage capacity and fan-out, not raw post-insert QPS, will drive sharding.*
- **Feed Read QPS:** $50 \times 10^6 \times 10 / 86400 \approx 5,787$ QPS average, $\approx 25,000$ QPS peak. *Too hot for uncached DB joins—needs Redis feed caches + read replicas.*
- **5-Year Metadata Storage:** $10^7$ posts/day $\times 1\text{ KB} \times 365 \times 5 \approx 18.25\text{ TB}$ raw ($\approx 82\text{–}110\text{ TB}$ with 3x replication and 1.5x–2x index/WAL overhead). *Exceeds a comfortable single-node SSD; plan range/hash sharding.*
- **Media Egress Bandwidth (images):** $25,000\text{ feeds/s} \times 5\text{ visible images} \times 200\text{ KB} = 25\text{ GB/s} = 200\text{ Gbps}$. *Impossible to serve straight from origin app servers—must go through Object Storage + CDN.*

</details>

---

## Tail Latency Amplification

Mean (`avg`) and median (`p50`) latency lie in distributed systems. When a user request fans out in parallel to $N$ independent backend shards or microservices and waits for **all $N$** to respond before rendering, the page is only as fast as the **slowest single shard**.

If each individual service call exceeds your target latency with probability $p$ (for example, $p = 0.01$ at the 99th percentile `p99`), the probability that *all $N$* finish fast is $(1 - p)^N$, so the probability that the user sees a slow request is:

$$P(\text{slow overall}) = 1 - (1 - p)^N$$

| Parallel Fan-Out ($N$) | Per-Call Slow Rate ($p = 0.01$) | User Requests Experiencing Slow Tail |
|---:|---:|---:|
| $N = 1$ | `1%` | `1.0%` |
| $N = 10$ | `1%` | `9.6%` |
| $N = 50$ | `1%` | **`39.5%`** |
| $N = 100$ | `1%` | **`63.4%`** |

At $N = 100$ shards, **nearly two out of every three users** hit a `p99` spike—even though every individual microservice dashboard looks "99% green"!

![Quantitative plot of tail latency amplification across parallel fan-out and M/M/1 queueing collapse as utilization approaches 100 percent](../figures/tail-latency-and-littles-law.png)

**How production systems fight tail latency (Jeff Dean & Luiz Barroso, *The Tail at Scale*):**
- **[Hedged Requests](systems-glossary.md#hedged-requests):** For idempotent reads, if replica A has not answered within the `p95` delay (e.g., 10 ms), send a second read to replica B and cancel the loser. Adds ~5% extra load while slashing `p99.9` latency dramatically.
- **Minimize fan-out:** Co-locate related data on the same shard key so 95% of queries touch **1 shard**, not 100.
- **Tight deadlines & partial degradation:** Enforce a propagating end-to-end deadline (`grpc-timeout`); if the "Related Recommendations" widget misses its 40 ms slice, render the core page without it.

---

## Little's Law and Queueing Collapse

Why does a service that runs smoothly at `60%` CPU suddenly jump from `20 ms` to `4,000 ms` and crash when traffic rises ~66% more (pushing utilization to `99.8%`)?

### Little's Law
For any stable system over a steady interval, average concurrency $L$ equals arrival rate $\lambda$ times average time spent in the system $W$:

$$L = \lambda W$$

*Concrete sizing example:* Your API processes $\lambda = 2,000$ requests/sec and each request holds a database connection for $W = 0.025\text{ s}$ (`25 ms`). Average concurrent DB connections needed is $L = 2000 \times 0.025 = 50$. If a slow query pushes $W$ from `25 ms` to `250 ms` (`10x`), concurrency explodes to $L = 500$—exhausting a 100-connection pool and queuing every subsequent request immediately!

### The M/M/1 Utilization Hockey Stick
In a classic single-queue model with utilization $\rho = \lambda / \mu$ (arrival rate divided by service capacity, where $\rho < 1$), expected total response time scales as:

$$E[T] = \frac{1}{\mu (1 - \rho)} = \frac{T_{\mathrm{service}}}{1 - \rho}$$

Look at the right panel of the figure above:
- At **50% utilization** ($\rho = 0.50$), latency is $2 \times T_{\mathrm{service}}$.
- At **80% utilization** ($\rho = 0.80$), latency is $5 \times T_{\mathrm{service}}$.
- At **95% utilization** ($\rho = 0.95$), latency is **$20 \times T_{\mathrm{service}}$**—and any 6% traffic blip pushes $\rho \ge 1$, creating an unbounded queue that eats all RAM and triggers OOM kills.

**Hard operational rule:** Target `50%–65%` steady-state utilization on latency-sensitive services, bound every internal queue explicitly, and shed excess traffic fast with HTTP `429`/`503` ([Admission Control](systems-glossary.md#admission-control)) rather than letting queues grow unbounded.

---

## Amdahl's Law and Universal Scalability

Adding more machines does not always speed up a system:

- **[Amdahl's Law](systems-glossary.md#amdahls-law):** If fraction $s$ of a workflow is strictly serial (e.g., acquiring a global sequence lock or writing to one hot DB row), speedup with $N$ workers is bounded by:
  $$S(N) = \frac{1}{s + (1 - s)/N} \le \frac{1}{s}$$
  If just `5%` of your checkout path serializes on one global counter, even 1,000 servers cap out at `20x` speedup.
- **Universal Scalability Law (Neil Gunther):** Real distributed systems are even harsher than Amdahl's Law because cross-node coherence traffic (cache invalidation, Raft replication, pairwise synchronization delay $\beta$) combines with serial lock contention ($\alpha$) to introduce **retrograde scaling**—adding more nodes past the peak actually makes throughput *drop*:
  $$C(N) = \frac{N}{1 + \alpha (N - 1) + \beta N (N - 1)}$$
  where $\alpha$ is serial queueing/lock contention and $\beta$ is cross-node coherence delay. This is why shared-nothing sharded cells scale cleanly while giant globally locked clusters collapse.

---

## Availability Nines and Error Budgets

| Availability Target | Allowed Downtime / Year | Allowed Downtime / Month (30d) | Typical Architectural Requirement |
|---|---:|---:|---|
| `99%` (two nines) | `3.65 days` | `7.2 hours` | Single region, automated backups, manual recovery |
| `99.9%` (three nines) | `8.77 hours` | `43.2 minutes` | Multi-AZ within one region, automated health checks & failover, rolling deploys |
| `99.95%` | `4.38 hours` | `21.6 minutes` | Multi-AZ + zero-downtime schema migrations + strict canary rollbacks |
| `99.99%` (four nines) | `52.6 minutes` | `4.32 minutes` | Multi-region failover, automated traffic drain, cell isolation, chaos testing |
| `99.999%` (five nines) | `5.26 minutes` | `25.9 seconds` | Multi-region active-active, zero human intervention on failover, formal control/data plane isolation |

**Serial dependency trap:** If your checkout flow *synchronously* requires 4 independent services each running at `99.9%` availability, combined availability drops to $0.999^4 \approx 0.996$ (`99.6%`, nearly **35 hours** of downtime/year!). Pushing non-critical steps to asynchronous queues or graceful fallbacks preserves your nines.

---

## Core Trade-Off Reference Table

| Architectural Decision | Option A | Option B | Deciding Signal |
|---|---|---|---|
| **Consistency** | Strong / Linearizable (PostgreSQL primary, Spanner, Raft) | Eventual (async replicas, Dynamo-style, caches) | Can a duplicate or stale read lose money, double-book inventory, or leak access? If yes → Strong |
| **Communication** | Synchronous (REST, gRPC) | Asynchronous (Kafka, SQS, Outbox) | Does the caller strictly need the result before answering the user? If no → Async |
| **Data Distribution** | Vertical scaling + read replicas | Horizontal sharding (hash / range / cell) | Does write QPS or dataset size exceed one large NVMe/RAM host? Scale up first, shard when proven |
| **Caching** | Cache-aside + TTL + Singleflight | Write-through / Materialized view | Read-heavy tolerance for bounded staleness vs strict read-after-write freshness |
| **Protocols** | HTTP/REST/JSON | gRPC/Protobuf · WebSocket · SSE | Public/browser interoperability (REST) vs high-QPS internal RPC (gRPC) vs server push (SSE) vs duplex chat (WebSocket) |

---

## Check Your Understanding

<details>
<summary>1. A search endpoint queries 30 independent index shards in parallel. Each shard has a 99% chance of answering in under 40 ms. What fraction of user searches will take longer than 40 ms?</summary>

Using $P(\text{slow}) = 1 - (1 - 0.01)^{30} = 1 - 0.99^{30} \approx 1 - 0.7397 = 0.260$ (`26.0%`). More than **1 in 4 searches** will miss the 40 ms latency target unless you reduce fan-out, use hedged reads, or return early once the top shards respond.

</details>

<details>
<summary>2. A payment worker pool handles 400 jobs/sec and each job takes 120 ms on average. What is the minimum concurrency needed just to keep up, and why would sizing the pool to exactly that number fail in production?</summary>

By Little's Law, $L = \lambda W = 400 \times 0.12 = 48$ concurrent workers at 100% utilization. Sizing the pool to exactly 48 gives $\rho = 1.0$, where any natural arrival burst or momentary slow downstream call causes queues and latency to shoot toward infinity. In production you provision headroom (e.g., 80–100 workers so steady $\rho \approx 0.50\text{–}0.60$) plus bounded queues and admission control.

</details>

---

## Sources & Further Reading

- **[Jeffrey Dean & Luiz André Barroso — The Tail at Scale (CACM 2013)](https://research.google/pubs/the-tail-at-scale/)** — Essential short paper on tail-latency amplification, hedged requests, tied requests, and micro-partitioning.
- **[Google SRE Book — Service Level Objectives](https://sre.google/sre-book/service-level-objectives/)** — Formal definitions of SLI, SLO, SLA, and error budgets.
- **[Neil J. Gunther — Universal Scalability Law](https://www.perfdynamics.com/Manifesto/USLscalability.html)** — Mathematical model showing why cross-node coherence degrades throughput beyond a peak.

**Next chapter:** Apply this framework to 5 canonical production architectures in [System Design Blueprints — Part 1](system-design-blueprints-part1.md).
