---
title: "PostgreSQL, MySQL, and SQLite: Engine Behavior and Operational Contracts"
created: 2025-12-30
modified: 2026-10-28
technical_review: 2026-10-28
type: guide
status: published
confidence: high
lang: en
tags:
  - topic/databases
  - type/guide
  - level/intermediate
related:
  - "databases-sql-fundamentals.md"
  - "nosql-databases-complete.md"
  - "database-internals-complete.md"
prerequisites:
  - "databases-sql-fundamentals.md"
  - "databases-transactions-acid.md"
reading_time: 28
difficulty: 5
---

# PostgreSQL, MySQL, and SQLite: Engine Behavior and Operational Contracts

The same SQL transaction can run through very different machinery. PostgreSQL coordinates client sessions through server processes and shared state. MySQL separates a server layer from storage engines such as InnoDB. SQLite executes inside the application process and coordinates access to a database file. These choices affect concurrency, recovery, memory, deployment, and the meaning of an operational change.

This chapter follows those mechanisms rather than ranking the products as “powerful,” “simple,” and “small.” A mobile application's local database, a shared server handling many independent writers, and a managed service face different operating constraints. Begin with [Databases Overview](databases-overview.md), [Databases Sql Fundamentals](databases-sql-fundamentals.md), and [Databases Transactions Acid](databases-transactions-acid.md); use [Database Internals Complete](database-internals-complete.md) when you need the storage algorithms beneath the behavior described here.

The documentation review is dated October 28, 2026. The new executable fixtures use **PostgreSQL 17.11** and **SQLite 3.53.0** installed locally. Those are test-runtime identities, not a recommendation to deploy an old PostgreSQL patch or a claim that all current PostgreSQL features were executed. MySQL details are checked against Oracle's **MySQL 8.4 manual**; no local MySQL server was executed. Current documentation, installed versions, and deployed capabilities must remain separate facts.

## Compare boundaries before feature lists

| Question | PostgreSQL | MySQL with InnoDB | SQLite |
|---|---|---|---|
| Where does SQL execute? | In a database server, normally with a backend process per client connection | In the MySQL server using the selected engine | In a library inside the application process |
| Where are earlier row states represented? | Tuple versions and visibility metadata, with cleanup/reuse work | Undo records support consistent reads and rollback; purge reclaims obsolete history | Journal-mode-dependent snapshots; WAL readers use committed database/WAL state |
| What coordinates writes? | Locks, visibility rules, constraints, and chosen isolation | InnoDB locks, undo/MVCC, constraints, and chosen isolation | One active writer per database, coordinated through file/shared-memory locking |
| What deployment responsibility appears? | Server identities, connections, resource admission, maintenance, recovery | Server and engine configuration, connections, maintenance, recovery | File ownership, connection/thread use, filesystem semantics, lifecycle and backup |

These are starting distinctions, not capacity limits. PostgreSQL and MySQL do not have unlimited concurrent reads or database size in every relevant sense. SQLite is not confined to tiny prototypes, and multiple processes can use it when their access and filesystem assumptions fit. Avoid theoretical maximum-size tables that compare different limits, build options, and row-storage definitions as if they were practical sizing advice.

SQL support is also versioned. Modern SQLite supports RIGHT and FULL OUTER JOIN, window functions, recursive CTEs, materialization hints, JSON functions and its own JSONB format. It supports application-defined functions and loadable extensions when the build and policy allow them. MySQL's InnoDB, NDB, and other engine behaviors must not be merged into a single capability row. PostgreSQL uses the PostgreSQL License, not simply the MIT license; its [license text](https://www.postgresql.org/about/licence/) defines the actual terms.

## Versions reduce some blocking and create history to manage

MVCC lets a reader use an appropriate earlier version rather than always waiting for a concurrent writer. It does not mean that every transaction gets one snapshot for its entire lifetime. The isolation level and operation determine that boundary. Nor does it eliminate locks: writers can conflict, explicit locking reads wait, and schema or maintenance operations have their own lock requirements.

