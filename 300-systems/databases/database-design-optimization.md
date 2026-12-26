---
title: "Database Design and Optimization: Preserve Meaning, Measure Work"
created: 2025-11-24
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/databases
  - databases/sql
  - databases/optimization
  - databases/design
  - type/concept
  - level/advanced
related:
  - "../architecture/caching-strategies.md"
  - "../architecture/microservices-vs-monolith.md"
  - "../architecture/api-design.md"
  - "database-internals-complete.md"
prerequisites:
  - "databases-sql-fundamentals.md"
  - "databases-transactions-acid.md"
reading_time: 35
difficulty: 7
lang: en
---

# Database Design and Optimization: Preserve Meaning, Measure Work

A faster query is useful only if it still answers the intended question. Replacing a join with a limited subquery can make it fast by omitting rows. Replacing an offset with a timestamp cursor can skip records that share a timestamp. Adding a cache can make a slow answer arrive quickly while making it wrong for the next user. Database optimization therefore begins with semantics: which rows, which snapshot, which tenant, and which invariants must the result preserve?

This chapter uses a small publishing application to connect schema design, query shape, indexes, connection management, and migrations. Read [Databases Sql Fundamentals](databases-sql-fundamentals.md) for joins and aggregation and [Databases Transactions Acid](databases-transactions-acid.md) for concurrency. [Database Internals Complete](database-internals-complete.md) explains why the physical plans behave as they do. The local integration examples passed on PostgreSQL 17.11 and Node 25.4.0 with `pg` 8.23.1; primary documentation was checked on 2026-10-28.

## Model the facts before choosing their access paths

An author has an identity, a display name, and an email address within a tenant. A post belongs to one author in the same tenant and has a publication state. These statements should be reflected in constraints, not left as informal assumptions scattered through application code.

A surrogate ID identifies a row but does not automatically encode a business uniqueness rule. A unique email policy might apply within a tenant rather than globally. A foreign key on `author_id` alone can accept a reference to another tenant's author if IDs or access paths permit it. A composite foreign key makes that relationship explicit.

The [design lab](examples/postgres_design_lab.py) creates this schema, with a separate tenant table and deterministic fixture rows:

```sql
CREATE TABLE author (
    tenant_id integer REFERENCES tenant(id),
    id integer,
    name text NOT NULL,
    email text NOT NULL,
    PRIMARY KEY (tenant_id, id)
);

CREATE UNIQUE INDEX author_email
ON author (tenant_id, lower(email));

CREATE TABLE post (
    tenant_id integer NOT NULL,
    id integer NOT NULL,
    author_id integer NOT NULL,
    created_at timestamptz NOT NULL,
    title text NOT NULL,
    status text NOT NULL
        CHECK (status IN ('draft', 'published', 'deleted')),
    PRIMARY KEY (tenant_id, id),
    FOREIGN KEY (tenant_id, author_id)
        REFERENCES author (tenant_id, id)
);
```

The expression index implements this example's chosen case-normalization policy; it is not a complete specification of international email identity. The foreign key rejects cross-tenant references, while `NOT NULL` and `CHECK` prevent missing or unknown states. A `CHECK` condition alone can accept a null result under SQL's three-valued logic, so it does not replace `NOT NULL`. Authorization must still restrict which tenant a caller may act for. Constraints protect the database relationship even when one writer has a bug; they do not authenticate the writer.

Foreign keys also have performance consequences. PostgreSQL indexes the referenced unique key, but does not automatically create an index on every referencing column. An index on `(tenant_id, author_id)` may help author-based queries and checks during referenced-row updates or deletion. Whether it is worth maintaining depends on the workload and table size. A constraint's correctness role and an index's performance role should be evaluated separately.

## Normalization removes contradictory representations of one fact

A functional dependency $X \rightarrow Y$ means that equal values of attributes $X$ imply equal values of $Y$ in every valid instance of the relation. It is a rule of the modeled domain, not merely a coincidence in today's small dataset. For example, `(tenant_id, author_id)` determines the author's current name. Repeating that name in every post gives several stored representations of the same current fact, which can disagree after an incomplete update.

