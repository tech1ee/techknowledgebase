---
title: "Choosing a Database: Workloads, Guarantees, and Operational Evidence"
created: 2025-12-22
modified: 2026-10-28
technical_review: 2026-10-28
type: comparison
status: published
confidence: high
lang: en
tags:
  - topic/databases
  - type/comparison
  - level/intermediate
related:
  - "databases-overview.md"
  - "nosql-databases-complete.md"
  - "databases-replication-sharding.md"
  - "../architecture/caching-strategies.md"
prerequisites:
  - "databases-sql-fundamentals.md"
  - "databases-fundamentals-complete.md"
reading_time: 21
difficulty: 5
---

# Choosing a Database: Workloads, Guarantees, and Operational Evidence

A product catalogue, an inventory ledger, and a search page can contain overlapping data while needing different guarantees. The catalogue may tolerate a short delay in a description update. The ledger must not reserve the same remaining unit twice. Search may need relevance ranking that neither record layout supplies efficiently. The useful selection question is how to meet each contract with an operable system, including the synchronization between representations.

“NoSQL” groups several data models and products; it does not specify isolation, durability, consistency, or deployment. A SQL engine can support JSON, replication, and distributed placement. A document store can enforce validation and transactions. Begin with [Databases Overview](databases-overview.md) and [Databases Transactions Acid](databases-transactions-acid.md) for the shared foundations, then use this chapter to compare candidates through the same workload and failure scenarios. [Nosql Databases Complete](nosql-databases-complete.md) is the separate engine/reference route, whose individual review status remains independent.

## Write the contract before scoring candidates

Describe the operations rather than only the nouns. “Store JSON for products” says little about whether updates change one aggregate, whether merchants need ad-hoc reporting, or whether stock and orders must change together. “One million users” says little about concurrent load, hot keys, item sizes, or retention. Those facts determine work more directly than a user-count architecture ladder.

For each important operation, record the keys and filters, result size and order, expected frequency, peak/concurrent demand, and the allowed response behavior. Then specify the invariant and failure boundary. Can a reservation be accepted twice after a timeout? Can a reader see an older password epoch? Can a region continue accepting writes while isolated? What data loss is acceptable after an acknowledged write, and how is restoration tested?

Separate **required guarantees**, **preferences**, and **unknowns**. A low latency score cannot compensate for a required residency or restore property that fails. An untested property is not a passing property. The [decision model](examples/database_selection_lab.py) expresses that distinction without maintaining a pretend registry of database capabilities:

```python
from database_selection_lab import Candidate, assess

candidate = Candidate("fixture deployment", {
    "reservation_atomicity": True,
    "tested_restore": None,
})
result = assess(candidate, ["reservation_atomicity", "tested_restore"])
assert not result["eligible"]
assert result["unknown"] == ["tested_restore"]
```

The facts here are caller-supplied observations about a **particular deployment and operation**. A product name is not evidence for them. Add a version, topology, configuration, test, and owner to a real assessment. A required property may legitimately eliminate every candidate until the design or evidence changes.

## Compare data models without inventing capability walls

Relational modelling is useful when shared identities, references, constraints, and varied queries matter. A document aggregate is useful when related fields are normally read or changed together and their size/lifecycle is bounded. Key/value and specialized structures suit known-key or specific ordered/set operations. Wide-column designs emphasize partition-key and clustering access. A property graph makes relationships and traversal explicit.

These are investigation directions rather than automatic winners. Embedding a growing history inside one document can create size or update contention problems. Splitting an aggregate across tables can introduce joins without being incorrect or slow. A graph traversal with a high branching factor can produce enormous work. A time-series system needs a retention and partitioning design, not merely a timestamp column.

| Candidate | Useful mechanisms to investigate | Boundary to verify |
|---|---|---|
| PostgreSQL and other relational engines | Constraints, joins, transactions, JSON/indexing options | Actual isolation, plans, replication/failover and operating model |
| MongoDB | BSON documents, aggregation, validation, replication/sharding, transactions | Aggregate boundaries, concerns, deployment restrictions and cross-document costs |
| Redis | Specialized structures, atomic commands/scripts, expiry, persistence, replication | Memory/eviction, acknowledged durability, failover loss and command-error behavior |
| DynamoDB | Managed item/key access, secondary indexes, conditional operations, transactions | Consistency per operation/index/region mode, partitions, capacity and feature limits |
| Cassandra | Partition/clustering access, distributed replication, tunable consistency, indexing options | Partition skew/size, query legality and cost, repair/deletion and conditional-update semantics |
| Search, graph, analytical engines | Relevance, traversal, scan/aggregation-oriented layouts | Freshness, transaction scope, amplification, recovery and source-of-truth policy |

