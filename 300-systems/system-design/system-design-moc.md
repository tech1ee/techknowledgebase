---
title: "System Design & Distributed Systems: Zero to Staff Engineer"
created: 2026-12-26
modified: 2026-12-26
type: moc
status: published
lang: en
tags:
  - topic/system-design
  - topic/architecture
  - topic/distributed-systems
  - type/moc
  - level/beginner
prerequisites: []
related:
  - "../architecture/architecture-overview.md"
  - "../../400-ai-ml/ai-engineering-moc.md"
  - "../../900-system/Home.md"
primary_sources:
  - title: "Martin Kleppmann — Designing Data-Intensive Applications"
    url: "https://dataintensive.net/"
    accessed: "2026-12-26"
  - title: "Google SRE Book — Site Reliability Engineering"
    url: "https://sre.google/sre-book/table-of-contents/"
    accessed: "2026-12-26"
  - title: "The Amazon Builders' Library"
    url: "https://aws.amazon.com/builders-library/"
    accessed: "2026-12-26"
  - title: "Jeffrey Dean & Luiz André Barroso — The Tail at Scale (CACM 2013)"
    url: "https://research.google/pubs/the-tail-at-scale/"
    accessed: "2026-12-26"
---

# System Design & Distributed Systems: Zero to Staff Engineer

**System design** is the engineering discipline of turning product requirements—such as *"send a message across the world in under 200 ms"* or *"charge a credit card exactly once even when servers crash"*—into concrete, reliable, cost-bounded software architectures. Instead of memorizing isolated buzzwords, this curriculum starts with **one real user action** and peels back every layer of the stack down to packets, disk pages, consensus logs, cloud blast-radius cells, and security boundaries.

![Conceptual cutaway of a modern global internet system from storage engines and load balancers up to edge relays](../figures/systems-architecture-cutaway-hero.jpg)

> **New to system design?** Read [How Modern Internet Systems Work](how-modern-internet-systems-work.md) first, keep the [Systems Engineering Glossary](systems-glossary.md) open whenever a term is unfamiliar, and follow the 7-stage path below in order. Every chapter works natively on both GitHub and Obsidian.

---

## The Recurring Architecture Backbone

Every distributed web, mobile, and AI backend shares the same seven control and data layers. Each stage of this curriculum zooms into one layer of this diagram:

![End-to-end internet request lifecycle from user device through DNS, CDN, load balancers, stateless services, storage, and observability](../figures/internet-request-lifecycle.png)

*Interactive quick-reference view (same flow, simplified):*

```mermaid
flowchart LR
    U["User Device"] --> E["Edge: DNS, Anycast, CDN, WAF"]
    E --> G["Ingress: L4/L7 LB & API Gateway"]
    G --> S["Stateless Services & Workers"]
    S --> C["Caches & Rate Limiters"]
    S --> D["Authoritative Storage: SQL, NoSQL, Object"]
    S --> Q["Event Log & Async Queues"]
    Q --> S
    G -.-> O["Observability: Traces, Metrics, Logs"]
    S -.-> O
    D -.-> O
```

**Beginner legend:** Rectangles = active subsystems · Solid arrows = request, state, or event flow · Dashed arrows = telemetry (OpenTelemetry traces, metrics, and logs) collected out-of-band so engineers can see latency and errors without blocking user traffic.

---

## 7-Stage Learning Path (Zero to Staff / Principal)

### Stage 0 — Start Here: From One Tap to Global Infrastructure
Understand the complete lifecycle of an internet request and master the vocabulary used across every backend, cloud, and interview conversation.

1. [How Modern Internet Systems Work](how-modern-internet-systems-work.md) — Trace a single button tap across DNS, Anycast, CDN, TLS 1.3, QUIC, L4/L7 load balancers, API gateways, caches, databases, and queues, with realistic 2026 latency budgets.
2. [System Design Framework & Capacity Estimation](system-design-framework-and-estimation.md) — Repeatable 6-step design method, back-of-the-envelope QPS/storage/bandwidth math, Little's Law, and why tail latency (`p99`) explodes under fan-out.
3. [Systems Engineering Glossary](systems-glossary.md) — Plain-English A–Z dictionary (95 core terms) linked directly into every deep-dive chapter.

### Stage 1 — Networking, Protocols & API Contracts
Learn how bytes travel reliably across hostile networks and how services define clean, backward-compatible contracts.