PostgreSQL's [MVCC introduction](https://www.postgresql.org/docs/current/mvcc-intro.html) explains snapshot visibility alongside its locking mechanisms. Its normal Read Committed statements can see different committed states across a transaction. Repeatable Read provides a transaction snapshot with PostgreSQL's documented behavior, while Serializable adds protection against nonserializable outcomes and can require retries. The name Read Uncommitted is accepted but provides Read Committed behavior, not dirty reads. The reviewed two-connection exercises in [Databases Transactions Acid](databases-transactions-acid.md) demonstrate those distinctions.

InnoDB reconstructs earlier versions using [undo information](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-multi-versioning.html). Under its default Repeatable Read, consistent nonlocking reads normally use the established snapshot, while locking reads and writes have different rules. [The isolation manual](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-transaction-isolation-levels.html) explains record/gap/next-key behavior and why a unique-key lookup differs from a range. A generic “Repeatable Read permits phantoms” table is not a substitute for the actual engine's read and lock semantics.

```mermaid
flowchart LR
    R[Reader needs an earlier visible state] --> P[PostgreSQL tuple visibility]
    R --> I[InnoDB undo reconstruction]
    R --> S[SQLite WAL snapshot boundary]
    P --> C[Retain history while needed]
    I --> C
    S --> C
    C --> M[Cleanup, purge, or checkpoint can be delayed]
```

A long-lived reader can therefore impose work even without blocking an ordinary update directly. PostgreSQL may need to retain tuple versions, InnoDB's purge cannot discard undo still needed by a read view, and SQLite may be unable to complete a checkpoint while an older reader is active. A read-only workload is not automatically maintenance-free. Bound transaction lifetimes, close idle transactions, and observe retained history rather than blaming every growth problem on the last writer.

## WAL is an ordering rule, not one universal recovery algorithm

Write-ahead logging requires the relevant log state to reach stable storage before dependent dirty data pages are written under the recovery protocol. A durable commit acknowledgement also depends on the selected flush policy and failure model. Updating a row in a memory buffer is not the same event as writing a page to disk, and generating a log record is not the same as durably flushing it.

