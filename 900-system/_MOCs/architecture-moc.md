---
title: "Architecture & System Design MOC"
created: 2025-11-24
modified: 2026-12-26
type: moc
status: published
lang: en
tags:
  - topic/architecture
  - topic/system-design
  - type/moc
  - navigation
related:
  - "../../300-systems/system-design/system-design-moc.md"
  - "../../300-systems/architecture/architecture-overview.md"
  - "../../400-ai-ml/ai-engineering-moc.md"
---

# Architecture & System Design MOC

Complete navigation map connecting top-down **System Design Blueprints** with the deep distributed-systems, API, caching, storage, and resilience building blocks in `300-systems/`.

---

## Start Here: System Design Track (Zero to Staff)

- [System Design & Distributed Systems MOC](../../300-systems/system-design/system-design-moc.md) — 7-stage curriculum, visual atlas, and runnable Python labs
- [How Modern Internet Systems Work](../../300-systems/system-design/how-modern-internet-systems-work.md) — End-to-end request anatomy from device tap to WAL commit and OTel traces
- [System Design Framework & Capacity Estimation](../../300-systems/system-design/system-design-framework-and-estimation.md) — 6-step method, back-of-the-envelope math, tail latency amplification, and Little's Law
- [System Design Blueprints — Part 1](../../300-systems/system-design/system-design-blueprints-part1.md) — URL Shortener, Distributed Rate Limiter, Real-Time Chat, Hybrid News Feed, Double-Entry Payment Ledger
- [System Design Blueprints — Part 2](../../300-systems/system-design/system-design-blueprints-part2.md) — Distributed Job Scheduler, Notification Pipeline, Search & Typeahead, Adaptive Video Streaming, Multi-Region DR
- [Systems Engineering Glossary (A–Z)](../../300-systems/system-design/systems-glossary.md) — 95 plain-English systems terms

---

## Core Architecture Building Blocks (`300-systems/architecture/`)

### System Boundaries & Evolution
- [Architecture Overview](../../300-systems/architecture/architecture-overview.md) — Quality scenarios, operation contracts, and SLIs/SLOs
- [Microservices vs Modular Monolith](../../300-systems/architecture/microservices-vs-monolith.md) — Capability, data ownership, and deployment boundaries
- [Dependency Injection Fundamentals](../../300-systems/architecture/dependency-injection-fundamentals.md) — Composition roots, lifetimes, and ownership
- [Technical Debt](../../300-systems/architecture/technical-debt.md) — Measuring, prioritizing, and safely paying down architectural debt

### APIs & Protocols
- [API Design](../../300-systems/architecture/api-design.md) — Contracts, idempotency, versioning, errors, and authorization boundaries
- [REST Deep Dive](../../300-systems/architecture/api-rest-deep-dive.md) — Resource semantics, conditional updates, ETags, cursor pagination
- [gRPC Deep Dive](../../300-systems/architecture/api-grpc-deep-dive.md) — Protocol Buffers, streaming modes, deadlines, internal RPC load balancing
- [GraphQL Deep Dive](../../300-systems/architecture/api-graphql-deep-dive.md) — Schema-first design, N+1 batching, depth/complexity limits, federation
- [Modern API Patterns](../../300-systems/architecture/api-modern-patterns.md) — API Gateways, BFF, Webhooks, tRPC

### Distributed Systems, Consensus & Events
- [Distributed Systems Core](../../300-systems/architecture/architecture-distributed-systems.md) — Partial failures, time, delivery ambiguity
- [CAP & Consistency Models](../../300-systems/architecture/distributed-systems-cap-consistency.md) — Linearizability, sequential, causal, read-your-writes
- [Consensus (Raft, Paxos, Fencing)](../../300-systems/architecture/distributed-systems-consensus.md) — Majority quorums, terms, stale-leader fencing
- [Quorums & Conflict Resolution](../../300-systems/architecture/distributed-systems-quorum-conflicts.md) — Leaderless quorums, version vectors, CRDTs
- [Distributed Transactions: 2PC vs Saga](../../300-systems/architecture/distributed-transactions-2pc-saga.md) — Atomic commitment, compensating actions, recovery journals
- [Event-Driven Architecture](../../300-systems/architecture/event-driven-architecture.md) — Kafka, Transactional Outbox, CDC, CloudEvents, DLQs

### Scaling, Caching, Traffic & Search
- [Caching Strategies](../../300-systems/architecture/caching-strategies.md) — Cache-aside, write-through/behind, Singleflight, TTL jitter
- [Rate Limiting](../../300-systems/architecture/architecture-rate-limiting.md) — Fixed window counterexample, Token Bucket, GCRA, Redis Lua atomicity
- [Resilience Patterns](../../300-systems/architecture/architecture-resilience-patterns.md) — Timeouts, retries with jitter, circuit breakers, bulkheads, load shedding
- [Performance Optimization](../../300-systems/architecture/performance-optimization.md) — Critical paths, queueing theory, tail latency, profiling
- [Search Systems](../../300-systems/architecture/architecture-search-systems.md) — Inverted indexes, BM25 ranking, freshness vs throughput

---

## Connected Tracks

- [Databases Overview](../../300-systems/databases/databases-overview.md) & [Database Internals](../../300-systems/databases/database-internals-complete.md)
- [Cloud Overview](../../300-systems/cloud/cloud-overview.md) & [Cloud Disaster Recovery](../../300-systems/cloud/cloud-disaster-recovery.md)
- [Security Overview](../../300-systems/security/security-overview.md) & [OWASP API Security](../../300-systems/security/security-api-protection.md)
- [AI System Design Blueprints](../../400-ai-ml/05-production/ai-system-design-blueprints.md)
- [System Design Interview Playbook](../_views/interview-bundles/interview-system-design.md)
