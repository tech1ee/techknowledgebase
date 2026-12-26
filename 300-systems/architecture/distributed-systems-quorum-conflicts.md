---
title: "Quorums, Concurrent Versions, and Convergent Data"
created: 2026-07-25
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - quorum
  - crdt
  - replication
  - type/concept
  - level/advanced
related:
  - "architecture-distributed-systems.md"
  - "distributed-systems-cap-consistency.md"
  - "../databases/databases-replication-sharding.md"
  - "../databases/nosql-databases-complete.md"
prerequisites:
  - "architecture-distributed-systems.md"
  - "distributed-systems-cap-consistency.md"
reading_time: 20
difficulty: 7
reviewed: 2026-10-28
lang: en
---

# Quorums, concurrent versions, and convergent data

Three replicas are useful only if the system has rules for what they acknowledge, which replies a reader trusts, and how they recover after disagreement. “Two out of three” describes a set size. It does not say whether a write is durable, whether a newer version supersedes an older one, or whether a concurrent purchase may spend the same unit twice.

This chapter follows those missing rules. Read [Distributed Systems Cap Consistency](distributed-systems-cap-consistency.md) for the observable contracts, then use [Distributed Systems Consensus](distributed-systems-consensus.md) to compare register replication with agreement on a command log. The examples share a [small Python model library](examples/distributed_guarantees_lab.py) and [23 executable tests](examples/test_distributed_guarantees_lab.py). They use no external service and do not claim to reproduce Cassandra, Dynamo, or a complete CRDT framework.

## Start with the set-intersection proof

Let a key have a fixed set of `N` eligible replicas. A completed write has acknowledgements from a set of size `W`, and a read obtains responses from a set of size `R`, both drawn from that same set. If `W + R > N`, those two sets must intersect: otherwise their union would contain more than `N` distinct members. For any particular pair, the overlap is at least `W + R - N`.

That is a deterministic fact about sets, not a probability estimate. Turning it into a storage guarantee requires more assumptions: acknowledgements must mean the relevant version was retained; later replica state must preserve the information needed to compare versions; and the read protocol must resolve replies correctly. A read that returns the first response while silently ignoring the other `R - 1` is not using their intersection evidence.

For `N = 5`, write set `{A, B, C}` and read set `{C, D, E}` overlap at `C`. If the write completed and nothing subsequently overwrote or discarded it, `C` can supply its version. That observation does not define the order of concurrent writes or tell the reader what to do with a partially completed write.

From `300-systems/architecture/examples`, enumerate the possibilities:

```python
from distributed_guarantees_lab import quorum_pairs

assert all(write & read for write, read in quorum_pairs(5, 3, 3))
assert any(not (write & read) for write, read in quorum_pairs(5, 2, 3))
```

The test suite exhaustively checks the equivalence between universal intersection and `W + R > N` for every valid size up to six replicas. It verifies the arithmetic independently of any database implementation.

## Why overlapping quorums are not the whole protocol

Consider replicas `A`, `B`, and `C`, all holding zero. A writer begins writing one but reaches only `A` before pausing. A reader contacts `{A, B}`, takes the highest version, returns one, and does no repair. A later reader contacts `{B, C}` and returns zero. Both reads used `R = 2`; the write was intended to use `W = 2` but has not completed.

```mermaid
sequenceDiagram
    participant W as Writer
    participant A as Replica A
    participant B as Replica B
    participant C as Replica C
    participant R as Readers
    W->>A: Store version 1
    Note over W,C: Writer pauses before reaching a write quorum
    R->>A: First read
    R->>B: First read
    A-->>R: Version 1
    B-->>R: Version 0
    Note over R: First read returns 1 without write-back
    R->>B: Later read
    R->>C: Later read
    B-->>R: Version 0
    C-->>R: Version 0
    Note over R: Later read returns 0: no linearizable ordering
```

No legal linearization can explain a read of one followed by a later read of zero when no other write exists. Returning one placed the overlapping write before the first read; real-time order then places the second read after it. The writer's missing success response does not make the observed one disappear from the history. An ambiguous write can affect storage even though the client saw a timeout.

A read protocol can propagate the selected version to a quorum before returning, preventing this particular new-then-old inversion. Atomic-register algorithms such as **ABD**, from Attiya, Bar-Noy, and Dolev's [*Sharing Memory Robustly in Message-Passing Systems*](https://doi.org/10.1145/200836.200869), combine intersecting quorums with version and read-back rules. Their result includes a wait-free atomic single-writer/multi-reader register under appropriate connected-majority and crash assumptions. A single writer can generate increasing version numbers; multi-writer variants need additional rules to obtain an ordered version before writing.

