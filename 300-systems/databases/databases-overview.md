---
title: "Databases: A Learning Map from Records to Reliable Systems"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-28
type: moc
status: published
area: databases
confidence: high
lang: en
tags:
  - topic/databases
  - sql
  - nosql
  - type/moc
  - level/beginner
related:
  - "database-design-optimization.md"
  - "databases-sql-fundamentals.md"
  - "databases-nosql-comparison.md"
  - "databases-transactions-acid.md"
  - "databases-replication-sharding.md"
  - "databases-backup-recovery.md"
  - "databases-monitoring-security.md"
reading_time: 17
difficulty: 3
---

# Databases: A Learning Map from Records to Reliable Systems

A program can put an order in a file. The harder questions appear when two requests try to buy the last item, the process stops between changes, or a customer retries after receiving no response. A database management system supplies mechanisms for representing data, enforcing selected rules, executing queries, and coordinating changes. The application must still choose the right rules and understand what a successful operation actually guarantees.

This map follows one example: an inventory service accepts reservations and later exposes them through a catalogue or search view. We begin with records and constraints, then add transactions, query plans, distribution, recovery, and authorization. The purpose is to build a connected understanding of the system before choosing a product. You do not need to memorize every database command to begin, but later stages depend on understanding the earlier guarantees.

## Begin with facts, identities, and relationships

A **database** is an organized collection of data. A **DBMS** is software that manages access to it; SQL is one possible query language, not a requirement for all DBMSs. An **RDBMS** is a DBMS based on the relational model. The distinction is about the model and supported mechanisms, rather than “a simple DBMS cannot connect records but a smart RDBMS can.”

In the inventory example, a product has an identity, a tenant, and a remaining quantity. A reservation has its own operation identity and refers to that product. The tenant is part of the reference because product `p` in one organization must not silently refer to product `p` in another. A primary or unique key expresses identity; a foreign key expresses a permitted reference. A `CHECK` constraint can reject a negative quantity.

These constraints protect the facts actually encoded in the schema. They do not infer every business rule. A foreign key will not decide whether the caller may reserve the product, whether a payment succeeded, or whether a reservation was intentionally cancelled. A nullable foreign-key column can also have different behavior from a required relationship, so `NOT NULL` and the reference constraint solve different parts of the problem.

There are three useful design views. **Conceptual design** identifies the business entities, relationships, and rules. **Logical design** represents them in a chosen data model with identities and constraints. **Physical design** chooses storage, indexes, partitioning, and deployment details. Moving between these views is normal: discovering a hot tenant can change physical placement without changing what an order means.

Start with [Databases Fundamentals Complete](databases-fundamentals-complete.md) for these definitions and [Databases Sql Fundamentals](databases-sql-fundamentals.md) for queries. Then use [Database Design Optimization](database-design-optimization.md) to connect schema rules to actual plans and workloads. A syntax example is easier to remember when you know which invariant it protects.

## Follow a reservation through a transaction

Suppose three items remain. A reservation of one item needs both a debit and a durable record of the operation. If the debit succeeds but receipt creation fails, the database must not leave that partial change committed. If the client retries a successful request after losing the response, the service must recognize the same operation rather than reserve a second item.

The [runnable SQLite exercise](examples/reservation_intro_lab.py) implements that local boundary. It uses an integer quantity, a tenant-scoped operation key, a conditional stock update, and an explicit transaction. A stored receipt includes the original product and quantity, so reusing the key for another intent is rejected. This is a complete local example, not an external payment or a distributed reservation protocol.

```sql
CREATE TABLE inventory (
    tenant TEXT NOT NULL,
    product TEXT NOT NULL,
    remaining INTEGER NOT NULL CHECK (remaining >= 0),
    PRIMARY KEY (tenant, product)
);
CREATE TABLE reservations (
    tenant TEXT NOT NULL,
    operation TEXT NOT NULL,
    product TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (tenant, operation),
    FOREIGN KEY (tenant, product) REFERENCES inventory (tenant, product)
);
```

