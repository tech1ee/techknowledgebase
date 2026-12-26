---
title: "Distributed Systems: A Learning Route"
created: 2025-12-22
modified: 2026-10-28
type: moc
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - cap
  - consistency
  - saga
  - type/moc
  - level/intermediate
related:
  - "architecture-overview.md"
  - "architecture-resilience-patterns.md"
  - "../databases/databases-transactions-acid.md"
prerequisites:
  - "microservices-vs-monolith.md"
  - "api-design.md"
reading_time: 9
difficulty: 6
reviewed: 2026-10-28
lang: en
---

# Distributed systems: a learning route

A service becomes distributed when its correctness depends on work performed across independently failing components. The components may be in one building or several regions. A request can reach a server whose reply never reaches the caller; a replica can be alive but disconnected; a worker can resume after another worker has taken over its job. These possibilities are the starting point for the subject, not exceptional details added after the architecture is finished.

Follow one running problem through this route: an online shop must reserve stock, accept payment, and notify a customer. The catalog may tolerate an older description. The stock reservation must enforce an availability rule. The payment request may succeed despite a timeout. The notification can be delayed, but its obligation must not be lost. Each step needs a different contract, so choosing one global label such as “strong consistency” cannot finish the design.

Start with [Api Design](api-design.md) for operation contracts and [Databases Transactions Acid](../databases/databases-transactions-acid.md) for atomic state changes. [Microservices Vs Monolith](microservices-vs-monolith.md) provides the service-boundary context; distributing a workflow is not itself evidence that the boundaries are useful. This map was substantively reviewed on October 28, 2026. All four chapters in this route now have substantive English reviews, with executable examples and explicit verification boundaries.

## Learn the guarantees before choosing the mechanisms

| Stage | Chapter | What you should be able to explain afterward |
|---|---|---|
| Observable behavior | [Distributed Systems Cap Consistency](distributed-systems-cap-consistency.md) | Which histories a model permits; what a partition changes; why fresh reads do not make a transaction atomic. |
| Replication and versions | [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) | What intersecting sets prove, how concurrent versions are merged, and why convergence differs from an invariant. |
| Agreement and authority | [Distributed Systems Consensus](distributed-systems-consensus.md) | Why progress needs assumptions, how Raft preserves committed history, and where an old lock holder must be rejected. |
| Outcomes across owners | [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) | How atomic commitment differs from a workflow of local commits and compensations. |

Read the first chapter before the next two. Replication and consensus share quorum intersection, but study different objects and surrounding rules. Then use the transactions chapter to reason about a business operation whose effects span owners. If you arrived to solve a checkout problem, first write the stock/payment invariants and ambiguous-timeout behavior; that will make the transaction options easier to evaluate.

The mathematical prerequisites are modest: sets, ordering, and the distinction between “for every execution” and “for the examples tested.” The advanced work is making assumptions explicit. Be able to say whether a claim requires durable votes, a fixed membership set, eventually delivered messages, a single writer per component, or enforceable rights at the final resource.

## Keep these distinctions separate

**Consistency** is a contract about allowed observations, not the claim that every replica is identical at every moment. **Linearizability** makes each operation appear to take effect within its invocation/response interval and preserves real-time precedence. **Serializability** orders transactions; **strict serializability** also preserves their real-time order. A read and a later write can each be linearizable while their combination still loses a concurrent update.

**Consensus** decides one permitted value per instance under a fault model. A replicated log uses a sequence of decisions. **Quorum intersection** supplies shared evidence between operations, but the version, voting, and persistence rules determine what that evidence means. Majority is a common quorum construction, not the definition of every quorum. Atomic read/write registers can be built with quorum protocols without solving general consensus.

**Convergence** means replicas agree after incorporating the relevant updates under the delivery assumptions. It does not imply that no useful edit was discarded or that a balance stayed nonnegative. **Invariant preservation** concerns what states are legal. Some invariants need coordinated decisions; others can be protected by restricting independent operations, such as spending disjoint preallocated inventory rights.

**Atomic commitment** asks whether several participants commit or abort one transaction together. Two-phase commit addresses this decision but can leave prepared participants waiting for a recoverable decision. It does not supply all isolation properties by itself. A **saga** instead makes local commits and uses business actions to recover from failure. Compensation is not a time machine: a shipment already delivered cannot be undone by rolling back a database row, and compensation itself can fail or require human resolution.

## Diagnose a symptom through its contract