1. [Networking Overview](../networking/01-fundamentals/networking-overview.md) & [DNS and TLS](../networking/02-protocols/network-dns-tls.md)
2. [HTTP Evolution (HTTP/1.1 → HTTP/2 → HTTP/3 QUIC)](../networking/02-protocols/network-http-evolution.md) & [Real-Time Protocols (WebSockets, SSE, WebRTC)](../networking/02-protocols/network-realtime-protocols.md)
3. [API Design](../architecture/api-design.md), [REST Deep Dive](../architecture/api-rest-deep-dive.md), [gRPC Deep Dive](../architecture/api-grpc-deep-dive.md), [GraphQL Deep Dive](../architecture/api-graphql-deep-dive.md), and [Modern API Patterns](../architecture/api-modern-patterns.md)

### Stage 2 — Storage Engines, Transactions & Sharding
Understand what actually happens on NVMe SSDs and RAM when a database commits a row, builds an index, or splits across 100 machines.

1. [Databases Overview](../databases/databases-overview.md) & [Database Internals (Pages, B+Trees, LSM-Trees, WAL)](../databases/database-internals-complete.md)
2. [Transactions & ACID Isolation Levels](../databases/databases-transactions-acid.md)
3. [Replication & Sharding (Consistent Hashing, Hot Keys)](../databases/databases-replication-sharding.md)
4. [SQL vs NoSQL Selection](../databases/databases-nosql-comparison.md), [Cloud Databases](../databases/cloud-databases-complete.md), and [Backup & Recovery](../databases/databases-backup-recovery.md)

### Stage 3 — Caching, Traffic Control & Resilience
Keep systems fast under 100x read bursts and stop cascading failures before one slow dependency takes down the entire product.

1. [Caching Strategies & Stampede Defense](../architecture/caching-strategies.md)
2. [Rate Limiting: Token Bucket, GCRA, Sliding Windows & Distributed Admission](../architecture/architecture-rate-limiting.md)
3. [Resilience Patterns: Timeouts, Retries with Jitter, Circuit Breakers & Bulkheads](../architecture/architecture-resilience-patterns.md)
4. [Performance Optimization & Bottleneck Profiling](../architecture/performance-optimization.md)
5. [Search Systems & Inverted Indexes](../architecture/architecture-search-systems.md)

### Stage 4 — Distributed Systems, Consensus & Event-Driven Workflows
Handle partial failures, network partitions, duplicate messages, and cross-service money or inventory state without corrupting data.

1. [Architecture Overview](../architecture/architecture-overview.md) & [Microservices vs Modular Monolith](../architecture/microservices-vs-monolith.md)
2. [Distributed Systems Core](../architecture/architecture-distributed-systems.md) & [CAP & Consistency Models](../architecture/distributed-systems-cap-consistency.md)
3. [Consensus (Raft, Paxos, Fencing Tokens)](../architecture/distributed-systems-consensus.md) & [Quorums & Conflict Resolution](../architecture/distributed-systems-quorum-conflicts.md)
4. [Event-Driven Architecture (Kafka, Outbox, CDC)](../architecture/event-driven-architecture.md) & [Distributed Transactions (2PC vs Saga)](../architecture/distributed-transactions-2pc-saga.md)

### Stage 5 — Cloud Architecture, Security & Production Operations
Turn whiteboard designs into multi-region, blast-radius-isolated, secure, and observable cloud infrastructure.

1. [Cloud Overview](../cloud/cloud-overview.md), [Cloud Platforms Essentials](../cloud/cloud-platforms-essentials.md), [AWS Core Services](../cloud/cloud-aws-core-services.md), and [GCP Core Services](../cloud/cloud-gcp-core-services.md)
2. [Serverless Patterns](../cloud/cloud-serverless-patterns.md), [Cloud Networking & Zero-Trust Security](../cloud/cloud-networking-security.md), and [Disaster Recovery & Multi-Region Failover](../cloud/cloud-disaster-recovery.md)
3. [Kubernetes Basics](../devops/kubernetes-basics.md), [Kubernetes Advanced](../devops/kubernetes-advanced.md), [Observability](../devops/observability.md), and [Incident Management](../devops/devops-incident-management.md)
4. [Security Overview](../security/security-overview.md), [OWASP Web Top 10 (2025)](../security/web-security-owasp.md), [OWASP API Security](../security/security-api-protection.md), [Secrets & Workload Identity](../security/security-secrets-management.md), [Threat Modeling](../security/threat-modeling.md), and [Security Incident Response (NIST SP 800-61r3)](../security/security-incident-response.md)

### Stage 6 — End-to-End System Design Blueprints & Runnable Labs
Synthesize every layer into 10 complete production designs and test core algorithms locally with zero external dependencies.