A **superkey** determines all attributes of a relation. A **candidate key** is a minimal superkey, and a **prime attribute** belongs to at least one candidate key. These definitions matter because normal forms concern all relevant dependencies and candidate keys, not just whichever column was declared `PRIMARY KEY`.

| Normal form | Condition in the usual relational model | Practical question |
|---|---|---|
| 1NF | Attributes hold values of their defined domains, without repeating groups in the relation structure | Is a list of independently queried facts being hidden inside one field? |
| 2NF | 1NF; every non-prime attribute depends on the whole of each candidate key | Does a property depend on only part of a composite identity? |
| 3NF | For every nontrivial dependency $X \rightarrow A$, $X$ is a superkey or $A$ is prime | Is a non-key fact being determined through another non-key fact? |
| BCNF | Every determinant of a nontrivial dependency is a superkey | Does any dependency use a determinant that is not a key? |

The [normalization chapter slides by Silberschatz, Korth, and Sudarshan](https://www.db-book.com/slides-dir/PDF-dir/ch7.pdf) give the formal 3NF condition and its dependency-preservation motivation. The common phrase “each non-key field depends on the key, the whole key, and nothing but the key” is a useful mnemonic, but the formal 3NF condition handles overlapping candidate keys more precisely. BCNF does not remove functional dependencies; it restricts which determinants are permitted. Arrays and JSON types are supported SQL values, so declaring that every array is automatically illegal confuses a modeling discussion with a product's type system. The important question is what facts and constraints the application needs to address independently.

Consider an order line identified by `(order_id, product_id)`. Its quantity depends on the whole key, while the current product name depends only on `product_id`. Moving current product attributes to a product relation prevents inconsistent copies. An order's agreed unit price, however, can be a historical fact belonging to that sale. Replacing it with today's product price would destroy information. Distinguish redundant current state from an intentional historical snapshot before “normalizing” a schema.

A decomposition must be **lossless**: joining its components under the stated dependencies should recover the original relation without invented combinations. It may also be desirable to preserve dependencies so they can be enforced locally. These goals can conflict when decomposing to BCNF. For a relation `(student, course, instructor)` with dependencies `(student, course) → instructor` and `instructor → course`, candidate keys include `(student, course)` and `(student, instructor)`. All three attributes are prime, so the relation satisfies 3NF, but `instructor → course` violates BCNF. Splitting into `(instructor, course)` and `(student, instructor)` is lossless under that dependency, yet the rule “one instructor per student/course” is no longer enforceable by checking each component independently.

The [Berkeley functional-dependency and decomposition notes](https://cs186berkeley.net/notes/note13/) develop closures, keys, BCNF, and lossless joins. Work through those ideas when the schema has overlapping identities; counting joins is not a substitute for understanding the dependencies.

## Denormalization creates a maintenance obligation

Denormalization stores a derived or duplicated representation to serve a workload more efficiently. A dashboard might store counts per author, or a search index might copy a post's title and author name. The design must specify the source of truth, update mechanism, freshness objective, and repair procedure. “Mostly reads” is insufficient: one source update can fan out to millions of copies.

A transactionally maintained summary can stay consistent with its source but adds write work and contention. A trigger that updates every post when an author changes name performs that fan-out inside the author transaction; it must also handle initial inserts, author reassignment, deletion, and concurrent changes. Showing only an author-update trigger leaves those cases unresolved. An asynchronous projection avoids holding that transaction open, but exposes a freshness gap and requires durable delivery, idempotency, and rebuilding. [Event Driven Architecture](../architecture/event-driven-architecture.md) explains the outbox and projection boundaries.

A PostgreSQL materialized view stores a query result. It does not refresh itself merely because the source changes. The lab inserts a new post, verifies that an author-count view is stale, then refreshes it and verifies the changed count. `REFRESH MATERIALIZED VIEW CONCURRENTLY` permits concurrent reads under documented requirements, including a qualifying unique index and an already populated view. It is not a general incremental-maintenance command, and only one refresh per view runs at a time. See [materialized-view refresh](https://www.postgresql.org/docs/current/sql-refreshmaterializedview.html).

Caching introduces similar questions. A cache key must include the scope that affects the answer, such as tenant, authorization context where appropriate, filters, and representation version. TTL bounds one kind of staleness but does not make a cached authorization decision universally safe. An update racing with cache population can repopulate an old value after invalidation. Explain that race and choose a strategy appropriate to the consistency contract before adding a second storage system. Continue with [Caching Strategies](../architecture/caching-strategies.md) for the dedicated treatment.

## Measure the expensive work before prescribing an index

Begin with a representative request and a budget: required latency, expected concurrency, result size, and acceptable staleness. Separate waiting for a connection, network transfer, query execution, lock waits, and application serialization. A one-millisecond query can still belong to a slow request if it is executed hundreds of times or waits in a saturated pool.

PostgreSQL's `pg_stat_statements` aggregates normalized statement statistics. Its current execution-time columns include `total_exec_time`, `mean_exec_time`, and `max_exec_time`; older examples using `total_time` and `mean_time` can fail on newer versions. After the extension and its required preload configuration have been installed by the database operator, this diagnostic identifies statements consuming the most aggregate execution time:

```sql
SELECT query, calls, total_exec_time, mean_exec_time, max_exec_time,
       rows, shared_blks_hit, shared_blks_read,
       temp_blks_read, temp_blks_written
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;
```

High total time identifies a different priority from high average time. A rare maintenance query and a modest query executed thousands of times per second deserve different interpretations. These statistics are not an endpoint latency percentile distribution, and a normalized query can hide severe parameter skew. Reset times, workload changes, observation windows, and permissions also affect interpretation. The [extension documentation](https://www.postgresql.org/docs/current/pgstatstatements.html) gives setup and field definitions.

Slow-query logging can reveal individual executions, but production logs need a deliberate retention and sensitive-data policy. A configuration assignment such as `log_min_duration_statement` belongs in PostgreSQL configuration or an appropriate SQL setting command, not in a SQL fence pretending to be a query. A one-second threshold is an example of a policy, not a universal default for every service.

Use plain `EXPLAIN` to inspect a plan without executing the statement. Use `EXPLAIN (ANALYZE, BUFFERS)` in a suitable environment to compare estimated and actual work. The latter executes writes too. Read row counts with loop counts, distinguish relative cost from elapsed time, and remember that parent timings include child work. A buffer read does not necessarily mean a physical device read. [Database Internals Complete](database-internals-complete.md) provides a real covering-index and visibility-map experiment rather than fabricated timing output.

Optimization then becomes a controlled comparison. Hold the query's meaning constant, inspect the suspected cause, change an access path or formulation, and compare correctness plus workload performance. Record dataset size and skew, cache state, concurrency, server version, configuration, and error behavior. Claims such as “one million rows always take five seconds without an index and five milliseconds with one” are unsupported without that context.

## Design an index for a predicate and an ordering

For a tenant's published-post feed, an appropriate candidate is:

```sql
CREATE INDEX post_feed
ON post (tenant_id, created_at DESC, id DESC)
WHERE status = 'published';
```

The tenant equality restricts the leading key, the remaining keys provide the feed order, and the partial predicate excludes irrelevant states. The query must make the predicate implication recognizable to the planner. A generic prepared plan with an unknown status parameter cannot simply assume that it means `'published'`; a custom plan may have more information. Predicate matching is not an arbitrary theorem prover. See [partial indexes](https://www.postgresql.org/docs/current/indexes-partial.html).

An index on `email` and an index on `lower(email)` represent different expressions. A query using the latter may benefit from a matching expression index, and making that index unique can enforce the chosen normalization policy. Functions, collations, casts, operator classes, and volatility requirements affect eligibility. It is too broad to say that any function makes all indexes unusable. [Expression indexes](https://www.postgresql.org/docs/current/indexes-expressional.html) explain the supported approach.

Composite indexes also deserve more precision than “the first column must always be in WHERE.” Leading equality conditions often make a conventional scan efficient, but an index can sometimes serve ordering, coverage, a full index scan, or version-dependent skip-scan strategies. The question is how much work the actual plan performs. Likewise, `OR`, negation, and low-cardinality columns do not categorically forbid index use; bitmap combinations, skew, partial indexes, and the required result can change the choice.

Substring search and full-text search answer different questions. `LIKE '%search%'` seeks a character pattern; text search uses a configured linguistic representation such as lexemes. Replacing one with the other can change results. PostgreSQL's [trigram extension](https://www.postgresql.org/docs/current/pgtrgm.html) offers index support for suitable pattern and similarity operations, while GIN text-search indexes support their own operators. Identify the desired matching semantics before choosing a search structure.

Indexes consume storage, cache, write bandwidth, and maintenance time. A covering index can reduce some table access, but PostgreSQL visibility checks can still require heap visits. A rarely scanned unique index may be essential for correctness; a low usage count alone is not permission to remove it. Observation windows can miss monthly jobs, failover roles, or workloads served elsewhere. Review constraints and dependencies as well as scan counts.

`CREATE INDEX CONCURRENTLY` avoids the ordinary build's long write-blocking phase, but it is not lock-free or guaranteed to have no production impact. It performs additional work, can wait for transactions, cannot run inside a transaction block, and may leave an invalid index after failure. Unique-build failures have further consequences that need inspection. The [index-creation manual](https://www.postgresql.org/docs/current/sql-createindex.html) supplies the recovery and concurrency rules. Budget build I/O, WAL, disk space, and replica lag rather than promising a fixed two-times duration.

## Reduce round trips without changing cardinality

The N+1 pattern retrieves a parent list, then issues one query per parent for related data. It is a pattern of application/database interaction, not another name for the executor's nested-loop join. A database nested loop can be an excellent indexed plan inside one query; a hundred sequential application round trips add network and scheduling work even when each lookup is cheap.

A join can load a post and its author together because the author reference identifies at most one matching author. Joining posts to tags is different: one post may produce several result rows. Applying `LIMIT 20` after that join limits joined rows, not necessarily twenty distinct posts. Fetch the parent page first, then load its collections in a batch, or use a query structure whose parent-page semantics are explicit. A left join is necessary when missing optional related data should not remove the parent.

A batched lookup needs an output contract. The backend may return rows in a different order or omit missing keys. The caller must map results back to the requested keys, preserve duplicates when relevant, and represent missing or forbidden results deliberately. Authorization belongs inside the batch query or its equivalent boundary; batching across tenants without a scoped key can leak data. The executable GraphQL/DataLoader examples in [Api Graphql Deep Dive](../architecture/api-graphql-deep-dive.md) demonstrate request-scoped loading.

DataLoader groups loads scheduled within its dispatch window. Issuing independent loads before awaiting them permits batching; awaiting one `.load()` before issuing the next generally creates separate dispatches. Its batch function must return an array of the same length and positional correspondence as the keys. Its memoization cache is normally scoped to a request and must not be mistaken for a shared authorization-aware cache. The [DataLoader project](https://github.com/graphql/dataloader) defines these contracts.

Django's `select_related()` follows suitable single-valued relationships through SQL joins, while `prefetch_related()` performs separate retrieval and assembly for broader relationship types. The exact query count depends on the relationship graph and usage; the methods do not promise that every object graph becomes one query. Other ORMs have different lazy-loading APIs. Merely reading a Sequelize association property does not establish the implicit database lookup shown in some Python-style examples. Inspect generated SQL and request traces rather than transferring one ORM's behavior to another. [Django QuerySet documentation](https://docs.djangoproject.com/en/6.0/ref/models/querysets/) explains the distinction.

## Preserve semantics when rewriting SQL

Two superficially similar queries can differ in duplicates, null handling, ordering, or rows omitted by a limit. Rewriting `WHERE a OR b` as two branches joined by `UNION ALL` duplicates a row that satisfies both predicates. `UNION` removes duplicates, but deduplication of projected values can itself change multiplicity when distinct source rows have identical projected fields. The lab uses a primary-key projection to isolate the first counterexample: three matching rows become four under the incorrect `UNION ALL` rewrite.

A correlated `LATERAL` subquery is useful when its intended meaning is “the latest three comments for each selected post.” Adding `LIMIT 3` to replace an unrestricted join changes the result; it is not a harmless optimizer hint. An `ORDER BY` is also required to define which three. The lab demonstrates an unrestricted join returning three child rows while a per-parent `LIMIT 1` returns two.

The textual order of ordinary inner joins does not generally force PostgreSQL's physical join order. Replacing them with a CTE likewise does not automatically materialize an intermediate result. PostgreSQL can fold suitable side-effect-free CTEs into the surrounding query, and `MATERIALIZED` or `NOT MATERIALIZED` changes that behavior under documented conditions. Forcing materialization can prevent useful predicate pushdown; forcing folding can repeat expensive work. Read the [WITH-query documentation](https://www.postgresql.org/docs/current/queries-with.html) and verify the actual plan.

Filter pushdown, join reordering, and subquery decorrelation can be valuable transformations when they preserve meaning. Outer joins and volatile expressions impose additional constraints. A performance comparison should therefore compare result sets or multisets where appropriate, not just elapsed time. Explicit column projection also reduces unnecessary transfer and makes the result contract clearer, but `SELECT *` is not inherently invalid in exploratory work or every internal query.

## Pagination needs a total order and a continuation contract

Offset pagination asks the database to produce an ordered result and discard a prefix. A deep offset commonly requires processing many rows that will not be returned. That can be expensive, but exact work depends on the plan; shallow administrative pages can still be a reasonable use. It also has a concurrency issue: inserting a new row before the current offset can shift a row from the previous page into the next page.

Keyset pagination continues after a known ordered key. A timestamp alone is often not unique, so the order must include a tie-breaker. For the tenant feed, use `(created_at DESC, id DESC)`, with both values non-null and a suitable index. After a page ends at a particular pair, the next query is:

```sql
SELECT id, created_at, title
FROM post
WHERE tenant_id = 1
  AND status = 'published'
  AND (created_at, id) < ('2026-01-01 00:00:02+00'::timestamptz, 7)
ORDER BY created_at DESC, id DESC
LIMIT 2;
```

The literal values make the fixture reproducible; application code must bind values as parameters. The comparison includes the timestamp tie and the ID tie-breaker. Using only `created_at < cursor_time` skips other rows at the same timestamp. Omitting `ORDER BY` makes any pagination contract unreliable. Mixed sort directions, nullable keys, and custom collation require a predicate matching that exact ordering rather than blindly copying this tuple comparison.

```mermaid
flowchart LR
    A[First page ends at time T and ID 7] --> B[Next page uses key less than T and 7]
    N[Newer post is inserted] --> O[OFFSET positions shift]
    N --> K[Existing key boundary stays fixed]
    B --> K
    K --> R[Older matching rows follow]
```

The fixture deliberately places three posts at one timestamp and uses a two-row page. Tests prove that the composite cursor visits all matching rows exactly once on the fixed dataset, while the timestamp-only cursor loses one. A new insertion then demonstrates an offset duplicate and an unchanged keyset boundary. This tests correctness; it does not claim constant latency for every page size or data distribution.

Keyset pagination is not automatically a historical snapshot. Updates to ordering keys can move rows across the boundary, deletions can remove them, and filters can change between requests. Stable sort keys, snapshot or version semantics, and a clear product contract determine what a user should expect. The cursor should bind tenant, filters, sort direction, and representation version as appropriate, and its encoding should prevent unauthorized alteration where that affects access or cost. [Api Design](../architecture/api-design.md) and [Api Rest Deep Dive](../architecture/api-rest-deep-dive.md) cover the client-facing cursor contract.

## Connection pools are bounded queues with session state

A pool reuses connections and limits how many operations can hold a database session at once. It avoids repeated setup work, but acquisition is not guaranteed to be instantaneous. If every connection is busy, requests wait or time out. Making the pool arbitrarily larger can overload the server, increase contention, and move the queue into a less controlled layer.

Size the system-wide connection budget, including all application instances, workers, maintenance clients, and reserve capacity. A pool of twenty connections in each of fifty replicas is a different deployment from one pool of twenty. The old formula based on CPU cores and disk spindles is at most a workload-specific heuristic, not a universal answer for SSDs, serverless applications, or remote databases. Measure throughput and tail latency while varying concurrency, and observe pool wait time separately from query execution.

For one independent statement, node-postgres `pool.query()` acquires and returns a connection. A transaction must instead use the same checked-out client for `BEGIN`, every statement, and `COMMIT` or `ROLLBACK`. Calling `pool.query()` for successive transaction statements can send them to different sessions. The [pooling](https://node-postgres.com/features/pooling) and [transaction](https://node-postgres.com/features/transactions) guides document this distinction.

The complete [pool contract](examples/postgres_pool_contract.cjs) implements a transaction helper. It rolls back when the callback fails, releases the connection in `finally`, and discards it if rollback itself fails. A commit whose acknowledgement is lost remains an application reconciliation problem; blindly retrying the callback is not made safe by the helper. Its six real checks verify reuse, rollback, successful commit, queueing at a one-connection limit, persistent session state, and transaction-local state.

Returning a client to the pool does not reset every `SET` command, temporary object, or application assumption. The lab sets `application_name`, returns the connection, and observes that the next borrower inherits it. `SET LOCAL` expires at transaction end and is preferable for settings intended only for that transaction. Tenant state deserves particular care: an unchecked reused session variable must not determine another user's authorization. Server-side poolers introduce their own session-versus-transaction pooling compatibility rules; verify features such as prepared statements, temporary tables, and advisory locks against the chosen mode and version.

Keep transactions short and avoid holding a connection while waiting for unrelated remote services or a user decision. Set acquisition, statement, lock, and request deadlines according to their different purposes. On shutdown, stop accepting work, let bounded in-flight operations finish or cancel them deliberately, then close the pool. Observing idle-in-transaction sessions, queued requests, and rejected acquisitions provides more useful evidence than counting open connections alone.

## Migrate with explicit progress and compatible writers

A schema migration is a period during which different application versions may coexist. The expand–migrate–contract pattern first introduces a compatible representation, then moves data and readers, and removes the old representation only after old writers and rollback needs have been addressed. Adding a nullable column does not by itself solve the transition.

Suppose `old_name` may legitimately be null. A backfill that repeatedly selects `WHERE new_name IS NULL` and copies `old_name` will keep selecting those null-source rows forever. It also cannot distinguish “not migrated” from “migrated to null.” The fixture makes progress explicit:

```sql
CREATE TABLE profile (
    id integer PRIMARY KEY,
    old_name text,
    new_name text,
    name_migrated boolean NOT NULL DEFAULT false
);
```

Each bounded batch locks selected rows, reads the authoritative current source value, writes the target, and marks completion in the same transaction:

```sql
WITH batch AS (
    SELECT id
    FROM profile
    WHERE NOT name_migrated
    ORDER BY id
    LIMIT 2
    FOR UPDATE
)
UPDATE profile AS p
SET new_name = p.old_name,
    name_migrated = true
FROM batch AS b
WHERE p.id = b.id
RETURNING p.id;
```

The runner commits each batch as a separate client operation and stops when no rows are returned. Re-running after completion changes nothing, including for a null source. The lab also models a compatible writer that already changed both fields and marked the row complete, then verifies that the backfill preserves that newer value. This is a single-worker fixture; a multi-worker runner using `SKIP LOCKED` needs a completion protocol because an empty batch can mean that unfinished rows are currently locked elsewhere.

Writer compatibility is the central invariant. Before the backfill is relied upon, every active writer must maintain the chosen source and target rule, or an equivalent database mechanism must do so. An old writer that updates only `old_name` after `name_migrated=true` can make the target stale again. A migration marker records progress; it does not magically control obsolete writers. For transformations that read values outside the update transaction, a version comparison or row-locking protocol must prevent overwriting newer state.

A realistic migration therefore has a deployment barrier, a restartable backfill, reconciliation, a reader cutover, an observation period, and a separately authorized contraction step. Monitor row progress, lock waits, WAL volume, replica lag, dead tuples, and disk headroom. Backfill batches should be bounded by measured impact rather than a universal ten-thousand-row rule. Throttle and retry with clear failure handling; do not assume that wrapping a loop in `DO` makes transaction control valid in every invocation context.

DDL still acquires locks. A metadata-only change can wait behind an old transaction and then affect other requests queued behind it. Supported `NOT VALID` constraints and later `VALIDATE CONSTRAINT` can separate enforcement for new writes from checking existing rows, but the commands have specific lock and object restrictions. Use a deliberate lock timeout and an abort/retry plan. The [ALTER TABLE manual](https://www.postgresql.org/docs/current/sql-altertable.html) explains the actual operation rather than promising “zero downtime” from a sequence of SQL statements alone.

## Multiple databases add boundaries as well as capabilities

SQL versus NoSQL is too broad to select an architecture. Relational systems can store JSON and scale through replicas or distributed extensions. Document databases can support joins and multi-document transactions under specific configurations; MongoDB's [`$lookup`](https://www.mongodb.com/docs/manual/reference/operator/aggregation/lookup/) and [transaction documentation](https://www.mongodb.com/docs/manual/core/transactions/) directly contradict the blanket claims that it has neither. A key-value API does not imply that the entire system is an in-memory cache, and a wide-column store is not the same physical model as an analytical column store.

Polyglot persistence can be justified when one system owns transactional orders and another serves specialized search. The boundary needs an update protocol, version or freshness rules, deletion propagation, access controls, backup, and reconciliation. A transaction in PostgreSQL does not atomically include an independent Redis write or search-index update. An outbox can make an update durable for later delivery, while the derived store remains temporarily behind. Whether that lag is acceptable depends on the operation: search suggestions and authorization decisions have different requirements.

Choose from a workload description, not a list assigning each product a universal role. Consider supported queries and invariants, operational competence, failure recovery, migration cost, and the cost of serving the whole request. [Databases Replication Sharding](databases-replication-sharding.md) covers distributed placement and failover; [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) covers effects spanning transactional boundaries. Splitting a service or adopting event sourcing does not automatically solve those problems.

## Reproduce the checks and extend the design

The standard-library PostgreSQL runner creates and removes its own private Unix-socket-only cluster. It ignores inherited `PG*` settings and never connects to an existing application database:

```bash
python3 300-systems/databases/examples/postgres_design_lab.py
```

Thirteen checks cover tenant relationships, expression uniqueness, state constraints, timestamp ties, insertion between pages, incorrect SQL rewrites, null-safe migration progress, restartability, materialized-view freshness, and current query-statistics fields. The companion Node contract adds six connection-pool checks. To reproduce that optional part, install the pinned package in a disposable directory and pass its absolute module path:

```bash
npm install --prefix /tmp/tech-design-runtime --ignore-scripts --no-audit --no-fund pg@8.23.1
python3 300-systems/databases/examples/postgres_design_lab.py \
  --node-pg /tmp/tech-design-runtime/node_modules/pg
```

The pool fixture uses a size of one to expose queueing and reuse, not as a production recommendation. The integration suite does not benchmark latency, test every isolation schedule, or prove a migration safe with old application versions still running. Its value is that the examples produce the documented counterexamples and corrected results.

To extend the exercise, add tags without changing the number of parent posts in a page. Decide whether an author's old display name should remain on a historical publication. Design a migration rollback after new writers have stopped maintaining the old field. For each answer, state the invariant first, then the query or protocol, and finally the observation that would falsify your design.

For deeper study, Codd's relational model supplies the conceptual foundation, while the later normalization literature develops the dependency conditions. Selinger and colleagues' 1979 [System R access-path paper](https://research.ibm.com/publications/access-path-selection-in-a-relational-database-management-system) is a foundational cost-based optimization reference; it should not be reduced to an unsupported claim that every modern planner uses the same algorithm. Ramakrishnan and Gehrke's *Database Management Systems* develops relational design and query processing. Petrov's *Database Internals* explains storage mechanisms, and Kleppmann's *Designing Data-Intensive Applications* connects representations and distributed boundaries. Continue with [Databases Monitoring Security](databases-monitoring-security.md) and [Databases Backup Recovery](databases-backup-recovery.md) for operational observation and recovery, and [Databases Overview](databases-overview.md) for the wider database route.
