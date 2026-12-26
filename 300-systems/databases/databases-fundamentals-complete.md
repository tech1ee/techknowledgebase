---
title: "Database Foundations: Models, Constraints, Queries, and Reliable State"
created: 2026-07-25
created_basis: first_git_commit
modified: 2026-10-27
sources_checked: 2026-10-27
lang: en
type: guide
status: published
difficulty: 3
tags:
  - topic/databases
  - type/guide
  - level/beginner
related:
  - "databases-sql-fundamentals.md"
  - "databases-transactions-acid.md"
  - "sql-databases-complete.md"
  - "nosql-databases-complete.md"
  - "../architecture/architecture-distributed-systems.md"
  - "../../400-ai-ml/05-production/ai-service-boundaries.md"
sources:
  - https://www.postgresql.org/docs/current/ddl-constraints.html
  - https://www.sqlite.org/foreignkeys.html
  - https://www.sqlite.org/isolation.html
  - https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf
  - https://dataintensive.net/
---

# Database Foundations: Models, Constraints, Queries, and Reliable State

A store needs to remember customers, orders, payments, and returns. Saving each record in a JSON file is possible, but the difficult questions soon appear: what happens when two requests update the same order, a process crashes halfway through a change, or a report needs to combine thousands of records? A database management system supplies mechanisms for answering those questions consistently and efficiently.

The **database** is the organized data; the **DBMS** is the software that stores, queries, and manages it. The distinction matters because data can outlive the program that created it. Several applications, reports, and migration scripts may all write to the same database, so correctness cannot depend on one form in one user interface being used properly.

This chapter introduces the decisions behind a small order system and connects them to larger distributed systems. You need basic programming ideas such as values, conditions, and functions. SQL syntax is developed next in [Databases Sql Fundamentals](databases-sql-fundamentals.md), while [Databases Transactions Acid](databases-transactions-acid.md) examines concurrent execution in detail.

## Begin with questions and invariants

A useful design starts with the operations the application must support. For our store, these include finding a customer's orders, calculating the amount paid, and recording a return. It also starts with **invariants**: facts that must remain true after valid changes. An order must refer to an existing customer; quantities must be positive; a payment must belong to the intended order.

An invariant is different from a report. “Show the ten most recent orders” is a query requirement. “Every order has a valid customer” is a correctness requirement. An index can help the former, while a foreign-key constraint can help the latter. Confusing these responsibilities leads to systems that are fast at returning invalid data.

Identity is another early decision. A customer's display name can change and need not be unique. Give the record a stable key instead of using the name to join related data. In a multi-tenant system, decide whether identifiers are globally unique or unique only within a tenant, and represent that choice consistently.

## Choose a data model for the relationships

A relational model represents facts through relations and keys. In SQL systems, tables are a practical representation, but SQL is not identical to mathematical set-based relational algebra: ordinary query results can contain duplicates, and SQL has null semantics that require care. The next chapter works through those differences.

For the store, a customer can have many orders, an order can have many line items, and an order can receive several payments. Those relationships suggest separate tables. A line item stores a product identifier, quantity, and the price agreed for that purchase. It should not silently change when the product's current catalog price changes.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : receives
    CUSTOMERS {
        text tenant_id PK
        int customer_id PK
        text name
    }
    ORDERS {
        text tenant_id PK,FK
        int order_id PK
        int customer_id FK
        text status
    }
    ORDER_ITEMS {
        text tenant_id PK,FK
        int order_id PK,FK
        int line_no PK
        int quantity
        int unit_price_cents
    }
    PAYMENTS {
        text tenant_id PK,FK
        int payment_id PK
        int order_id FK
        int amount_cents
    }
```

The diagram describes the lab's relationships; the SQL schema is the precise constraint definition. In particular, the tenant ID participates in composite keys and foreign keys. The database can therefore reject an order in one tenant that refers to a customer ID existing only in another tenant. That structural protection complements application authorization; it does not decide who may run a query.

Other models organize access differently. A document model can keep a bounded nested object together, such as a configuration and its small set of options. A key-value model emphasizes retrieval by a known key. A graph model makes relationships and traversals central. A column-oriented analytical system organizes storage and execution for scanning selected columns and aggregating many records. These categories overlap in real products, and they do not determine transaction guarantees by themselves.

## Make invalid states difficult to store

A **primary key** identifies a row and rules out duplicate identity. A **foreign key** requires a referenced key to exist. `NOT NULL` rejects an absent value. `CHECK` constrains values or combinations of values in a row. `UNIQUE` enforces another uniqueness condition, such as a business identifier.

Here is part of the runnable SQLite lab's schema:

```sql
CREATE TABLE customers (
    tenant_id TEXT NOT NULL,
    customer_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    PRIMARY KEY (tenant_id, customer_id)
) STRICT;

