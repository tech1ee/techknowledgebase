---
title: "Distributed Transactions: Commitment, Sagas, and Recovery"
created: 2026-07-25
modified: 2026-10-28
type: concept
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - saga
  - transactions
  - microservices
  - type/concept
  - level/intermediate
related:
  - "architecture-distributed-systems.md"
  - "distributed-systems-consensus.md"
  - "../databases/databases-transactions-acid.md"
  - "event-driven-architecture.md"
prerequisites:
  - "architecture-distributed-systems.md"
  - "../databases/databases-transactions-acid.md"
reading_time: 23
difficulty: 7
reviewed: 2026-10-28
lang: en
---

# Distributed transactions: commitment, sagas, and recovery

An order reserves stock, charges a customer, and asks a warehouse to fulfill it. The warehouse rejects the request. Returning an error to the customer does not release the stock or return the money. Worse, a payment timeout might mean the charge succeeded and its response was lost. Recovery depends on what actually happened, which decisions are durable, and which actions the business permits next.

**Atomic commitment** coordinates whether several transactional participants commit or abort one distributed transaction. A **saga** coordinates a business workflow whose local transactions commit separately, with subsequent actions to compensate for an unsuccessful partial execution. Neither term alone specifies isolation, retry safety, or how an operator discovers unresolved work.

Read [Databases Transactions Acid](../databases/databases-transactions-acid.md) for local transactions and [Distributed Systems Consensus](distributed-systems-consensus.md) for agreement and persistence assumptions. This chapter adds a real PostgreSQL prepared-transaction exercise and a separately persisted saga journal/participant lab. The latter is a teaching simulation of inventory, payment, and fulfillment commands; it does not call a payment provider or ship anything.

## Two-phase commit makes a durable decision

![Double-entry payment ledger with idempotency lock, transactional outbox, CDC relay, idempotent consumer, and fencing token protection](../figures/outbox-saga-idempotency-flow.png)

In two-phase commit, a transaction manager coordinates resource managers that support the protocol. Each participant executes its local work and is asked to **prepare**. Voting yes means it has durably retained enough state to commit later and will not independently discard that promise. A participant that cannot prepare votes no or aborts before making the promise. Preparation is not a successful global commit.

The coordinator may decide commit only after every required participant has prepared. It records its decision durably before telling participants to act on it. Participants then commit or abort according to that decision and acknowledge completion. Retransmission and recovery use the same transaction identity. A production protocol also defines when decision records can safely be forgotten; dropping a record too early can strand a participant that missed the message.

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Inventory database
    participant B as Billing database
    C->>A: Prepare transaction T
    C->>B: Prepare transaction T
    Note over A,B: Each persists prepared state<br/>before voting yes
    A-->>C: Prepared
    B-->>C: Prepared
    Note over C: Persist COMMIT decision
    C->>A: Commit T
    C->>B: Commit T
    A-->>C: Committed
    B-->>C: Committed
