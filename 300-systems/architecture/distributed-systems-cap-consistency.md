---
title: "CAP, PACELC, and Consistency Models"
created: 2026-07-25
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - cap
  - consistency
  - type/concept
  - level/intermediate
related:
  - "architecture-distributed-systems.md"
  - "distributed-systems-consensus.md"
  - "distributed-systems-quorum-conflicts.md"
  - "../databases/nosql-databases-complete.md"
prerequisites:
  - "architecture-distributed-systems.md"
  - "../databases/databases-transactions-acid.md"
reading_time: 18
difficulty: 6
reviewed: 2026-10-28
lang: en
---

# CAP, PACELC, and consistency models

A customer changes a delivery address, receives confirmation, and refreshes the order page. The old address appears. There are several possible explanations: a replica has not caught up, an HTTP cache has an older response, the page read a delayed projection, or the write was never durably accepted. Calling all of these “eventual consistency” hides the question that matters: what did the service promise after it acknowledged the change?

A consistency model defines which observations an interface permits when operations overlap, messages arrive late, and data has multiple copies. It describes externally visible behavior, not whether every replica has identical bytes at every instant. Start with [Databases Transactions Acid](../databases/databases-transactions-acid.md) for atomicity and isolation, and use [Architecture Distributed Systems](architecture-distributed-systems.md) as the route through replication, agreement, and transactions across services.

This chapter moves from a concrete partition to operation histories and product decisions. The accompanying Python lab checks small, completed read/write histories. It is a model of permitted observations, not a test of any database's implementation.

## The partition that makes CAP unavoidable

Suppose two servers, East and West, initially store `address = A`. The connection between them fails, but each still serves its local customers. A customer writes `B` at East and receives success. After that response, another customer reads at West. No information about the update has crossed the broken connection.

West cannot distinguish this execution from one in which East received no write. Returning `A` can violate the promise that a completed write is visible to a later read. Returning `B` would require knowledge West does not have. Waiting for communication, redirecting to an unreachable server, or rejecting the operation gives up guaranteed completion at West. This indistinguishability is the core of the CAP argument; adding another cache does not remove it.

```mermaid
sequenceDiagram
    participant A as Customer A
    participant E as East replica
    participant W as West replica
    participant B as Customer B
    Note over E,W: Connection unavailable<br/>Both initially store A
    A->>E: Write address B
    E-->>A: Success
    B->>W: Read after the write completed
    Note over W: No message about B has arrived
    W-->>B: Return A, or wait/reject
    Note over E,W: Stale reply:<br/>lose linearizability<br/>Wait or reject:<br/>lose CAP availability
```

In Gilbert and Lynch's formulation, consistency is an atomic read/write object's **linearizability**. Availability requires every request received by a non-failing node eventually to complete according to the object's specification. An arbitrary error response does not satisfy the read/write operation. Partition tolerance allows executions in which messages between groups are lost. The theorem says these requirements cannot all hold for every permitted execution. Their [author retrospective](https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf) explains the model and how it differs from operational uses of “availability.”

This availability definition is not a 99.99% service-level objective or a 200 ms latency bound. A service can have excellent measured uptime while refusing some requests during partitions. Conversely, an algorithm's eventual-response guarantee says little about whether customers tolerate the delay. Distinguish formal liveness, observed uptime, and useful response deadlines when discussing a production system.

“Choose any two of three” is therefore a poor design method. You cannot choose to prevent every possible network failure. You can choose a failure model, limit where acknowledgements are issued, and decide which operations remain available in each failure case. During a partition a majority component may continue processing strongly consistent operations while a minority refuses them; consistency does not require the entire service to shut down. Different endpoints can also expose different contracts: a stale catalog view and a guarded stock reservation need not have the same behavior.

Without a partition, CAP does not forbid both linearizability and availability. It also does not promise that an implementation delivers either one, or that it does so quickly. Crashes, overload, disk failures, implementation defects, and client retries still need their own analysis.

## Linearizability is an ordering rule

Imagine each operation has an invocation and a response. A linearizable execution admits a single sequential ordering in which each operation takes effect somewhere within its own interval. That order must satisfy the object's sequential specification and preserve real-time precedence: if one operation finishes before another starts, the first must appear first. This is the definition developed by [Maurice Herlihy and Jeannette Wing](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf).

For a register initially holding zero, a write of one followed by a later read must return one unless another write intervenes. If the read overlaps the write, either zero or one can be legal: the read may be placed before or after the write. A write completing during a read does not automatically force that read to return the new value. “Always returns the newest value at response time” is stronger than the actual requirement and is not the definition.

Real-time precedence is a relation between observable operation intervals. It does not require every server to share an exact physical clock. Implementations can establish order with protocols; a test harness can record invocation/response events. Comparing unrelated wall-clock timestamps from unsynchronized machines is not enough to reconstruct a trustworthy history.

### Run a history rather than memorize a label