| Symptom | First investigation | Useful connection |
|---|---|---|
| A saved edit disappears on refresh | Compare acknowledgement, cache, session token, replica progress, and failover behavior. | [Distributed Systems Cap Consistency](distributed-systems-cap-consistency.md) and [Api Rest Deep Dive](api-rest-deep-dive.md) |
| Two workers both believe they own a job | Separate election/lease state from enforcement at the resource receiving writes. | [Distributed Systems Consensus](distributed-systems-consensus.md) and [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md) |
| A concurrent cart addition is lost | Inspect the data type and merge rule; whole-object LWW can discard independent edits. | [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) |
| A deleted record returns after repair | Check deletion metadata, outage duration, repair coverage, and rejoining procedures. | [Databases Replication Sharding](../databases/databases-replication-sharding.md) |
| A payment timeout creates a second charge on retry | Determine whether the first effect occurred and whether the operation identity is durable. | [Api Modern Patterns](api-modern-patterns.md) and [Event Driven Architecture](event-driven-architecture.md) |
| A cluster stops writing with several healthy nodes | Count eligible communicating voters in the actual configuration and failure domains. | [Distributed Systems Consensus](distributed-systems-consensus.md) |

A stale response may be allowed by the contract, caused by an unintended configuration, or be an implementation defect. Diagnose from the promised behavior and evidence rather than assuming “eventual consistency” explains every surprise. Likewise, a five-node cluster is not automatically safer in every deployment: placement and quorum latency can matter more than the additional count.

## Practice with counterexamples

The shared [Python lab](examples/distributed_guarantees_lab.py) and [test suite](examples/test_distributed_guarantees_lab.py) cover 23 cases with no service credentials or network dependency. From the vault root:

```sh
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_distributed_guarantees_lab.py' -v
```

First, compare a stale read after a completed write with a read that overlaps the write. Find a legal ordering or explain why none exists. Next, reproduce the new-then-old read anomaly over intersecting quorum sizes. Then inspect the counter that loses an increment when two writers reuse one replica identity. Finally, compare unrestricted local spending against disjoint rights, and a resumed lock holder against a resource that enforces fencing tokens.

These are bounded models of specific statements, not proofs of an entire storage system. The history checker handles only small completed single-register histories. The escrow model has fixed allocations and no transfer or crash recovery. The Raft functions implement two predicates rather than the full protocol. Learning those boundaries is part of the exercise: a passing function test cannot certify an unrelated deployment.

The transaction continuation adds a [durable saga recovery lab](examples/saga_recovery_lab.py) with ten tests, including recovery in another Python process, and a [PostgreSQL prepared-transaction lab](examples/prepared_transaction_lab.py) with six checks in its own disposable cluster. The latter demonstrates retained locks, MVCC visibility, and prepared-state persistence across a server restart. See [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) for reproduction commands and the distinction between an unknown outcome and a definitive rejection.

For a design exercise, specify the checkout workflow in prose. Name the authoritative stock transition, the payment request identity, the durable record of unfinished work, and the response returned during ambiguity. Explain what happens if payment succeeds but the response is lost, or stock expires while payment is still uncertain. Connect each recovery action to a stored fact rather than to an assumption that “the previous call probably failed.”

## Read the roots, then the implementation contract

The primary reading route begins with Gilbert and Lynch's [CAP retrospective](https://groups.csail.mit.edu/tds/papers/Gilbert/Brewer2.pdf) and Herlihy and Wing's [linearizability paper](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf). Continue with [FLP](https://groups.csail.mit.edu/tds/papers/Lynch/jacm85.pdf), [Paxos Made Simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf), and the [extended Raft paper](https://raft.github.io/raft.pdf). Read the assumptions and safety arguments before treating a diagram as an implementation recipe.

For replication semantics, study the [Dynamo paper](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf), the [CRDT overview](https://arxiv.org/abs/1805.06358), and the [bounded-counter paper](https://arxiv.org/abs/1503.09052). Abadi's [PACELC article](https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf) adds ordinary-operation latency to the partition discussion. Kleppmann's *Designing Data-Intensive Applications* (2017), chapters 5 and 7–9, supplies a connected book-length treatment; API details and supported modes should still be checked in current product documentation.

The route then widens into [Architecture Resilience Patterns](architecture-resilience-patterns.md) for retries and overload, [Event Driven Architecture](event-driven-architecture.md) for durable handoffs and projections, [Architecture Rate Limiting](architecture-rate-limiting.md) for distributed quotas, and [Kubernetes Basics](../devops/kubernetes-basics.md) for deployment and failure domains. [Synchronization Primitives](../../100-foundations/cs-foundations/03-concurrency/synchronization-primitives.md) provides a useful comparison with local mutual exclusion, whose communication and failure assumptions are different. Return to [Architecture Overview](architecture-overview.md) when deciding how much distribution the application actually needs.