```

The diagram omits recovery messages, storage delays, and final record cleanup. “Two phases” is not a promise of exactly two network round trips, and a coordinator process is not the only component whose failure matters.

### The uncertain interval is after the promise

Suppose every participant has voted yes and the coordinator becomes unreachable. A participant that has not learned the outcome is **in doubt**. It cannot safely abort merely because a timer expired: the coordinator might already have recorded commit and informed another participant. It cannot safely commit merely because its own preparation succeeded: another participant might have voted no.

If another participant or a recovered decision log provides authoritative evidence, the outcome can be learned. The difficult case is when the available information cannot distinguish commit from abort. A prepared participant then retains its obligation and relevant resources until the decision becomes available. In PostgreSQL this includes locks; not every query is necessarily blocked, because ordinary MVCC reads can still observe an earlier committed version.

Before a participant votes yes, it has more freedom to abort. After it learns a durable decision, it can finish even if the coordinator disappears again. Thus “the coordinator crashed, so all nodes wait” misses the phase and evidence that determine the actual behavior. Forcibly resolving different prepared participants in contradictory ways can violate atomic commitment rather than repair it.

### Atomicity, isolation, and consensus are related but distinct

Two-phase commit coordinates the final commit/abort outcome. It does not by itself make arbitrary reads across participants observe one globally isolated transaction. Isolation comes from additional locking, timestamp, snapshot, or concurrency-control rules. A system can implement distributed ACID transactions by combining those mechanisms; ACID is not restricted to one machine.

Coordinator state can be replicated, and transaction managers can recover. A single unreplicated coordinator is a failure-sensitive design choice, not a requirement that every distributed transaction depend permanently on one process. Gray and Lamport's [*Consensus on Transaction Commit*](https://arxiv.org/abs/cs/0408036) connects the subjects directly: Paxos Commit uses consensus to make commit coordination fault tolerant. The accessible preprint explains classic two-phase commit as a special case of its construction.

The votes have different meanings. Every resource manager must be prepared for the whole transaction to commit; a majority of replicated coordinators can preserve and agree on the relevant decisions. A majority of resource managers agreeing to commit cannot authorize ignoring an unprepared participant. Replicating coordination also cannot force an unavailable business participant to perform arbitrary work.

Three-phase commit adds an intermediate state under stronger timing/failure assumptions. It should not be presented as removing blocking under arbitrary asynchronous partitions. The practical choice is to understand the implemented protocol and its assumptions, not to infer that adding a phase makes failure uncertainty disappear.

## Observe prepared state in PostgreSQL

PostgreSQL's [PREPARE TRANSACTION documentation](https://www.postgresql.org/docs/current/sql-prepare-transaction.html) describes durable prepared state, resolution from another session, and retained locks. It warns that leaving transactions prepared can also interfere with vacuum and transaction-ID maintenance. This is operational state that must have an owner and a recovery procedure.

The [isolated exercise](examples/prepared_transaction_lab.py) creates its own temporary PostgreSQL cluster with a private Unix socket and `max_prepared_transactions=10`. It opens no TCP listener and never connects to a default database. Install the PostgreSQL server/client executables on your development machine, make `initdb`, `pg_ctl`, and `psql` available on `PATH`, and run from the vault root:

```sh
python3 300-systems/architecture/examples/prepared_transaction_lab.py
```

The tested engine is PostgreSQL 17.11. The script creates an account with balance 100 and performs the following transaction in one connection:

```sql
BEGIN;
UPDATE account SET balance = 75 WHERE id = 1;
PREPARE TRANSACTION 'lesson-commit';
```

That connection exits. A new connection still finds `lesson-commit` in `pg_prepared_xacts`, while an ordinary read sees the old committed balance of 100. A conflicting `SELECT ... FOR UPDATE NOWAIT` fails with SQLSTATE `55P03`. The script stops and restarts its own server, verifies that the prepared transaction remains, then resolves it from another connection:

```sql
COMMIT PREPARED 'lesson-commit';
```

The balance becomes 75. A second prepared update is rolled back with `ROLLBACK PREPARED`, leaving 75 unchanged. The lab verifies that no prepared transactions remain and stops its private server. Six checks cover disconnection, MVCC visibility, conflicting locks, restart persistence, commit, and rollback. This exercises one PostgreSQL participant, not a complete multi-database transaction manager.

In an actual deployment, inspect [the prepared-transactions view](https://www.postgresql.org/docs/current/view-pg-prepared-xacts.html), decision logs, transaction ages, and ownership together. An operator must establish the global outcome before manually issuing a resolution command. A low timeout cannot safely replace that evidence.

## Sagas expose intermediate business states

Garcia-Molina and Salem's [1987 Sagas paper](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf) addresses long-lived transactions by decomposing work into transactions that can interleave with other work. If a sequence cannot complete, compensating transactions amend its partial execution. Modern service-oriented sagas apply that idea across independently committing owners.

An order may reserve stock in one local transaction and commit a charge in another service; if fulfillment later fails, recovery can require both a refund and reservation release. Each completed step has been visible to someone, so compensation is a new business action. A refund creates a distinct accounting event; a cancellation message does not make a recipient forget the original email. Compensation must preserve intervening legitimate work rather than restore an old whole-row snapshot over newer data.

The workflow therefore needs explicit states such as `payment_pending`, `awaiting_fulfillment`, `refund_pending`, `cancelled`, and `needs_attention`. “Eventual consistency” alone does not say which state will eventually be reached, under what assumptions, or by what deadline. A saga may remain unresolved if a provider disappears, a refund is rejected, or recovery authority is unavailable.

Sagas also do not provide automatic isolation. Another workflow can observe or act on a reservation, and a reservation itself can prevent others from buying stock for a long time. Local database locks may be short-lived while semantic claims on resources persist. Techniques such as version checks, reservation expiry, conditional transitions, and explicit pending states protect particular invariants; they must be designed with compensation and race conditions in mind.

### Order steps by business reversibility

A **compensatable** step has a defined recovery action. A **pivot** is a chosen point after which the workflow aims to finish forward instead of undoing earlier business work. A **retryable** step is designed so repetition can safely pursue completion. These are useful design categories, not a theorem that every workflow has exactly one pivot in its middle or that every later operation must eventually succeed regardless of external conditions.

Reserve before charging when the business prefers avoiding refunds for unavailable stock. Authorization-before-capture can be another design when the provider supports it and the timing rules fit. Sending a final confirmation before the order is actually accepted creates a communication problem that may require a correction message. The appropriate position of payment depends on whether the operation authorizes, captures, settles, or refunds money.

Reverse-order compensation is natural for a simple dependency chain: undo payment before releasing the reservation if the domain requires that order. More complex workflows can require a different compensation order or independent recovery branches. Microsoft's [compensating-transaction guidance](https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction) explicitly discusses that distinction and the possibility of failed compensation and manual intervention.

## Recover the gap between an effect and its acknowledgement

An orchestrator cannot make an external service call atomic with its own journal update merely by putting `await` inside a `try` block. The participant can commit, the reply can be lost, and the orchestrator can still believe the step is pending. An in-memory list of completed steps loses even more information on restart.

The recovery boundary is the participant's operation identity. A durable receipt binds that identity to the intended request and result; the receipt and effect commit together at the participant. Repeating the same command returns its existing result. Reusing the identity for a different amount is rejected. The orchestrator durably records its intended workflow and repeats the same identity after uncertainty. This is the same effect/receipt principle used by [Api Modern Patterns](api-modern-patterns.md) and [Event Driven Architecture](event-driven-architecture.md).

```mermaid
flowchart TD
    P[Pending step with stable identity] --> C[Call participant]
    C -->|Accepted| J[Record progress]
    C -->|Definitively rejected| U[Schedule compensation]
    C -->|Unknown outcome| R[Retry or reconcile same identity]
    R --> C
    J --> N[Next step or completed]
    U --> K[Run durable compensation]
    K -->|Accepted| D[Next compensation or cancelled]
    K -->|Unresolved after retry budget| A[Needs attention]
    A --> O[Reconcile and authorize recovery]
    O --> K