1. [System Design Blueprints — Part 1: Core Web, Real-Time & Financial Systems](system-design-blueprints-part1.md) — URL Shortener, Distributed Rate Limiter, Global Chat (WhatsApp/Slack), Hybrid Social News Feed, Double-Entry Payment Ledger.
2. [System Design Blueprints — Part 2: Scale, Media, Search & Multi-Region Systems](system-design-blueprints-part2.md) — Distributed Job Scheduler, Notification Pipeline, Low-Latency Typeahead Search, Adaptive Video Streaming, Multi-Region Active-Active DR.
3. [AI System Design Blueprints](../../400-ai-ml/05-production/ai-system-design-blueprints.md) — Apply these exact systems laws to Enterprise RAG, Sandboxed Coding Agents, Real-Time Voice AI, and Disaggregated GPU Inference.

---

## Visual Reference Atlas (`300-systems/figures/`)

| Visual | Concept Illustrated | Primary Chapter |
|---|---|---|
| [systems-architecture-cutaway-hero.jpg](../figures/systems-architecture-cutaway-hero.jpg) | Conceptual stacked layers of global internet infrastructure | [System Design MOC](system-design-moc.md) |
| [internet-request-lifecycle.png](../figures/internet-request-lifecycle.png) | Full request path from device to storage & observability | [How Modern Internet Systems Work](how-modern-internet-systems-work.md) |
| [tail-latency-and-littles-law.png](../figures/tail-latency-and-littles-law.png) | Exact fan-out `p99` amplification & M/M/1 queueing hockey stick | [Framework & Capacity Estimation](system-design-framework-and-estimation.md) |
| [storage-engines-btree-vs-lsm.png](../figures/storage-engines-btree-vs-lsm.png) | B+Tree page updates + WAL vs LSM MemTable, SSTables & compaction | [Database Internals](../databases/database-internals-complete.md) |
| [consistent-hashing-and-sharding.png](../figures/consistent-hashing-and-sharding.png) | Consistent hash ring with virtual nodes & minimal rebalance movement | [Replication & Sharding](../databases/databases-replication-sharding.md) |
| [replication-raft-and-quorums.png](../figures/replication-raft-and-quorums.png) | Raft leader election, commit index, and strict quorum overlap | [Consensus](../architecture/distributed-systems-consensus.md) |
| [caching-and-stampede-defense.png](../figures/caching-and-stampede-defense.png) | Cache patterns + Singleflight coalescing & probabilistic early expiry | [Caching Strategies](../architecture/caching-strategies.md) |
| [rate-limiter-algorithms-comparison.png](../figures/rate-limiter-algorithms-comparison.png) | Fixed Window boundary spike vs Token Bucket vs GCRA pacing | [Rate Limiting](../architecture/architecture-rate-limiting.md) |
| [outbox-saga-idempotency-flow.png](../figures/outbox-saga-idempotency-flow.png) | Double-entry ledger, transactional outbox, CDC & fencing tokens | [Blueprints Part 1](system-design-blueprints-part1.md) |
| [chat-and-feed-fanout-architecture.png](../figures/chat-and-feed-fanout-architecture.png) | WebSocket chat routing vs hybrid celebrity feed fan-out | [Blueprints Part 1](system-design-blueprints-part1.md) |
| [multi-region-cell-failover.png](../figures/multi-region-cell-failover.png) | Cell-based blast-radius isolation & multi-region DR topology | [Blueprints Part 2](system-design-blueprints-part2.md) |

---

## Runnable Local Labs (`300-systems/examples/`)

Every lab runs offline with standard Python 3.11+ and ships with automated unit tests proving the underlying system invariant:

| Lab | Invariant Demonstrated | Run Command |
|---|---|---|
| [consistent_hash_ring_lab.py](../examples/consistent_hash_ring_lab.py) | Adding 1 node to $N$ moves $\approx 1/(N+1)$ of keys; virtual nodes cut shard skew | `python3 300-systems/examples/consistent_hash_ring_lab.py` |
| [rate_limiter_lab.py](../examples/rate_limiter_lab.py) | Fixed-window `2x` boundary spike counterexample vs Token Bucket & GCRA pacing | `python3 300-systems/examples/rate_limiter_lab.py` |
| [outbox_idempotency_lab.py](../examples/outbox_idempotency_lab.py) | Double-entry payment invariant, duplicate-retry safety, and stale-leader fencing | `python3 300-systems/examples/outbox_idempotency_lab.py` |

Run all systems lab tests together:

```bash
python3 -m unittest discover -s 300-systems/examples -p 'test_*.py' -v
```