From the vault root, run the focused lab:

```sh
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_distributed_guarantees_lab.py' -v
```

For an interactive experiment, change into `300-systems/architecture/examples` and run:

```python
from distributed_guarantees_lab import Op, register_witness

history = [
    Op('writer', 'write', 0, 1, 1),
    Op('reader', 'read', 2, 3, 0),
]
assert register_witness(history) is None
assert register_witness(history, real_time=False) == (1, 0)

# A concurrent read may be placed before the write.
overlap = [
    Op('writer', 'write', 0, 4, 1),
    Op('reader', 'read', 1, 3, 0),
]
assert register_witness(overlap) == (1, 0)
```

The returned tuple is an ordering of operation indices. `None` means the bounded search found no legal ordering. In the first history, linearizability forces the completed write before the read, which makes the returned zero impossible. When real-time precedence between different clients is removed, the read can be ordered first. The second history permits that ordering even with real-time constraints because the intervals overlap.

The [checker](examples/distributed_guarantees_lab.py) searches histories of at most nine completed operations, with one outstanding operation per modeled client. It does not handle pending operations, multi-object transactions, or arbitrary data types. Real linearizability testing needs those semantics, accurate histories, and a search strategy that can handle far larger executions. These restrictions make the teaching example inspectable without disguising it as a production verifier.

## Several useful guarantees, not one universal ladder

**Sequential consistency** also requires one legal total order shared by the entire history, preserving each process's program order. It need not preserve real-time order between different processes. It does not mean different observers may invent incompatible total orders. In the first lab history, the reader can come before the writer because they are different clients; a client that writes one and then reads zero cannot use that escape.

**Causal consistency** preserves dependencies. If a user reads a question and then publishes a reply, another observer must not observe the reply without the question's causal history. Program order, reads-from relationships, and their transitive closure create these dependencies. Concurrent updates can have different observation orders, subject to the model's rules. The application must transmit dependency information across sessions or services when an interaction crosses those boundaries; causality is not inferred from the meaning of a sentence.

**Eventual consistency** concerns convergence: once updates stop and the required propagation continues, replicas eventually agree. It supplies no universal deadline. A delivery mechanism and a deterministic resolution rule are needed; “we use asynchronous replication” is not a convergence proof. A system can converge to a value that discarded a useful concurrent update. The [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) chapter separates convergence from the semantics of merging.

For the same object/history model, linearizability implies sequential consistency, which imposes stronger ordering than causal consistency. Eventual convergence is a different concern: it is not simply the last rung of an ordering ladder. For example, a system can preserve causal dependencies while indefinitely failing to deliver an unrelated update unless its progress assumptions also require delivery. Always identify both the ordering contract and the propagation assumptions.

**Serializability** concerns transactions: their effects must be equivalent to a serial execution. It need not preserve real-time ordering of non-overlapping transactions. **Strict serializability** adds that real-time constraint. Linearizable single-key operations do not automatically make a sequence of operations a transaction. Two clients can each read a balance of 100 and then write 90; every individual operation can be linearizable while one intended debit disappears. Use an atomic conditional update or a transaction that protects the whole invariant. See [Databases Transactions Acid](../databases/databases-transactions-acid.md) for isolation anomalies and [Api Rest Deep Dive](api-rest-deep-dive.md) for conditional requests.

## Session guarantees and their failure boundaries

A user often needs continuity within a session even if every other user does not immediately see the same state. **Read-your-writes** prevents a later read from omitting that session's completed writes. **Monotonic reads** prevent the session from moving backward through observed versions. **Monotonic writes** preserve its write order. **Writes-follow-reads** orders a new write after the versions on which it depends. Together these are useful ingredients of causal sessions, but the exact scope depends on the interface.

An address-edit response can return a version token. Later requests carry that token, and the service waits for a replica that has applied at least that version, routes to a suitable replica, or reports that it cannot satisfy the requirement. This is a real contract if tokens, failover, and replica progress are handled correctly. “Read from the primary for five seconds” is only a heuristic unless the system guarantees that all relevant state catches up within that period. A sticky connection also stops helping when the replica loses acknowledged state or the client reconnects elsewhere.

Session guarantees do not automatically travel through HTTP caches, search indexes, analytics stores, or event-derived read models. If a write is version 42 but a projection has applied only version 39, the projection must wait or explicitly expose its lag when the caller requires version 42. This is why [Event Driven Architecture](event-driven-architecture.md) treats projection progress as part of the API contract.

MongoDB's [causal-session documentation](https://www.mongodb.com/docs/manual/core/causal-consistency-read-write-concerns/) lists which read/write concern combinations support each guarantee. Its majority-read/majority-write combination supports the full set with durability; merely opening a session is not sufficient for every concern combination. That is more useful guidance than calling MongoDB categorically “CP.”

## PACELC asks about the ordinary request path