```

An idempotency key only helps if the participant actually enforces it over the relevant scope and retention period. If a provider has forgotten the key, blind replay can duplicate an old effect. Querying by a durable provider reference or reconciling against a ledger may be necessary. A lookup returning “not found” is also not proof of absence unless the lookup's consistency and coverage support that conclusion.

### Run the durable recovery lab

The [saga model](examples/saga_recovery_lab.py) uses two SQLite files. One holds the workflow journal. The other is a mock participant implementing separately committed reserve, charge, fulfill, refund, and release commands. Each participant command atomically stores its receipt with its effect. The two files share no transaction; the acknowledgement gap is intentional.

From the vault root, run its ten tests:

```sh
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_saga_recovery_lab.py' -v
```

For an interactive experiment, change into `300-systems/architecture/examples`:

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from saga_recovery_lab import Participant, Saga, LostAcknowledgement

with TemporaryDirectory() as directory:
    root = Path(directory)
    participant = Participant(root / 'effects.sqlite')
    saga = Saga(root / 'journal.sqlite', participant)
    saga.start('order-1', 1200)  # Integer minor currency units.
    saga.tick('order-1')        # Reserve the single available unit.
    try:
        saga.tick('order-1', lose_ack=True)  # Charge commits, then reply is lost.
    except LostAcknowledgement:
        pass
    assert participant.snapshot('order-1')['charged'] == 1
    assert saga.state('order-1')['position'] == 1  # Journal still says charge.

    recovered = Saga(root / 'journal.sqlite', Participant(root / 'effects.sqlite'))
    recovered.tick('order-1')  # Reuses the participant's charge receipt.
    assert recovered.tick('order-1') == 'completed'
```

