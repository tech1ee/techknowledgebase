---
title: "Cloud Databases: Contracts, Operations, and Selection"
created: 2025-12-30
modified: 2026-10-29
technical_review: 2026-10-29
type: guide
status: published
lang: en
tags:
  - topic/databases
  - type/guide
  - level/intermediate
related:
  - "../cloud/cloud-platforms-essentials.md"
  - "databases-replication-sharding.md"
  - "../cloud/cloud-aws-core-services.md"
prerequisites:
  - "databases-fundamentals-complete.md"
  - "databases-transactions-acid.md"
  - "databases-replication-sharding.md"
  - "../cloud/cloud-platforms-essentials.md"
difficulty: 5
---

# Cloud Databases: Contracts, Operations, and Selection

A managed database changes who operates the machinery. It does not remove the need to understand the machinery's contract. An order can commit just before a connection breaks; a healthy reader can return an older order; a regional failover can restore availability while losing recent writes. Each outcome is compatible with some cloud configurations. The useful question is which configurations your application can tolerate and how it will recognize them.

Begin with [Databases Fundamentals Complete](databases-fundamentals-complete.md) for data models, [Databases Transactions Acid](databases-transactions-acid.md) for transaction boundaries, and [Databases Replication Sharding](databases-replication-sharding.md) for replica visibility. [Cloud Platforms Essentials](../cloud/cloud-platforms-essentials.md) supplies the vocabulary of regions, availability zones, networks, and identities. This chapter connects those ideas to service selection, client behavior, recovery, migration, and cost. The concrete setting is an order service whose stock changes must remain correct while its infrastructure changes around it.

> **Review date and executable evidence:**
> Product behavior was checked against primary documentation on October 29, 2026. The linked local exercises run without cloud accounts. They test actual SQLite persistence and actual DynamoDB SDK request construction; they do not provision cloud resources or certify vendor failover behavior. Prices in the arithmetic exercise are explicitly invented inputs, not current vendor quotations.

## What the provider manages, and what you still own

A **database as a service** exposes a data interface while the provider operates some combination of machines, storage, replication, patching, and recovery tooling. The boundary varies. A managed PostgreSQL instance, an automatically scaled document service, and a backend platform that exposes authorized database operations directly to mobile clients are different products. “Managed” is a responsibility boundary, not an isolation level.

You still choose the data model, indexes, permissions, retention policy, recovery objectives, and application response to errors. You must enable and configure features that are optional, verify the resulting deployment, and exercise restoration. A provider's ability to create a backup does not prove that your application can restore its data, keys, roles, and dependencies in time. A managed service can reduce operational work substantially; its benefit is workload- and team-dependent rather than a universal percentage saving.

| Responsibility | Typical provider contribution | Application team's remaining decision |
|---|---|---|
| Patching | Supported releases, maintenance mechanisms, host operations | Upgrade compatibility, maintenance policy, client behavior during interruption |
| Availability | Replicas, failure detection, replacement or promotion | Deployment topology, write authority, connection recovery, acceptable data loss |
| Backup | Snapshot and log-retention mechanisms | Retention, access, key survival, independent restoration and validation |
| Scaling | Larger compute, replicas, partitions, or automatic capacity | Hot keys, query shape, connection budget, quotas, cost ceiling |
| Security | Network and identity integrations, encryption mechanisms | Grants, tenant scope, credential lifecycle, safe logs and client trust |

A serverless service moves more capacity management to the provider. It can still have a capacity floor, maximum throughput, connection limit, warm-up delay, and storage bill while compute is paused. An open-source engine can also create migration costs through extensions, collations, identity integrations, or provider-specific networking. Conversely, a proprietary key-value service can be a sensible choice when its access patterns and operational contract fit the workload. Assess the actual exit path instead of labeling all SQL portable and all managed services locked in.

## Start with an operation, then choose a service family

For the order service, write down a conditional stock decrement, a retry after an unknown commit, an order-history query, and a recovery from regional loss. Specify the scope of atomicity and freshness for each. “We need ACID” omits whether the transaction spans two rows, two partition keys, or two regions. “We need global” omits where writes originate and how much latency a commit can incur.

| Family | Representative services | Question that distinguishes a suitable deployment |
|---|---|---|
| Managed familiar relational engines | RDS, Cloud SQL, Azure SQL Database, managed PostgreSQL offerings | Are the required SQL dialect, extensions, roles, and maintenance operations supported? |
| Distributed relational systems | Spanner, Aurora DSQL | What isolation, key distribution, regional topology, SQL subset, and retry contract apply? |
| Key-value or document systems | DynamoDB, Firestore, Cosmos DB, MongoDB Atlas | Can partition-key access and transaction scope express the invariant without scans? |
| Cache or durable in-memory systems | ElastiCache, Memorystore, MemoryDB | Can the data be rebuilt, or must acknowledged writes survive a failure? |
| Specialized and analytical systems | Bigtable, Neptune, time-series services, Redshift, BigQuery | Is the workload a keyed operation, traversal, time-window analysis, or large scan? |
| Integrated application backends | Supabase, Firebase services | Which server-side mechanism authorizes each client operation, and where does business logic run? |

