---
title: "Database Internals: From Storage to Transactions"
type: guide
status: published
tags:
  - topic/databases
  - type/guide
  - level/advanced
related:
  - "databases-transactions-acid.md"
  - "../../100-foundations/operating-systems/os-file-systems.md"
  - "databases-fundamentals-complete.md"
  - "databases-replication-sharding.md"
created: 2026-07-25
modified: 2026-10-28
prerequisites:
  - "databases-transactions-acid.md"
  - "databases-fundamentals-complete.md"
reading_time: 35
difficulty: 8
lang: en
---

# Database Internals: From Storage to Transactions

A database turns a request such as “increase this account balance” into changes to memory, indexes, log records, and eventually storage. These changes happen at different times. Other transactions may still need the old balance, a crash may interrupt the write, and an index may point to a row version that the reader cannot see. Understanding those boundaries explains many behaviors that otherwise look arbitrary: a sequential scan beating an index, a committed write surviving without its data page on disk, or a large table remaining large after deletion.

Start with [Databases Fundamentals Complete](databases-fundamentals-complete.md) for tables, keys, and query execution, then [Databases Transactions Acid](databases-transactions-acid.md) for isolation and transaction schedules. This chapter follows a row from its physical representation through access paths, concurrency, and recovery. Its executable experiments use PostgreSQL 17.11; the PostgreSQL documentation retrieved on 2026-10-28 identifies itself as version 18. Engine-specific behavior is named explicitly.

## Pages, rows, and the cost of finding a value

![Database storage engines comparison: page-oriented B+Tree with WAL vs log-structured LSM-Tree with MemTable, SSTables, and compaction](../figures/storage-engines-btree-vs-lsm.png)

A storage engine groups records into pages so that it can manage allocation, caching, concurrency, and I/O at a useful granularity. A database page is not necessarily the same size as an operating-system memory page or a device sector. PostgreSQL normally uses 8 KiB pages, selected at build time. A row can also refer to out-of-line storage, so “one row equals one page read” is an unreliable model.