This is an important counterexample to “only consensus can provide linearizability.” Linearizable plain read/write registers are possible without solving general consensus. A register does not by itself provide a conditional winner, compare-and-swap, or an arbitrary replicated state machine. The original paper's result and failure assumptions were checked through its publisher-deposited abstract; the tiny local example illustrates the missing propagation step and is not an implementation or proof of ABD.

Other pitfalls have different causes. **Sloppy quorum** permits temporary substitute nodes outside a key's normal replica set. The write set `{A, spare}` and read set `{B, C}` are disjoint even though `2 + 2 > 3`; the claimed universe of three was wrong. **Hinted handoff** remembers where a temporary copy should eventually go, but does not make that delivery already complete. The [Dynamo paper](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf) describes these mechanisms as explicit availability choices.

Concurrent writes need a resolution rule; quorum intersection alone does not choose one. An incomplete write can leave partial state and cannot generally be treated as rolled back. Reconfiguration can invalidate an intersection proof if the old and new replica sets are not bridged safely. A permanently lost acknowledged version changes the durability assumptions. These cases should be analyzed separately instead of grouped under “quorums sometimes fail.”

## Choose read and write requirements with the failure budget

The following table describes response thresholds over one fixed replica set. It does not assign a consistency model independently of the rest of the protocol.

| Thresholds | What the intersection rule permits | What becomes unavailable when a replica cannot respond |
|---|---|---|
| `W = N`, `R = 1` | Every read set intersects a completed write set. | Any write needing all replicas. |
| `W = 1`, `R = N` | Every complete read set intersects the write acknowledgement. | Any read needing all replicas. |
| `W = R = floor(N/2) + 1` | Read/write sets intersect; majority write sets also intersect. | Operations when too few eligible replicas can communicate. |
| `W = R = 1`, `N > 1` | No universal overlap. | Fewer immediate dependencies, but freshness and recovery remain separate questions. |

A write-heavy workload does not automatically justify `W = 1, R = N`. It trades away read availability and may weaken durability if acknowledgement means only one copy. A read-heavy workload may dislike waiting for every replica on a write because one slow disk becomes part of the response path. Measure actual latency distributions, not a table's “fast/medium/slow” labels.

In multiple data centers, identify the replica universe for each operation. Two local quorums in different regions can be disjoint globally. Cassandra's [replication documentation](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html) distinguishes `QUORUM`, `LOCAL_QUORUM`, and `EACH_QUORUM`; use the replication strategy and read/write consistency levels together. A familiar majority formula over the wrong set proves nothing about a remote read.

Read repair and background anti-entropy also have different roles. Read repair discovers divergence in data being read; background comparison can find divergence in cold data. Hinted handoff helps with temporary unavailability. None can deliver through a partition that never heals. Tombstone retention and node rejoining procedures must account for what these recovery paths actually guarantee.

## Last-write-wins chooses a winner, not a history

A last-write-wins register chooses the value with the greatest ordering tag. If that tag is a wall-clock timestamp, “last” means greatest timestamp, not necessarily the latest real-world action. An early writer with a clock far ahead can defeat a later writer whose clock is behind. Clock synchronization reduces some error; it does not turn arbitrary timestamps into proof of causal or real-time order.

A deterministic tie-breaker is necessary. The old example replaced a value only when a timestamp was strictly greater, so two replicas with equal timestamps and different values could each retain their own value indefinitely. The corrected model orders by `(timestamp, writer ID)` and requires that one update identifier name only one value:

```python
from distributed_guarantees_lab import LWW, merge_lww

red = LWW(100, 'a', 'red')
blue = LWW(100, 'b', 'blue')
assert merge_lww(red, blue) == merge_lww(blue, red) == blue

old = LWW(500, 'fast-clock', 'old address')
new = LWW(400, 'slow-clock', 'new address')
assert merge_lww(old, new).value == 'old address'
```

The first assertion establishes deterministic resolution for the tie; it does not establish that blue was the user's preferred edit. The second shows convergence with an undesirable business outcome. A real writer must make update identifiers unique even when multiple edits occur within one clock tick. Cassandra has its own cell/timestamp/tombstone resolution rules; this small register is not a replica of those rules.

LWW can be appropriate for replaceable observations when discarding a competing observation is acceptable. A profile field can still deserve conflict detection when concurrent edits are significant. A shopping cart represented as one LWW JSON object can lose an independent addition; an increment represented as “read total, add one, write total” can lose concurrent increments. Choose semantics by operation, not merely by data shape.