The tests also resume the charge case in a separate Python process. A definitive fulfillment rejection starts compensation; the lab refunds before releasing stock. Losing the refund acknowledgement and retrying does not create a second receipt. If compensation remains unavailable through the attempt budget, the journal persists `needs_attention` and stops automatic advancement. After investigation, an explicit recovery method retries the same pending command. It cannot override a definitive rejection receipt by pretending the earlier decision never happened.

An injected SQL failure proves that the participant's receipt and effect roll back together. Changed-intent retries, invalid amounts, stock exhaustion, terminal replay, and unknown outcomes have separate assertions. An unknown outcome stays in the forward/reconciliation path; it is not silently converted into a business rejection.

The lab assumes one runner per saga and a fixed workflow definition. It has no network transport, scheduler, backoff timer, authentication, multi-worker lease protocol, schema migration, reservation-expiry policy, or real payment integration. Its mock participant co-locates several domain commands to keep the effect boundary inspectable; each call still commits separately. Production systems need all the missing ownership and recovery decisions, including how an old workflow resumes after code changes. The example demonstrates durable recovery mechanics without claiming that a loop over callbacks is a workflow platform.

## Choose orchestration or choreography by ownership and recovery

In **orchestration**, a component stores the workflow state and explicitly requests steps. This can make progress, deadlines, compensation, and operator intervention easier to locate. It can also accumulate business decisions that belong to participants. Keep each owner responsible for validating its own transition; an orchestrator's instruction is not authority to bypass inventory or payment rules.

In **choreography**, participants react to events and publish resulting facts. The workflow is distributed across handlers and contracts. This can suit independent reactions, but someone must still define completion, correlate events, detect cycles, and own recovery. Event transport does not eliminate coordination; it changes where the coordination logic lives.

Step count alone does not justify choosing choreography for four steps and orchestration for five. A three-step workflow with long deadlines and manual recovery can benefit from orchestration. A larger set of independent notification consumers may not need one global saga at all. Examine dependency structure, who changes the process, and who diagnoses a stranded instance.

For either approach, committing state and publishing the next message is another dual-write boundary. A transactional outbox can preserve the obligation to publish, with consumers prepared for duplicates. A lost acknowledgement does not become safe because the call travels through a broker. See [Event Driven Architecture](event-driven-architecture.md) for the outbox and durable inbox exercises.

## Read workflow-engine guarantees at the effect boundary

The following capabilities were checked against primary documentation on October 28, 2026. They describe different execution models; adopting an engine does not define a domain's compensation policy.

| Tool | Relevant documented behavior | What the application must still decide |
|---|---|---|
| Temporal | Activities can execute again; maintainers recommend idempotent activity behavior. | Stable external identities, retry policies, activity granularity, and business recovery. |
| AWS Step Functions | Standard workflows document exactly-once workflow execution, with explicitly configured retries; asynchronous Express uses at-least-once execution, synchronous Express at-most-once. | Which workflow type fits, and what task retries or external ambiguous outcomes mean for effects. |
| Camunda job workers | Jobs can be reassigned after activation timeout; current documentation also offers opt-in activation lease tokens. | Idempotent external work and whether the effect resource enforces its own ownership boundary. |
| Conductor OSS | The maintained project continues the original Netflix Conductor lineage, with Orkes identified as its primary maintainer. | Task contracts, persistence configuration, workers, operational recovery, and product-specific retry behavior. |

Temporal's [activity definition](https://docs.temporal.io/activity-definition) explains repetition and idempotency. AWS's [workflow-type comparison](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html) scopes its execution guarantees; do not translate an engine's exactly-once state-transition claim into an unsupported guarantee about a payment provider.

