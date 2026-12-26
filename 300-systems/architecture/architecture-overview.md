---
title: "Software Architecture: A Connected Learning Map"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: moc
status: published
tags:
  - topic/architecture
  - system-design
  - distributed-systems
  - type/moc
  - level/beginner
related:
  - "../../100-foundations/programming/programming-overview.md"
  - "../cloud/cloud-overview.md"
  - "../databases/databases-overview.md"
  - "../../400-ai-ml/ai-engineering-moc.md"
---

# Software Architecture: A Connected Learning Map

Software architecture connects a system's responsibilities to the structures and decisions that make its behavior possible. Those structures include modules, runtime processes, data ownership, deployment boundaries and operational responsibilities. A diagram of services is one view of that system. It does not by itself explain who can change a record, what happens after a timeout or how a user recovers from a failed operation.

This section follows those questions from one useful operation to a system that can be changed and operated with evidence. You can begin with a small application; distributing it is not a prerequisite for learning architecture. For a top-down, product-first System Design track with back-of-the-envelope capacity math, 10 end-to-end production blueprints, and runnable labs, start at the [System Design & Distributed Systems MOC](../system-design/system-design-moc.md) and [Systems Engineering Glossary](../system-design/systems-glossary.md). [Bass, Clements and Kazman's *Software Architecture in Practice*, fourth edition (2021)](https://www.sei.cmu.edu/library/software-architecture-in-practice-fourth-edition/) provides a broader treatment of architecture, analysis and evolution. The chapter routes below turn those concerns into concrete local exercises and counterexamples.

![End-to-end internet request lifecycle from user device through DNS, CDN, load balancers, stateless services, storage, and observability](../figures/internet-request-lifecycle.png)

All twenty Markdown files directly in this architecture directory now have substantive English reviews, dated October 29, 2026 or earlier. Each chapter records its own evidence and scope. This is directory coverage, not a claim that the entire vault or every linked platform chapter has been reviewed. The [vault audit](../../900-system/_audits/knowledge-base-audit-2026-10-21.md) and [language inventory](../../900-system/_audits/english-migration-2026-10-29.json) preserve exact coverage.

## Start with an operation and a quality scenario

Suppose a customer submits an order and the reply is lost after the order is stored. What should a retry do? A useful answer needs an operation identity, authoritative state, a repeated-intent rule and a response contract. It cannot be derived from a choice of REST versus GraphQL or monolith versus microservices alone. [Api Design](api-design.md) and [Api Rest Deep Dive](api-rest-deep-dive.md) develop that scenario before the distributed-systems chapters explore its more difficult failure cases.

Quality attributes become actionable when expressed as scenarios. Name the actor or stimulus, the conditions, the required response and a measurable outcome. “Fast” is incomplete. “An authenticated customer can obtain the first twenty eligible orders under the stated workload within the response target, with failed requests reported separately” identifies a task and measurement boundary. A recovery scenario needs a loss or corruption event, permitted data loss, recovery time and a tested restoration procedure.

| Concern | Ask a concrete question | Evidence to seek |
|---|---|---|
| Correctness | Can a retry create a second charge or overwrite a newer edit? | State invariants, duplicate-intent cases, concurrency schedules |
| Performance and capacity | Which work is required, and where does it wait under load? | Result-equivalent profiles, distributions, pool/queue waits and errors |
| Availability and recovery | What can the user do during a dependency failure, and what survives? | Defined service indicators, failure exercises and restore results |
| Security | Who supplies identity, which operation is authorized, and when is it rechecked? | Trusted context boundaries, refusal cases, tenant and revocation tests |
| Modifiability | Which teams, modules and stored meanings must change together? | Import/deployment dependencies, compatibility tests, change history |
| Operability and cost | Who can diagnose, recover and pay for the workload? | Traces, alerts, owned runbooks, resource and billing dimensions |

These concerns affect one another, but they are not fixed opposite ends of a universal slider. For example, adding an index can improve a read while increasing write costs, whereas a smaller dependency surface can improve security and maintainability together. Adding replicas can help capacity while leaving a shared write bottleneck. State the mechanism and validate the relevant consequences.

## A dependency-ordered route through the section

| Stage | Read and practice | What you should be able to explain afterwards |
|---|---|---|
| 1. Operation contracts | [Api Design](api-design.md), [Api Rest Deep Dive](api-rest-deep-dive.md) | Identity, validation, retries, conditional updates, errors and scoped pagination |
| 2. Alternative interfaces | [Api Graphql Deep Dive](api-graphql-deep-dive.md), [Api Grpc Deep Dive](api-grpc-deep-dive.md), [Api Modern Patterns](api-modern-patterns.md) | Execution and type boundaries, batching, partial results, streaming, cancellation and compatibility |
| 3. Internal boundaries | [Microservices Vs Monolith](microservices-vs-monolith.md), [Dependency Injection Fundamentals](dependency-injection-fundamentals.md) | Capability/data/deployment separation, object composition, ownership and resource lifetimes |
| 4. Time and delivery | [Event Driven Architecture](event-driven-architecture.md), [Architecture Distributed Systems](architecture-distributed-systems.md) | Event records, delivery duplication, outboxes, histories and the distinction between known and uncertain outcomes |
| 5. Distributed guarantees | [Distributed Systems Cap Consistency](distributed-systems-cap-consistency.md), [Distributed Systems Consensus](distributed-systems-consensus.md), [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) | Partition behavior, consensus assumptions, quorum limits, conflict resolution and fencing |
| 6. Cross-boundary workflows | [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) | Prepared decisions, recovery journals, compensation and ambiguous external effects |
| 7. Bounded operation | [Architecture Resilience Patterns](architecture-resilience-patterns.md), [Architecture Rate Limiting](architecture-rate-limiting.md) | Deadlines, retry eligibility, admission, queue bounds and overload outcomes |
| 8. Derived results | [Caching Strategies](caching-strategies.md), [Architecture Search Systems](architecture-search-systems.md) | Freshness, invalidation, candidate eligibility, ranking, visibility and stable continuation |
| 9. Evidence and evolution | [Performance Optimization](performance-optimization.md), [Technical Debt](technical-debt.md) | Workload-based measurement, critical paths, flow control and safe changes with explicit benefit hypotheses |

The table is a learning sequence, not a mandated production architecture. A single process can need idempotency, concurrency and durable recovery; a product can depend on remote services from its first release. Revisit earlier chapters when a later failure changes your understanding of an operation's contract.

```mermaid
flowchart LR
    O[One useful operation] --> C[Contracts and state invariants]
    C --> B[Capability data and runtime boundaries]
    B --> F[Failures delivery and recovery]
    F --> L[Load freshness and derived results]
    L --> E[Measure and evolve]
    E -. revised constraints .-> C
```

## Keep distinct guarantees distinct

CAP concerns the incompatibility of specified consistency and availability properties during a network partition under its formal model. Formal availability is not simply a monthly uptime percentage, and linearizable behavior is not every meaning of “consistent.” [Distributed Systems Cap Consistency](distributed-systems-cap-consistency.md) explains the operation-history scope. Labeling an entire product CP or AP does not tell you how a particular read, write or cross-region failure behaves.

SQL versus NoSQL is not ACID versus eventual consistency. A relational product's guarantee depends on its transaction scope, isolation, replication and client settings; some nonrelational systems offer transactions or strong operations under defined conditions. [Databases Overview](../databases/databases-overview.md) and [Databases Nosql Comparison](../databases/databases-nosql-comparison.md) teach selection through actual access and correctness requirements. Avoid using a business category such as banking or social media as a substitute for an operation contract.

Synchronous versus asynchronous interaction and blocking versus nonblocking execution are also different dimensions. A synchronous API can use nonblocking I/O internally. An asynchronous job can perform blocking work. Queues move waiting and recovery into another boundary, which can improve decoupling while adding delivery, state and monitoring responsibilities. [Event Driven Architecture](event-driven-architecture.md) and [Architecture Resilience Patterns](architecture-resilience-patterns.md) explain what must happen when work is duplicated, delayed or abandoned.

A monolith is not automatically simple, and a service split is not automatically scalable or autonomous. [Microservices Vs Monolith](microservices-vs-monolith.md) separates capability, authoritative data, deployment, runtime and organizational boundaries. [Dependency Injection Fundamentals](dependency-injection-fundamentals.md) applies a related discipline inside a process: receiving an interface does not establish correct ownership, authorization or lifetime. No fixed user count or team size determines the correct combination.

## Describe experience, targets, and agreements precisely

The [Google SRE chapter on service-level objectives](https://sre.google/sre-book/service-level-objectives/) distinguishes an observed indicator (SLI), a target (SLO) and an agreement with defined consequences (SLA). A useful indicator has a numerator, denominator, time window and exclusion policy. Decide what counts as a valid request and a good outcome before measuring the target.

For a request-based 99.9-percent objective across one million valid requests, the arithmetic allows one thousand bad requests under that definition. It does not directly imply an amount of clock-time downtime. A time-based availability indicator has a different denominator. Latency and availability may also use separate or combined good-event criteria. Document those choices, including how missing telemetry and excluded traffic are treated.

Higher targets can require changes in architecture, operations and product behavior, but there is no universal exponential price curve or rule that every extra nine requires active-active regions. Failure domains, recovery paths, deployment practices and common dependencies matter. Replication alone does not provide a tested restore, and a second region can share a bad configuration or corrupted input. Connect the target to [Databases Backup Recovery](../databases/databases-backup-recovery.md), [Cloud Databases Complete](../databases/cloud-databases-complete.md) and the resilience route before estimating the cost.

## Record decisions and show the right views

A useful decision records what was chosen, why its alternatives were rejected, which constraints made it reasonable, and what would cause reconsideration. [Michael Nygard's architecture-decision record](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) provides a compact context/decision/status/consequences form. Keeping an earlier record and marking it superseded preserves the rationale behind a later change.

For example, an order service might initially keep inventory reservations in the same transaction because the invariant requires an atomic update and the load fits one database. A later proposal to extract inventory must explain how the invariant, failure behavior, compatibility and recovery change. “We need microservices” does not answer those questions. An ADR should point to the workload or tests that support the decision rather than describe a technology as universally best.

Use diagrams to answer a named question. A context view shows users and external systems; a container or runtime view shows major executable/data boundaries; a component view explains responsibilities; a sequence shows ordering and uncertain outcomes; a deployment view shows physical failure domains. The [C4 model](https://c4model.com/) supplies a vocabulary for structural views. [“Container” in that vocabulary](https://c4model.com/abstractions/container) does not necessarily mean a Docker container. Draw trust, state ownership and failure boundaries explicitly where they matter.

Code and configuration remain important evidence, but they rarely preserve why a discarded alternative was unacceptable. Conversely, a diagram can drift from reality. Link views and decisions to actual entry points, schemas, interfaces and checks, and update them when those change. Avoid duplicating a large inventory of service names across pages that cannot be kept synchronized.

## A capstone that connects AI to the rest of the system

Build a small tenant-scoped document assistant, following [Ai Engineering Moc](../../400-ai-ml/ai-engineering-moc.md), [Retrieval And Rag Foundations](../../400-ai-ml/02-core-skills/retrieval-and-rag-foundations.md) and [Aiml Databases Complete](../databases/aiml-databases-complete.md). Start with a source record containing owner, revision and permission state. Retrieval results are derived evidence, not a new authority over the source. Show why a late indexing job cannot safely republish a deleted or superseded document merely because the job succeeds.

Give ingestion an operation identity, durable status and a repeatable-intent rule. Decide whether the HTTP response means accepted work or completed indexing. Add an outbox or another justified handoff, then test duplicate delivery and a lost response. At generation time, check eligibility and provenance under the declared permission model; a database filter supplied from untrusted request data is not sufficient authorization.

Introduce only the distribution needed for the exercise. A remote model already creates a network and cost boundary. Measure time to first useful content, full completion, accepted-answer quality, errors and cost per accepted task. Cancellation of the client response does not prove the provider stopped generating or billing. Bound concurrency and preserve evidence when a tool's external effect becomes uncertain. [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md), [Agent Production Deployment](../../400-ai-ml/04-agents/agent-production-deployment.md) and [Ai Cost Optimization](../../400-ai-ml/05-production/ai-cost-optimization.md) connect these concerns to AI workloads.

The completion evidence should explain the operation contract, data authority, permission origin, object/resource ownership, failure recovery, load boundary and deployment assumptions. Add an alternative that was rejected and a condition under which it should be reconsidered. Then perform one deliberate failure exercise and one result-equivalent performance comparison. This ties architectural vocabulary to behavior that a reader can inspect and reproduce.

## Continue beyond this directory

[Programming Overview](../../100-foundations/programming/programming-overview.md), [Solid Principles](../../100-foundations/programming/01-principles/solid-principles.md) and [Design Patterns Overview](../../100-foundations/programming/02-design-patterns/design-patterns-overview.md) develop implementation structure. [Databases Overview](../databases/databases-overview.md) connects storage, queries, replication, recovery and clients. [Authentication Authorization](../security/authentication-authorization.md) and [Security Overview](../security/security-overview.md) develop trust and authorization; [Networking Overview](../networking/01-fundamentals/networking-overview.md), [Cloud Overview](../cloud/cloud-overview.md) and [Devops Overview](../devops/devops-overview.md) connect protocols, infrastructure, deployment and operations. Those broader routes retain their own review status; a link from this map is not a factual certification of every linked page.

Begin with stage one if the vocabulary is new. If you already build services, use one failure or difficult change from your own system to choose a route, then return to its prerequisites when a guarantee is unclear. The goal is to explain what a system does, what its evidence establishes and how its boundaries support change—not to reproduce a particular diagram or stack.