A PostgreSQL heap page contains a header, item identifiers, free space, and tuple data. Item identifiers grow from one end while tuples occupy space from the other. This indirection lets a tuple move within the page without changing its item number. The header includes a page log sequence number, or LSN, used during recovery. Index pages can reserve additional space for access-method metadata. The [page-layout documentation](https://www.postgresql.org/docs/current/storage-page-layout.html) gives the actual structures; diagrams should be understood as layouts, not byte-accurate substitutes for them.

A **heap** does not promise an ordering by primary key. PostgreSQL indexes are separate structures that lead to heap tuples. InnoDB uses a different arrangement: its clustered index stores row data with the clustered key, and secondary index entries contain that key to locate the row. A primary key is the usual clustered key, with documented alternatives when none exists. This makes a wide primary key a storage cost in secondary indexes too. PostgreSQL's `CLUSTER` can rewrite a table in index order, but subsequent writes do not maintain that order automatically. [InnoDB clustered and secondary indexes](https://docs.oracle.com/cd/E17952_01/mysql-8.4-en/innodb-index-types.html) explain the distinction.

A row-oriented layout keeps the fields of a record close together. It suits operations that retrieve or change a few whole records. A column-oriented layout groups values of a column, allowing compression and scans that skip unused columns. An analytical query summing one numeric column can benefit greatly; a point lookup that needs many columns must assemble them. Actual systems combine buffering, vectorized execution, indexes, and delta stores, so these are workload tradeoffs rather than rules that every insert is slow in a column store or every `SELECT *` is fast in a row store.

## B-trees: spend a small number of page visits to narrow a search

A balanced search tree uses separator keys to direct a lookup toward a smaller key range. Database indexes commonly use B-tree variants. In the B+ tree model, internal nodes guide the search and leaf nodes hold the indexed entries; links between leaves support ordered traversal. A classical B-tree may store entries in internal nodes too. Names in product documentation do not always expose every implementation detail.

If a node has effective fanout $B$ and the index contains $N$ entries, a root-to-leaf lookup has height on the order of $\log_B N$. A range scan adds the leaf pages needed for the result. Fetching the corresponding table rows can cost much more than traversing the index, especially when those rows are scattered. Cached upper levels, compression, page occupancy, key width, and table correlation all affect observed I/O. A tree does not have a universally fixed height of three or four.

An insertion first finds the relevant leaf. If the page has room, the engine inserts there; otherwise it may split the page and add a separator to its parent. A split can propagate upward. Deletion, page reuse, and merging policies vary by implementation. Concurrency control must let searches remain correct while these structural changes occur, and recovery must handle interrupted changes. “Update in place” describes an access pattern, not permission to overwrite a shared page without logging or synchronization.

A B-tree index orders keys, so it can support equality, ranges, and compatible ordering. A hash index organizes equality lookups by hash bucket and must still compare keys when hashes collide; it does not naturally answer an ordered range. In PostgreSQL, hash indexes do not enforce uniqueness. Other index families solve different problems: GIN indexes composite values such as document terms, GiST supports extensible search strategies, SP-GiST supports partitioned search structures, and BRIN summarizes ranges of heap blocks. BRIN can be compact and useful for a large table whose physical order correlates with the predicate, but its summaries produce candidate blocks requiring rechecks. Choose according to the operator and data distribution, not the index's name alone. [PostgreSQL index types](https://www.postgresql.org/docs/current/indexes-types.html) document supported operations.

## LSM trees: defer organization, then pay for merging

A log-structured merge approach accumulates writes in memory and periodically writes sorted immutable runs to storage. A write-ahead log can make those buffered changes recoverable before they reach a sorted file. When a memtable is frozen, new writes move to another memtable while the old one is flushed. On-disk sorted string tables, or SSTables, usually include indexes and filters to avoid reading every block.

A lookup must reconcile versions across the current memtable, immutable memtables, and relevant runs. Searching a newer run first is useful only when the engine's sequence numbers and run organization make that order meaningful. In leveled layouts, nonoverlapping ranges in a level narrow the candidates, while overlapping level-zero files may require several probes. Snapshot reads need a version no newer than their snapshot. There is no single useful complexity expression that ignores the number of runs, overlap, filters, cache state, and version retention.

```mermaid
flowchart LR
    W[Incoming write] --> L[Recovery log]
    W --> M[Mutable memtable]
    M --> I[Immutable memtable]
    I --> S[Sorted files]
    S --> C[Compaction merges runs]
    C --> S
    R[Read at a chosen version] --> M
    R --> I
    R --> F[Filters and file indexes]
    F --> S
```

The log and memtable branches are conceptual responsibilities, not a claim that the log must reach durable storage before memory changes. The acknowledgement policy and the write-ahead rule determine the required persistence ordering.

**Compaction** merges runs, removes superseded versions when safe, and reorganizes key ranges. Leveled compaction generally trades more rewriting for fewer overlapping runs and lower space overhead. Tiered compaction keeps several similarly sized runs and merges them together, often reducing rewriting while increasing read and space costs. RocksDB's implementation has its own level-zero and hybrid details; its “universal” mode is a tiered approach. FIFO policies discard old files under configured rules and are suitable only when that retention behavior matches the data. There is no universal write-amplification factor for any of these policies. [RocksDB compaction documentation](https://github.com/facebook/rocksdb/wiki/Compaction) describes the choices and their qualifications.

Three ratios make the tradeoff concrete. Write amplification compares bytes written at a defined storage boundary with logical bytes ingested; read amplification measures extra work needed to serve a logical read; space amplification compares occupied storage with the logical live data. State whether WAL, replication, compaction, filesystem writes, and device-internal writes are included. Counting an in-memory assignment as a physical disk write mixes boundaries. Key-value separation can reduce repeated copying of large values, but introduces indirection and value-log garbage collection; its benefit depends on the workload.

Deletion exposes the correctness problem. Removing a key from the newest memtable is insufficient if an older file still contains it. The engine writes a **tombstone**, a marker that hides the old value. Dropping that marker during a partial compaction can resurrect the value. A full merge may discard it only when the engine knows no older relevant value or retained snapshot still needs it. Replicated stores add further requirements concerning replicas and repair; see [Distributed Systems Quorum Conflicts](../architecture/distributed-systems-quorum-conflicts.md).

The local [storage models](examples/storage_models.py) make these rules executable. `Runs.get()` checks key membership rather than the truthiness of its value, so `0`, `False`, an empty string, and `None` remain valid values. The model searches newest runs first and retains deletion markers until a merge includes all older runs. It deliberately excludes snapshots, concurrency, persistence, and partial compaction; extending it to those cases requires additional metadata rather than simply adding more dictionaries.

## Bloom filters answer a narrower question than an index

A Bloom filter is a bit array with several hash-derived positions per key. Insertion sets those bits. A query finding any required bit unset can reject membership; finding every bit set means “possibly present.” Different keys share bits, so a positive result still requires a real lookup. Ordinary Bloom filters cannot safely delete by clearing those bits, because other keys may rely on them.

For $n$ inserted keys, $m$ bits, and $k$ approximately independent hash probes, the usual approximation is

$$
p \approx (1-e^{-kn/m})^k,
\qquad k \approx \frac{m}{n}\ln 2,
\qquad m \approx -\frac{n\ln p}{(\ln 2)^2}.
$$

At one million keys and a target false-positive probability of 1%, the idealized calculation gives about 9.59 million **bits**, or 1.20 million bytes, with seven probes. It does not give 9.59 MB. Metadata, block-based layouts, alignment, and practical hashing change real allocations and error rates. RocksDB's documented approximately 9.9 bits per key for a 1% filter is an implementation figure, not a contradiction of the ideal formula. [RocksDB Bloom filters](https://github.com/facebook/rocksdb/wiki/RocksDB-Bloom-Filter) explain the operational choices.

The `Bloom` implementation in the linked model uses deterministic SHA-256-derived positions and a byte array. Tests check the allocation units, every inserted key, invalid parameters, and an explicit false positive. They do not infer a production false-positive rate from one small run. A filter helps most when it avoids sufficiently expensive unsuccessful probes; allocating more filter memory can be counterproductive if it displaces more valuable data from cache.

## Buffer pools, pins, and the write-ahead rule

A buffer pool caches database pages. A page can be resident but clean, or resident and dirty because memory contains a newer version than storage. A **pin** prevents a buffer from being reused while an operation depends on it. A page latch protects a short physical operation; transaction locks protect logical concurrency rules and can live much longer. Confusing these mechanisms makes both deadlock analysis and performance diagnosis difficult.

Replacement policies decide which eligible page to evict. LRU favors recently used pages; LRU-K considers the history of repeated references; clock algorithms approximate recency with inexpensive reference tracking. A large one-time scan can pollute a naïve cache, so engines use variations, scan strategies, and background writers. A high hit ratio alone does not prove good performance: the remaining misses might be on a latency-critical path, or the real bottleneck might be CPU, locks, or log flushes.

**Write-ahead logging** means the recovery log describing a data-page change must be durable before the changed data page is written to durable storage. It does not mean every in-memory change waits for a disk flush. An engine can change a buffered page, assign or record its log position, and flush the log later while preventing premature page persistence. For a commit acknowledged as locally durable, the commit record must also reach the required durable boundary. The [PostgreSQL WAL introduction](https://www.postgresql.org/docs/current/wal-intro.html) describes why a commit need not flush every changed data page.

Consider a page change at LSN 10 and its commit record at LSN 11. Flushing the log through 10 permits the page write but is not enough to acknowledge the commit as durable. Flushing through 11 allows the durable acknowledgement even if the data page remains dirty in memory: recovery can redo the logged change. `WalPage` in the model tests both boundaries. Its integer LSNs are an ordering illustration, not a PostgreSQL log implementation.

Group commit lets several transactions share a log flush. Checkpoints establish recovery information and arrange for earlier dirty data to be persisted, reducing the work required after a crash. A checkpoint does not erase history immediately or guarantee that all recovery starts at the checkpoint record itself. The required redo position, outstanding transactions, replication consumers, and archive policy determine which older records remain necessary. Stable storage also assumes that the operating system and device honor the durability requests; WAL cannot repair a device that falsely acknowledges them.

## MVCC keeps multiple answers until readers no longer need them

Multi-version concurrency control lets a reader select the row version appropriate to its snapshot. In PostgreSQL, an update normally creates a new heap tuple version. Tuple metadata records transaction information, including `xmin` and `xmax`, but visibility is more involved than comparing those numbers with one snapshot number. The engine considers committed versus aborted transactions, transactions in progress when the snapshot was taken, command visibility, and special cases such as lock-only tuple metadata or multitransactions.

At Read Committed, PostgreSQL normally obtains a new snapshot for each statement. At Repeatable Read, ordinary snapshot reads share the transaction's snapshot, established by its first relevant statement. A transaction that starts early but has not yet acquired that snapshot is therefore a useful counterexample to “the snapshot is always taken at BEGIN.” PostgreSQL treats Read Uncommitted as Read Committed. Its Serializable mode adds mechanisms to detect dangerous dependency patterns and can abort a transaction for retry. These engine-specific rules and the retry responsibility are explained in [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) and [Databases Transactions Acid](databases-transactions-acid.md).

Ordinary MVCC reads often avoid blocking ordinary row updates, but “readers never block writers” is too broad. Locking reads, schema changes, explicit locks, and resource contention still interact. A shared/exclusive compatibility table is meaningful only after naming the lock type and engine. An update-lock mode in one product is not a universal SQL feature, and deadlock avoidance cannot be reduced to using that mode everywhere. Consistent lock ordering, shorter transactions, appropriate indexes, and retrying an aborted transaction remain useful strategies.

Old tuple versions cannot be reclaimed while relevant snapshots might still need them. `VACUUM` makes obsolete tuple space reusable, maintains visibility information, and freezes old transaction identifiers to prevent wraparound problems. Ordinary vacuum usually reuses space inside the relation rather than returning its full size to the operating system. A table rewrite such as `VACUUM FULL` has different locking, temporary-space, and operational costs. Estimated dead-tuple counts are useful signals, but they are not exact measurements of physical bloat. [Routine vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html) also documents insert-driven and anti-wraparound work, not just deletion cleanup.

Autovacuum thresholds are version-dependent and table-dependent. The retrieved version-18 documentation includes a maximum vacuum threshold in addition to the base-plus-scale calculation and separate insert thresholds. Copying an old formula and two defaults into every tuning guide misses those distinctions. Long transactions, prepared transactions, replication slots, and standby feedback can retain old data or otherwise delay cleanup; investigate the retention source before repeatedly increasing vacuum intensity.

Heap-only tuple updates, or HOT updates, can reduce index maintenance when the changed columns do not require new relevant index entries and the page has room for the new version. PostgreSQL's exact eligibility rules distinguish summarizing indexes. An included payload column in a B-tree is still index data: changing it can prevent this optimization. A tuple's `ctid` is a physical locator that can change, not a durable application identifier. See [HOT updates](https://www.postgresql.org/docs/current/storage-hot.html).

## An index is a proposal for an access path

Index design begins with an actual query. For a customer order history, `(customer_id, id)` groups one customer's entries and orders them by ID. Adding `total_cents` as an included payload makes that value available from the index without making it part of the search ordering. That can support this query:

```sql
SELECT id, total_cents
FROM orders
WHERE customer_id = 42
ORDER BY id
LIMIT 10;
```

The complete [PostgreSQL storage and replication lab](examples/postgres_storage_replication_lab.py) creates 100,000 deterministic rows and this index:

```sql
CREATE INDEX orders_customer_cover
ON orders (customer_id, id) INCLUDE (total_cents);
```

The leftmost equality narrows the range, the following key provides the requested ordering, and `LIMIT` permits early stopping. This is a much more useful justification than “index every filtered column.” Composite-index behavior, including opportunities such as skip scans, varies by engine and version; inspect the actual plan. A prefix `LIKE` predicate likewise needs compatible data types, collation, and operator classes before assuming a B-tree range scan is available.

A **covering index** contains the columns needed by a query. A PostgreSQL **index-only scan** additionally needs to establish visibility. Because heap tuple visibility is not fully stored in each index entry, the executor checks the heap page's all-visible bit in the visibility map. When that bit is unset, it may fetch the heap even though all requested values are in the index. [Index-only scans and covering indexes](https://www.postgresql.org/docs/current/indexes-index-only-scans.html) explain this extra requirement.

The lab first vacuums the fixture and observes zero heap fetches. It updates an included value, clearing the relevant page's visibility state, and observes heap fetches in the same index-only plan. After another vacuum, the count returns to zero. Autovacuum is disabled only on this disposable fixture to make that transition observable; that setting is not production advice. Adding many payload columns also makes an index larger and more expensive to maintain, so coverage is not automatically a net benefit.

Selectivity means the fraction of rows a particular predicate is expected to match. The number of distinct values is only one clue. A Boolean column can have a rare value worth indexing, while a high-cardinality column can still have a very common value. PostgreSQL statistics include common-value frequencies, histograms, null fractions, and distinct-value estimates. A negative `n_distinct` represents a fraction of the row count rather than a negative number of values. Extended statistics can describe correlations that independent column estimates miss. Keep statistics current and inspect skew before blaming the access method. [Planner statistics](https://www.postgresql.org/docs/current/planner-stats.html) provide the underlying definitions.

## Read an execution plan as an explanation of work

SQL passes through parsing, name and type analysis, rewriting, planning, and execution. The planner chooses among considered plans using estimates and a cost model. It does not prove that its chosen plan is the globally fastest possible execution. Incorrect row-count estimates can change join order, access methods, memory demand, and parallelism.

```sql
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
SELECT id, total_cents
FROM orders
WHERE customer_id = 42
ORDER BY id
LIMIT 10;
```

`ANALYZE` executes the statement. For a write, that means real effects; a transaction rollback does not reverse every possible sequence increment or external side effect. Start unfamiliar investigations with plain `EXPLAIN`, or use an owned fixture. The lab is deliberately disposable and never accepts a production connection string.

Planner costs are relative units, not milliseconds. Actual time and row figures must be interpreted with `loops`; repeated nodes report per-loop averages. Parent timings and costs include child work, so summing every node double-counts. A shared-buffer hit avoids a PostgreSQL buffer read, while a shared-buffer read can still be satisfied by the operating-system cache rather than a physical device. Buffer counts, rows removed by filters, sort spill information, and estimate-to-actual differences help identify the work. The [EXPLAIN guide](https://www.postgresql.org/docs/current/using-explain.html) explains these conventions.

An index scan is not the goal of optimization. In the fixture, a whole-table aggregation over an unindexed payload chooses a sequential scan, which avoids thousands of separate lookups. The lab also checks that forced alternative access methods produce the same selected rows. Planner switches are used to compare behavior in the experiment, not to prescribe disabling access methods in production. Report measured plans and environment; do not turn one tiny local timing into a performance ranking.

### Joins must preserve relational meaning

A nested-loop join checks matching inner rows for each outer row. With a selective indexed lookup it can be excellent; without one it can perform a large Cartesian search. A hash join builds buckets for one side and probes them with the other. Each bucket must retain every matching row, not just the last one, and hash equality must still be resolved through key equality. Hashing two rows with the same key into a single stored payload silently changes query results.

A merge join walks ordered inputs and matches equal-key groups. If the left side has two rows for a key and the right side has three, an inner equality join produces six combinations. A simple “advance both cursors once” algorithm loses results. SQL equality also does not match `NULL` to `NULL`; null-safe equality is a different predicate. Outer joins require additional unmatched-row handling.

The model's `inner_hash_join()` stores a list of right-hand payloads for each key and excludes `None` keys under the stated SQL-style equality contract. Tests compare its duplicate-preserving result with a nested-loop oracle. Production joins must also handle collations, type semantics, memory limits, spill, and parallel execution; the model isolates correctness before those engineering concerns.

## Recovery: distinguish a general algorithm from a particular engine

ARIES is an influential recovery design by C. Mohan and colleagues. Its three phases are **analysis**, **redo**, and **undo**. Analysis reconstructs transaction and dirty-page information. Redo repeats relevant history, including changes by transactions that had not committed at the crash. Undo then rolls back transactions that must not survive; the [CMU recovery notes](https://15445.courses.cs.cmu.edu/fall2024/notes/21-recovery.pdf) walk through the log records and restart cases. Describing redo as “replay only committed transactions” loses the central repeat-history idea. [IBM's ARIES publication record](https://research.ibm.com/publications/aries-a-transaction-recovery-method-supporting-fine-granularity-locking-and-partial-rollbacks-using-write-ahead-logging) identifies the 1992 paper and authors.

Redo avoids unnecessarily repeating page changes using information such as the dirty-page table, each page's recovery LSN, and the page LSN already persisted. Undo follows per-transaction log chains and writes compensation log records, or CLRs. A CLR records a completed compensation and where undo should continue; it can be redone after another crash without undoing the compensation itself. Recovery must therefore handle a crash during recovery, not just a single uninterrupted restart.

Two buffer-management choices explain why recovery needs this machinery. **STEAL** permits a page containing uncommitted work to reach storage, creating a need to prevent that work from becoming a surviving committed effect. **NO-FORCE** permits commit without flushing every modified data page, creating a need to redo durable work after a crash. In an ARIES-style design, undo and redo address those needs. They are not a universal prescription for every engine's data structures.

PostgreSQL uses WAL redo with MVCC visibility and transaction status; it does not implement the textbook ARIES loser-transaction page-undo phase. Uncommitted tuple versions can remain physically present while being logically invisible and later reclaimed. SQLite rollback-journal mode, copy-on-write engines, and other recovery designs arrange the responsibilities differently. WAL is a mechanism supporting recovery and durability, not by itself a proof of atomicity, isolation, or correct application invariants.

A database participating in two-phase commit may also recover an unresolved prepared transaction that must await a durable decision. That is a different problem from choosing an isolation level or running two-phase locking. Continue with [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) for prepared-state recovery, coordinator decisions, and compensation across independent systems.

## Tune from a measured resource budget

Memory is shared among the database buffer cache, operating-system cache, connection state, query operators, maintenance work, and other processes. PostgreSQL `work_mem` is a per-operation allowance that can be consumed by several operators and workers across concurrent queries; multiplying a single value only by the connection count is not a reliable upper bound. `effective_cache_size` is a planner estimate of cache availability, not an allocation. [Resource configuration](https://www.postgresql.org/docs/current/runtime-config-resource.html) defines their actual roles.

For a slow workload, first identify the limiting resource and the query shape. Check row estimates and indexes, then working-set residency, temporary-file spills, checkpoint and WAL pressure, lock waits, and vacuum progress. Change one relevant parameter or access path, replay a representative workload, and compare throughput, latency percentiles, errors, and resource use. A single successful query is insufficient evidence about concurrency or sustained compaction.

Durability settings require an explicit recovery objective. PostgreSQL `synchronous_commit=off` allows acknowledged transactions to be lost after a crash, while disabling `fsync` can compromise recoverability more broadly. They are not interchangeable “speed” settings. Replication changes the failure boundary again: a locally durable commit might never reach the standby selected after failover. [Databases Replication Sharding](databases-replication-sharding.md) follows that transition.

## Work through the experiments

From the vault root, run the standard-library model tests and the owned PostgreSQL experiment:

```bash
python3 -m unittest discover -s 300-systems/databases/examples -p test_storage_models.py -v
python3 300-systems/databases/examples/postgres_storage_replication_lab.py
```

The models have 17 tests covering storage, joins, WAL order, and the routing concepts continued in the next chapter. The PostgreSQL program creates private Unix-socket-only primary and standby clusters, ignores inherited `PG*` connection settings, and removes its clusters after stopping them. It requires PostgreSQL server/client binaries on `PATH`. Its storage portion checks six behaviors; the replication portion checks nine more. It is a correctness demonstration, not a throughput benchmark or a production failover certification.

Before reading the assertions, predict three outcomes. If a Bloom filter says “present,” what still needs to happen? If a page change is logged but its commit record is not durable, which acknowledgement is unjustified? If a covering index gains heap fetches after an update, which visibility fact changed? Then change the fixture deliberately: add duplicate join keys, retain an older run while dropping its tombstone, or request a large fraction of a table. Explain the resulting behavior in terms of the mechanisms above.

## Roots and further study

Bayer and McCreight's B-tree work established an influential family of balanced external-memory structures. Patrick O'Neil, Edward Cheng, Dieter Gawlick, and Elizabeth O'Neil's 1996 [LSM-tree paper](https://www.cs.umb.edu/~poneil/lsmtree.pdf) explains deferred merging; modern LSM engines add substantial engineering beyond that original design. Mohan, Haderle, Lindsay, Pirahesh, and Schwarz's ARIES paper supplies the recovery foundation described above. Burton Bloom's 1970 work is the origin of the membership-filter tradeoff.

For a sustained course of study, Alex Petrov's *Database Internals* connects storage engines and distributed systems. Jim Gray and Andreas Reuter's *Transaction Processing: Concepts and Techniques* develops transaction and recovery ideas in depth. Garcia-Molina, Ullman, and Widom's *Database Systems: The Complete Book* covers the broader database system, while Andy Pavlo's [CMU database systems course](https://15445.courses.cs.cmu.edu/fall2025/) connects concepts to implementations. Use books for durable models and the linked engine manuals for version-specific behavior. Continue to [Databases Replication Sharding](databases-replication-sharding.md), [Databases Backup Recovery](databases-backup-recovery.md), and [Database Design Optimization](database-design-optimization.md) to connect these mechanisms to operational and schema decisions.
