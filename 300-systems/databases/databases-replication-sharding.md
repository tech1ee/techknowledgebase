---
title: "Replication and Sharding: Scaling Data Without Losing Its Meaning"
created: 2025-12-22
modified: 2026-10-28
type: deep-dive
status: published
confidence: high
tags:
  - topic/databases
  - replication
  - sharding
  - scaling
  - distributed
  - type/deep-dive
  - level/intermediate
related:
  - "databases-overview.md"
  - "databases-transactions-acid.md"
  - "databases-nosql-comparison.md"
  - "../architecture/architecture-distributed-systems.md"
  - "database-internals-complete.md"
prerequisites:
  - "databases-transactions-acid.md"
  - "database-internals-complete.md"
  - "../architecture/distributed-systems-cap-consistency.md"
reading_time: 30
difficulty: 7
lang: en
---

# Replication and Sharding: Scaling Data Without Losing Its Meaning

Suppose an order service has outgrown one database server. Some requests need more read capacity, others wait for writes, and an outage would stop the business. These are different problems. **Replication** maintains additional copies of data; **sharding** distributes different subsets of data across database nodes. A system can do both: split orders into shards and maintain several replicas of every shard. Neither mechanism removes the need to define what an acknowledged write or a successful read means.

This chapter begins with one primary and one replica, then follows the consequences of adding shards. Read [Database Internals Complete](database-internals-complete.md) for WAL, pages, and snapshots, and [Distributed Systems Cap Consistency](../architecture/distributed-systems-cap-consistency.md) for consistency guarantees. The runnable experiment uses PostgreSQL 17.11. Primary documentation was checked on 2026-10-28; product capabilities below are scoped to those sources rather than treated as permanent properties of a brand.

## First decide which resource or failure you are addressing

![Consistent hashing ring with virtual nodes minimizing key movement when scaling out shards](../figures/consistent-hashing-and-sharding.png)

*(Reproduce the `75%` vs `25%` key-movement and virtual-node variance measurements locally in [consistent_hash_ring_lab.py](../examples/consistent_hash_ring_lab.py).)*

A read replica can serve eligible queries without making the primary execute each one. It still consumes bandwidth, storage, replay CPU, and operational attention. Replication work affects the primary too, and slow consumers can retain WAL or interfere with cleanup. Ten replicas therefore do not promise ten times the application throughput. A query that requires the latest state may need to remain on the primary or use a stronger read protocol.

Sharding can spread storage and write work because each shard handles only part of the data. It also distributes indexes, transaction boundaries, migrations, and failures. A single oversized tenant or globally contended counter can remain a bottleneck even when the average shard is lightly loaded. A shard key is a workload decision, not simply a hash function.

Start by measuring query plans, working-set size, lock contention, write volume, storage growth, and recovery objectives. Fixing an inefficient query or an unnecessary transaction can be more effective than distributing it. There is no database-size threshold that makes sharding universally necessary: a large append-only archive and a smaller highly contended transactional workload have different limits. Vertical capacity, caching, partition maintenance, replicas, and sharding should answer observed needs.

A useful analogy is a library catalogue. Replication creates additional catalogues containing the same entries; sharding assigns different collections to different catalogues. A copied catalogue might be out of date, while a sharded catalogue requires knowing which collection owns an entry. The analogy stops before concurrency and recovery: databases must also decide when a change counts as accepted and what happens if two owners act simultaneously.

## Acknowledgement, persistence, and visibility are separate events

A primary can acknowledge after its own durable log flush, after another node has received or flushed the log, or after another node has applied it. Those policies provide different failure and read guarantees. “Synchronous replication” is incomplete unless the required replicas and acknowledgement stage are named.

