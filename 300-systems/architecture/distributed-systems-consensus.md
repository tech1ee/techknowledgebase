---
title: "Consensus: FLP, Paxos, Raft, and Stale Leaders"
created: 2026-07-25
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - consensus
  - raft
  - paxos
  - type/concept
  - level/advanced
related:
  - "architecture-distributed-systems.md"
  - "distributed-systems-cap-consistency.md"
  - "distributed-systems-quorum-conflicts.md"
  - "../../100-foundations/cs-foundations/03-concurrency/synchronization-primitives.md"
prerequisites:
  - "architecture-distributed-systems.md"
  - "distributed-systems-cap-consistency.md"
reading_time: 20
difficulty: 8
reviewed: 2026-10-28
lang: en
---

# Consensus: FLP, Paxos, Raft, and stale leaders

A replicated order service must decide whether command 817 reserved the last available unit. One replica cannot safely answer “yes” while another permanently decides “no” for that same log position. Replication gives the service more copies; consensus gives those copies a way to agree on decisions despite some failures. The difficulty is preserving agreement while allowing progress when a machine or communication path stops responding.

Read [Distributed Systems Cap Consistency](distributed-systems-cap-consistency.md) first for operation histories and failure assumptions. This chapter follows one decision into a replicated log, then follows an old leader outside that log to show why a correct consensus service does not automatically protect every external side effect. The [executable models](examples/distributed_guarantees_lab.py) exercise specific predicates and counterexamples. They are deliberately not a home-built Raft implementation.

## State the agreement problem and the failure model

![Distributed consensus (Raft leader replication and majority quorum) compared with leaderless W+R>N quorums](../figures/replication-raft-and-quorums.png)

For a single consensus instance, participants propose values and decide one. **Agreement** prevents different correct participants from deciding different values. **Validity** connects the decision to permitted proposals rather than allowing an arbitrary constant solution. **Termination** requires the appropriate correct participants eventually to decide under the stated assumptions. Precise formulations vary, so a proof must specify which participants and executions it covers.

Agreement and validity are safety properties: a finite bad execution can expose their violation. Termination is a liveness property: waiting longer might still produce progress. A service that never answers can preserve agreement perfectly while being useless. A service that always answers quickly by letting isolated replicas decide independently can violate agreement. Good protocol design identifies both obligations and the conditions under which each is established.

Paxos and Raft normally use a crash-fault model. A participant may stop, lose communication, or restart from correctly persisted protocol state; it does not fabricate votes or deliberately send contradictory evidence. Their guarantees also depend on correct implementation, durable state where required, and valid membership changes. “Safety always holds” should mean within those assumptions, not despite disk corruption, erased votes, arbitrary code defects, or malicious participants.

A Byzantine fault allows arbitrary behavior, including different lies to different peers. This is a different threat model, not a slower version of a crashed server. Authentication can establish which participant sent a message, but cannot make that participant honest.

## What FLP proves, and what it leaves possible

