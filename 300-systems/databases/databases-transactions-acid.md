---
title: "Transactions and ACID: Isolation, Conflicts, and Recovery"
created: 2025-12-22
modified: 2026-10-27
sources_checked: 2026-10-27
lang: en
type: deep-dive
status: published
difficulty: 6
tags:
  - topic/databases
  - type/deep-dive
  - level/intermediate
prerequisites:
  - "databases-sql-fundamentals.md"
related:
  - "databases-fundamentals-complete.md"
  - "../architecture/architecture-distributed-systems.md"
  - "../architecture/distributed-transactions-2pc-saga.md"
  - "../../400-ai-ml/05-production/ai-service-boundaries.md"
sources:
  - https://www.postgresql.org/docs/current/transaction-iso.html
  - https://www.postgresql.org/docs/current/explicit-locking.html
  - https://www.postgresql.org/docs/current/wal-async-commit.html
  - https://www.sqlite.org/isolation.html
---

# Transactions and ACID: Isolation, Conflicts, and Recovery

Two customers try to reserve the last item in stock. Each request reads a quantity of one, decides that a reservation is possible, and writes zero. Every individual statement is valid, yet the application may promise the same item twice. The problem is not SQL syntax; it is the relationship between observations and concurrent changes.

Transactions provide a framework for reasoning about those changes, but “use a transaction” is not a complete design. You need to know which invariant the transaction preserves, which concurrent observations are allowed, and what happens when it conflicts or the client loses the commit response. This chapter works through those questions with reproducible PostgreSQL schedules.

Read [Databases Sql Fundamentals](databases-sql-fundamentals.md) first. The examples here rely on understanding predicates, affected rows, and the difference between an application-computed value and an expression evaluated by the database.

## Give ACID a precise scope

**Atomicity** concerns the transaction's logical database changes: they commit together or are rolled back according to the database's transaction semantics. It does not mean that no physical log record was written, that every generated identifier is reused after rollback, or that an email sent during the transaction is undone. PostgreSQL sequence increments, for example, are not rolled back with the transaction.

**Consistency** means preserving the intended invariants when correct transactions execute. The database can enforce declared constraints, but it does not infer every business rule. A transaction that intentionally inserts the wrong price can commit atomically and durably. ACID does not make incorrect application logic correct.

**Isolation** determines how concurrent transactions interact and what they observe. Serializable isolation is a strong target, but many transactions run at weaker levels. A database can provide transactions while allowing anomalies that matter to a particular application.

**Durability** describes the survival of committed changes under the configured failure model. Logs, storage flushing, replication, and recovery settings contribute to that guarantee. PostgreSQL's [asynchronous commit documentation](https://www.postgresql.org/docs/current/wal-async-commit.html) explicitly describes a configuration that can acknowledge a transaction before its log is durably flushed, risking recent data loss after a crash.

These properties apply to a defined boundary. A local SQL transaction does not automatically include a separate payment API, queue, or vector service. [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md) follows the failure window between a database commit and an external effect.

## Observe a transaction without assuming serial execution

A **serial** execution runs transactions one after another. A **serializable** concurrent execution has an effect equivalent to some valid serial ordering of the committed transactions. Serializable does not mean that the engine literally runs only one transaction at a time.

An isolation anomaly is a difference that cannot be understood under the expected observation rules. A dirty read observes another transaction's uncommitted change. A nonrepeatable read sees a previously read row change. A phantom concerns a changed set of rows satisfying a predicate. A serialization anomaly is broader: the committed result does not correspond to any permitted serial ordering.