The executable first enables and checks SQLite foreign-key enforcement on its own connections. This matters because a schema declaration and runtime enforcement are distinct in SQLite. The [official foreign-key documentation](https://sqlite.org/foreignkeys.html) explains that requirement. Other engines have different defaults and configuration boundaries; do not copy a SQLite assumption into PostgreSQL or reverse it.

The update at the center of the transaction is:

```sql
UPDATE inventory
SET remaining = remaining - :quantity
WHERE tenant = :tenant AND product = :product
  AND remaining >= :quantity;
```

The application must check whether a row changed before creating the receipt. A valid SQL statement that updates zero rows is not a successful reservation. The exercise uses `BEGIN IMMEDIATE` to acquire SQLite's writer transaction before its receipt check and debit; it is not an instruction to use that syntax in every engine.

Run the complete exercise with:

```sh
python3 300-systems/databases/examples/reservation_intro_lab.py
```

Its **13 actual checks** cover a normal reservation, a repeated operation, changed intent, overselling, failure between debit and receipt, constraint refusal, concurrent candidates, tenant isolation, reopening, and identifier conversion. Eight concurrent attempts claim exactly the two remaining items after the initial reservation. Reopening observes committed rows; this is not a power-loss or replicated-durability test.

**Atomicity** is the all-or-nothing transaction boundary illustrated by the injected failure. **Consistency** in ACID concerns preservation of the encoded rules, not the same definition as CAP consistency. **Isolation** determines how concurrent transactions can interact; not every isolation level behaves as if transactions ran serially. **Durability** concerns acknowledged state surviving the failures covered by the actual configuration and storage assumptions. Read [Databases Transactions Acid](databases-transactions-acid.md) before treating “ACID” as proof of the entire application workflow.

The transaction does not include an external payment provider. If the provider charges successfully and the local process stops, rolling back SQLite cannot refund the provider. [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) and [Event Driven Architecture](../architecture/event-driven-architecture.md) explain uncertain outcomes, stable operation identities, recovery journals, and transactional outboxes. This is where a local database lesson becomes a backend-systems lesson.

## Ask useful queries before adding indexes

An index is an additional access structure. It can reduce the work needed to locate or order matching records, while consuming storage and adding maintenance work. A B-tree is a high-fanout tree, not a binary tree that necessarily requires exactly `log2(row_count)` disk operations. An index lookup can still read many matching entries and table pages, and a sequential scan can be the sensible plan for a query returning much of a table.

Begin with the query's meaning: which rows, which columns, what order, how many results, and which tenant? Then inspect the plan and measure with representative data. PostgreSQL's [EXPLAIN guide](https://www.postgresql.org/docs/current/using-explain.html) separates estimated costs from actual execution measurements. `EXPLAIN ANALYZE` executes the statement; testing a mutation requires the appropriate rollback and side-effect precautions. [Database Design Optimization](database-design-optimization.md) develops selectivity, composite keys, pagination, covering access, and workload diagnosis.

The old universal comparison of “one million rows takes seconds without an index and milliseconds with one” omitted row width, cache state, selectivity, storage, and concurrency. No row-count threshold establishes either latency. A tiny result can still wait behind locks or an exhausted connection pool; an indexed query can still do a costly join or fetch large values.

Types are part of meaning as well as performance. The exercise stores both `00123` and `123` as text identifiers. Text equality distinguishes them, while casting the column to an integer makes them compare as the same numeric value. That is a semantic change before it is an index question. An implicit mismatch can produce an error, a conversion, or an index-compatible expression depending on the engine and types. Prepared statements separate values from SQL text, but do not automatically prove that the chosen parameter type expresses the intended identifier.

## Choose a model for the operations it must support

Relational tables, documents, key/value collections, wide-column partitions, and property graphs offer different ways to represent and access data. The categories overlap in deployed products. A relational engine can store and index JSON; a document database can validate a schema and execute multi-document transactions. SQL syntax does not imply a single server, and the absence of SQL does not imply infinite horizontal capacity.

| Need to investigate | Model or mechanism to examine | Counterexample to a shortcut |
|---|---|---|
| Shared identities and cross-record constraints | Relational keys, transactions, and joins | A transaction does not include arbitrary remote effects |
| An aggregate usually loaded and changed together | Embedded document or relational JSON | Variable fields still need compatibility and validation rules |
| Direct lookup, counters, ordered sets | Key/value and specialized data structures | Fast access does not establish persistence or failover guarantees |
| Bounded per-device time ranges | Partitioned/time-series or wide-column design | One unbounded device partition can become a hotspot |
| Repeated relationship traversal | Graph model and query plan | A highly connected traversal can still expand enormously |
| Relevance search or aggregate reporting | Search index or analytical layout | Derived results may lag the authoritative record |

[Databases Nosql Comparison](databases-nosql-comparison.md) turns this into a selection process with explicit invariants and failure scenarios. [Sql Databases Complete](sql-databases-complete.md) and [Nosql Databases Complete](nosql-databases-complete.md) provide the engine route; their own review status remains separate from this map. [Aiml Databases Complete](aiml-databases-complete.md) and [Vector Databases Guide](../../400-ai-ml/02-core-skills/vector-databases-guide.md) connect to retrieval workloads. A vector similarity result is a candidate for application processing, not an independent authorization decision.

An embedded engine such as SQLite avoids a separate database server and can fit local, mobile, or application-owned storage well beyond a disposable prototype. Its write-concurrency and deployment model still matter. [SQLite's appropriate-use guide](https://sqlite.org/whentouse.html) explains why suitability follows the workload and connection topology rather than a universal file-size cutoff. [Mobile Databases Complete](mobile-databases-complete.md) develops local persistence, while [Cloud Databases Complete](cloud-databases-complete.md) addresses service-managed alternatives.

## Scale the bottleneck and define the failure behavior

A slow request might spend time waiting for a connection, waiting for a lock, executing a poor plan, transferring results, or waiting on another service. Measure those components before adding infrastructure. A larger machine, better query, bounded pool, cache, replica, partitioning, or sharding addresses different causes. There is no mandatory ladder in which every application must first add partitions and only later add replication.

Replication can improve read capacity and support failover, but a replica may lag and copy accidental deletion. Partitioning can improve pruning or retention on one server without distributing work across machines. Sharding distributes ownership and introduces routing, skew, rebalancing, and cross-shard coordination. [Database Internals Complete](database-internals-complete.md) explains the storage beneath these choices; [Databases Replication Sharding](databases-replication-sharding.md) explains their visibility and ownership contracts.

```mermaid
flowchart LR
    A[Observe request and workload] --> B[Identify waiting or work]
    B --> C[Choose a targeted change]
    C --> D[Measure correctness and resource use]
    D --> E[Inject the relevant failure]
    E --> F[Keep evidence and recovery plan]
    F --> A
```

For a distributed operation, state whether a reader may observe stale data and what happens when replicas cannot communicate. CAP's consistency concerns a single-copy/linearizable behavior under its model, and availability has a precise response requirement. CAP is not a permanent ranking of SQL versus NoSQL products or a rule that “CA means one region.” [Distributed Systems Cap Consistency](../architecture/distributed-systems-cap-consistency.md) supplies the definitions and counterexamples; [Distributed Systems Quorum Conflicts](../architecture/distributed-systems-quorum-conflicts.md) explains why intersecting quorums alone do not establish every desired guarantee.

A stale catalogue description may be acceptable for a bounded interval. A stale permission decision can expose private data. A system can use different mechanisms for these operations within the same product. The question is which outcome the application permits during a failure, not whether a logo sits at one corner of a CAP triangle.

## Learn operations as part of database correctness

A successful write can still leave the business exposed if nobody can restore the database. Define recovery point and recovery time objectives, take appropriate backups, preserve required logs and keys, and perform a restoration exercise. A replica, a backup, and a tested restore are different artifacts. [Databases Backup Recovery](databases-backup-recovery.md) connects logical exports, physical backups, incremental chains, and point-in-time recovery through executed examples.

Authorization belongs at every data boundary. Use scoped application identities, parameter binding, tenant-aware keys and predicates, and the actual database privilege model. A query containing `WHERE tenant = ?` is only as trustworthy as the source of that parameter and the code paths that enforce it. [Databases Monitoring Security](databases-monitoring-security.md) and [Auth Authorization Models](../security/auth-authorization-models.md) explain restricted roles, row policies, mutable context, and application enforcement.

Operational tools have specific roles. `psql` is a PostgreSQL client, `pg_stat_statements` aggregates statement observations, and a connection pool manages a bounded resource. A high-availability controller requires a failover and fencing design; a dashboard does not supply one. Migration systems such as Flyway, Liquibase, Alembic, and golang-migrate can track changes, but compatibility, locking, backfill, and rollback behavior belong to the migration itself. Choose tooling with the application's language and deployment workflow rather than a blanket “enterprise” label.

Managed services move parts of patching, backup, capacity, or failover operation to a provider under a contract. They do not remove schema decisions, application authorization, query behavior, restore testing, or cost analysis. Include compute, storage, indexes, I/O, replicas, backups, network transfer, observability, and operating effort in a stated scenario. Avoid treating a dated instance price as a universal cost for an application.

## Follow a path with observable learning outcomes

| Stage | Read next | Demonstrate understanding |
|---|---|---|
| Represent facts | [Databases Fundamentals Complete](databases-fundamentals-complete.md), [Databases Sql Fundamentals](databases-sql-fundamentals.md) | Explain keys and constraints, then query a reproducible fixture |
| Preserve local invariants | [Databases Transactions Acid](databases-transactions-acid.md) | Produce a concurrency counterexample and identify the needed isolation/constraint |
| Explain the work | [Database Internals Complete](database-internals-complete.md), [Database Design Optimization](database-design-optimization.md) | Read a plan and connect it to storage and workload |
| Extend across nodes | [Databases Replication Sharding](databases-replication-sharding.md), [Architecture Distributed Systems](../architecture/architecture-distributed-systems.md) | State visibility, ownership, failure, and retry assumptions |
| Recover and protect | [Databases Backup Recovery](databases-backup-recovery.md), [Databases Monitoring Security](databases-monitoring-security.md) | Restore data and prove an unauthorized operation is refused |
| Select deliberately | [Databases Nosql Comparison](databases-nosql-comparison.md) | Compare candidates against the same operations and acceptance tests |

This map and the linked fundamentals, SQL, transaction, storage, design, replication, recovery, and monitoring/security chapters have substantive English reviews dated in their frontmatter. The SQL, NoSQL, mobile persistence, cloud database, and AI-specific database chapters also have substantive reviews. The broader backend route continues through the whole-vault review. A navigable link is not a claim that its target has already been reviewed.

For the roots, study Codd's relational model as a separation of logical relationships from access paths, then transaction and distributed-systems sources at their actual guarantee boundaries. Martin Kleppmann's [Designing Data-Intensive Applications](https://dataintensive.net/) connects models, storage, replication, and integration; read it to compare assumptions rather than memorize product rankings. Current PostgreSQL, SQLite, and other engine documentation supplies the implementation details that historical books cannot establish.

1. Why does checking “stock is available” before a later independent update permit overselling? Identify the transaction boundary in the exercise.
2. Why can a perfectly valid foreign key still leave an authorization bug? Include the source of the tenant identity.
3. A replica is healthy but a table was accidentally deleted. Explain which recovery artifact is missing and why another copy alone is insufficient.
4. A text-to-integer conversion makes two product codes equal. Explain why a faster plan would not fix the wrong result.
5. A search view lags a successful write. Specify a user-visible freshness rule and an authoritative fallback before choosing another database.