The table intentionally omits universal millisecond rankings. Compare end-to-end tail latency under the same result sizes, network placement, concurrency, durability, and failure assumptions. An in-process lookup, a network cache request, and a remote quorum write do different work even when their output contains the same string.

## MongoDB: choose document boundaries, then verify transaction and read rules

A product with category-specific attributes can fit a document model, but it can also fit relational columns plus JSON. MongoDB's [schema validation](https://www.mongodb.com/docs/manual/core/schema-validation/) can enforce selected document rules; “schemaless” does not mean compatibility and validation disappear. PostgreSQL's [JSON types and indexing](https://www.postgresql.org/docs/current/datatype-json.html) provide another set of tradeoffs, rather than proof that either product covers an invented percentage of all applications.

MongoDB supports [multi-document transactions](https://www.mongodb.com/docs/manual/core/transactions/) on supported replica-set and sharded deployments. The former statement that it has no real transactions was false. The useful questions are the intended transaction scope, read/write concerns, retry/commit ambiguity, limits, and measured contention. Transactions are not a substitute for choosing reasonable aggregate boundaries, and the database transaction still cannot roll back an external payment provider.

A read's behavior depends on read preference, read concern, write concern, sessions, and the actual topology. A majority write alone is not a complete proof of the reader's freshness, causal behavior, or linearizability. MongoDB's [read isolation, consistency, and recency guidance](https://www.mongodb.com/docs/manual/core/read-isolation-consistency-recency/) explains those distinctions. Preserve them in the assessment instead of calling the entire deployment simply “CP.”

For a catalogue, test the real update/read journey, document growth, needed filters and indexes, and how a newly introduced field interacts with old clients. For inventory, additionally test the conditional/transactional invariant and ambiguous retry. The choice can differ even within one application because the operations differ.

## Redis: specify persistence and authority, not just speed

Redis is a database with [persistence options](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/), not officially “only a cache.” Whether a deployment should hold authoritative state depends on its acknowledged-write, persistence, replication, failover, eviction, recovery, and operational contracts. RDB snapshots and AOF policies have different loss and recovery tradeoffs. Persistence does not automatically make every acknowledged change survive every failover, and a replica is not a historical backup.

This distinction matters for sessions and quotas as well as business records. Losing a cache entry can be harmless when it is recomputable. Losing a session store may sign people out. Losing consumed quota or idempotency state may admit work twice. Decide which effect is acceptable rather than declaring all key/value data disposable. [Auth Sessions Jwt Tokens](../security/auth-sessions-jwt-tokens.md) and [Architecture Rate Limiting](../architecture/architecture-rate-limiting.md) show how these state roles differ.

Redis [MULTI/EXEC transactions](https://redis.io/docs/latest/develop/using-commands/transactions/) execute their queued commands with defined isolation from other clients, but do not supply SQL-style rollback of earlier successful commands after every execution-time error. Scripts also need validation before mutations where partial effects matter. The existing rate-admission exercise demonstrates that boundary against a real Redis server. “Atomic” must name the specific guarantee rather than imply arbitrary compensation.

Likewise, Pub/Sub, a list used as a queue, and a stream with consumer handling have different delivery contracts. They are not interchangeable because they all move messages. Current Redis [Search and Query](https://redis.io/docs/latest/develop/ai/search-and-query/) capabilities also invalidate the blanket claim that Redis can never index/query fields. Check the installed distribution, version, data type, and configuration rather than assuming either every feature exists or none can exist.

A memory budget must include object/index overhead, fragmentation, replicas, persistence/rewrite headroom, and operating margin, not merely payload bytes. The old universal RAM-versus-SSD price ratio was unsupported. Calculate a dated deployment scenario; verify what happens when memory pressure triggers eviction, refusal, or process failure under the chosen policy.

## DynamoDB: evaluate the key access path and the consistency mode

A DynamoDB table's partition/sort keys and secondary indexes shape the operations it can serve efficiently. A `Query` uses a partition-key value and supported sort-key conditions; secondary indexes supply additional access paths. A `Scan` and PartiQL syntax do not remove the underlying work. The presence of a query language is not a guarantee of cheap arbitrary joins or filters.

A [filter expression](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.FilterExpression.html) is evaluated after the Query reads its candidates. The documented one-megabyte page limit applies before filtering, and filtering does not reduce the read capacity already consumed for those items. Design pagination around the actual continuation state; an empty returned page need not prove there are no more matching items. A query returning ten records can therefore have read far more than ten records.

DynamoDB's [read-consistency documentation](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html) distinguishes eventually and strongly consistent reads. Table and local-secondary-index reads support both choices; global-secondary-index and stream reads are eventually consistent. Do not infer that a strong base-table read makes an independently updated index equally fresh.

[Global tables](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/V2globaltables_HowItWorks.html) now distinguish multi-Region eventual consistency (MREC) from multi-Region strong consistency (MRSC). Their topology, region availability, and feature restrictions differ. The old permanent “DynamoDB is AP/eventual” label omitted an important current capability. Conversely, an MRSC label does not imply every transaction, TTL, or index feature has the same behavior as an MREC deployment. Validate the exact supported combination against the provider's current documentation.

DynamoDB also supports [transactional APIs](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html) with documented scope and limits. Conditional writes are useful for item-level invariants. Neither mechanism should be replaced by a client-side read/check/write race, and neither is an implicit atomic transaction across arbitrary external systems.

[TTL deletion](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html) is asynchronous: expired items can remain pending deletion. An authorization rule that says “this token expires at time T” must enforce the timestamp at use, rather than wait for a background cleanup. The same principle applies to many retention/expiry systems, but the cleanup behavior is product-specific.

Before selecting DynamoDB, test the required accesses under hot-key skew, item sizes, pagination/filtering, capacity limits, and failure/retry behavior. Include indexes, transactional work, replication, backups, exports, and transfers in cost. Server-managed infrastructure changes who operates the service; it does not make latency, capacity, or invoices independent of the workload.

## Cassandra: bound partitions and test supported query paths

Cassandra's [data-modelling guidance](https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/intro.html) starts from access patterns. The partition key selects placement; clustering columns determine the organization within that partition. A common time-series design uses a device plus time bucket as a partition key and a timestamp/event identifier for ordering. The bucket limits how much one partition can accumulate, but a hot device can still concentrate load.

An example access contract is “fetch one device's events for these bounded daily buckets.” A request for all devices above a value threshold is a different query and may need another representation or supported index. It is incorrect to claim Cassandra cannot filter any non-key field: [Storage-Attached Indexing](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/indexing/sai/sai-overview.html) supplies additional indexed access. It is equally incorrect to assume arbitrary queries will execute efficiently just because filtering is syntactically possible.

Normal writes, logged batches, conditional/lightweight transactions, and selected consistency levels have distinct semantics; the [CQL data-manipulation reference](https://cassandra.apache.org/doc/latest/cassandra/developing/cql/dml.html) specifies their atomicity and isolation boundaries. Do not describe Cassandra as simply having “no transactions,” or assume `QUORUM` turns every operation into a fully serializable transaction. [Distributed Systems Quorum Conflicts](../architecture/distributed-systems-quorum-conflicts.md) develops the relevant counterexamples and repair/deletion assumptions. Capacity expansion also involves data placement, streaming, repair, and workload skew; adding a node is not a universal promise of linear throughput.

For a candidate test, specify partition sizes, update/delete patterns, consistency requirements, failed-node behavior, and repair obligations. Denormalizing one fact into multiple query tables introduces a synchronization problem; it does not erase relationships or their correctness requirements. A design with heavy updates can be suitable, but its amplification and maintenance costs must be measured rather than prohibited by a categorical rule.

## Graph, search, and analytical stores solve different query problems

A graph database represents nodes and relationships directly; Neo4j's [modelling guide](https://neo4j.com/docs/getting-started/data-modeling/) is a useful starting point. Ask which traversals, path lengths, predicates, and authorization checks matter. “Relationships are more important than data” is not a technical criterion: relational data also contains relationships, and a large unbounded graph expansion can still be expensive.

Search engines organize data for retrieval, ranking, and aggregation. Elasticsearch's [near-real-time search explanation](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) distinguishes indexing from search visibility. A write acknowledged by the source database and a result visible in the search index are separate milestones. Analytical columnar layouts likewise favor some scans/aggregations while imposing their own ingestion, update, and freshness contracts.

Time-series workloads need retention, downsampling, late-arrival, cardinality, and deduplication decisions. An event timestamp alone does not select Cassandra, a time-series product, or a relational extension. Vector search needs embedding/version/filter/retrieval-quality decisions in addition to index performance; follow [Vector Databases Guide](../../400-ai-ml/02-core-skills/vector-databases-guide.md) for that route. Evaluate the complete query and lifecycle rather than adding a new product for each field type.

## Polyglot persistence adds a data contract between stores

Multiple stores can be valuable when a measured query or operating requirement justifies the additional representation. They also introduce synchronization, schema evolution, authorization, backup/restore, reconciliation, and ownership responsibilities. A team-size limit such as “no more than three databases” is no more universal than saying all large systems require four.

```mermaid
flowchart LR
    C[Validate command and tenant] --> A[Authoritative transaction]
    A --> O[Durable publication obligation]
    O --> P[Versioned projection worker]
    P --> S[Search or catalogue view]
    P --> K[Cache representation]
    S --> R[Freshness-aware read path]
    K --> R
    R --> F[Authoritative fallback when required]
```

Assign authority per fact. An order can snapshot a product description and price at purchase time intentionally, while the current catalogue later changes. That is different from accidentally treating two unsynchronized prices as equally authoritative. For a search result, validate current resource authorization where required; a stale indexed permission must not become a new source of access rights.

Avoid an unsafe dual write that commits the source database and then independently updates search with no durable recovery obligation. A transactional outbox or equivalent supported change-data-capture design can preserve the obligation, but downstream delivery can still be delayed, duplicated, or reordered. [Event Driven Architecture](../architecture/event-driven-architecture.md) explains durable handoff and consumer receipts. Each consumer still needs a contract for applying events.

The [projection model](examples/database_selection_lab.py) uses one ordered source version per tenant/entity. It ignores older updates, accepts an exact duplicate, rejects conflicting content under the same version, and retains deletion tombstones. Its **22 tests** include all six delivery orders of a three-version history, duplicate delivery, explicit recreation, tenant isolation, a minimum-version read requirement, and the counterexample where dropping a tombstone lets an older event resurrect a deleted record.

```python
from database_selection_lab import Change, Projection

view = Projection()
view.apply(Change("shop", "product-7", 2, None))  # Versioned deletion.
assert view.apply(Change("shop", "product-7", 1, "old title")) == "stale"
assert view.read("shop", "product-7", minimum_version=2) is None
```

These are application-side rules in memory, not a complete broker or projection service. Versions must come from one ordering authority per entity; arbitrary client timestamps or unrelated writers cannot manufacture that order. Minimum-version checks only establish that this view reached a known version, not that no later source update exists. Tombstone cleanup needs a replay/retention horizon, and rebuilding needs a consistent source snapshot plus a catch-up plan.

## Compare cost with units and validate the decision

A defensible cost estimate states quantities, units, prices, date, region, and omitted terms. Include writes and reads, evaluated rather than only returned data where relevant, secondary indexes, replication, retention, backups, transfers, monitoring, and operating effort. Fixed instance cost and request-priced capacity are different shapes; neither is inherently cheaper without a workload.

The model's decimal helper performs only a dimensional scenario sum. The following numbers are deliberately invented exercise inputs, not current provider prices:

```python
from decimal import Decimal
from database_selection_lab import scenario_cost

cost = scenario_cost(
    {"request_millions": "1.5", "operator_hours": 2},
    {"request_millions": "0.1", "operator_hours": "30.25"},
)
assert cost == Decimal("60.65")
```

The helper refuses mismatched unit keys, negative quantities/prices, and nonfinite values. It does not model billing tiers, burst credits, rounding, discounts, or capacity reservations. Add those deliberately from an actual current quotation. A precise decimal result is still only as valid as its assumptions.

For finalists, run the same correctness and workload cases: hot versus ordinary keys, expected and oversized payloads, retry after uncertain acknowledgement, concurrent mutation, replica/index lag, node/network failure, backup restore, and denied cross-tenant access. Record what actually ran, which configuration it covered, and the acceptance threshold. A local SQLite reservation experiment establishes its local atomicity boundary; it cannot certify a managed DynamoDB deployment or a Cassandra cluster.

A useful decision record names the selected contract, rejected alternatives and reasons, remaining unknowns, ownership, costs, and conditions that would trigger reconsideration. The system can evolve after measured requirements change. [Databases Replication Sharding](databases-replication-sharding.md), [Databases Backup Recovery](databases-backup-recovery.md), [Databases Monitoring Security](databases-monitoring-security.md), and [Caching Strategies](../architecture/caching-strategies.md) provide the connected operational route.

1. A document database supports transactions. Which additional facts are needed before approving it for an inventory invariant and an external payment workflow?
2. A DynamoDB filter returns no records but includes a continuation key. Explain why neither “no more matches” nor “zero read cost” follows.
3. A Redis write was acknowledged. List the configuration and failure facts needed to state its durability, rather than answering from the product name.
4. A deleted product returns after a consumer rebuild. Explain how replay ordering, tombstone retention, and snapshot/catch-up boundaries can cause the problem.
5. A weighted score ranks one candidate first, but its required restore test is unknown. Explain why the assessment must not treat the score as a passing guarantee.

For the roots, DeCandia and colleagues' Dynamo paper explains a particular highly available key/value design; it is not a current specification of every DynamoDB mode. Chang and colleagues' Bigtable paper describes a particular distributed structured-data system; it does not make Cassandra and Bigtable interchangeable. The reviewed distributed-systems chapters connect those papers to their original claims. Pair architectural reading such as [Designing Data-Intensive Applications](https://dataintensive.net/) with the primary product documentation and dated experiments above, and keep historical design influence separate from current implementation capabilities.