CREATE TABLE orders (
    tenant_id TEXT NOT NULL,
    order_id INTEGER NOT NULL,
    customer_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'paid', 'cancelled')),
    created_at TEXT NOT NULL,
    PRIMARY KEY (tenant_id, order_id),
    FOREIGN KEY (tenant_id, customer_id)
        REFERENCES customers(tenant_id, customer_id)
) STRICT;
```

`STRICT` is a SQLite-specific table option available from version 3.37.0; it is not portable SQL syntax. The lab uses it to reject inappropriate stored types. SQLite's ordinary tables have flexible typing and affinity rules, so examples should state which mode they rely on. See [SQLite's datatype documentation](https://www.sqlite.org/datatype3.html).

Constraints do not express every domain rule automatically. The status check above allows three values but does not enforce a transition such as “a cancelled order cannot become paid.” A foreign key proves that a customer exists, not that the current caller owns that customer account. Some rules need transaction logic, authorization, or a different schema.

Also combine `CHECK` with `NOT NULL` when a missing value is invalid. In SQL, a check that evaluates to unknown can pass; `CHECK (quantity > 0)` alone should not be read as “quantity must be present and positive.” PostgreSQL's [constraint documentation](https://www.postgresql.org/docs/current/ddl-constraints.html) explains this behavior and the scope of row checks.

In SQLite, enable and verify foreign-key enforcement for each connection:

```sql
PRAGMA foreign_keys = ON;
PRAGMA foreign_keys;
```

The lab expects the second statement to return `1`. Do this before beginning a transaction; do not assume that writing a `REFERENCES` clause is enough in every SQLite connection configuration. The [foreign-key documentation](https://www.sqlite.org/foreignkeys.html) describes enforcement and its configuration.

## Run the order system locally

The [database lab](examples/database_lab.py) creates an in-memory SQLite database, enables foreign keys, defines the complete schema, and inserts fictional data for two tenants. It makes no network requests and creates no persistent database file.

```sh
python3 300-systems/databases/examples/database_lab.py
python3 -m unittest discover -s 300-systems/databases/examples -p 'test_*.py' -v
```

Its output is:

```text
paid customer totals: [(1, 'Alice', 3200), (2, 'Bob', 0), (3, 'Cara', 0)]
incorrect join totals: (5000, 5000)
independent totals: (2500, 2500)
running paid total: [(101, 2500, 2500), (102, 700, 3200)]
```

Amounts are integer cents in one fictional teaching currency. Real money handling also requires a currency, its scale, explicit rounding rules, and a decision about maximum amounts. Binary floating-point arithmetic is a poor default for exact decimal monetary accounting; integer minor units or an appropriate decimal type are common choices, depending on the domain.

The deliberately incorrect total is part of the lesson. One order has two line items and two payments. Joining both child tables directly creates four combinations, duplicating both amounts before summing them. Pre-aggregating each child table to one row per order restores the correct total. The next chapter explains the query and why `DISTINCT` is not a general repair for this mistake.

The tests verify rejected orphan references, a cross-tenant reference, invalid quantities and types, safe parameter binding, and rollback of a multi-statement operation. They also show that a customer with no paid orders can remain in a report with a zero total rather than disappearing accidentally.

## Understand what a query asks the engine to do

SQL is declarative: a query describes the desired result, while the optimizer chooses an execution plan. A join might use indexed lookups, a hash table, or a merge over ordered inputs. The best choice depends on data size, value distribution, available indexes, memory, and the query's predicates.

For example, finding one order by its key differs from summing every payment for a year. An index that is excellent for the lookup may not help a query that must inspect most rows anyway. A sequential scan is not automatically a sign of a bad plan.

Use `EXPLAIN` to inspect the chosen plan. PostgreSQL's `EXPLAIN ANALYZE` actually executes the statement and reports observed work; it is not a harmless preview of a write query. Compare estimates with actual row counts, and investigate large mismatches before assuming that adding an index is the answer. See [Using EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html).

Bind values using the database driver rather than concatenating user input into SQL. Binding keeps a value from becoming SQL syntax. It does not authorize that value: an application must still prevent a caller from selecting another tenant's ID. [Api Design](../architecture/api-design.md) and [Authentication Authorization](../security/authentication-authorization.md) connect query execution to the request boundary.

## Indexes trade write work and space for access paths

An index stores an additional organization of data that helps certain searches or orderings. A B-tree supports ordered traversal, equality lookup, and ranges for suitable operators. A composite index orders by several keys, which can make a query such as “this tenant, this customer, most recent orders” efficient.

The lab creates:

```sql
CREATE INDEX orders_customer_idx
ON orders(tenant_id, customer_id, created_at);
```

The column order reflects that access pattern. It is not a universal recommendation for every query on the table. Adding `status`, changing the sort order, or querying all tenants can change which index is useful. Check the actual query plan and measured workload.

Indexes consume storage and must be maintained on writes. A table with many redundant indexes can become slower to update, and creating an index can consume substantial CPU, memory, and I/O. PostgreSQL offers [several index types](https://www.postgresql.org/docs/current/indexes-types.html), including types suited to inverted and range-summary access patterns. Choose the structure for the operators and data rather than treating “indexed” as a single performance property.

Storage engines also differ. Log-structured merge designs buffer writes and merge sorted runs over time; B-tree-oriented designs update an ordered page structure. Compaction, caching, write amplification, and read amplification influence the tradeoff. A design advertised as write-optimized is not automatically faster for every write workload or operational budget. The [LevelDB implementation notes](https://github.com/google/leveldb/blob/main/doc/impl.md) provide a concrete example of log files, sorted tables, and compaction.

For embeddings, nearest-neighbor ordering requires different access paths from ordinary key lookup. [Vector Databases Guide](../../400-ai-ml/02-core-skills/vector-databases-guide.md) shows how vector search can coexist with SQL and relational metadata, while still requiring its own recall and filtering evaluation.

## Normalize facts that need one authoritative home

Suppose every order row stores the customer's current name and address. Correcting the current address now requires updating many rows, and a partial update can leave contradictory values. Normalization uses dependencies among attributes to reduce such update anomalies.

In the simple design, a customer's current profile belongs in `customers`, while an order references that customer. A functional dependency such as `(tenant_id, customer_id) -> name` expresses that the customer key determines the stored name in this relation. A key can consist of several attributes; it is not necessarily an automatically generated integer.

Normalization is not a command to eliminate every repeated value. An order's shipping address at purchase time may intentionally be a historical snapshot. Its meaning differs from the customer's current address, so storing both is not necessarily an anomaly. Likewise, an order line's agreed price is a historical fact and should survive a catalog-price change.

Denormalization deliberately stores derived or repeated data for an access pattern. A cached order total or materialized report can reduce read work, but introduces a maintenance obligation. Decide who updates it, whether updates are atomic with the source, and how to reconcile errors. A copied value without an update strategy becomes an accidental second source of truth.

Learn formal normal forms and decomposition in [Database Design Optimization](database-design-optimization.md) after understanding these anomalies. Their purpose is to preserve intended dependencies, not to maximize the number of tables.

## Transactions coordinate a change

A transaction groups database operations into a unit with defined commit, rollback, isolation, and durability behavior. In the lab, inserting a customer and an invalid order inside one transaction rolls back the successful customer insertion when the later statement fails. That prevents a partial result from being mistaken for completion of the intended operation.

ACID names four properties, but each needs its scope understood:

| Property | Question it addresses | What it does not establish by itself |
|---|---|---|
| Atomicity | Are the transaction's database changes committed together or rolled back? | That an unrelated external API call is rolled back |
| Consistency | Do valid transactions preserve declared and application-enforced invariants? | That the DBMS knows every business rule |
| Isolation | Which effects of concurrent transactions can be observed? | That every configured isolation level is serializable |
| Durability | Which failures can acknowledged commits survive under this configuration? | Survival of every disaster without backups or appropriate replication |

Isolation levels differ, and implementations with the same level name can provide different guarantees. PostgreSQL's repeatable-read behavior, for example, is stronger than the minimum SQL-standard allowance for phantom reads, yet it can still permit serialization anomalies. [Databases Transactions Acid](databases-transactions-acid.md) provides concrete schedules and remedies.

Durability also depends on configuration. PostgreSQL's [asynchronous commit documentation](https://www.postgresql.org/docs/current/wal-async-commit.html) explains that acknowledging a transaction before its log is durably flushed can lose recent acknowledged transactions after a crash. A database's product label does not replace understanding its configured failure model.

## Replication, backups, and partitioning solve different problems

Replication maintains additional copies that can support availability or read scaling, depending on the design. An asynchronous replica may lag behind the primary. Reading from it immediately after a write can therefore return older data unless the system provides an appropriate read-after-write strategy.

A backup preserves recoverable historical state. Replication is not a substitute: an accidental deletion can be replicated quickly. Test restoration, record recovery objectives, and ensure that encryption keys and required logs are available. A backup that has never been restored is incomplete evidence of recoverability.

Partitioning divides data into pieces. A table can be partitioned within one database for management or pruning; sharding distributes responsibility across nodes. Sharding can reduce work per node while making cross-shard joins, transactions, rebalancing, and uniqueness harder. A small table does not need sharding merely because the application might grow someday.

Caching stores reusable results or values closer to consumers. Its central correctness question is when a cached value stops being applicable. Include tenant scope and relevant versions in keys, and plan for invalidation or bounded staleness. The same principles apply to retrieved evidence and generated-answer caches in [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md).

## Understand CAP through a failed communication link

CAP concerns distributed services under communication failures. For an atomic read/write object, the relevant consistency property is linearizability: operations appear to take effect at a single point between invocation and response, respecting real-time order. Availability requires requests at non-failing participants to receive an appropriate response. During a partition, a service cannot guarantee both properties for all such operations. This is more precise than a general “choose any two” menu. Gilbert and Lynch explain the assumptions in [Perspectives on the CAP Theorem](https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf).

Imagine two replicas that cannot communicate. One acknowledges a new policy value; a later reader reaches the other replica. That replica cannot distinguish the acknowledged write from a world in which it never occurred. It must either avoid answering until it can establish the value or risk returning an older one.

This consistency meaning differs from ACID's invariant-preservation meaning. CAP also does not choose a database product for you: operation semantics, bounded staleness, latency, recovery, and which requests may be rejected still require design decisions. Continue in [Architecture Distributed Systems](../architecture/architecture-distributed-systems.md) for those models.

## Choose the simplest system that meets the workload

SQLite can be a strong fit for local, embedded, and appropriately scoped single-host applications. It is not merely a toy database. Its concurrency and deployment model matter: writes are serialized, and its standard WAL design allows readers and a writer to coexist but is not intended for multiple hosts sharing a database over a network filesystem. Read [SQLite isolation](https://www.sqlite.org/isolation.html) and [WAL behavior](https://www.sqlite.org/wal.html) before selecting that arrangement.

A client-server relational database can centralize concurrent access and provide a broader operational environment. A specialized search engine, analytical store, or graph service may serve a particular workload better. Add a second store when its benefits justify synchronization, monitoring, recovery, and access-control work across systems.

Before choosing a product, describe the data model, invariants, query shapes, expected volumes and concurrency, latency needs, failure tolerance, and operational capacity. Then test representative queries and failure cases. “SQL versus NoSQL” is too coarse to answer those questions.

## Test your understanding with the lab

> **Change one invariant:**
> Try inserting a line item with quantity zero, an order for a nonexistent customer, and an order in `shop-b` referring to a customer who exists only in `shop-a`. Explain which constraint rejects each operation. Then explain why those constraints still do not authorize a user to read `shop-b`.

<details>
<summary>Why can a database contain valid rows but an incorrect business result?</summary>

Row constraints may not express a cross-row invariant, an application transition, or an external effect. The schema, transaction logic, and authorization policy must work together.

</details>

<details>
<summary>Why does a join sometimes duplicate an amount?</summary>

A join returns combinations of matching rows. Joining two one-to-many child tables can multiply those combinations before aggregation. Aggregate each child to the intended grain or otherwise design the query to preserve that grain.

</details>

<details>
<summary>Why keep an order's historical price if the product already has a price?</summary>

The two values represent different facts: the agreed price for that purchase and the current catalog price. Updating the latter must not rewrite the former.

</details>

<details>
<summary>Why is a replica not enough protection against accidental deletion?</summary>

It can faithfully copy the deletion. Recovery requires an appropriate historical backup or retained log and a tested restoration process.

</details>

## Read further with a specific question

Use the [PostgreSQL manual](https://www.postgresql.org/docs/current/) for concrete SQL, constraint, planning, and concurrency behavior, and the [SQLite documentation](https://www.sqlite.org/docs.html) for its embedded architecture and configuration. These are implementation references, so compare their behavior instead of assuming all SQL engines are identical.

E. F. Codd's [1970 relational-model paper](https://research.ibm.com/publications/a-relational-model-of-data-for-large-shared-data-banks) explains the motivation for separating a logical data model from its physical representation. Read it for that design idea rather than as a manual for modern SQL syntax.

Martin Kleppmann's [Designing Data-Intensive Applications](https://dataintensive.net/) connects storage, replication, transactions, and distributed processing through their tradeoffs. Read it after working through the local lab so the failures and design choices have a concrete basis. Continue with [Databases Sql Fundamentals](databases-sql-fundamentals.md) to write correct queries and [Databases Transactions Acid](databases-transactions-acid.md) to reason about concurrent changes; [Databases Moc](../../900-system/_MOCs/databases-moc.md) maps the wider database material.
