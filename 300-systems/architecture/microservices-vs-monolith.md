---
title: "Monoliths and Microservices: Boundaries, Ownership, and Change"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
type: concept
status: published
lang: en
tags:
  - topic/architecture
  - architecture/patterns
  - architecture/microservices
  - architecture/monolith
  - type/concept
  - level/intermediate
related:
  - "technical-debt.md"
  - "../networking/03-infrastructure/network-cloud-modern.md"
  - "../networking/02-protocols/network-realtime-protocols.md"
  - "api-design.md"
prerequisites:
  - "api-design.md"
  - "../databases/databases-transactions-acid.md"
  - "architecture-resilience-patterns.md"
difficulty: 5
---

# Monoliths and Microservices: Boundaries, Ownership, and Change

An order flow needs inventory, payment, fulfillment, and notifications. You can put their implementation in one deployable application or distribute parts across independently operated services. Neither arrangement determines whether the business rules are correct, whether teams can change code safely, or whether an order survives an ambiguous payment response. Those properties come from boundaries and protocols that must be designed explicitly.

The architectural choice is therefore a question about change and responsibility. Which capabilities need different release schedules, resource envelopes, failure policies, security privileges, or owners? Which invariants require coordinated state changes? What extra work will a remote boundary introduce? Answer those questions before counting containers or choosing a service mesh.

Read [Api Design](api-design.md) for operation contracts and [Databases Transactions Acid](../databases/databases-transactions-acid.md) for local invariants. [Architecture Resilience Patterns](architecture-resilience-patterns.md) explains what changes when an operation can time out independently of the effect it triggered. This chapter compares deployment structures, develops modularity within one application, and follows an extraction through compatibility and recovery.

## Separate the axes that architecture labels often hide

A **monolithic application** has a substantially coordinated deployment unit for its application capabilities. That unit can run many replicas, use workers or several process roles, call external services, and depend on more than one datastore. A single repository is not the definition: one repository can contain many services, and one deployed application can depend on libraries maintained elsewhere.

A **microservice architecture** aims for independently deployable services organized around capabilities and explicit contracts. Lewis and Fowler's [2014 description](https://martinfowler.com/articles/microservices.html) discusses those characteristics rather than a universal service-size limit. Deployment independence is a property to verify: the existence of separate deployment commands does not prove that one service can change safely while its consumers remain on older versions.

A **modular monolith** uses deliberate internal boundaries while retaining a coordinated application deployment. It is a form of monolith, not an entirely different physical category. A module can own a capability and hide its implementation without a network hop. Conversely, several networked processes can share tightly coupled data and release requirements. Physical separation and semantic modularity are different axes.

| Axis | Question to answer before choosing a topology |
|---|---|
| Capability and model | Which rules and vocabulary belong together, and where do they differ? |
| Data ownership | Who may change each authoritative record, and which invariants span records? |
| Change and release | Which components can evolve while other versions continue to run? |
| Runtime and resources | Which parts need distinct scaling, isolation, privileges, or execution environments? |
| Organization | Who understands, builds, operates, and responds to incidents for each boundary? |

These axes can support different decisions. A search indexer may need a separate worker and resource budget before it needs an independently owned public service. A regulated payment adapter may deserve a security boundary even for a small team. Several large teams may work effectively on a modular application if ownership and release practices support them. There is no architectural theorem that switches the answer at ten or fifty developers.

## Begin with the business invariant and the likely change

Consider “reserve stock and create an order.” If those records live in one database and the application deliberately coordinates one transaction, both changes can commit or roll back together. Putting the coordinating code in two modules does not remove that database capability. If the operation also charges an external payment provider, the database transaction does not roll back that external charge, even when all your own application code runs in one process.

Moving stock and orders to separate authorities changes the implementation of the invariant. Each service can still use local ACID transactions; the system may need reservations, an outbox, idempotency receipts, compensation, or another explicitly designed coordination protocol. “Microservices use eventual consistency” does not explain which reads can lag, which states are provisional, or what happens after an uncertain response. [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) provides executable recovery examples rather than treating a saga as automatic rollback.