These rows overlap: serverless is a capacity model, not a separate data model; geographic distribution is a topology, not a query language. Cosmos DB's SQL-like document query surface does not make it interchangeable with a relational SQL server. A warehouse's large-scan economics do not establish its suitability for an interactive stock reservation. Use [Databases Nosql Comparison](databases-nosql-comparison.md) to turn these categories into operation-based evidence.

## AWS relational services: distinguish the deployment shapes

### RDS and the two meanings of Multi-AZ

[RDS's overview](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html) lists familiar engines including PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, and IBM Db2. Availability, versions, licensing, and custom-deployment options depend on the engine and region. RDS Custom is a particular operating model; it is not a promise that any arbitrary engine can be uploaded to ordinary RDS.

A **Multi-AZ DB instance deployment** has a primary and a standby that supports failover but does not serve application reads. A **Multi-AZ DB cluster deployment** has a writer and two readable standby instances. These are explicitly different [RDS deployment types](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html). A rule that “Multi-AZ never serves reads” describes the first and misdescribes the second. Separate read replicas are another mechanism, with their own engine-specific replication and promotion behavior.

Choose a shape from failure and access requirements. A single instance might be acceptable for a disposable development database. A production order system may require a multi-zone configuration and a tested client reconnect path. A remote read replica may reduce geographic read latency, yet expose older stock. Route reservation decisions through the authoritative transaction rather than make a purchase decision from a nearby stale cache or replica.

Failover replaces a database role; it does not continue an arbitrary in-flight application transaction. Pools must discard broken connections, resolve the current endpoint, and retry only when the operation permits it. The client that loses a commit response needs a business receipt or other reconciliation mechanism. Blindly retrying the entire checkout can charge twice even if the database's own failover preserves every committed row. [Api Design](../architecture/api-design.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) develop that distinction.

### Aurora: shared storage does not eliminate reader lag

Aurora separates compute instances from its distributed cluster volume. Its [high-availability documentation](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.AuroraHighAvailability.html) describes storage copies across three availability zones and six storage nodes, while reader instances use asynchronous replication. The [storage guide](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Overview.StorageReliability.html) explains the cluster volume. This is a different architecture from independently copying a full disk for every reader, but shared durable storage does not imply that every reader has already applied every writer change.

For example, a writer commits order 42 and the application immediately sends the confirmation query to a reader. That query can lag the writer. Reading from the writer for that workflow, or using a documented freshness mechanism, addresses the requirement; asserting that shared storage means “no replication lag” does not. [Reader endpoints](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Endpoints.Reader.html) distribute connections rather than magically rebalance every query in an existing connection pool. Monitor the replica and application behavior you actually use.

The historical Aurora paper explains storage-level quorum choices and reduced log-processing work. Those mechanisms do not establish that your current query will run five times faster, that two lost zones leave all operations available, or that a particular failover always completes within a fixed number of seconds. Benchmark equivalent schemas, datasets, durability settings, instance shapes, and concurrency. Record query latency and total cost together. A result that holds for one workload is evidence for that workload.

### Aurora DSQL: PostgreSQL interfaces with a different transaction contract

Aurora DSQL is distinct from an Aurora PostgreSQL cluster with reader instances. Its [concurrency guide](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-concurrency-control.html) describes optimistic concurrency control and **snapshot isolation**; its [compatibility guide](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-postgresql-compatibility-unsupported-features.html) identifies the isolation level as PostgreSQL Repeatable Read. A `40001` serialization-failure response for an OCC conflict does not mean that successful transactions ran at serializable isolation.

Consider two doctors who each read a snapshot in which both are on call and then update different rows to mark themselves off call. A system that detects only their conflicting row writes need not reject either update: each changes a different row. The cross-row rule “someone remains on call” needs an implementation that the chosen isolation and constraint mechanisms actually protect. [Databases Transactions Acid](databases-transactions-acid.md) explains this write-skew counterexample. Do not infer a successful DSQL reproduction from that general example; test the chosen schema and current service contract.

Compatibility evolves. The current DSQL guide documents foreign-key support and other differences from conventional PostgreSQL; old lists claiming that DSQL categorically lacks foreign keys are stale. Audit your exact types, DDL, indexes, extensions, permissions, transaction sizes, and connection lifetime using the [SQL compatibility entry point](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/working-with-postgresql-compatibility.html) and its linked feature pages. PostgreSQL wire compatibility alone does not certify application compatibility. For conflicts, retry the entire database transaction with a bounded budget, and keep external effects out of any callback that can be re-entered.

## DynamoDB: make the access path and transaction visible

DynamoDB stores items addressed by a partition key and, when configured, a sort key. Model the queries before choosing their encoding. A user history sorted by `ORDER#<timestamp>#<id>` has a chronological component and a tie-breaker. Sorting arbitrary order IDs descending only gives reverse key order; it is not necessarily “latest first.” Tenant identifiers belong in every relevant primary and secondary access path, with authorization enforced before the query.

An order header and its item rows must be readable through the path you describe. If the header exists only under a user's partition while line items exist under the order partition, querying the order partition cannot retrieve that header. Either store a header there, explicitly fetch the separate item, or maintain a deliberate projection. Similarly, one index attribute cannot simultaneously encode both “lookup by order” and “lookup by status” for the same item. A second index or a projection item is a real design choice, with write and consistency costs.

The low-level Boto3 client expects DynamoDB attribute-value dictionaries such as `{"N": "12.30"}`. The higher-level resource layer performs conversion; copying its Python values directly into a low-level transaction is an interface mismatch. Use the SDK serializer, retain decimal amounts, and validate the exact request. The [request fixture](examples/dynamodb_request_contract.py) includes a two-item transaction: a conditionally created order record and a conditional stock decrement, both tenant-scoped. It demonstrates request construction rather than a complete order schema.

[Transactional writes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html) are atomic within their documented account/region scope and limits. The same item cannot be targeted by two separate actions in one transaction. Combine repeated product quantities before constructing a cart transaction, or the same stock item can appear twice. Conditions must reject duplicate business creation and overselling. A successful SDK call is not a substitute for checking those service-side conditions against a real table.

A stable `ClientRequestToken` provides a documented ten-minute idempotency window after the request finishes. Reusing it with changed parameters within that window is an error; using the same token later is not an indefinite business deduplication guarantee. Maintain a durable order identity and receipt for a longer retry lifecycle. The local SDK fixture confirms that identical retries construct the same request, not that AWS executed deduplication.

### Freshness, pagination, and capacity are separate concerns

[DynamoDB read consistency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html) distinguishes base-table and local-secondary-index reads from global-secondary-index and stream reads. Request strong reads only where supported. A stale status index should not decide whether a stock transaction committed. Global tables also require a choice between the documented [multi-region eventual and strong modes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/V2globaltables_HowItWorks.html); do not project one mode's semantics or regional support onto the other.

A query's `Limit` bounds evaluated items rather than guaranteeing that many matching items. Filtering happens after the query reads its candidate page, so a page can be empty and still have a `LastEvaluatedKey`. Continue using that key. The [Query reference](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_Query.html) documents these boundaries and the page-size limit. The SDK exercise stubs an empty first page with a continuation and verifies that the second page is fetched and decoded.

Capacity units depend on item bytes, consistency, transaction mode, and operation type. They are not a universal “one request equals one unit” counter. A filter that discards most rows does not retroactively make their reads free, and an on-demand billing mode does not remove per-partition pressure or account quotas. Model the expensive access path, including index writes, before comparing a service bill with a fixed-size relational instance.

[DynamoDB TTL](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html) removes expired items asynchronously. Enabling it is useful for cleanup, but an expired session or invitation can remain physically present while deletion is pending. Authorization must check its expiry at use time. Treat physical cleanup, business validity, and replicated deletion cost as distinct issues.

## Cache services and durable in-memory databases

A cache can lose all its data if the authoritative store can regenerate it within the application's operating budget. A primary database cannot casually make that assumption. [MemoryDB](https://docs.aws.amazon.com/memorydb/latest/devguide/what-is-memorydb-for-redis.html) describes Valkey/Redis OSS compatibility and a multi-zone transactional log supporting recovery. [ElastiCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.html) provides managed caching options whose engines and deployment choices have their own durability and replication behavior.

Do not transfer every self-hosted Redis persistence option to every managed offering, label an availability percentage as “durability,” or quote an unverified fixed price premium. For a cached order summary, ask what happens on a miss or stale refill. For a cart or balance stored as primary data, ask what acknowledges a write and what recovery can lose. A financial use case is not validated by the presence of an in-memory API and a log. [Nosql Databases Complete](nosql-databases-complete.md) supplies executable lease, stream, and cache-race counterexamples.

## Google Cloud: local engine familiarity or distributed relational semantics

### Cloud SQL and AlloyDB

Cloud SQL is a managed familiar-engine route; AlloyDB is a PostgreSQL-compatible service with separated storage/compute and additional execution capabilities, including a columnar engine. [AlloyDB's overview](https://cloud.google.com/alloydb/docs/overview) describes its architecture. A provider benchmark for a selected analytical workload is not a general speed multiplier for all PostgreSQL applications, and an assumed “twice the price” is not a substitute for a regional configuration quote.

Compare a representative transaction workload, analytical queries, supported extensions, connectivity, operational limits, and restoration. A small CRUD system may value familiar operations and a smaller deployment. A mixed workload may benefit from specialized execution or read pools. Neither conclusion follows from whether the application happens to use AI: vector search, embeddings, or model calls introduce specific requirements, not a generic entitlement to one product.

[Cloud SQL HA](https://cloud.google.com/sql/docs/postgres/high-availability) concerns a particular regional deployment and failover behavior. A read replica, a standby, and a cross-region disaster-recovery target serve different purposes. Maintain the same distinction used for RDS: serving old data quickly, preserving committed data, and restoring writes are separate objectives.

### Spanner, external consistency, and key distribution

Spanner combines distributed relational transactions with [external consistency and TrueTime](https://cloud.google.com/spanner/docs/true-time-external-consistency). TrueTime represents time with an uncertainty interval; the system's transaction protocol uses that information together with replication and commit ordering. It is not an ordinary wall-clock timestamp that independently creates consensus. External consistency means that transaction order respects the real-time order of non-overlapping completed transactions, not that every possible operation can succeed during every partition.

A strong transaction can require communication with the relevant replicas. Where those replicas and leaders reside affects write latency. Stale read options deliberately choose a different freshness contract. A regional deployment's availability and failure coverage differ from those of a multi-region configuration. Avoid turning a particular SLA into an unconditional property of the product name, or a historical uncertainty measurement into a permanent API latency bound.

[Spanner schema design](https://cloud.google.com/spanner/docs/schema-design) connects ordered primary keys to data placement. A monotonically increasing leading timestamp can direct new traffic into one key range and create a hotspot. Interleaving related rows can improve locality for some access patterns, but is a schema and placement decision rather than a general replacement for indexes. Randomized leading keys spread writes at the cost of some natural range locality; inspect the actual query and distribution before choosing them.

Transaction callbacks can be retried. Keep email, payment, and other nontransactional effects outside a retryable callback; commit an outbox intent instead. Use exact numeric representations for prices rather than assume a floating-point demonstration is an accounting implementation. [Event Driven Architecture](../architecture/event-driven-architecture.md) connects that outbox to downstream delivery, while [Distributed Systems Cap Consistency](../architecture/distributed-systems-cap-consistency.md) explains why geographic replication never abolishes partition tradeoffs.

## Azure: consistency level, transaction scope, and current SDK strategy

Azure SQL Database is a [managed relational service](https://learn.microsoft.com/en-us/azure/azure-sql/database/sql-database-paas-overview?view=azuresql). Cosmos DB is a different family with partitioning, request-unit accounting, and API-specific behavior. A SQL-like Cosmos query does not provide arbitrary relational joins and transactions across every partition. Compare the operation contract rather than list the two products as interchangeable alternatives for a “standard web app.”

Cosmos DB documents [five consistency levels](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels): strong, bounded staleness, session, consistent prefix, and eventual. Bounded staleness uses configured version/time bounds. Session guarantees depend on the session token's scope and propagation; a new SDK client on another application server does not automatically inherit the previous client's session. Pass the relevant session state through the documented mechanism when a load balancer moves subsequent reads.

The traditional `ConsistencyLevel` request override can relax the account default. Setting `ConsistencyLevel.Strong` on a weaker account is not a general upgrade mechanism. Current [consistency-management documentation](https://learn.microsoft.com/en-us/azure/cosmos-db/how-to-manage-consistency) also describes a **preview** `ReadConsistencyStrategy` feature in Java SDK v4.69+ and .NET SDK v3.46+, supported in direct mode rather than gateway mode. It allows stronger per-read strategies. This newer facility must not be confused with the older property or assumed present in all SDKs.

The strategy distinction matters: `LATEST_COMMITTED` uses a local-region quorum and barriers to read locally committed data; it does not create a cross-region staleness or recovery-point bound while replication remains asynchronous. The documentation separately names `GLOBAL_STRONG`. Treat preview status, SDK version, transport mode, and the requested strategy as part of the configuration under review. The chapter's local fixtures do not execute Cosmos requests.

The classic strong and bounded-staleness read costs should not be summarized as arbitrary 2× and 1.5× multipliers respectively. The consistency documentation describes the additional replica-read work for both. Actual request charges also depend on operation shape and data. Record the returned charge, throttling, retries, and end-to-end latency instead of promising one universal ratio for a whole workload.

A [transactional batch](https://learn.microsoft.com/en-us/azure/cosmos-db/transactional-batch) groups operations within the same logical partition key. That can be a good fit for an order aggregate; it does not atomically transfer stock from unrelated partitions merely because all operations were sent by one client. Partition selection is therefore both a scale decision and a business-invariant decision. Queries need parameters and continuation handling. Reuse a properly scoped client rather than construct a fresh one per operation and silently discard its pooling and session state.

## Serverless compute, branches, and application-backend platforms

### Scale to zero is a configured lifecycle

Aurora Serverless auto-pause supports a zero minimum on eligible engine versions and configurations. Its [current guide](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-serverless-v2-auto-pause.html) describes pausing after an eligible period without user connections and resuming on demand. Thus “Aurora Serverless always has a 0.5-ACU minimum” is stale. Conversely, “serverless always costs zero when idle” is also wrong: feature compatibility, connections, minimum settings, storage, backups, and resume behavior matter.

[Neon scale to zero](https://neon.com/docs/introduction/scale-to-zero) suspends inactive compute and distinguishes fixed free-plan behavior from paid-plan configuration. [Branching](https://neon.com/docs/introduction/branching) creates a data timeline derived from another point; it can be valuable for preview environments and migration rehearsal. Shared history does not mean unlimited free storage, automatic sanitization of copied production data, or a Git-style merge of every row back into production.

A warm connection pool may keep a service active; a paused service may add latency to the first request. Test the actual driver and pool configuration. [Neon's pooling guide](https://neon.com/docs/connect/connection-pooling) also describes the implications of transaction pooling. Session-level state, long transactions, migration tools, and driver features must be checked against the chosen endpoint. Pooling multiplexes connections; it does not create unlimited simultaneous database execution capacity.

[PlanetScale's current platform](https://planetscale.com/docs) includes Vitess, Neki, and PostgreSQL offerings. The old description “serverless MySQL with a free tier and unlimited scale” loses both current product scope and meaningful limits. The [PostgreSQL route](https://planetscale.com/docs/postgres) and the [Vitess deploy-request workflow](https://planetscale.com/docs/vitess/schema-changes/deploy-requests) are distinct. Do not assume a Vitess schema workflow describes every engine or copies development data into production.

A deploy request can review and execute supported schema changes. It cannot establish application compatibility merely by finishing its DDL. Old clients may still require a removed column; a data backfill may still be incomplete; reverting a schema may discard or orphan data under particular changes. Use the expand/backfill/contract method in [Database Design Optimization](database-design-optimization.md) and test both old and new application versions during the transition.

### Supabase and Firebase: direct clients still need server-side authority

Supabase combines PostgreSQL with application-facing services. Its [RLS guide](https://supabase.com/docs/guides/database/postgres/row-level-security) explains database policies for exposed data, while [Postgres Changes](https://supabase.com/docs/guides/realtime/postgres-changes) uses replication/publication mechanisms rather than being merely `LISTEN/NOTIFY`. A browser subscription is useful for updating a screen; it is not an independently durable business-processing queue. Reconnect and reconcile from authoritative state.

Client-readable keys do not replace row authorization. Separate SELECT, INSERT, UPDATE, and DELETE policy requirements, including checks on the proposed new row. In PostgreSQL, permissive policies can combine with OR, so a public-published SELECT policy changes the effective visibility of the table. A service credential with elevated access belongs on a trusted server. [Databases Monitoring Security](databases-monitoring-security.md) demonstrates the distinction between table privileges, RLS, owners, and bypass roles.

Firebase is not synonymous with one document database. Firestore and Realtime Database address document/tree synchronization use cases; the [current SQL Connect guide](https://firebase.google.com/docs/sql-connect) describes a PostgreSQL-backed managed GraphQL service, currently named Firebase SQL Connect in the documentation reached from the earlier Data Connect URL. Its client operations are predefined and deployed, with generated SDKs; they are not arbitrary client-submitted GraphQL executed without a server-side operation definition. Check the actual product, client behavior, authorization, offline model, and billing components.

For a mobile order screen, a direct SDK can remove backend boilerplate while increasing the importance of data-access rules. A checkout that touches payments, stock, and compliance rules may still need a server-owned workflow. “Backend as a service” describes integrated capabilities; it does not make untrusted device code authoritative over money or inventory. [Mobile Databases Complete](mobile-databases-complete.md) follows local edits through pending state, server acceptance, and conflict recovery.

## Regional recovery: the database and application recover together

**RPO** states how much recent data loss is acceptable; **RTO** states how long the application may remain unavailable. They are objectives to validate against a failure scenario, not fixed durations assigned to a diagram. Backup/restore, pilot light, warm standby, and active-active describe broad recovery strategies. Their actual objectives depend on retained data, capacity, dependencies, routing, and write protocols.

[Aurora Global Database recovery](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-global-database-disaster-recovery.html) distinguishes a planned switchover from an unplanned failover. Asynchronous cross-region replication can leave a promoted target missing recent commits. A planned coordinated transition can wait for synchronization; a disaster may remove the ability to wait. Forwarding a remote write to one primary is different from accepting independent regional writes with a multi-writer conflict protocol.

```mermaid
sequenceDiagram
    participant C as Order client
    participant A as Primary region
    participant B as Async recovery region
    C->>A: Commit operation 42
    A-->>C: Accepted with receipt 42
    Note over A,B: Replication has reached only receipt 41
    Note over A: Primary becomes unreachable
    B-->>C: Recovered service is available
    Note over C,B: Receipt 42 may require reconciliation
```

“Active-active” alone does not prove zero RPO or linearizable transactions. It can describe independent regional writers with conflict resolution, synchronous distributed commits, or different per-key ownership arrangements. The chosen mechanism determines what an acknowledgement means and which failures prevent progress. [Distributed Systems Quorum Conflicts](../architecture/distributed-systems-quorum-conflicts.md) connects those mechanisms to concrete ordering and merge counterexamples.

A recovery drill should include connection renewal, current DNS and endpoint resolution, credentials and key access in the recovery region, service quotas, application capacity, and downstream effects. Measure time until a representative user operation works correctly, not just time until the provider marks the database healthy. Reconcile previously acknowledged operations, establish a single permitted write authority, and define how the old primary rejoins. Removing one unhealthy endpoint from a load balancer does not fence every old writer.

## Migration: prove the boundary before switching traffic

A migration has at least three independently testable parts: schema/application compatibility, data transfer, and transfer of write authority. A full load copies existing data; change-data capture follows ongoing mutations. The transfer tool's successful status is useful evidence about that transfer, not proof that every function, grant, sequence, extension, trigger, and business invariant migrated correctly.

[AWS DMS validation](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Validating.html) documents supported validation and its limitations. Assess conversion and validation capabilities for the actual source/target pair. A schema-conversion assessment can identify work; it does not finish application semantics. The previous example's `DROP_AND_CREATE` preparation could destroy a deliberately prepared target schema, and limited LOB mode with a small maximum could truncate data. [DMS LOB documentation](https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Tasks.LOBSupport.html) explicitly describes truncation beyond the limited size. Choose a mode from actual data measurements and verify large values.

A safe cutover rehearses the following transition. First, create and validate the compatible target, including roles, constraints, sequences, and application queries. Copy data and apply ordered changes while the old database remains authoritative. Then stop and fence source writes, capture a final source position, and wait until the target has applied that position without gaps. Compare contents and invariants at that stable boundary before granting the new write authority and moving clients.

```mermaid
flowchart LR
    subgraph Prepare[Prepare final state]
        direction TB
        A[Source remains write authority] --> B[Full copy and ordered changes]
        B --> C[Fence source writes and capture final position]
    end
    subgraph Validate[Keep target closed to application writes]
        direction TB
        D{Position and contents verified?} -->|No| E[Repair transfer and validate again]
        E --> D
    end
    subgraph Activate[Activate target]
        direction TB
        F[Verify compatibility and recovery dependencies] --> G[Transfer write authority and route clients]
        G --> H[Monitor and reconcile outcomes]
    end
    Prepare --> Validate
    Validate -->|Yes| Activate
```

A dashboard reporting zero lag can be stale, sampled, or measuring the wrong queue. A matching row count can hide different keys or truncated values. A target at position 90 is not ready when the frozen source ends at 91. After the target begins accepting writes, pointing traffic back to the old source without synchronizing those new writes can lose data. “Keep a rollback plan” must specify this point of no return and the mechanism for returning safely.

The [local migration lab](examples/cloud_migration_lab.py) uses separate SQLite source and target files. Each source change is recorded with its row update. Target application commits the row change and applied position together, refuses gaps and conflicting duplicates, and preserves deletions across retries. A persisted freeze flag fences writes in this fixture. It is deliberately a small CDC/data-readiness model: it does not implement DMS, a consistent initial snapshot, distributed credential fencing, application routing, schema conversion, or target-to-source rollback.

From the vault root, run the example below. The compatibility flag represents a separately completed assessment; setting it in code is not a real compatibility test. The exercise exposes the independent gates instead of certifying a live migration.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from sys import path
path.insert(0, "300-systems/databases/examples")
from cloud_migration_lab import Source, Target, cutover_problem

with TemporaryDirectory() as directory:
    source = Source(Path(directory) / "source.db")
    target = Target(Path(directory) / "target.db")
    change = source.write("tenant-a", "order-42", "accepted")
    barrier = source.freeze()
    assert barrier == 1
    assert cutover_problem(source, target, compatibility_checked=True) == "position_mismatch"
    target.apply(change)
    target.apply(change)  # Redelivery is safe for this unchanged position and payload.
    assert cutover_problem(source, target, compatibility_checked=True) is None
```

Run `python3 -m unittest discover -s 300-systems/databases/examples -p 'test_cloud_migration_lab.py'` from the vault root for this exercise. For the SDK fixture, create a private virtual environment, install [the pinned requirements](examples/cloud_sdk_requirements.txt), and run `python 300-systems/databases/examples/dynamodb_request_contract.py` with that environment. The fixture supplies dummy credentials and Stubber responses; it does not read a cloud profile or send AWS requests.

The [22 tests](examples/test_cloud_migration_lab.py) also cover interrupted target application, reopening, equal counts with wrong contents, missing final changes, deleted rows, tenant identity, and the independent compatibility gate. These are causal counterexamples, not assertions that one locally simulated schedule proves every cloud migration safe.

## Security: identify the caller and authorize the data operation

Start with private network paths where appropriate and a narrowly allowed application source. Then verify the server's TLS certificate and hostname, authenticate a workload identity, and authorize its database operations. A private subnet alone does not prevent an authorized-but-compromised workload from reading every table. A cloud identity allowed to configure an instance is not automatically the SQL role that should read tenant data.

[RDS IAM database authentication](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.IAMDBAuth.html) uses an authentication token with a fifteen-minute lifetime; the token's expiry does not terminate an already-established session. Generate tokens for connection establishment, configure the appropriate database role and `rds-db:connect` scope, and plan pool turnover and revocation. This is separate from a short-lived transaction and from per-row authorization. A connection pool can outlive a token or application request.

For PostgreSQL, follow the [RDS TLS guide](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.SSL.html). Configure certificate and hostname verification, typically `sslmode=verify-full` with the appropriate current CA bundle. Merely requesting encrypted transport with `require` should not be presented as equivalent identity verification. Keep CA rotation and certificate expiry in the operating procedure; do not copy an old fixed-year CA filename indefinitely.

Use provider-managed secrets or short-lived workload credentials through their documented lifecycle. Do not expose master credentials to an application browser, commit them in Terraform variables, or assume marking a value “sensitive” encrypts all state. Terraform state, logs, backups, database exports, and preview branches can all carry sensitive material. Encryption at rest depends on key availability during recovery, while client-side encryption can also change query and indexing capabilities. Test restoration with the recovery identity and key policy.

Audit control-plane changes and data-plane access through the mechanisms that actually cover them. CloudTrail events about instance configuration are not a full SQL audit trail. Query logs can leak parameters; unrestricted debug logging can create a second sensitive datastore. [Authentication Authorization](../security/authentication-authorization.md) and [Databases Monitoring Security](databases-monitoring-security.md) connect credential lifecycle, grants, RLS, audit scope, and restricted-role verification.

## Capacity and cost: compare the full operating scenario

Replace unscoped price tables with a dated, reproducible quote. Record provider, region, engine/version, compute shape, availability topology, storage and I/O assumptions, backup retention, read traffic, cross-region transfer, support, and contractual commitments. [RDS PostgreSQL pricing](https://aws.amazon.com/rds/postgresql/pricing/) illustrates why compute is only one line item. [Cosmos serverless](https://learn.microsoft.com/en-us/azure/cosmos-db/serverless) is consumption-based; a provisioned RU/s reservation is a different billing model. Neither should be labeled as the other to make a comparison look inexpensive.

Integrate billed capacity over time. If a unit costs an **invented** $0.12 per unit-hour, two units for half an hour cost $0.12. Zero billed compute for the next half hour adds nothing to that line item, but storage and other charges can remain. If an idle service instead holds a 0.5-unit floor for that half hour, it adds $0.03. An idle request counter is not evidence that the billed capacity was zero.

```python
from sys import path
from decimal import Decimal
path.insert(0, "300-systems/databases/examples")
from cloud_migration_lab import compute_cost

paused = compute_cost([("0", "1800", "2"), ("1800", "3600", "0")], "0.12")
warm = compute_cost([("0", "1800", "2"), ("1800", "3600", "0.5")], "0.12")
assert paused == Decimal("0.12")
assert warm == Decimal("0.15")
```

The calculator uses actual billed units supplied by the caller, decimal arithmetic, and contiguous time intervals; it rejects gaps and nonfinite values. It does not infer a vendor's rounding, minimum charge, paused state, currency conversion, or discounts. Add storage, backup, I/O, data transfer, proxy/pooling, observability, and recovery infrastructure separately. For branch environments, include data-retention and compute-lifetime policies as well as creation speed.

Commitment discounts can help a known baseline but can also create unused commitments. Serverless capacity can help variable demand but can be more expensive at steady high use. Read replicas can reduce writer work, yet each adds cost and may change freshness. Archiving data can reduce one storage bill while introducing retrieval latency and costs. Evaluate the complete scenario, including operator time and recovery, without inventing universal savings percentages.

Application scaling also multiplies connection demand. Ten processes with eight connections each consume a possible eighty slots; eleven processes consume eighty-eight. With a server limit of 100 and 20 slots reserved for administration and maintenance, the latter exceeds the application's budget. A proxy can multiplex some workloads, but session pinning, long transactions, and query concurrency still matter. [RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html) documents its service behavior.

```python
from sys import path
path.insert(0, "300-systems/databases/examples")
from cloud_migration_lab import connection_budget

assert connection_budget(10, 8, 100, 20)
assert not connection_budget(11, 8, 100, 20)
```

## Observe the workload, and make infrastructure reviewable

Begin with end-to-end success, tail latency, timeout rate, throttling, and retry amplification. Connect those to database waits, query plans, active sessions, connection saturation, replica visibility, capacity limits, storage growth, and restore evidence. A high CPU value can reflect real useful work or an inefficient plan; a low CPU value can coexist with lock waits and terrible latency. Average active sessions above the vCPU count do not automatically prove CPU overload when many sessions are waiting for locks or I/O.

The current [RDS monitoring route is CloudWatch Database Insights](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DatabaseInsights.html), with Standard and Advanced capabilities and service-specific support. Older examples that merely enable a Performance Insights flag are not a complete current monitoring design. Verify the supported mode, retention, cost, and metric dimensions for the actual instance or cluster. An alarm with the wrong dimensions can watch no useful time series. Tie thresholds to workload objectives and recovery headroom rather than assume every database should run at 70% CPU.

Make an infrastructure change reviewable before deployment. Pin the provider and module versions, select a currently supported engine minor version and parameter-group family together, and retain the dependency lock. Specify network exposure, application source rules, encryption/key policy, secret ownership, backup retention, deletion behavior, and recovery topology explicitly. A cluster resource alone may not create the required compute instances; global-cluster membership alone does not configure every regional network and key dependency.

A production example must also define every referenced resource and separate its engine-specific parameter settings. Some changes require a reboot or rolling maintenance. Avoid mixing HCL, Python, Prisma schemas, and application code into one code fence and calling it runnable. Validate formatting and provider schema, inspect a plan with the intended account and region, then execute and verify in an authorized environment. This chapter intentionally provides local executable contract examples rather than an untested “complete production” deployment with missing security groups, alert destinations, and stale version pins.

Read-only service inspection belongs in that same identity discipline: first verify the intended local profile, account, project, subscription, and region. Then inspect the deployment, metrics, recent events, and backup state. Creating snapshots, changing retention, promoting replicas, or deploying schema changes are mutations with cost and operational consequences. A copied command list is less useful than a runbook that states the expected state and explains how to validate the result.

## Selection exercise and further study

For the order service, compare at least two plausible deployments against the same operations. Ask each to show a conditional reservation, retry after a lost response, user history with stable pagination, a reader immediately after a write, and a recovery drill. Record observed behavior and the source contract separately. Include a load spike, a hot customer key, an unavailable region, and a migration boundary. Reject an unsupported claim rather than fill its cell with a marketing adjective.

A familiar managed relational engine is a reasonable candidate when the application already relies on its SQL and operations. A distributed relational system deserves investigation when its placement and transaction model meet a real geographic or scale requirement. A keyed service deserves investigation when its access paths and transaction scope fit the invariant. An integrated backend deserves investigation when its client and authorization model fit the product. None is selected solely because the application is a startup, financial, mobile, or AI project.

<details>
<summary>A target has the same row count as the source and its CDC chart shows zero lag. Can traffic switch safely?</summary>

Establish a stable final source position after fencing writes, confirm contiguous target application, compare keys and values or equivalent trustworthy validation, and verify schema/application compatibility. Then transfer write authority and update clients. Counts and sampled lag alone do not prove these conditions.

</details>

<details>
<summary>Does a successful managed failover make retrying checkout safe?</summary>

It restores a database role under a particular durability contract. The client can still have an unknown earlier result, and payments or emails can already have happened. Reconcile stable business receipts and retry only the safe part of the workflow.

</details>

<details>
<summary>Does a stronger per-read option improve the durability of writes already acknowledged asynchronously in another region?</summary>

A read strategy changes how data is observed under its documented scope. It does not retroactively replicate a missing write. Cosmos's preview local latest-committed strategy explicitly lacks a cross-region staleness/RPO bound; traditional consistency overrides and the newer strategy API must be distinguished.

</details>

<details>
<summary>Is a preview database branch a complete staging environment?</summary>

It supplies a database timeline or schema branch under a particular product's semantics. Data privacy, secrets, downstream services, schema compatibility, branch cleanup, and billing still need explicit configuration. A branch is not automatic production-data sanitization or an arbitrary data merge.

</details>

For mechanisms, read James Corbett and colleagues' [*Spanner: Google's Globally-Distributed Database* (2012)](https://research.google/pubs/spanner-googles-globally-distributed-database/) alongside the current service documentation. The paper develops TrueTime and externally consistent transactions; the current docs establish supported configurations and limits. Anurag Verbitski and colleagues' [*Amazon Aurora: Design Considerations for High Throughput Cloud-Native Relational Databases* (2017)](https://www.amazon.science/publications/amazon-aurora-design-considerations-for-high-throughput-cloud-native-relational-databases) explains the storage/compute architecture rather than serving as a present-day price or performance guarantee.

Martin Kleppmann's *Designing Data-Intensive Applications* (2017) provides a foundation for reasoning about replication, transactions, and dataflow; Alex Petrov's *Database Internals* (2019) develops storage and distributed-system mechanisms. Use them to ask sharper questions of product documentation, then reproduce the behavior that matters. Continue to [Aiml Databases Complete](aiml-databases-complete.md) for AI-specific data systems, [Databases Backup Recovery](databases-backup-recovery.md) for restoration, [Database Design Optimization](database-design-optimization.md) for schema evolution, and [Cloud Aws Core Services](../cloud/cloud-aws-core-services.md) for surrounding infrastructure. [Databases Overview](databases-overview.md) connects this route to the rest of the database curriculum.