[Fischer, Lynch, and Paterson's 1985 paper](https://groups.csail.mit.edu/tds/papers/Lynch/jacm85.pdf) shows that deterministic consensus cannot guarantee termination in every admissible execution of a fully asynchronous message-passing system if even one process may crash. “May crash” matters: the algorithm must tolerate that possibility, and an adversarial execution can keep decisions unresolved by delaying information. The theorem does not say consensus never succeeds, nor that every real execution contains a permanent network partition.

In the asynchronous model there is no known upper bound on message delay or process speed. A timeout therefore cannot prove that a peer has crashed. A slow peer and a failed peer can look identical at the instant a decision is needed. Waiting for certainty may never end; guessing incorrectly must not allow inconsistent decisions.

Practical crash-tolerant protocols preserve safety through arbitrary delays within their model and obtain progress when additional conditions hold: a communicating quorum, a sufficiently stable leader, and eventually suitable timing behavior. Partial synchrony formalizes timing assumptions that become usable eventually, without requiring the system to know in advance exactly when the network will stabilize. Randomized protocols offer another route, with probabilistic termination assumptions rather than a deterministic guarantee for every schedule. Randomized election timeouts reduce repeated collisions; they do not turn elapsed time into proof of failure.

This is the operational consequence: when a quorum is unavailable, a service may stop committing new work rather than produce conflicting decisions. In a partition with a healthy majority, that majority may continue. An overloaded disk can also prevent progress even when every process is reachable. Monitor election churn, durable-write latency, and quorum communication; a network ping alone does not establish that consensus is healthy.

## Paxos: a later proposer must preserve earlier decisions

Lamport's [Paxos Made Simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf) separates proposers, acceptors, and learners. These are roles; one machine can perform several. For a single value, acceptors persist information about promised proposal numbers and previously accepted proposals. A value becomes chosen when the required quorum accepts it, even if the proposer fails before a client learns the result.

A proposer first sends a **prepare** with a new proposal number. Acceptors promise not to accept lower-numbered proposals and report their highest accepted proposal, if any. After enough promises, the proposer selects the value associated with the highest reported accepted proposal; only if none was accepted may it choose its own proposed value. It then sends an **accept** request. Acceptors honor it only if it does not violate a newer promise.

The important step is carrying forward the earlier value. Quorum intersection ensures a later prepare encounters evidence relevant to an earlier chosen proposal. The promise and value-selection rules make that evidence constrain the next decision. Counting replies without these rules would not be Paxos and would not establish agreement.

A replicated state machine needs a sequence of decisions, not one. Multi-Paxos uses repeated instances and can amortize the preparation work under a stable leader. The log orders commands, and a deterministic state machine applies them in that order. Reading wall-clock time, generating random identifiers, or calling a payment API while replaying a command would introduce effects not determined by the log. Record required inputs and keep external actions behind explicit durable protocols, as in [Event Driven Architecture](event-driven-architecture.md).

## Raft: election rules and log rules must work together

[Ongaro and Ousterhout's extended Raft paper](https://raft.github.io/raft.pdf) decomposes replicated-log consensus into leader election, log replication, and safety constraints. Its goal is understandability, not removal of the difficult failure cases. The following description assumes a fixed voting configuration; membership changes add another protocol.

A server tracks a monotonically increasing **term**, its vote for that term, and its log. Votes and log entries that the protocol requires after a restart must be durable before the corresponding successful reply. A candidate solicits votes; a voter grants at most one vote per term and checks the candidate's log. Intersecting majorities plus the voting rules prevent two leaders from being elected in the same term. Leaders from different terms can temporarily both believe they lead because a partitioned old leader has not learned about the new term.

The log-freshness check compares the term of the last entry first, then its index. A longer log is not necessarily newer. A candidate ending at `(term 4, index 3)` is considered more up to date than a voter ending at `(term 3, index 100)`. This sounds surprising until terms are understood as evidence about leadership history; raw length alone cannot establish which entries are safe to preserve.

The leader appends a command and sends `AppendEntries`. A follower checks the preceding entry's index and term before accepting a suffix. Conflicting uncommitted suffixes can be replaced. The log-matching rules ensure that matching entries imply matching prefixes, while the election restriction helps preserve committed entries in later leaders.

### The majority rule needs its current-term condition

A leader can directly advance commitment by counting a majority for an entry from its **current term**. It cannot simply count copies of an older-term entry and declare that entry committed. Once a current-term entry commits, preceding entries become committed through the log's ordering and matching properties. Figure 8 and §5.4.2 of the paper show why the older-term shortcut is unsafe.

Run this example from `300-systems/architecture/examples`:

```python
from distributed_guarantees_lab import raft_log_eligible, raft_direct_commit

voters = {'a', 'b', 'c'}
assert raft_log_eligible(4, 3, 3, 100)
assert not raft_log_eligible(3, 100, 4, 3)
assert raft_direct_commit(4, 4, {'a', 'b'}, voters)
assert not raft_direct_commit(4, 3, {'a', 'b'}, voters)
```

The last assertion concerns direct replica counting, not whether an older entry can ever commit. The model assumes the acknowledgements refer to the same durably stored entry and come from the fixed set of voters. It omits RPC state, elections, log conflict handling, snapshots, and recovery. Passing these assertions verifies the examples, not a consensus implementation.

A client timeout is still ambiguous. The command may have committed even though its response was lost. Retrying the same business operation needs a stable command identifier and state-machine deduplication, not a fresh assumption that the first attempt failed. Consensus orders commands; it does not know whether two commands mean the same purchase.

### Reads and membership need their own rules

An isolated former leader cannot safely serve linearizable reads merely because it once led. A read protocol must establish sufficient current authority and ensure that the state machine has applied the relevant committed entries. The Raft paper discusses quorum confirmation for reads; lease-based optimizations need additional clock and timing assumptions. A read need not append a new log entry on every request, so a universal “one consensus write per read” cost claim is wrong.

Changing membership is also a safety problem. Replacing one voter set with another in one uncoordinated step can leave disjoint groups each claiming a majority. Raft's joint-consensus approach uses overlapping old/new configurations during the transition. Real libraries may implement other proven variants. Follow the implementation's membership procedure, including how learners become voters; do not edit peer lists independently and infer safety from the final node count.

## Quorum arithmetic and deployment choices

For a simple majority of `N` voting members, the threshold is `floor(N / 2) + 1`. In a fixed crash-fault configuration, progress can tolerate at most `N - quorum` unavailable voters, assuming the remaining quorum can communicate and complete the protocol.

| Voting members | Majority | Unavailable voters tolerated for progress |
|---|---|---|
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |
| 6 | 4 | 2 |
| 7 | 4 | 3 |

Odd sizes are often economical because the next even size does not increase that failure budget. Even sizes are not mathematically invalid or universally pointless: they can occur during transitions or reflect deployment constraints. Latency depends on which quorum responds, geography, storage, and scheduling, not just parity. A five-voter cluster can tolerate two unavailable voters, but putting three voters in one failure domain still lets that domain's loss stop progress.

“Quorum” itself does not mean “majority” in every protocol. Quorum systems can use different intersecting sets and different phase requirements. [Distributed Systems Quorum Conflicts](distributed-systems-quorum-conflicts.md) uses the same intersection principle for read and write sets, then shows why the surrounding protocol determines the actual guarantee.

For comparison, Castro and Liskov's classic **PBFT** construction uses `3f + 1` replicas to tolerate `f` Byzantine faults, with quorum and authentication rules designed for equivocation. Its normal agreement exchanges include all-to-all communication. That is a statement about this construction and model, not a universal node/message formula for every Byzantine protocol or a claim that Byzantine tolerance matters only for blockchains. Choose the fault model from the trust boundary and recovery requirements.

ZooKeeper uses **Zab**, a primary-based atomic broadcast protocol, rather than Raft. Its [maintainer description](https://zookeeper.apache.org/doc/current/zookeeperInternals.html) explains ordered proposals and recovery. Similar use cases do not make the protocols interchangeable line by line.

## A paused lock holder can outlive its lease

A worker obtains a lock and then pauses for garbage collection. Its lease expires. Another worker receives the lock, updates a file, and proceeds. The first worker wakes and sends its delayed write. The lock service may have behaved correctly throughout; the file service still sees an ordinary authenticated request from the old worker.

A **fencing token** is a monotonically increasing ownership generation. The protected resource checks the token atomically with the mutation and rejects tokens older than the highest generation it has accepted. The lock service must issue tokens reliably; the resource must persist and enforce them. Merely attaching a number to an HTTP header has no effect if the recipient ignores it. Kleppmann's [distributed-locking analysis](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) develops this delayed-client failure case.

```mermaid
sequenceDiagram
    participant A as Worker A
    participant L as Lock service
    participant B as Worker B
    participant R as Protected resource
    L-->>A: Ownership token 33
    Note over A: Pauses beyond lease expiry
    L-->>B: Ownership token 34
    B->>R: Write with token 34
    R-->>B: Persist token and value atomically
    A->>R: Delayed write with token 33
    R-->>A: Reject stale generation
```

Run the corresponding model from the examples directory:

```python
from distributed_guarantees_lab import FencedRegister

resource = FencedRegister()
assert resource.write(34, 'new owner value')
assert not resource.write(33, 'delayed old owner value')
assert resource.value == 'new owner value'
```

This model deliberately exposes a boundary: a resource that has never observed token 34 cannot infer from token 33 alone that token 33's lease expired. A stronger requirement to reject immediately upon ownership transfer needs the transfer to establish the new epoch at the resource, or another authority check integrated with the write. Fencing also does not deduplicate two writes carrying the same token or order that owner's delayed requests. Add operation identities, expected versions, or another appropriate state transition rule when those properties matter.

Conditional writes and transactions at the protected resource can provide alternative ways to enforce ownership. Lease schemes can be correct under explicit bounds on clock drift and pauses. The principle is resource-side enforcement of the required invariant, not a claim that one header is the only possible solution. A distributed mutex without an enforceable effect boundary leaves a gap exactly where the protected action happens.

## Decide which operation actually needs agreement

Unique ownership, configuration changes, and a replicated command log are common uses for consensus. A grow-only analytics counter can instead merge independently accumulated counts if its semantics and tolerated lag allow it. A cache may accept staleness, but a cache used to authorize revocation or enforce a spending limit has a different contract. UUID generation can avoid coordination with a collision-risk model; globally ordered or centrally allocated identifiers impose different requirements.

There is also an important theoretical boundary: linearizable read/write registers can be implemented with quorum-based protocols such as ABD without solving general consensus. Atomic conditional decisions and arbitrary replicated-state-machine commands are stronger problems than a plain register. Do not reduce every use of the word “strong” to a requirement for Paxos. The next chapter explains the register counterexample and its assumptions.

Two-phase commit addresses atomic commitment across participants, whereas consensus addresses agreement under a specified failure model. The subjects are related: coordinator state can itself be replicated through consensus. Neither “both have two phases” nor “one waits for everyone” is a sufficient analysis. Continue to [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) for prepared state, recovery, and compensation across business owners.

## Check your reasoning and read the proofs

<details>
<summary>Why can an old leader exist without causing a second committed history?</summary>

It can retain an outdated belief about leadership, but it must still satisfy protocol rules to commit. A minority old leader cannot gather a valid quorum once the necessary members have moved to a later term. External resources require their own enforcement because they do not automatically participate in that log.

</details>

<details>
<summary>A log entry is on three of five voters. Is it committed?</summary>

Node count alone is insufficient. In Raft, direct commitment by counting replicas also requires a current-term entry and valid matching durable acknowledgements. Older entries can commit indirectly. Membership transitions change the applicable quorum rule.

</details>

<details>
<summary>Does extending the lock timeout eliminate the paused-worker problem?</summary>

It reduces the frequency of lease expiry under a chosen workload but does not eliminate delayed actions. Inspect the resource's conditional-write or fencing behavior and the timing assumptions. A client-side check can be followed immediately by another pause.

</details>

For the formal progression, read FLP's system model before its impossibility argument; then read Lamport's value-preservation rule and Raft's §5.4 safety restrictions. [Dwork, Lynch, and Stockmeyer's partial-synchrony paper](https://groups.csail.mit.edu/tds/papers/Lynch/jacm88.pdf) makes the progress assumptions precise. [Castro and Liskov's PBFT paper](https://pdos.csail.mit.edu/6.824/papers/castro-practicalbft.pdf) changes the fault model. Martin Kleppmann's *Designing Data-Intensive Applications* (2017), chapters 8–9, connects these ideas to operational failure scenarios; use current maintainer documentation for a specific product's API behavior.

The local predicates and 23 shared model tests were checked on October 28, 2026. They exercise histories, intersections, merge laws, fencing, and selected Raft rules. They make no claim to model-check all of Raft or prove a deployed cluster safe. Continue with [Architecture Resilience Patterns](architecture-resilience-patterns.md) for client behavior while progress is unavailable, and [Synchronization Primitives](../../100-foundations/cs-foundations/03-concurrency/synchronization-primitives.md) to compare local mutual exclusion with these network and persistence assumptions.