Camunda's [job-worker documentation](https://docs.camunda.io/docs/components/concepts/job-workers/) describes `withLease` and `jobLeaseToken`: for leased jobs, completion/failure commands must carry the matching activation token, and superseded activations are rejected. This protects interaction with the engine. It does not retroactively undo an external effect already performed by a stale worker. The same documentation describes migration behavior for jobs that have opted into leasing, so mixed worker configurations need attention. [Conductor's project documentation](https://conductor-oss.github.io/conductor/) establishes the current project identity; the historical “Netflix Conductor” name alone is not a maintenance-status check.

## Operate unfinished work as an obligation

Record the saga identity, business operation identity, participant reference, workflow version, current state, attempts, and the next recovery action. Measure age in pending and compensating states, not just request latency. A dead-letter queue is a place to preserve an unresolved message, not a certificate that the business process was cancelled.

Use bounded retries with backoff and jitter for transient failures, with deadlines and an escalation owner. A permanent rejection, expired authorization, invalid destination, or revoked credential can require a new business decision. Do not repeatedly retry a stale lease token after the engine has authoritatively rejected that activation. Separate transport uncertainty, business rejection, and operator intervention in both telemetry and the user-facing status.

For an AI agent, the same rules apply to paid tool calls and external actions. Cancelling model generation or timing out an RPC does not cancel a charge, reservation, or queued job already committed elsewhere. A durable tool receipt and workflow state make recovery possible; an LLM's statement that it “rolled back” is not evidence of a compensating effect. Connect this chapter to [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md) and [Agent Production Deployment](../../400-ai-ml/04-agents/agent-production-deployment.md).

## Choose the boundary before the protocol

If stock and order invariants can reasonably live under one transactional owner, a local transaction may be the clearest design. Repeated coordination is evidence to examine the boundary, not proof that two services must always be merged. Separate ownership, geography, external providers, and organizational constraints can justify a distributed workflow even when it costs more to recover.

Use atomic commitment when the participating resources support the required protocol and the application needs an atomic outcome with an operationally acceptable recovery model. Use a saga when separately visible local commits and domain-defined recovery are acceptable. Neither choice comes with a universal duration threshold, effortless debugging, or automatic global isolation.

<details>
<summary>Every participant voted prepared, then the coordinator disappeared. May a participant abort after thirty seconds?</summary>

Not merely because the timer elapsed. Another participant may already have learned a durable commit decision. Recover authoritative outcome evidence or follow the implemented termination protocol; independently guessing can break atomic commitment.

</details>

<details>
<summary>A charge request timed out. Should the saga immediately refund and release stock?</summary>

First resolve or safely retry the same charge identity. The charge may have succeeded, failed, or still be running. Compensation based on a guessed outcome can race the original action or lose the ability to identify the correct effect.

</details>

<details>
<summary>The refund service is unavailable and the retry budget expires. Is the order cancelled?</summary>

Only if the domain's cancellation contract is already satisfied. Otherwise persist an unresolved compensation state, expose the appropriate customer status, and assign recovery. Logging an exception or dead-lettering a message does not return the money.

</details>

<details>
<summary>Does a workflow engine's activation lease prevent a stale worker from writing to every external system?</summary>

No. It governs the boundary that validates the token. An external resource needs conditional updates, durable operation identities, fencing, or another mechanism appropriate to its own contract.

</details>

For deeper study, follow Gray and Reuter's *Transaction Processing: Concepts and Techniques* (1993) for transaction machinery, the original Sagas paper for decomposition and compensation, and Chris Richardson's *Microservices Patterns* (2018), chapter 4, for service workflows. Kleppmann's *Designing Data-Intensive Applications* (2017), chapter 9, connects commitment and coordination. Continue into [Architecture Resilience Patterns](architecture-resilience-patterns.md) for retry scheduling and overload, [Microservices Vs Monolith](microservices-vs-monolith.md) for ownership boundaries, and [Architecture Distributed Systems](architecture-distributed-systems.md) for the surrounding learning route.