Level names should be interpreted through the actual DBMS. The [PostgreSQL isolation documentation](https://www.postgresql.org/docs/current/transaction-iso.html) gives these relevant behaviors:

| PostgreSQL level | Ordinary read view | Important consequence |
|---|---|---|
| Read uncommitted | Implemented as read committed | It does not permit dirty reads in PostgreSQL |
| Read committed | A new snapshot for each statement | Two reads in one transaction can see another transaction's intervening commit |
| Repeatable read | A stable snapshot from the first non-transaction-control statement | Stable reads, but serialization anomalies such as write skew remain possible |
| Serializable | Snapshot behavior plus dependency checks | Transactions may abort to prevent a nonserializable committed outcome |

All levels also let a transaction observe its own prior changes. PostgreSQL repeatable read prevents phantom reads even though the SQL standard's minimum requirements for that name permit them. Do not transfer this table unchanged to another engine.

## Run deterministic two-connection experiments

The [PostgreSQL isolation lab](examples/postgres_isolation_lab.py) creates its own randomly named schema, opens two connections, and controls the order of statements. It removes that schema when finished. Run it against a disposable learning database using an explicit connection string:

```sh
python3.12 -m venv .venv-postgres-lab
.venv-postgres-lab/bin/python -m pip install 'psycopg[binary]==3.3.6'
.venv-postgres-lab/bin/python \
  300-systems/databases/examples/postgres_isolation_lab.py \
  --dsn 'host=127.0.0.1 port=5432 dbname=learning'
```

Use the connection details of your learning database; the command does not create that database or configure its credentials. The lab was tested on 2026-10-27 with PostgreSQL 17.11, Python 3.12.10, and psycopg 3.3.6 in an isolated local cluster. No production database was used.

Expected output:

```text
READ COMMITTED reads: 100 90
REPEATABLE READ reads: 100 100
stale read-modify-write: 90
conditional reservation: (0,) None
REPEATABLE READ write skew: active= 0 serialization_failure= False
SERIALIZABLE write skew: active= 1 serialization_failure= True
```

These are controlled schedules, not a throughput benchmark. Their purpose is to make a particular interleaving reproducible without depending on timing luck or arbitrary sleeps.

## A snapshot changes what a repeated read sees

The first experiment starts with quantity 100. Connection A begins a transaction and reads it. Connection B changes the quantity to 90 and commits. A then reads again before ending its transaction.

At read committed, A sees 100 and then 90 because each statement gets a new snapshot. At repeatable read, A sees 100 both times because its snapshot remains stable. B's change still exists; A simply continues to read the version visible to its transaction.

A stable snapshot is useful for a report that must not combine incompatible moments in time. It is not necessarily a current view of the world. A long-running transaction can continue seeing an old policy or inventory state after a newer value commits, and retained old versions can also have operational costs.

Multi-version concurrency control, or MVCC, supports such snapshots by retaining versions and applying visibility rules. It does not mean “no locks.” Writes still conflict, schema changes can require locks, and old versions need eventual cleanup. MVCC is a family of implementation techniques, not an isolation level by itself.

## Repair stale read-modify-write logic

The second experiment reads 100 into two application variables. Each request intends to subtract 10. A writes 90; B then writes its independently computed 90. The final quantity is 90, although two decrements should have produced 80.

In the lab, the reads and writes are separate transactions, making the stale-value problem explicit. Merely wrapping arbitrary code in transactions at read committed does not make every read-modify-write pattern safe. Choose a concurrency strategy appropriate to the invariant.

For a simple bounded reservation, let the database evaluate the update predicate and arithmetic together:

```sql
UPDATE stock
SET quantity = quantity - 1
WHERE id = 1 AND quantity >= 1
RETURNING quantity;
```

Starting from one, the first successful reservation returns zero. The next returns no row because the predicate is no longer satisfied. The application must treat the zero-row result as “reservation not performed,” not as a successful reservation with a missing display value.

A row-level `CHECK (quantity >= 0)` is still useful as a backstop. The conditional update expresses the intended operation, while the constraint rejects invalid stored states from other write paths. Their responsibilities complement each other.

Another strategy is optimistic version checking:

```sql
UPDATE documents
SET body = $1, version = version + 1
WHERE document_id = $2 AND version = $3
RETURNING version;
```

Here `$3` is the version the caller previously read. If another update changed it, no row matches. The application must reload, merge, reject, or retry according to the task; silently ignoring the zero-row result loses the conflict signal. This fragment assumes a `documents` table with the shown columns and uses PostgreSQL parameter syntax.

## See why snapshot isolation allows write skew

Suppose two reviewers are active and the invariant requires at least one to remain active. Alice and Bob each want to become inactive if another reviewer is still available. Both transactions read an active count of two before either writes.

| Step | Transaction A | Transaction B |
|---|---|---|
| 1 | Read active count: 2 | |
| 2 | | Read active count: 2 |
| 3 | Set Alice inactive and commit | |
| 4 | | Set Bob inactive and commit |

At PostgreSQL repeatable read, both can commit because they update different rows. The final active count is zero. Each transaction made a decision that seemed valid in its snapshot, but their combined result violates the cross-row invariant.

No serial ordering of these correctly checking transactions would do that. If A completed before B began its check, B would see only one active reviewer and stay active. If B completed first, A would stay active. The concurrent result is therefore a serialization anomaly called **write skew**.

The lab repeats the same schedule at serializable isolation. PostgreSQL detects the problematic dependency pattern and raises a serialization failure for the second transaction in this controlled schedule. One reviewer remains active. In general, do not assume a particular transaction will be chosen as the one that fails.

Serializable execution protects the serial behavior of the transaction logic. If the transaction never checks the invariant and simply sets itself inactive, even a serial execution can violate the rule. The stronger isolation level cannot invent the missing business condition.

### Follow the dependency cycle

For a simple read/write schedule, two operations conflict when they access the same item, at least one writes, and they belong to different transactions. Draw an edge from the earlier transaction to the later one for each such ordering constraint. An acyclic precedence graph characterizes conflict-serializable schedules; a cycle means no serial ordering can preserve all those conflict orders.

The reviewer example creates two opposing constraints: A must precede B to see Bob active, while B must precede A to see Alice active. The cycle `A → B → A` explains why both decisions cannot belong to one serial ordering. Snapshot isolation prevents some write conflicts, but these transactions write different rows.

Two-phase locking prevents such cycles under its lock protocol. Andy Pavlo's [CMU lecture notes on two-phase locking](https://15445.courses.cs.cmu.edu/fall2024/notes/17-twophaselocking.pdf) connect the growing/shrinking rule to serializability and deadlocks. Conflict serializability is a specific formal criterion; do not equate it with every broader notion of equivalent execution.

## Retry the whole decision after a serialization failure

A serialization failure means the transaction's observations and decisions cannot safely be committed in that interleaving. Retry the entire transaction from a fresh snapshot, including the reads that led to the write. Repeating only the last SQL statement can reuse an obsolete decision.

PostgreSQL uses SQLSTATE `40001` for serialization failures. The application should have a bounded retry policy, recognize retryable errors by their documented codes, and record repeated conflicts. Add backoff where appropriate, but do not treat every exception as transient.

Keep irreversible external actions outside a blindly retried transaction body. If the transaction calls a payment API and then fails serialization, retrying the body can repeat the payment. Instead, design a durable operation record, outbox, or provider-supported idempotency flow with reconciliation. [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) develops coordination across service boundaries.

A lost connection during `COMMIT` creates another kind of uncertainty: the client may not know whether the commit succeeded. Do not equate missing acknowledgment with rollback. A durable operation key and a later status lookup can resolve the outcome without inventing a second business operation.

## Use locks for a defined invariant

`SELECT ... FOR UPDATE` locks selected rows against conflicting operations until the transaction ends. It can support a read-then-update sequence when the relevant records are known and the lock covers the invariant. The [PostgreSQL locking documentation](https://www.postgresql.org/docs/current/explicit-locking.html) describes the lock modes and conflicts.

A row lock on Alice alone does not protect the earlier “at least one active reviewer” condition against Bob updating a different row. Possible designs include locking an appropriate shared coordination row, locking the complete relevant set in a consistent order with carefully chosen semantics, or using serializable transactions. Predicate changes and newly inserted rows require particular attention; locking today's matching rows is not automatically a lock on every future row that could match.

Keep transactions short enough to avoid holding locks while waiting for user input or a slow network call. A database connection occupied by an idle transaction can retain locks and versions without doing useful work. Transaction duration is an operational design variable, not merely a code-style issue.

Two-phase locking is a classical protocol: acquire locks during a growing phase, then release them during a shrinking phase without acquiring new ones afterward. It is sufficient for conflict serializability under its locking assumptions. It is not a necessary condition for every serializable execution or the only way to implement serializable isolation. PostgreSQL's serializable snapshot approach illustrates a different mechanism.

Two-phase **locking** and two-phase **commit** solve different problems. The former concerns concurrency control; the latter coordinates a commit decision across participants. Similar names do not make them interchangeable.

## Diagnose deadlocks rather than calling every wait a deadlock

A lock wait occurs when one transaction waits for a resource another holds. A deadlock requires a cycle of dependencies. For example, A holds row 1 and wants row 2, while B holds row 2 and wants row 1. Neither can proceed without one giving up.

PostgreSQL detects deadlocks and aborts one involved transaction. The chosen victim is not something the application should depend on. Retry the appropriate unit of work after rollback when the operation remains valid, and investigate repeated deadlocks as a design problem.

Consistent lock acquisition order reduces a common source of cycles. If every transfer locks the lower account ID before the higher one, two transfers are less likely to acquire the same pair in opposite order. This is not a universal proof of deadlock freedom when other resources and transaction paths exist, but it makes the dependency structure easier to reason about.

Timeouts bound waiting; they are not proof that a deadlock occurred. A slow transaction can cause a lock timeout without any cycle. Inspect the blocking transactions, their statements, and transaction age before choosing a remedy.

## Connect durability to recovery

Write-ahead logging records information needed for recovery before corresponding data-page changes are considered durable under the protocol. After a crash, recovery can reconstruct a consistent state from durable log and data. This does not require every dirty data page to be written to its final location before every commit.

The exact guarantee depends on storage behavior and configuration. Disabling or weakening required synchronization changes the failure model. Asynchronous replication adds another question: does a failover target contain every commit acknowledged by the former primary? A successful local commit and a replicated durable commit are different contracts.

Backups and retained logs address historical recovery. Replication may copy an accidental deletion or corrupted application update, so it cannot replace a tested restore process. Recovery objectives should specify acceptable data loss and restoration time, then be exercised rather than assumed.

SQLite demonstrates that implementation details matter. Its [isolation documentation](https://www.sqlite.org/isolation.html) explains serialized writes and WAL-mode snapshot behavior. A SQLite concurrency demonstration is not evidence that PostgreSQL, MySQL, and a distributed database share identical transaction schedules.

## Apply the same reasoning to AI actions

An agent may choose which order to inspect, but the order service should preserve its invariants independently of the model. A model-generated “approved” flag cannot bypass authorization or turn an outdated read into a valid write. Use current domain state at the commit boundary.

For a refund, distinguish the user's intent, the model's tool request, the service's operation record, and the payment provider's confirmed state. Those events can occur at different times and can be retried separately. A database transaction can make the local operation record reliable while a reconciliation process handles the external outcome.

The practical question is always: which component owns the truth about this effect, and how can a later attempt determine what happened? [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md) and [Ai Agents Advanced](../../400-ai-ml/03-advanced/ai-agents-advanced.md) connect that question to tool calls, retries, and final user-facing claims.

## Exercises that distinguish the guarantees

> **Change the write-skew schedule:**
> Run the isolation lab and inspect the two transactions. Move B's first read until after A commits, then predict the active count if the application checks the count before updating. Explain why changing the schedule can remove the anomaly without proving that the original implementation was safe under every schedule.

<details>
<summary>Does repeatable read mean every transaction sees the newest committed data?</summary>

No. It preserves a transaction's snapshot. That stability can intentionally hide commits that occurred after the snapshot was established.

</details>

<details>
<summary>Why does locking the row being updated not always preserve an invariant?</summary>

The invariant may depend on other rows or on a predicate over a changing set. Two transactions can update different rows while making incompatible decisions from overlapping reads.

</details>

<details>
<summary>Why must a serialization retry include the reads?</summary>

The rejected transaction's decisions depended on an interleaving that could not safely commit. A fresh transaction needs fresh observations before deciding what to write.

</details>

<details>
<summary>Does a timeout during commit establish that nothing changed?</summary>

No. The commit may have succeeded before the acknowledgment was lost. Resolve the operation through durable identity and status rather than assuming failure.

</details>

<details>
<summary>Can ACID prevent a wrong refund amount supplied by application code?</summary>

Only if a declared constraint or correct transaction rule rejects it. Atomic and durable storage of an incorrect amount remains incorrect.

</details>

Use the [PostgreSQL concurrency-control manual](https://www.postgresql.org/docs/current/transaction-iso.html) as the implementation reference for the tested schedules. Continue with [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) for multi-service coordination and [Database Design Optimization](database-design-optimization.md) for expressing invariants and access patterns in the schema.