[PostgreSQL's WAL explanation](https://www.postgresql.org/docs/current/wal-intro.html) describes redo-based recovery and the relationship to data-file writes. Uncommitted tuple visibility is handled through its transaction/visibility machinery; it should not be described as implementing the complete ARIES analysis/redo/undo algorithm merely because it has WAL. ARIES is an important recovery design to study in [Database Internals Complete](database-internals-complete.md), with its own assumptions and mechanisms.

InnoDB has [redo logging](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-redo-log.html) for recovery and undo information for rollback and earlier versions. The MySQL [binary log](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/binary-log.html) serves a different role, including replication and recovery workflows. “Redo log equals binlog” would hide a critical configuration boundary. Durability and recovery claims need the engine's flush settings, binary-log policy where relevant, storage behavior, and acknowledged-write contract.

SQLite's rollback journal and WAL mode are different recovery/concurrency mechanisms. In WAL mode, committed changes reside in the WAL until checkpoint work transfers the appropriate pages back to the database file. A WAL file is not a user-managed replication stream or an automatic backup. While the database is live, copying only the main file can omit committed state; use a supported backup/snapshot procedure. [Databases Backup Recovery](databases-backup-recovery.md) explains why a recoverable copy and a running replica solve different problems.

## PostgreSQL: processes, shared state, and resource budgets

The [architecture tutorial](https://www.postgresql.org/docs/current/tutorial-arch.html) describes the server and backend processes. Backends share buffers and coordination structures, and background processes perform tasks such as WAL writing, checkpointing, and vacuum work. Historical diagrams that always include a separate statistics-collector process can become stale as implementation details change; use the target version's process and monitoring documentation.

A backend per connection makes admission and pooling relevant, but no fixed “TCP creation always costs 20–50 ms” rule follows. Authentication, TLS, process work, placement, and load affect connection latency. A pool bounds and reuses server connections; transaction pooling also changes the lifetime of session state. Apply the actual pool contract to prepared statements, temporary objects, locks, and session settings. The executed pool exercises in [Database Design Optimization](database-design-optimization.md) are a better starting point than setting the largest possible connection count.

Memory budgets must account for shared buffers, connection-associated work, concurrent query operators, maintenance, extensions, operating-system caching, and headroom. A per-operation allocation multiplied by simultaneous operators and sessions can exceed a casual “per query” estimate. Change resource settings to address measured work; raising a hash/sort budget is not a universal remedy for a slow join.

## PostgreSQL JSON: representation, meaning, and indexable predicates

PostgreSQL `json` preserves its input textual representation, including duplicate object members. `jsonb` stores a decomposed representation, does not preserve formatting/key order, and retains the last value for a duplicate key. The [JSON manual](https://www.postgresql.org/docs/current/datatype-json.html) explains those tradeoffs and indexing. Neither representation is universally faster for every workload, and arbitrary casts can fail if documents contain unexpected types.

This complete fixture is used by the executable contract:

```sql
CREATE TABLE products (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant text NOT NULL,
    name text NOT NULL,
    attributes jsonb NOT NULL CHECK (jsonb_typeof(attributes) = 'object')
);
INSERT INTO products (tenant, name, attributes) VALUES
('shop', 'Phone', '{"brand":"Alpha","specs":{"storage":256},"nullable":null}'),
('shop', 'Tablet', '{"brand":"Beta","specs":{"storage":128}}');
```

The shape constraint rejects an array at the root; it does not impose a complete product schema or authorize a tenant. Decide which values need relational columns/constraints and which can remain flexible attributes. A financial amount or shared referenced identity should not be hidden inside JSON merely to avoid choosing its type and rules.

```sql
SELECT attributes -> 'brand' AS json_value,
       attributes ->> 'brand' AS text_value,
       attributes #>> '{specs,storage}' AS storage_text
FROM products WHERE id = 1;

SELECT attributes -> 'absent' IS NULL AS absent_is_sql_null,
       attributes -> 'nullable' IS NULL AS json_null_is_sql_null,
       jsonb_typeof(attributes -> 'nullable') AS json_null_type
FROM products WHERE id = 1;
```

The first query returns a JSON string, a text string, and text extracted from a nested number. In the second, a missing member produces SQL NULL, while the explicit JSON null remains a JSON value whose type is `null`. Text extraction maps JSON null to SQL NULL as well, so the operator you choose changes which distinction remains visible. The runtime fixture checks both cases.

```sql
UPDATE products
SET attributes = jsonb_set(attributes, '{specs,storage}', '512')
WHERE id = 1;

SELECT jsonb_set('{}'::jsonb, '{missing,leaf}', '1');
SELECT '{"a":{"x":1,"y":2}}'::jsonb || '{"a":{"x":9}}'::jsonb;
```

The update changes a nested value without discarding `brand`. The next expression does not invent missing intermediate objects, and `||` replaces a conflicting top-level member rather than recursively merging nested objects. Treating either as an automatic deep-patch operation would lose or omit data. Concurrent updates still need an appropriate row/transaction contract; JSON syntax does not make independent read-modify-write cycles safe.

Index selection follows the predicate and operator class:

```sql
CREATE INDEX products_gin ON products USING gin (attributes);
CREATE INDEX products_brand ON products ((attributes ->> 'brand'));

SELECT id FROM products WHERE attributes @> '{"brand":"Alpha"}';
SELECT id FROM products WHERE attributes ->> 'brand' = 'Alpha';
```

The default GIN `jsonb_ops` supports containment, supported existence operators, and indexable JSON-path matches. The alternative `jsonb_path_ops` supports `@>`, `@?`, and `@@`, but not key-existence operators such as `?`. It is not merely “the operator class for `@>` only.” An expression index on an extracted member is a different access path, and an index on the whole document does not automatically match every nested expression.

```sql
CREATE INDEX products_path ON products USING gin (attributes jsonb_path_ops);
SELECT id FROM products WHERE attributes @@ '$.brand == "Alpha"';
```

The [PostgreSQL contract](examples/postgres_engine_contract.py) seeds a larger fixture and checks these access-path distinctions, as well as JSON representation, updates, shape refusal, vacuum, and reindex completion. Where it disables sequential scans, that setting is explicitly an **eligibility diagnostic**; it does not establish that the index is the natural best plan or a performance win. Compare real plans and measurements separately through [Database Design Optimization](database-design-optimization.md).

## Extensions have their own installation, semantics, and lifecycle

An extension can add types, operators, indexes, functions, and background behavior. Its package must be available for the server's platform/version, its SQL objects installed under appropriate privileges, and its upgrade/backup/recovery process understood. A managed service may support only selected versions or features. `CREATE EXTENSION IF NOT EXISTS` cannot install absent native binaries or prove that an existing extension has the intended version.

PostGIS supplies spatial types and functions. [ST_DWithin](https://postgis.net/docs/ST_DWithin.html) uses the geometry's coordinate units for geometry arguments, and meters for geography arguments. A longitude/latitude geometry in SRID 4326 is not automatically a distance in meters. The index expression must fit the chosen geometry/geography predicate; casting a column in a query does not mean an index on a different expression is sufficient.

pgvector adds vector types and distance/index operations. Choose dimension, embedding/version contract, metric, approximate-index parameters, and filter/authorization behavior together. A placeholder vector such as `[0.1,0.2,...]` is not runnable input, and an IVFFlat index should not be treated as a generic empty-table initialization ritual. The [project documentation](https://github.com/pgvector/pgvector) and [Vector Databases Guide](../../400-ai-ml/02-core-skills/vector-databases-guide.md) cover the actual choices; the reviewed PostgreSQL/pgvector exercise already demonstrates real queries and plans with stated limits.

TimescaleDB adds time-series mechanisms whose APIs and policies depend on extension version. Current [Hypercore guidance](https://docs.tigerdata.com/use-timescale/latest/hypercore/) explains the row/column storage route. Historical `compress` and newer columnstore configuration examples should not be mixed into an unversioned recipe. Hypertables, retention, refresh windows, late arrivals, and continuous aggregate visibility each need an explicit policy. These capabilities do not come from core PostgreSQL merely because their SQL resembles ordinary DDL.

## Maintenance preserves visibility and planning information

PostgreSQL needs vacuum work to reclaim reusable space, maintain visibility information, and manage transaction-ID aging. [Routine vacuum guidance](https://www.postgresql.org/docs/current/routine-vacuuming.html) distinguishes ordinary `VACUUM` from `VACUUM FULL`. Ordinary vacuum generally permits ordinary reads/writes, but it takes locks and can conflict with other operations. It usually makes space reusable within the table rather than returning all freed space to the operating system.

`VACUUM FULL` rewrites the table and requires a much stronger lock and extra space. It is not an automatic first response to a high estimated dead-tuple count. Diagnose retention, transaction age, growth patterns, free space, and actual workload first. `n_dead_tup` is an estimate of dead tuples, not a direct measurement of wasted bytes or an exact bloat percentage. A long transaction or replication-related retention can constrain cleanup even if autovacuum is enabled.

`ANALYZE` updates statistics used by the planner; it does not itself compact rows. Index rebuilding is another operation. [REINDEX CONCURRENTLY](https://www.postgresql.org/docs/current/sql-reindex.html) reduces interference with ordinary writes compared with the conventional rebuild, but still has locks, waits, extra work, and restrictions. “Concurrently” does not mean lock-free or instant.

```sql
VACUUM (ANALYZE) products;
REINDEX INDEX CONCURRENTLY products_brand;
```

Run these outside an explicit transaction block in a disposable fixture with the appropriate privileges. The contract executes both and checks that the query result and resulting index validity are preserved. It does not simulate every concurrent maintenance conflict. In production, use observed thresholds, transaction/replication state, storage headroom, and a rollback/incident plan rather than copying the fixture's settings. Autovacuum is disabled only inside the owned deterministic test cluster, not recommended for deployment.

## InnoDB: clustered records, undo, and buffer management

InnoDB's [clustered index](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-index-types.html) normally organizes records by the primary key; if none is suitable, documented fallback rules apply. Secondary entries include the clustered-key columns needed to locate records. A long clustered key therefore affects more than the primary index. This differs from treating every PostgreSQL secondary index as though it stored a complete clustered primary record.

The [buffer pool](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-buffer-pool.html) caches data/index pages and participates in managing dirty pages. Its size must fit the server's entire memory budget, query/connection demand, co-located processes, and operating environment. A dedicated-server percentage is a planning heuristic, not a universally safe setting. A high cumulative hit ratio can coexist with expensive tail-latency misses, lock waits, or a poor plan; inspect intervals and the work behind the ratio.

Undo retained for a long consistent read requires purge work later, so “InnoDB needs no cleanup” is incorrect. Redo capacity, dirty-page pressure, checkpoints, and purge can affect sustained behavior even when a short isolated query is fast. Verify memory and log settings against the actual version, hardware, and durability target; do not copy a twelve-gigabyte allocation into an unknown machine.

MySQL 8.4 supports window functions, CTEs, JSON features, and [invisible indexes](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/invisible-indexes.html). An invisible secondary index can be excluded from ordinary optimizer consideration while it remains maintained, so the experiment isolates some read-planning consequences rather than removing all write/storage cost. Important constraints and index restrictions still apply. The optimizer may choose different plans after visibility changes, and that outcome requires an actual workload measurement.

MySQL's [JSON type](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/json.html) validates JSON and uses its own representation and functions. PostgreSQL `jsonb`, MySQL JSON, and SQLite JSONB are not binary interchange formats. Expressions such as JSON extraction, generated/indexed values, null handling, and collation need dialect-specific validation when migrating data or queries. The presence of a JSON column is not evidence that all three engines execute identical predicates.

No MySQL server was installed for this review. These paragraphs rely on Oracle's official 8.4 manual, reached through its readable official mirror after direct `dev.mysql.com` requests returned 403. Treat them as documented behavior to test in the intended MySQL environment, not as locally measured performance or a certification of an existing production configuration.

## SQLite: WAL snapshots, one writer, and checkpoint progress

SQLite's [WAL documentation](https://sqlite.org/wal.html) explains concurrent readers and a writer, but also explicitly describes cases that return `SQLITE_BUSY`. Multiple connections/processes can share an appropriate local database; only one writer owns the write transaction at a time. WAL relies on shared-memory/file coordination and is not a general recipe for a database file on an arbitrary network filesystem.

A WAL reader sees the committed state available at its snapshot boundary. If another connection commits after that read begins, the older reader does not simply acquire the new state halfway through its transaction. Attempting to turn that stale read snapshot into a writer can fail with `SQLITE_BUSY_SNAPSHOT`; continuing to retry only the last update is not the same as restarting the read/decision transaction.

```mermaid
sequenceDiagram
    participant A as Connection A
    participant D as SQLite database and WAL
    participant B as Connection B
    A->>D: BEGIN and read value 10
    B->>D: Update value to 20 and commit
    A->>D: Read again within old snapshot
    D-->>A: Value 10
    A->>D: Try to upgrade snapshot and write
    D-->>A: SQLITE_BUSY_SNAPSHOT
    A->>D: Roll back and begin a new decision
    D-->>A: New read can observe value 20
```

A different conflict occurs when one writer holds a write transaction and another tries to begin one. A busy timeout can wait for some lock conflicts, but it does not make a stale snapshot correct, guarantee fairness, or create parallel writers. `BEGIN IMMEDIATE` can obtain the writer transaction earlier for a bounded read/decision/write operation, at the cost of holding that ownership earlier.

Checkpointing moves eligible WAL state into the database file. A long reader can prevent complete checkpoint/truncation even while a writer commits. The [SQLite contract](examples/sqlite_engine_contract.py) shows a truncate checkpoint reporting busy with an active reader and succeeding after that reader releases its snapshot. An expanding WAL file is therefore a question about workload and checkpoint progress, not automatically evidence that the database is corrupt.

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;
```

These are explicit choices to read back and validate on the intended connections. WAL mode persists as a database setting and can be changed back when the appropriate access/locking conditions hold; it is not an irreversible connection optimization. Other PRAGMAs have different scopes and constraints. Do not assume every setting in a copied block applies to every future pooled connection.

With WAL and `synchronous=NORMAL`, the documented consistency protection differs from durability of the latest acknowledged commits after power loss or hard reboot. `FULL` adds the relevant commit synchronization work under the filesystem/storage assumptions. Neither setting is a universal promise about broken storage hardware. The old blanket “NORMAL is still safe” concealed the durability choice; the [PRAGMA documentation](https://sqlite.org/pragma.html) gives the mode-dependent details.

The executable reads back NORMAL and FULL to verify configuration, but does not claim a power-loss experiment. It also tests WAL-to-rollback-mode transition after closing competing connections. There is no fixed “seven times faster” benchmark in this chapter: measure the required operation, synchronization setting, transaction grouping, storage, and concurrency together.

## SQLite features and replacement semantics matter to clients

SQLite [STRICT tables](https://sqlite.org/stricttables.html) strengthen type enforcement, yet still allow documented lossless coercions. In the fixture, text `'42'` becomes an integer while nonnumeric text is rejected for the integer column. Ordinary SQLite's affinity rules are different. A migration must decide whether it depends on permissive storage, rather than assuming a declared column type behaves identically in every engine.

[SQLite JSONB](https://sqlite.org/json1.html) is an internal binary representation with its own performance properties, not PostgreSQL JSONB's format or a promise of identical lookup complexity. The runtime fixture observes a BLOB result and extracts its value. Feature/version/build checks also matter for [materialization hints](https://sqlite.org/lang_with.html), FTS5, application-defined functions, and [extension loading](https://sqlite.org/loadext.html). A feature being present in one Python SQLite build does not prove it exists in every Android system library.

`INSERT OR REPLACE` is especially easy to misunderstand. Under the relevant conflict behavior, it deletes conflicting rows and inserts a replacement; a foreign-key cascade can therefore remove children. It is not shorthand for updating the existing parent in place. The [conflict documentation](https://sqlite.org/lang_conflict.html) defines the details, and the contract demonstrates a child disappearing after REPLACE while an `ON CONFLICT ... DO UPDATE` preserves it.

For Android Room, choose entity constraints, DAO operations, transactions, migrations, and connection settings according to their actual semantics. An `OnConflictStrategy.REPLACE` annotation inherits the replacement hazard; use an appropriate update/upsert contract where that is what the application means. [Room's AUTOMATIC journal mode](https://developer.android.com/reference/androidx/room/RoomDatabase.JournalMode) has platform/resource-dependent behavior, so “WAL on every API16+ device” was too broad. A singleton also needs its second instance check under the synchronization boundary; the old double-checked construction omitted it.

Keep paging orders deterministic with a unique tie-breaker. A reactive `Flow` of a large unrestricted result is not the same as bounded paging. Do not label every list insert, caller workflow, or set of suspend functions one atomic business transaction without verifying the DAO/database transaction boundary. The mobile route in [Mobile Databases Complete](mobile-databases-complete.md) develops these concerns further; this engine exercise does not claim an Android/Room runtime test.

## Plans, replication, and recovery complete the engine contract

A plan node is not a moral grade. Sequential scans, bitmap access, nested loops, and hash joins can each be appropriate. Compare estimates with actual rows, loops, waits, I/O and result size, rather than declaring every sequential scan bad and every index-only scan fastest. PostgreSQL index-only access also depends on visibility information, not merely listing all selected columns in the index. The prior storage exercise demonstrates that distinction.

Composite-index prefix guidance is useful, but “a nonleading-column condition can never use the index” is too broad. The [current multicolumn-index manual](https://www.postgresql.org/docs/current/indexes-multicolumn.html) describes skip-scan behavior and other access possibilities; installed older versions can differ. Partial/expression predicates must match what the planner can prove, and arbitrary OR-to-UNION rewrites can change duplicate semantics. [Database Design Optimization](database-design-optimization.md) connects those mechanisms to checked counterexamples.

Replication introduces another boundary. PostgreSQL physical streaming replays WAL state; logical replication has different object/schema/DDL and identity considerations. In MySQL, replication built around binary logging differs from InnoDB's local redo and from NDB's architecture. A synchronous acknowledgement may concern remote write, flush, or apply depending on the actual mode. It is not a generic proof that every read replica will immediately return the new row.

Avoid copying commands that stop an existing service or overwrite its data directory. The reviewed fixture in [Databases Replication Sharding](databases-replication-sharding.md) creates private clusters and demonstrates flush versus visibility and promotion under stated assumptions. Follow it with [Databases Backup Recovery](databases-backup-recovery.md) and [Databases Monitoring Security](databases-monitoring-security.md) for restores, restricted roles, lock diagnosis and configuration evidence. A production failover additionally needs ownership, fencing, client routing and recovery procedures.

## Reproduce the evidence and extend it deliberately

The SQLite script runs with the Python standard library. The PostgreSQL script requires `initdb`, `pg_ctl`, and `psql` on PATH and imports the [owned-cluster helper](examples/owned_postgres.py). It creates a private Unix-socket-only cluster, excludes ambient `PG*` settings, stops the owned server, and removes its temporary files. It never targets a running application database.

```sh
python3 300-systems/databases/examples/sqlite_engine_contract.py
python3 300-systems/databases/examples/postgres_engine_contract.py
```

The scripts establish their named local behaviors, not throughput, power-loss durability, a MySQL installation, a physical mobile device, or a complete HA controller. Chapter SQL examples are additionally executed against their documented fixtures. Keep the actual output, runtime version, source date, and scope with the result when adapting the exercise.

1. An ordinary reader does not block an update, yet history/WAL keeps growing. Explain the cleanup boundary separately for PostgreSQL, InnoDB, and SQLite.
2. A JSON patch replaces a nested object and loses a sibling field. Explain the difference between top-level concatenation, path update, and deep merge.
3. SQLite refuses an update from a stale read transaction. Explain why a longer busy timeout does not make the earlier decision valid.
4. A maintenance command includes `CONCURRENTLY`. Identify which locking, waiting, disk-space and transaction restrictions still need investigation.
5. A copied SQL query works on PostgreSQL but differs on SQLite or MySQL. Check representation, nulls, coercions, collation, isolation and feature version before assuming the optimizer is the problem.

For theory, study multiversion concurrency, snapshot-isolation anomalies and recovery algorithms through the primary-paper route in [Database Internals Complete](database-internals-complete.md) and [Databases Transactions Acid](databases-transactions-acid.md). Use those papers to ask precise questions, not to label every implementation with one historical algorithm. Current engine manuals and the executable schedules here supply the bridge from theory to observed behavior. Continue to [Nosql Databases Complete](nosql-databases-complete.md) for alternate models, while retaining the same discipline about operation guarantees and evidence.