Daniel Abadi's PACELC formulation asks two questions: under a **P**artition, how does the system trade **A**vailability against **C**onsistency; **E**lse, how does it trade **L**atency against **C**onsistency? The [2012 article](https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf) develops the framework, following the earlier 2010 formulation. Neither CAP nor PACELC says partitions occupy a fixed percentage of a system's life.

A nearby replica can answer a stale read without contacting a distant group. A stronger read may require a leader check, a quorum exchange, a timestamp condition, or another coordination mechanism. Geography, replication topology, caching, and the exact algorithm determine the cost. Stronger guarantees do not imply a fixed latency multiplier, and not every strong read appends a new consensus-log entry.

Use PACELC to inspect request paths rather than assign permanent two-letter badges to vendors. Ask when a write is acknowledged, where reads can run, what failover preserves, and whether the chosen scope is one partition, one region, or several regions. A database's default mode may differ from a transaction mode, index interface, or optional read concern.

## Read current product guarantees at the operation level

The following examples were checked against primary documentation on October 28, 2026. They illustrate how to read contracts; they are not a feature ranking.

| Interface | Documented distinction | Consequence for design |
|---|---|---|
| DynamoDB table and local secondary index reads | Eventual reads are the default; strong reads are available. Global secondary indexes and streams do not offer that same strong-read option. | Check the actual access path, not only the table's name. |
| DynamoDB global tables | Multi-Region eventual consistency and multi-Region strong consistency are distinct modes with deployment constraints. | Do not assume all global tables use asynchronous conflict resolution. |
| etcd v3.7 KV and watches | Default KV operations have strong ordering guarantees; the optional `serializable` read mode may be stale. Watches have separate revision/ordering guarantees and are not linearizable reads. | A watch notification is not a substitute for checking current state when making a decision. |
| MongoDB causal sessions | Guarantees depend on read concern, write concern, and session propagation. | Put concern and session settings in the application's contract and tests. |

AWS states that eventual reads cost half as much as comparable strong reads in its [read-consistency documentation](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html). This is a scoped billing distinction, not evidence that latency is halved or that most applications can safely use eventual reads. Its [global-table documentation](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/V2globaltables_HowItWorks.html) describes the two replication modes. Consult [etcd's API guarantees](https://etcd.io/docs/v3.7/learning/api_guarantees/) for the KV/watch distinction; a product option named `serializable` should not be generalized into a universal definition of transaction isolation.

## Choose a business invariant before a database mode

Displaying a slightly old balance may be acceptable if the interface says it is informational. Authorizing a debit is different: the state transition must enforce the spending rule. Even a fresh read does not prevent another debit between that read and the write. Similarly, showing “one item left” does not reserve the item. The reservation operation needs atomic enforcement, expiration rules, and a response for ambiguous timeouts.

A centralized atomic reservation is one design. Another is to preallocate inventory rights to regions: East can sell only its 60 units and West only its 40, preserving a total bound of 100 without cross-region coordination on each sale. East must refuse or obtain more rights once it exhausts its allocation, even if West still has stock. Bounded-counter research makes this tradeoff precise; it does not defeat CAP by allowing unrestricted sales everywhere. Continue to [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) for the escrow example.

For feeds, causal ordering can prevent a reply from appearing before its parent, while eventual propagation determines when the reply arrives. For user profiles, session continuity may matter more than immediate visibility to strangers. For analytics, a defined freshness window and reconciliation process may be adequate. None of these choices follows from the noun “profile,” “money,” or “analytics” alone: state the decision the reader or system will make from the data.

## Check your reasoning

<details>
<summary>A read begins before a concurrent write finishes and returns the older value after that write's response. Is it necessarily non-linearizable?</summary>

No. The read can be ordered before the overlapping write. A read invoked after the write completed has a different real-time constraint. Draw invocation/response intervals before deciding.

</details>

<details>
<summary>Can a strong inventory read followed by an unconditional decrement prevent overselling?</summary>

No. Another buyer can act between the operations. Enforce the reservation and availability condition atomically, or spend exclusive preallocated rights. The read alone protects neither the invariant nor a whole transaction.

</details>

<details>
<summary>A page shows the saved version for five seconds, then reverts. Which guarantee was promised, and what must be inspected?</summary>

Inspect the session/version contract, cache behavior, replica durability, failover, and projection progress. A timed primary-read heuristic cannot establish read-your-writes indefinitely. Acknowledgement and propagation evidence distinguish an expected stale read from a defect.

</details>

<details>
<summary>Does a server returning HTTP 503 during a partition satisfy CAP availability because it responded?</summary>

No. It has not completed the requested read/write according to the object's specification. The response may still be the correct operational behavior for preserving the promised consistency.

</details>

For the next step, [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) explains how replicas exchange evidence and resolve versions. [Distributed Systems Consensus](distributed-systems-consensus.md) explains agreement and progress assumptions. [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) then asks a separate question: how to coordinate outcomes when several owners each have their own state.