## Vector clocks distinguish causality from concurrency

A vector associates a counter with each tracked actor. A local event advances that actor's component. Receiving an event merges component-wise maxima and then advances the receiving actor's local event counter. If vector `a` is no greater than `b` in every component and strictly smaller in at least one, `a` causally precedes `b`. If neither precedes the other and they are not equal, they are concurrent.

Comparison must use the union of component keys, treating a missing component as zero. Equal vectors are equal, not concurrent. The old code missed both subtleties: it iterated only one dictionary and classified “neither before” as concurrency without excluding equality. The corrected helper makes all four outcomes explicit:

```python
from distributed_guarantees_lab import vector_relation

assert vector_relation({'a': 1}, {'a': 1, 'b': 0}) == 'equal'
assert vector_relation({'a': 1}, {'a': 1, 'b': 1}) == 'before'
assert vector_relation({'a': 2}, {'b': 1}) == 'concurrent'
```

The last case has evidence of two independent histories. The vector does not decide which edit to keep. A store can retain siblings for application resolution, merge according to domain rules, or apply a winner policy while acknowledging the information it discards. Lamport's [1978 paper on event ordering](https://lamport.azurewebsites.net/pubs/time-clocks.pdf) supplies the happens-before foundation; a single Lamport scalar clock alone does not detect concurrency because a smaller scalar does not prove causal precedence.

Version vectors use similar component comparisons to summarize versions in replicated storage. Actor identity, restart behavior, and metadata pruning affect their meaning. Dropping old components without a justified protocol can erase evidence of causality; “vectors grow, so trim them” is not a safe generic recipe. Dotted versions and causal-context schemes address more specific storage requirements, but their correctness also depends on how update identities are generated and retained.

## CRDTs make a particular merge semantics converge

A conflict-free replicated data type defines operations and replication rules that make replicas agree once they have incorporated the same updates. That does not mean the user's intentions can never conflict. An add-wins set and a remove-wins set deliberately choose different outcomes for concurrent add/remove operations; both can be convergent designs.

For a **state-based** CRDT, the usual construction orders states in a join semilattice. Local updates move upward in that order, and merge computes the least upper bound. Merge is associative, commutative, and idempotent, so grouping, order, and duplicate delivery of states do not change the joined result. Those algebraic laws are not sufficient alone: updates must respect the state order, and communication must eventually propagate the necessary information.

For an **operation-based** CRDT, replicas send operations rather than entire states. The operation algebra and delivery requirements differ; many designs need causal delivery and duplicate control. Replaying `increment(1)` twice is not made idempotent simply by calling the counter a CRDT. Preguiça, Baquero, and Shapiro's [CRDT overview](https://arxiv.org/abs/1805.06358) explains this distinction and the required dissemination assumptions.

### A grow-only counter stores contributions separately

Each replica owns one nonnegative component. Increment changes only that component; merge takes component-wise maxima; the visible total is the sum. Keeping contributions separate prevents concurrent increments from overwriting each other:

```python
from distributed_guarantees_lab import GCounter

east, west = GCounter('east'), GCounter('west')
east.increment(5)
west.increment(3)
east.merge(west)
east.merge(west)  # Duplicate state delivery changes nothing.
west.merge(east)
assert east.value == west.value == 8
```

This requires exactly one serialized writer per component identity, with state retained appropriately across crashes. If two independent writers both use ID `east`, increment from zero to one, and merge by maximum, the result is one rather than two. The test suite includes that counterexample. Reusing an identity after losing its counter can similarly suppress new work. The model rejects negative and non-integer increments; otherwise the monotonic-state argument would already be broken.

The tests enumerate 729 triples of small two-component states to check associativity, commutativity, and idempotence of the join. That finite check catches implementation mistakes and supports the examples. The mathematical argument for all states is component-wise `max`, not the fact that a finite test suite happened to pass.

| Data type | Replicated meaning | Design boundary |
|---|---|---|
| G-counter | Sum of grow-only per-actor contributions | No decrement; stable unique actor ownership. |
| PN-counter | Difference of two grow-only totals | Convergence alone does not enforce a nonnegative result. |
| G-set | Union of added elements | No removal. |
| Two-phase set | Added elements minus permanently removed elements | An element cannot be re-added under the same identity. |
| Observed-remove set | Remove the addition tags observed by that removal | Concurrent unseen additions may survive; metadata and identity matter. |
| LWW register | Value with the maximal total-order tag | Converges by discarding competing values. |
| Replicated sequences and documents | Defined insertion/deletion semantics over identified elements | Application invariants, undo, access control, and metadata remain separate work. |