Choose a boundary around a coherent responsibility and an explicit information model. A [bounded context](https://martinfowler.com/bliki/BoundedContext.html) delimits where a domain model and vocabulary apply. It is not automatically one process, one team, or exactly one microservice. One context may contain several modules or services; a boundary chosen for organization or deployment still needs a sensible translation between models.

Parnas's 1972 paper on decomposition asks which partitioning criteria improve comprehensibility and changeability. Its [publisher-deposited abstract and bibliographic record](https://api.crossref.org/works/10.1145/361598.361623) are a useful historical starting point. A practical application is to hide a volatile decision behind a capability interface rather than expose tables or framework objects to every caller. Dividing a system into generic “HTTP,” “business,” and “database” network services can instead make one ordinary business change cross every service.

## What staying together buys, and what it does not

An internal call can avoid network transport, serialization, authentication handshakes, remote admission, and independent timeout states. It can make refactoring and coordinated transactions easier. These are useful advantages without inventing a universal nanosecond-versus-millisecond multiplier. The real comparison includes useful work, contention, data access, and workload placement on both sides.

A coordinated deployment can simplify packaging and release coordination. It does not make the release atomic for all users: old and new replicas can overlap during rollout, background jobs can remain active, and schema migrations have their own lifecycle. A local stack trace can help debug one execution path, but asynchronous tasks, replicas, databases, and external providers still require correlated evidence. A monolith does not eliminate operational work or the need for recovery procedures.

Shared code can also create accidental coupling. A feature change that touches unrelated modules, an unbounded import graph, and a shared mutable object model can make an application hard to change. The remedy may be better internal ownership, an interface, a query projection, or a targeted worker boundary. Creating a network service before clarifying that responsibility can preserve the coupling while making refactoring more expensive.

Runtime risks need similar precision. A process failure can affect capabilities in that process, but replicas and appropriate deployment/failure domains can improve availability. A bad query or memory-heavy task can contend with other work; bulkheads, bounded executors, separate worker roles, or process separation may be warranted. Determine which resource is shared and what isolation the chosen mechanism actually supplies.

## What separating services buys, and what it costs

A service boundary can allow a capability to scale or release independently and can restrict privileges or resource use. These benefits require compatible contracts, suitable ownership, and runtime isolation. A separately deployed service that every request must call synchronously can remain a common availability dependency. A shared database bottleneck can survive a move to many application containers.

Remote calls add partial failures. The caller can time out while the callee commits; a retry can duplicate an effect; a dependency can be slow rather than wholly unavailable. Several individually reasonable retry policies can multiply traffic. Specify deadlines, retry ownership, admission limits, cancellation semantics, and reconciliation. [Architecture Rate Limiting](architecture-rate-limiting.md), [Architecture Resilience Patterns](architecture-resilience-patterns.md), and [Auth Api Service Patterns](../security/auth-api-service-patterns.md) connect these choices to operating and identity boundaries.

Separate data ownership introduces costs as well as autonomy. A local join can become an API composition or derived read model. A changing address or permission can need propagation and revocation rules. A cross-service dashboard may require a dedicated analytical projection rather than synchronous calls to every owner. These are product semantics and dataflow problems, not merely a transport-library choice.

Technology diversity can be justified by a real workload or boundary. It also expands patching, dependency, expertise, build, and incident burdens. A service mesh can provide selected traffic/security capabilities, but does not decide business authorization, make writes idempotent, or version an event schema. Use a shared platform where it reduces repeated work; do not infer that every distributed application requires every possible platform component.

Costs should be measured at an equivalent outcome and reliability target. Include replica minima, idle capacity, network traffic, data copies, observability, recovery, operator time, and release lead time. A single aggregate cost percentage from another workload does not establish your break-even point. [Cloud Databases Complete](../databases/cloud-databases-complete.md) and [Ai Cost Optimization](../../400-ai-ml/05-production/ai-cost-optimization.md) develop explicit units and operating-scenario comparisons.

## Make a modular monolith's rules executable

A useful module publishes capability operations and stable value contracts. Its repositories, storage layout, and incidental framework types remain internal. A caller that invokes `Inventory.reserve(...)` depends on a business operation; a caller that edits inventory tables or imports an internal repository depends on the implementation. Renaming a package to `api` is not enough if that API leaks a mutable repository handle.

```mermaid
flowchart LR
    subgraph Application[Coordinated application deployment]
        O[Orders capability] --> I[Inventory public API]
        O --> E[Published order contract]
        E --> N[Notification handler]
    end
    I --> D[Inventory-owned state]
    O --> S[Order-owned state]
    N --> R[Delivery state and retries]
```

Ownership can be enforced through import/dependency checks, repository interfaces, build visibility, database privileges, and review. Separate schemas alone do not stop an application credential with broad grants from writing every table. Choose the degree of enforcement that matches the risks and the language/runtime. Architecture rules are not automatically security isolation.

[Spring Modulith verification](https://docs.spring.io/spring-modulith/reference/verification.html) checks rules such as module dependency cycles, access through exposed APIs, and optionally allowed dependencies. Its [fundamentals](https://docs.spring.io/spring-modulith/reference/fundamentals.html) explain how modules and interfaces are identified. [ArchUnit](https://www.archunit.org/userguide/html/000_Index.html) supplies Java architecture-testing mechanisms. These tools make selected rules testable; they do not prove that the chosen business boundary is correct or that a future service extraction will be inexpensive.

The [Python boundary exercise](examples/module_boundary_lab.py) applies a declared policy to leaf-module source strings under `app`: cross-module imports must use exposed interfaces, dependencies must be allowed, and the declared module graph must be acyclic. It resolves the relative-import cases used in the exercise and flags dynamic imports for review. It is deliberately a conservative import check, not a complete resolver, semantic verifier, or sandbox.

```python
from sys import path
path.insert(0, "300-systems/architecture/examples")
from module_boundary_lab import inspect

public = {"orders": {"app.orders.api"}, "inventory": {"app.inventory.api"}}
allowed = {"orders": {"inventory"}, "inventory": set()}
good = {"app.orders.checkout": "from app.inventory.api import reserve"}
bad = {"app.orders.checkout": "from app.inventory._tables import update_stock"}
assert inspect(good, public, allowed)[0] == []
assert any(kind == "private_import" for _, _, kind in inspect(bad, public, allowed)[0])
```

The [18 tests](examples/test_module_boundary_lab.py) cover exposed and internal imports, relative paths, package exports, wildcard/dynamic imports, undeclared owners, unapproved dependencies, syntax failures, cycles, and repeated edges. This verifies the stated import contract. It cannot discover a business invariant, see every runtime capability leak, or enforce datastore ownership by itself. An intentionally different dependency policy can be valid; document and test that policy instead of treating this exercise's rules as universal laws.

## Events change the dependency shape, not the need for a contract

A direct call asks another component to perform an operation under the caller's current workflow. An event announces a fact or change under a delivery contract. Events can let producers avoid waiting for some consumers and support independent projections. They also create dependencies on event meaning, schema, ordering, identity, and retention. A renamed event field can break consumers as effectively as a renamed HTTP field.

Inside one application, distinguish an ordinary synchronous listener, an after-commit handler, a durable publication registry, and an external broker. Throwing an exception from one listener does not necessarily undo an earlier external effect. A background handler can be lost after process exit if no durable intent was recorded. An event bus object alone does not provide replay or recovery.

[Spring Modulith's event documentation](https://docs.spring.io/spring-modulith/reference/events.html) describes its publication registry and transactional listener integration, including recording publication information with the business transaction under the configured mechanism. That is a specific facility with configuration and recovery APIs, not a property of every in-memory event. [Event Driven Architecture](event-driven-architecture.md) provides tested inbox/outbox and replay examples; reuse those mechanisms when their scope fits rather than replacing a method call with an untracked callback.

Shared libraries need the same reasoning. A small stable value type or deliberately shared kernel can be sensible. A widely used library that owns changing business decisions can force many releases together. Sharing a library is not automatically a distributed monolith, and asynchronous messaging is not automatically independent evolution. Inspect the changes that actually require coordination.

## Test deployment independence as a compatibility matrix

Ask whether provider version N can serve old and new consumers, and whether old/new application instances can coexist with the migration's intermediate schema. An [OpenAPI document](https://spec.openapis.org/oas/v3.2.0.html) can describe an HTTP contract, but shape validation alone does not prove semantic compatibility. Changes to units, defaults, ordering, error handling, authorization, or idempotency can break a consumer without changing an obvious field type.

A database expansion can have the same hidden compatibility problem. Adding a column often permits explicit-column old readers and writers to continue, but can break code that unpacks `SELECT *` positionally. Adding a default also encodes a data assumption: assigning `USD` to legacy amounts is safe only if that premise was independently established. A migration tool cannot infer the historical currency of an unlabeled number.

The [SQLite compatibility fixture](examples/deployment_compatibility_contract.py) executes this overlap. It starts with old order statements, adds a currency column under a declared USD-only legacy premise, and shows that explicit old statements and a new writer still execute. However, the old reader omits the newly introduced EUR currency: syntactic compatibility does not make a USD-only consumer safe for those rows. A rollout must restrict the new domain values or supply an appropriate adapter before old consumers can encounter them. A positional old reader fails on the extra column. Renaming the amount column before the old reader retires then breaks that reader, while the new explicit-column reader works.

Its **ten runtime checks** also exercise rollback of deliberately coordinated module writes in one transaction and store reopening. They do not constitute a real rolling deployment, an ORM compatibility test, a guarantee of online DDL, or rollback of external payments. The lesson is the matrix: a coordinated deployment artifact and an independently deployable service both need a safe transition across versions.

Use expand/backfill/validate/contract steps appropriate to the actual database and client behavior. Keep old fields or adapters while old readers remain; make new writes compatible with the transition; verify existing data; remove the old contract only after evidence shows its users have retired. [Database Design Optimization](../databases/database-design-optimization.md) develops restartable backfills and migration constraints. Coordinating every release can be a legitimate temporary safety measure, but it should not be confused with achieved deployment independence.

## Extract one capability through an explicit ownership transition

Martin Fowler's [Monolith First](https://martinfowler.com/bliki/MonolithFirst.html) argues for learning boundaries before paying for remote ones and also discusses the difficulty of separating an already coupled application. Treat it as a reasoned strategy, not a physical law that forbids all service-first designs. A known external integration, privilege boundary, or specialized worker can justify early separation when its contract is understood.

A [strangler-style migration](https://martinfowler.com/bliki/StranglerFigApplication.html) introduces new behavior around the existing system and transfers selected responsibility incrementally. Start with one measured pain and a candidate capability whose interface is coherent. Define its authoritative data, clients, freshness/invariants, identity, overload behavior, and operating owner. Implement adapters and migration/reconciliation before changing the authoritative route.

```mermaid
flowchart LR
    A[Observe a concrete change or runtime constraint] --> B[Define capability and data ownership]
    B --> C[Create and test an internal contract]
    C --> D[Implement compatible remote path and recovery]
    D --> E[Transfer write authority and route selected traffic]
    E --> F[Measure outcome and retire the old path deliberately]
```

Avoid a period in which two uncontrolled writers each believe they own the same record. A data copy, queue subscription, or gateway switch alone does not solve that authority problem. Shadow reads can compare results, but replaying real writes into both paths can duplicate effects. A rollback after the new service accepts writes needs a way to preserve those writes; simply pointing clients back can lose them. [Cloud Databases Complete](../databases/cloud-databases-complete.md) connects these concerns to migration barriers and cutover evidence.

Keep the new service's first version compatible and its operational scope bounded. Measure change lead time, coordinated-release frequency, origin work, cost, tail latency, error propagation, and recovery. A successful migration may extract one workload while the rest remains a modular application. If the measured benefit fails to justify the new burden, consolidation can be a valid outcome rather than a failure of architectural ambition.

## Recognize a distributed monolith through its coupling

A distributed monolith is a useful diagnosis when network-separated components still behave like a tightly coordinated change/runtime unit while paying remote-boundary costs. Signs include mandatory synchronized upgrades, cross-owner table writes, cyclic request dependencies, and a single business change that repeatedly requires every team. These are observations to investigate, not a checklist in which one shared resource proves the whole diagnosis.

A shared physical database can host separately owned schemas and restricted credentials, yet remain an operational dependency. Separate physical databases can still be tightly coupled by cross-service contracts and coordinated releases. A synchronous call can be appropriate; a long mandatory chain can make a nominally isolated capability depend on all earlier services. Understand the failure and change graph before prescribing “database per service” or “make every call asynchronous.”

Consolidate components when they always change together and do not obtain enough separate runtime or ownership value. Separate a capability when its constraints justify the boundary and a team can operate it. Clarify the model when responsibilities are confused. These actions address different causes; changing process count without changing the dependency or authority contract may fix none of them.

## Organization and engineering cases: preserve the scope of the evidence

Conway's [1968 paper](https://www.melconway.com/Home/Committees_Paper.html) connects design structures with the communication structures of the organization. This is a useful lens on ownership and coordination. It does not imply that a small team must never operate services or that reorganizing teams automatically creates good interfaces. Work on communication, incentives, ownership, and architecture together rather than infer a mandatory reorganization from a slogan.

Shopify's [2019 account of modularizing its monolith](https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity) discusses developer productivity and internal boundaries in a large Rails codebase. It is evidence that internal modularity matters at substantial organizational scale. It is not a current inventory of every Shopify system or proof that every product should remain one deployment forever.

Istio's [2020 introduction of istiod](https://istio.io/latest/blog/2020/istiod/) describes consolidating control-plane components into a single binary. The article relates that decision to rollout, scaling, and orchestration costs. The scope is Istio's control plane; it is not a claim that every application managed by a service mesh should be consolidated.

The often-cited 2023 Prime Video story concerns a stream-monitoring tool, not a claim that the whole streaming platform became one instance. The old article URL now redirects to general entertainment material. Werner Vogels's contemporaneous [engineering commentary](https://www.allthingsdistributed.com/2023/05/monoliths-are-not-dinosaurs.html) discusses that narrow case and the broader need to revisit architecture. Use the scoped lesson about co-location and evolution; an unavailable original benchmark should not become a universal ninety-percent cost-saving promise.

These accounts replace unsupported company counts and causal stories. Neither Netflix-sized service counts nor another company's consolidation tells you your own contract, workload, or staffing needs. A useful decision record states the observed constraint, alternatives, expected benefit, new failure/ownership obligations, evidence threshold, and conditions for revisiting the choice. [Technical Debt](technical-debt.md) and [Systems Thinking](../../500-craft/thinking/04-thinking-tools/systems-thinking.md) help connect that record to long-term maintenance and feedback.

## Run the examples and continue

From the vault root, run `python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_module_boundary_lab.py'` for the import-policy exercise. Run `python3 300-systems/architecture/examples/deployment_compatibility_contract.py` for actual private SQLite old/new schema checks. Neither program provisions services, contacts an account, or measures network performance.

For deeper study, read Lewis and Fowler's microservices article alongside the scoped engineering cases. Sam Newman's [*Building Microservices*, second edition](https://samnewman.io/books/building_microservices_2nd_edition/) develops service design and operations beyond deployment diagrams. Use current framework and protocol documentation for implementation details. Continue with [Dependency Injection Fundamentals](dependency-injection-fundamentals.md) for composing implementations behind interfaces, [Docker For Developers](../devops/docker-for-developers.md) for packaging, and [Architecture Distributed Systems](architecture-distributed-systems.md) for the consequences of a remote boundary.

<details>
<summary>Does one deployment make a checkout atomic?</summary>

Only operations inside a deliberately chosen transactional boundary have that atomicity. An external charge, asynchronous job, or separate datastore can remain independent, and old/new application versions can overlap during rollout.

</details>

<details>
<summary>Are events sufficient to decouple two teams?</summary>

Teams still depend on event meaning, schema, delivery, ordering, replay and ownership. Events can remove waiting from one workflow without removing those change and operating dependencies.

</details>

<details>
<summary>When is an additional service justified?</summary>

Identify the capability's concrete release, security, resource or ownership constraint, then show that a tested remote contract and operating model improve it enough to justify their added burden. Team size alone cannot establish that result.

</details>

<details>
<summary>Does a passing boundary checker prove a modular design?</summary>

It verifies its declared syntactic rules. It does not establish domain coherence, datastore permissions, runtime object encapsulation, or the safety of a future extraction. Combine it with explicit ownership and behavior/recovery tests.

</details>