For PostgreSQL streaming replication, the following distinctions apply when a synchronous standby set is configured. All the listed non-`off` modes wait for the local WAL flush. [WAL settings](https://www.postgresql.org/docs/current/runtime-config-wal.html) and [synchronous replication](https://www.postgresql.org/docs/current/warm-standby.html#SYNCHRONOUS-REPLICATION) define the details.

| Commit mode | Additional condition before success | What a standby query may observe |
|---|---|---|
| `local` | No synchronous standby acknowledgement is required | The write may not yet have arrived |
| `remote_write` | Required standby has written WAL to its operating system | Replay may lag; an operating-system crash can lose unflushed WAL |
| `on` | Required standby has durably flushed WAL | Replay can still lag, so a query can see older data |
| `remote_apply` | Required standby has replayed the commit | A new suitable snapshot there can see the transaction |

When `synchronous_standby_names` is empty, these non-`off` modes provide the same local flush behavior; a value such as `remote_apply` does not invent a remote participant. With `synchronous_commit=off`, even the local durable flush need not precede success. Do not confuse the absence of a synchronous replica with the absence of local durability.

```mermaid
sequenceDiagram
    participant C as Client
    participant P as Primary
    participant S as Standby
    C->>P: Change order
    P->>P: Flush local commit WAL
    P->>S: Stream WAL
    S->>S: Flush WAL<br/>replay is paused
    S-->>P: Durable flush acknowledgement
    P-->>C: Success with synchronous_commit=on
    C->>S: New query
    S-->>C: Old visible value
    S->>S: Resume replay and apply commit
    C->>S: New query
    S-->>C: New visible value
```

The diagram is the exact distinction exercised by the local lab. `remote_apply` would wait at the paused replay step. It does not refresh an already established Repeatable Read snapshot, guarantee that every replica has applied the write, or solve a later failover to an ineligible node. Read routing must use the same guarantee that the write actually established.

A lost acknowledgement creates a separate uncertainty: the transaction might have committed even though the client timed out. Retrying a non-idempotent operation blindly can duplicate its effect. A synchronous policy changes where durable copies exist; it does not turn a network timeout into proof of rollback. Use stable request identities and an outcome lookup or a transactional deduplication design, as explained in [Api Design](../architecture/api-design.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md).

## Replication topologies change who orders conflicting writes

In a single-primary topology, one writable authority orders the changes that its followers replay. Failover must establish a new authority without leaving the old one free to accept conflicting writes. In a multi-primary topology, several nodes accept writes; the system needs either coordination or explicit conflict semantics. Assigning different tenants to different writable owners reduces some conflicts but does not resolve cross-tenant invariants automatically.

A leaderless design can send writes to several replicas and reconcile versions during reads or repair. It does not follow that every successful read is current. The inequality $R+W>N$ proves set intersection under particular assumptions, not a complete linearizable-register protocol. Version selection, concurrent writes, partial operations, membership changes, and repair still matter. The schedules in [Distributed Systems Quorum Conflicts](../architecture/distributed-systems-quorum-conflicts.md) show why the slogan “quorum means strong consistency” is insufficient.

Cascading replication forwards changes through another replica, reducing direct primary fan-out or cross-region traffic. It introduces another lag and failure boundary. PostgreSQL's primary knows its directly connected synchronous standbys, not arbitrary downstream nodes in a cascade. Selecting a direct standby for synchronous acknowledgement therefore does not imply synchronous protection at the end of the chain. [Log-shipping standby documentation](https://www.postgresql.org/docs/current/warm-standby.html) describes the supported arrangement.

Physical and logical replication also serve different purposes. PostgreSQL physical replication replays the cluster's WAL into a compatible physical standby, which remains in recovery until promoted. Built-in logical replication publishes selected table changes into a subscriber; it is useful for selective movement and migrations, but does not automatically replicate every schema change or sequence state. A subscriber's permissions and write policy must be managed explicitly. DDL coordination, replica identity, supported object types, and sequence readiness matter before cutover. See [logical replication restrictions](https://www.postgresql.org/docs/current/logical-replication-restrictions.html).

## Read routing needs a consistency contract

Sending all writes to a primary and all reads to arbitrary replicas is easy to implement and easy to get wrong. A user saves a shipping address, immediately reloads the page, and sees the old address. The write succeeded; the selected replica had not applied it. The result violates the expected read-your-writes behavior even if replicas eventually converge.

One option is to keep relevant reads on the primary. Another is to carry a replication-position token and wait until the selected replica has replayed at least that position before taking a new snapshot. In PostgreSQL, an LSN can serve this role within the relevant replication stream and timeline lineage. It must be captured after the transaction commits and compared correctly; an arbitrary LSN from an unrelated cluster or divergent timeline is not a transferable consistency token. A sample taken later can include other transactions and cause extra waiting, while still being a sufficient replay bound in the stated setting.

Session affinity can reduce visible regressions but is not a proof of freshness. A fixed “stick to the primary for two seconds” rule fails whenever lag exceeds that duration. Likewise, reading twice from the same replica does not make a newly promoted or rebuilt replica inherit the old one's progress. Define the session guarantee, timeout, fallback behavior, and failover handling explicitly.

Replica queries can also conflict with recovery. A long-running query may require row versions or locks that WAL replay needs to remove or change. PostgreSQL may delay replay and eventually cancel a conflicting standby query. Hot-standby feedback can reduce some cleanup conflicts by retaining versions on the primary, at the cost of more retained data there. It does not remove every conflict. An analytics replica is therefore not automatically free of production impact. [Hot standby](https://www.postgresql.org/docs/current/hot-standby.html) documents these tradeoffs.

## Observe the stages, not just a single lag number

On a PostgreSQL primary, this diagnostic separates several progress positions:

```sql
SELECT application_name, state, sync_state,
       sent_lsn, write_lsn, flush_lsn, replay_lsn,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)
           AS bytes_ahead_of_replay,
       write_lag, flush_lag, replay_lag
FROM pg_stat_replication;
```

The byte difference is a position gap in the WAL stream, not a count of unprocessed business events or an exact amount of work. `NULL` can mean a stage or measurement is unavailable. The lag intervals describe recent acknowledgement timing; they are not catch-up-time estimates. When a system becomes idle and caught up, reported lag can become `NULL`. Conversely, subtracting the last replayed transaction timestamp from the current time makes an idle, healthy replica look increasingly stale. Use progress, workload, and measurement definitions together. [Replication statistics](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-REPLICATION-VIEW) explain these fields.

Replication slots protect required WAL from premature removal, but an abandoned or stalled slot can consume the primary's disk. A finite `max_slot_wal_keep_size` bounds one retention mechanism at checkpoints; exceeding it can make the consumer unable to continue from its old position. It does not both guarantee unlimited disconnection tolerance and unlimited free space. Monitor slot state, retained bytes, disk headroom, sender/receiver health, replay rate, and the business freshness objective. Check the [slot-retention configuration](https://www.postgresql.org/docs/current/runtime-config-replication.html) when sizing that disconnection budget.

Recovery capacity needs its own budget. If the incoming WAL rate remains above the replica's sustainable replay rate, waiting longer will not make it catch up. Bursts may be manageable if there is enough spare capacity afterward. Include competing read queries, storage bandwidth, network capacity, and retained-history size when estimating recovery time; avoid presenting a fixed one-second alarm as universally appropriate.

## Failover is an authority transition

Replication transports state. An HA controller decides when and where a replacement primary may become writable. PostgreSQL streaming replication alone does not elect that replacement, and a connection pooler such as PgBouncer is not a consensus or fencing mechanism. A routing proxy can redirect traffic but cannot by itself prove that the previous writer has lost authority. [PostgreSQL failover documentation](https://www.postgresql.org/docs/current/warm-standby-failover.html) makes the external coordination responsibility explicit.

A safe transition establishes that the old writer cannot continue serving conflicting writes, selects an eligible replica under the durability policy, promotes it, changes routing, and later rebuilds or safely rewinds the former primary. Fencing may involve infrastructure isolation, storage access controls, or a protocol whose epochs are enforced at the relevant resource. A network timeout only indicates uncertainty about another node; it does not prove that node has stopped. [Distributed Systems Consensus](../architecture/distributed-systems-consensus.md) explains elections, leases, and fencing in more detail.

With asynchronous replication, an acknowledged write that has not reached the promoted node can be lost. The gap has no universal “only a few seconds” bound. Synchronous acknowledgement reduces specific loss scenarios only when the failover process respects which copies acknowledged and which failures the policy covers. A remote flush on one standby does not justify promoting a different, stale standby.

Patroni illustrates how policy affects availability: its synchronous mode can change replication behavior when no suitable standby is available, while `synchronous_mode_strict` prevents switching off the required synchronous protection. That can block writes until a suitable replica returns; transaction-level durability overrides still matter. Consult the [Patroni replication modes](https://patroni.readthedocs.io/en/latest/replication_modes.html) for the precise conditions instead of treating “automatic failover” as a universal zero-loss promise.

CAP is relevant when a network partition prevents nodes from coordinating: the system cannot guarantee both linearizable behavior and a successful response to every request at nonfailed nodes under the theorem's assumptions. It is not a permanent “pick two” product label, nor a reason to assign all financial applications to a brand category. Different operations may have different guarantees. FLP concerns termination of deterministic consensus under an asynchronous model with possible failure; it does not say that useful replicated databases cannot be built. The dedicated [Distributed Systems Cap Consistency](../architecture/distributed-systems-cap-consistency.md) and [Distributed Systems Consensus](../architecture/distributed-systems-consensus.md) chapters develop these distinctions without hiding the operational assumptions.

## Sharding starts with the queries that should remain local

A shard owns a subset of the logical data. Local table partitioning can also divide rows, for example by month, while all partitions remain under one database instance. That helps retention and pruning but does not automatically distribute write capacity across machines. In a distributed system, each shard may itself be a replicated group with a leader and followers.

For a tenant-scoped application, distributing related tables by `tenant_id` can keep the tenant's users, projects, and invoices together. A join and transaction that include that key can often stay local. A global search, cross-tenant report, or transfer between tenants may still require coordination. Colocation is an explicit placement property, not merely two columns having the same name. Citus documents both distribution-column choices and colocated tables in its [data-modeling guide](https://docs.citusdata.com/en/stable/sharding/data_modeling.html).

Distribution keys should be assessed against several competing needs: balance of stored bytes, balance of request work, query locality, growth, and the ability to split an overloaded ownership unit. High cardinality does not guarantee balance. One tenant can issue most requests even when a million tenant IDs hash uniformly. A time key can create a hot newest partition for writes, yet still be valuable for retention; time partitioning combined with a secondary distribution strategy may fit that workload better.

The key is also not an authorization boundary. A query scoped to `tenant_id` still needs an authenticated identity and an authorization check tying that identity to the tenant. A fast wrong-tenant query is still a data leak. Connect distribution design to [Api Design](../architecture/api-design.md) and to the eventual database authorization policy.

### Range, hash, and directory routing

| Routing method | Useful property | Cost or failure case to reason about |
|---|---|---|
| Range | Nearby keys stay together, helping range queries and ordered scans | Sequential inserts can overload one range; splits move data |
| Hash | Can spread many independent keys across ownership units | Range queries scatter; one hot key remains hot |
| Directory | Placement can be changed explicitly, including isolating large tenants | Routing metadata needs availability, versioning, and consistent cutover |
| Consistent-hash ring | Adding a token changes ownership for a limited interval in the ring model | Token balance is not workload balance; replicas and migrations add rules |

The simple formula `hash(key) % shard_count` changes many assignments when the shard count changes. “Every key moves” is an overstatement: the fraction depends on the old and new counts and hash distribution. A stable hash function is required across clients and processes; a language's randomized runtime hash is often unsuitable for persisted routing.

In a consistent-hash ring, a key's hash belongs to the next token clockwise. Adding a token transfers the interval from its predecessor to that token, while other ownership assignments remain unchanged in this simple model. Virtual nodes assign several token ranges to one physical node and can improve granularity of balancing. They do not eliminate skew, replica-placement constraints, or the cost of moving the data. The original Dynamo paper is a useful example of such ideas; it is not evidence that every current DynamoDB implementation uses the same internal design.

The [routing model](examples/storage_models.py) uses SHA-256 and explicit sorted tokens. Its tests verify that adding one token only moves affected keys to the new owner, including wraparound behavior. A separate test sends most requests to one tenant and demonstrates severe work imbalance despite many distributed keys. This is an ownership model, not a distributed metadata service or a migration implementation.

### Cross-shard operations need an explicit execution strategy

A cross-shard join is possible, but it may require shipping rows, broadcasting a small reference table, repartitioning intermediates, or assembling results in a coordinator. Colocation can avoid that work for common queries. Denormalization trades read locality for additional update and consistency responsibilities; copying a price or customer name requires deciding whether it is historical data or a value that must track the source.

A global top-$k$ query illustrates the distinction between local and global order. Under a fixed dataset and a total ordering, taking each shard's local top $k$ and merging those candidates is sufficient for the global top $k$. The model orders `(score, globally_unique_id)` pairs so ties have deterministic meaning, and tests the result against sorting all rows together. With changing data, pagination, authorization filters, or an inconsistent snapshot across shards, that small algorithm is not a complete query protocol. An offset page can also make each shard produce much more data than the final page contains.

Uniqueness and transactions need similar care. A local unique constraint does not automatically enforce a global business key across shards. Options include routing equal business keys to the same authority, a coordinated global index, or a separate allocation service with a defined failure policy. Random UUIDs have an extremely small collision probability under appropriate generation, not mathematical impossibility. Time-ordered or Snowflake-style identifiers add timestamp, node-identity, and counter assumptions; clock rollback and duplicate node assignments must be handled. An identifier's sort order is not a proof of global commit order.

A transaction that changes several shards may require distributed atomic commit, or an application workflow with compensation and visible intermediate states. A system offering distributed SQL may provide this coordination internally, but its isolation, contention, retry, and latency behavior still need evaluation. See [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) before replacing a local invariant with several independent writes.

## Rebalancing is a state-transfer protocol

Moving a shard is not complete when the initial copy finishes. Writes may have continued during the copy, routers may hold old placement information, and rollback may be needed after traffic switches. A common pattern is to copy a consistent baseline, capture and apply subsequent changes, establish a cutover barrier, then change the authoritative routing version while preventing stale owners from accepting writes. The exact protocol varies by system.

```mermaid
flowchart LR
    A[Old owner serves writes] --> B[Copy a consistent baseline]
    B --> C[Catch up subsequent changes]
    C --> D[Establish cutover barrier]
    D --> E[Fence old write ownership]
    E --> F[Publish new routing version]
    F --> G[Validate new owner and retain recovery path]
```

This diagram shows responsibilities, not a universal command sequence. Some systems coordinate fencing and metadata publication atomically or use a more elaborate handoff. In every case, explain what happens to a request using the old routing version and to a write that arrives during the barrier. Copying rows twice without ordering or deduplication can overwrite newer data; switching traffic before catch-up can expose missing data.

Validation includes row or range counts where meaningful, checksums over comparable snapshots, invariant checks, application queries, and progress of the change stream. A checksum mismatch during ongoing writes is not automatically corruption, and equal row counts do not prove equal contents. Budget temporary duplicate storage, source read pressure, network egress, destination indexing, catch-up capacity, and the ability to stop safely. Automatic resharding moves some of this work into the product; it does not remove the resource costs.

## Choose tools by responsibility

PostgreSQL physical streaming replication supplies a standby data path. Patroni adds HA policy and coordination around PostgreSQL. PgBouncer provides connection pooling. Citus adds distributed PostgreSQL tables and related execution mechanisms. `pg_partman` maintains PostgreSQL partition sets; it is not by itself a cross-machine sharding engine. Its [project documentation](https://github.com/pgpartman/pg_partman) is useful for understanding that narrower responsibility.

For MySQL, Vitess provides a sharding architecture and VReplication-based movement workflows. ProxySQL supplies proxying and routing capabilities; routing rules alone do not copy, reconcile, and safely cut over shard contents. The [Vitess Reshard workflow](https://vitess.io/docs/24.0/reference/vreplication/reshard/) separates copying, verification with VDiff, traffic switching, and final cleanup. Cleanup removes recovery options and must be distinguished from a reversible traffic switch. The [ProxySQL documentation](https://proxysql.com/documentation/) describes the proxy responsibilities separately.

Managed product names also hide significant differences. An ordinary Aurora cluster, Aurora PostgreSQL Limitless Database, and Aurora DSQL are distinct architectures. [Limitless Database](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/limitless-architecture.html) uses DB shard groups and a distributed data arrangement. [Aurora DSQL](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/what-is-aurora-dsql.html) is a separate serverless distributed SQL service with PostgreSQL compatibility and active-active capabilities. Compatibility is not identity with a PostgreSQL server; check supported SQL, transaction restrictions, regional availability, quotas, and pricing for the proposed workload. Similar diligence is needed for distributed SQL systems such as Spanner and CockroachDB, whose coordination and operational models deserve their own review.

Compare candidates with a concrete workload and failure policy: tenant-local versus global queries, transaction sizes, write contention, tolerated staleness, recovery point and time objectives, migration requirements, and team operating capacity. Include cost per useful request as well as instance cost. Replication multiplies storage and can add cross-zone or cross-region transfer; scatter queries multiply database work; resharding temporarily duplicates data. No tool is universally the cheapest or most scalable without those conditions.

## Run the replica experiment, then design a recovery drill

From the vault root:

```bash
python3 300-systems/databases/examples/postgres_storage_replication_lab.py
python3 -m unittest discover -s 300-systems/databases/examples -p test_storage_models.py -v
```

The integration program creates its own private PostgreSQL primary and standby, makes a physical base backup, and starts streaming replication. It uses `pg_basebackup -R -X stream`; `-R` writes standby recovery configuration, while the program explicitly sets a matching `application_name` for the synchronous standby. An explicit fast checkpoint keeps this disposable fixture bounded; that choice can create unwanted I/O pressure in production. The [base-backup manual](https://www.postgresql.org/docs/current/app-pgbasebackup.html) explains the options.

The program pauses replay to demonstrate stale reads after a locally durable commit, resumes until a replay token is reached, then repeats with synchronous remote flush. It starts a separate `remote_apply` transaction and observes the `SyncRep` wait before allowing replay to continue. Finally it stops the former primary, promotes the standby, and verifies writes there. All 15 checks, including six storage-plan checks, passed on PostgreSQL 17.11. Both servers are stopped and their private files removed afterward.

Private Unix-socket trust authentication is appropriate only inside this owned, private temporary directory. A real installation needs a replication role and carefully scoped authentication, network protection, credential handling, sender/slot capacity, retention, backup, and monitoring policies. The fixture does not simulate an operating-system crash, a network partition, a regional outage, or an HA controller. Its successful promotion is evidence about the shown sequence, not evidence that arbitrary failover is safe.

For an operational drill, write down the failure and success criteria before inducing it. Determine which acknowledgements must survive, which node is eligible, how the old owner is fenced, how clients rediscover the service, and how an ambiguous request is reconciled. Measure both service restoration and data correctness. Recovery point objective describes the tolerated loss boundary; recovery time objective describes the tolerated restoration interval. Neither is established by the presence of a replica alone.

Replication is also not a backup. An accidental deletion or malicious change can propagate rapidly to every live copy. Maintain separately governed backups and sufficient recovery history, then prove restoration into an isolated environment. A delayed replica can add a recovery option, but it still needs capacity, monitoring, access controls, and a tested procedure. Continue with [Databases Backup Recovery](databases-backup-recovery.md) for that separate protection layer.

## Questions that expose a weak design

After a write is acknowledged under `synchronous_commit=on`, which exact replica is allowed to answer a read, and why? If a standby has durably flushed WAL but paused replay, the lab provides a counterexample to assuming visibility. If the client times out, explain how the application finds the transaction's outcome without duplicating the effect.

For a proposed shard key, trace the busiest tenant, a range query, a cross-shard transfer, and a global unique constraint. Then add a node and identify the ownership metadata, copy process, catch-up boundary, and stale-router behavior. A routing formula that cannot explain this transition is not yet a resharding design.

Finally, describe a failover after the old primary loses contact with the control plane but remains reachable by some clients. Naming a witness or a quorum is not enough: show where stale write authority is rejected. [Architecture Distributed Systems](../architecture/architecture-distributed-systems.md) connects these operational questions to the consensus, consistency, and transaction chapters. Martin Kleppmann's *Designing Data-Intensive Applications*, especially its replication and partitioning discussions, provides a sustained narrative; the linked primary product documentation supplies the current implementation details.