Yjs and Automerge are examples of collaborative-data libraries, not names for one universal sequence algorithm. Selecting a library requires examining its actual document model, persistence, synchronization, and security integration. A claim that a particular commercial editor uses CRDTs needs its own evidence; similarity of interface is insufficient.

## Convergence does not automatically preserve an invariant

Start with a balance of 150. Two isolated replicas each check that spending 100 is affordable, then each subtracts 100. A convergent PN-counter can accurately combine those decrements into a balance of −50. The merge succeeded; the spending rule failed. This is why arbitrary local validation of a global invariant is unsafe.

It does not follow that CRDTs can never preserve numeric bounds. **Escrow** allocates exclusive rights in advance. With 100 units, allocate 60 to East and 40 to West. Each owner may spend only its own remaining rights. The sum of permitted spending cannot exceed 100 if local spending is serialized and the rights are not duplicated.

```python
from distributed_guarantees_lab import FixedEscrow

stock = FixedEscrow({'east': 60, 'west': 40})
assert stock.spend('east', 60)
assert not stock.spend('east', 1)
assert sum(stock.allocations.values()) - sum(stock.used.values()) == 40
assert stock.spend('west', 40)
```

East rejects a sale while 40 units remain elsewhere. That is the price of this allocation under isolation. Rights transfers, durable ownership, retries, and recovery require additional rules; the fixed-allocation model implements none of those. It demonstrates the invariant argument without claiming to be a complete bounded-counter CRDT.

Balegas and colleagues' [*Extending Eventually Consistent Cloud Databases for Enforcing Numeric Invariants*](https://arxiv.org/abs/1503.09052) develops bounded counters using escrow ideas. Local operations can proceed when rights suffice; acquiring additional rights introduces communication and availability constraints. The correct conclusion is that some invariants can be preserved by restricting which local operations are legal. Unrestricted spending from every replica remains a different problem. Multi-account transfers, accounting obligations, and arbitrary cross-object predicates need separate designs; a bounded counter is not an entire payments system.

## Deletion is information that must survive recovery

If one replica physically removes an item while another remains offline with its old copy, later union can restore the item. A **tombstone** records the deletion so that merge can distinguish “never seen” from “known deleted.” Observed-remove designs may track removed addition identities or causal context; the exact representation varies.

Garbage-collecting that metadata requires evidence that an old state cannot reintroduce the deleted value, or a recovery protocol that prevents stale replicas from rejoining unchecked. A generic rule to retain tombstones “longer than average replication lag” is inadequate because outages and abandoned replicas can last much longer than the normal lag distribution.

Cassandra's [tombstone documentation](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html) explains `gc_grace_seconds`, compaction eligibility, and resurrection when a disconnected node outlives the repair/grace assumptions. The grace interval is not a command to delete every tombstone at an exact time, nor proof that all replicas have received it. Coordinate repair schedules, node replacement, and purge settings. Rebuilding a stale replica may be safer than letting it reintroduce state after the retention boundary.

## Work through the failure cases

<details>
<summary>With `N = 3`, `W = 2`, and `R = 2`, is every read linearizable?</summary>

The sets intersect if both come from the same replica universe, but that is only one premise. Inspect version ordering, incomplete writes, read-back behavior, durability, and membership. The new-then-old trace above violates linearizability without violating the set arithmetic.

</details>

<details>
<summary>Two values have equal timestamps. Can “keep my current value” be a valid LWW merge rule?</summary>

Not if different replicas keep different values indefinitely. A deterministic total order needs a tie-breaker and unique update identity. That fixes convergence, not the business meaning of which value should win.

</details>

<details>
<summary>Does vector-clock concurrency mean two operations happened at the same physical time?</summary>

No. It means neither causal history includes the other under the tracking protocol. Operations hours apart can be concurrent if no dependency was communicated.

</details>

<details>
<summary>Why can an escrow design preserve stock while a PN-counter with local checks cannot?</summary>

Escrow partitions permission to spend, so local decisions consume disjoint rights. A local check against the same replicated global balance lets different replicas spend the same capacity. The escrow owner may have to reject or wait when its allocation is exhausted.

</details>

The next practical step is [Databases Replication Sharding](../databases/databases-replication-sharding.md): map these guarantees onto placement, failover, repair, and query routing. Use [Event Driven Architecture](event-driven-architecture.md) to connect them to event identities and projection progress, and [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) when the invariant spans several independently committing owners. The substantive technical and example review for this chapter is dated October 28, 2026.
