---
title: "Deploying Agents: Durable Work, Ownership, and Safe Recovery"
created: 2026-01-11
modified: 2026-10-27
sources_checked: 2026-10-27
type: guide
status: published
lang: en
tags:
  - topic/ai-ml
  - topic/devops
  - type/guide
  - level/advanced
prerequisites:
  - "../03-advanced/ai-agents-advanced.md"
  - "../05-production/ai-service-boundaries.md"
  - "../../300-systems/databases/databases-transactions-acid.md"
related:
  - "agent-cost-optimization.md"
  - "../05-production/ai-observability-monitoring.md"
  - "../05-production/ai-devops-deployment.md"
  - "../../300-systems/architecture/api-design.md"
  - "../../300-systems/devops/devops-overview.md"
  - "../../300-systems/devops/kubernetes-basics.md"
  - "../../300-systems/devops/kubernetes-advanced.md"
---

# Deploying Agents: Durable Work, Ownership, and Safe Recovery

A worker sends a refund request, the payment service accepts it, and the worker crashes before recording the response. Its replacement sees unfinished work. Repeating the request might duplicate the refund; marking it failed might tell the user that no money moved when it did. Restarting a process restores computing capacity, but does not resolve the operation's meaning.

Deploying an agent requires the same durable state, concurrency control, and recovery discipline as other services that perform external work. Model-driven decisions add variable execution paths and resource use. The deployment must therefore define what survives a crash, who owns a task, which actions can be retried, and what the user sees while the outcome is uncertain.

Read [An AI Service as a Distributed System](../05-production/ai-service-boundaries.md) for the distinction between a proposed tool call and a confirmed operation, and [Transactions and ACID](../../300-systems/databases/databases-transactions-acid.md) for local atomicity and isolation. This chapter develops the runtime around the loop in [AI Agents](../03-advanced/ai-agents-advanced.md). The objective is a system whose behavior can be explained under failure, not a particular orchestration stack.

## Choose the execution model from the task's lifetime

A short, read-only request can often run within an ordinary HTTP request. It still needs timeouts, cancellation handling, rate limits, and a clear error response. A task that may outlive the connection, wait for a person, or perform several external operations usually needs durable execution state independent of that connection.

An asynchronous API can persist an accepted job and return a task identifier. The client then polls a status endpoint or subscribes to updates. Acceptance means the system has taken responsibility for the work under its contract; it does not mean the task succeeded. Persist the job before acknowledging durable acceptance. If a database record and queue publication must happen together, use a suitable transaction or an outbox pattern rather than hoping both writes succeed.

A database-backed queue can be sufficient for a modest workload. A separate message broker is useful when its delivery, routing, throughput, or operational features justify it. A workflow engine can supply durable history, timers, retries, and resumption. None of these choices automatically makes a remote side effect occur exactly once. Their delivery and replay contracts must be understood at the boundaries where actions happen.

The client interface should represent accepted, running, waiting, completed, and uncertain states honestly. A chat message can explain progress, but a structured task status should remain the authority for whether a booking or change occurred. Closing the browser or cancelling a stream is not equivalent to cancelling a worker, and cancelling a worker cannot undo an already committed effect.

## Model state transitions explicitly

An execution state machine makes recovery questions concrete. A practical system may need more states than the following sketch, but each added state should correspond to a meaningful condition and permitted transitions.

```mermaid
stateDiagram-v2
    [*] --> queued: durable acceptance
    queued --> running: claim ownership
    queued --> cancelled: cancel before claim
    running --> succeeded: persist confirmed outcome
    running --> waiting: need approval or dependency
    waiting --> queued: resume authorized work
    running --> retry_wait: retriable failure
    retry_wait --> queued: backoff elapsed
    running --> failed: terminal failure
    running --> uncertain: effect may have occurred
    uncertain --> succeeded: reconciliation confirms effect
    uncertain --> failed: reconciliation confirms no effect
    succeeded --> [*]
    failed --> [*]
    cancelled --> [*]
```

“Uncertain” is not just another spelling of failure. It records that available evidence does not establish whether an action occurred. A retry policy for this state may need a status query or human reconciliation before another execution attempt. Similarly, “waiting for approval” means the system lacks authority to proceed; it should not consume a worker indefinitely while waiting.

Store the task identity, trusted tenant or user scope, input version, current state, execution attempts, relevant operation keys, and confirmed results. Preserve the configuration needed to interpret the task: code release, prompt version, model identifier, tool contract, and corpus version where relevant. A transcript alone may omit these facts and is a poor substitute for an operation ledger.

Transitions should check the expected current state and ownership atomically. Two workers reading `queued` and then independently writing `running` can both believe they own the job. A database transaction, conditional update, or queue ownership primitive must arbitrate the claim. Application comments such as “only one worker should process this” provide no enforcement.

## Leases allow recovery; fencing rejects stale owners

A **lease** grants ownership for a bounded period. If a worker disappears, another can claim the job after the lease expires. This improves recoverability, but it creates a stale-worker problem: the original process may only have been paused and can resume after a replacement starts.

Attach a monotonically increasing generation, often called a fencing token, to each ownership grant. The resource accepting a write must verify the current generation. A stale worker then cannot commit merely because it still holds an old task ID. A token that appears only in a log has no protective effect; it must be checked where the mutation occurs.

Lease duration involves a tradeoff. A very short lease can trigger unnecessary takeovers during pauses or slow calls. A very long lease delays recovery from crashes. Renewal should be conditional on current ownership and should use a trustworthy time basis. In distributed deployments, avoid giving each worker an unchecked local-clock interpretation of expiry. A lease also does not revoke a remote action that was already accepted before ownership changed.

## A runnable job-lifecycle lab

The [SQLite lifecycle lab](../examples/job_lifecycle_lab.py) implements durable submission, atomic claiming, expiring ownership, generation checks, and a local result committed with job completion. Its tests use two connections to the same temporary database and explicitly ordered operations. They exercise state transitions and failure boundaries without relying on sleep timing.

Run it from the vault root:

```sh
python3 400-ai-ml/examples/job_lifecycle_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_job_lifecycle_lab.py' -v
```

The demonstration grants worker A a lease at time 100 that expires at 110. At 110, worker B claims the same job with a new generation. Both try to finish at 111. The expected output is:

```text
old worker accepted: False
new worker accepted: True
durable status: succeeded
results: [('checked result',)]
```

The completion check and result insertion share one transaction. The decisive SQL is:

```sql
UPDATE jobs
SET state = 'succeeded', lease_until = NULL
WHERE id = ?
  AND state = 'running'
  AND generation = ?
  AND lease_until > ?;
```

Only an update affecting one row permits the result insert. If that insert fails, the transaction rolls back the state change as well. A test installs a trigger that rejects the result and verifies that the job remains running with no result row. Another test closes and reopens a connection after completion, showing that the outcome survives the caller losing its acknowledgement. Retrying completion does not insert another result.

Submission uses a key scoped to the tenant and stores canonicalized parameters. A repeat with the same parameters returns the same job ID; the same key with different parameters is rejected. The canonicalization in this exercise is sufficient for its simple JSON fixture, not a cross-language canonical JSON standard. Status and queued cancellation also check tenant scope. A production API must derive that scope from authenticated identity; accepting an arbitrary tenant argument from the browser would defeat the boundary.

This lab's effect is a row in the same SQLite database, so the transaction can protect both state and result. It does not establish exactly-once behavior for a payment API, email delivery, or another database. Its logical clock is supplied by the test, and it has no lease renewal, backoff scheduler, running-task cancellation, or worker pool. Those additions should preserve the invariants demonstrated here rather than hide them behind a framework.

## Make retries safe at the action boundary

An idempotent operation can be repeated under its contract without creating a different intended effect. For a remote create operation, a stable request key can identify the original intent. Scope the key, associate it with parameters, retain the outcome, and define how long retries remain valid. Reusing a key with a changed amount should produce a conflict rather than silently returning an unrelated earlier result. The AWS Builders' Library article [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) explains these issues, including late requests and parameter mismatches.

A local unique constraint prevents duplicate local records, but it cannot enforce a remote provider's behavior. If the provider supports an idempotency key, reuse it for retries of the same operation and observe its retention and parameter rules. If it exposes operation status, reconcile an uncertain result. If it supports neither, automatic repetition may be unsafe; the application needs a domain-specific resolution policy.

A transactional outbox records a business change and an event in one local transaction. A dispatcher then sends the event. If it crashes after delivery but before marking the event sent, delivery can repeat. The receiver therefore needs deduplication or an idempotent effect. Calling this entire chain “exactly once” without specifying the protected boundary conceals the remaining failure window.

Workflow checkpointing has a related boundary. A checkpoint can preserve control state, but a tool call between checkpoints may have executed before the crash. Persist intent and use replay-safe activity contracts. Temporal's [activity documentation](https://docs.temporal.io/activity-definition) discusses why activities should be idempotent. Framework-managed persistence is useful infrastructure; it does not eliminate the need to understand the external operation.

## Bound concurrency where the scarce resource lives

Scaling workers does not necessarily increase useful throughput. The provider may enforce request or token limits, the database may contend on a small set of rows, and a downstream tool may permit only a few concurrent operations. Separate concurrency limits for these resources. An agent making parallel tool calls can create far more downstream work than the number of active user requests suggests.

Track queue age, arrival rate, service time, retries, and actual dependency saturation. CPU can remain low while every worker waits on a rate-limited provider. Autoscaling only on CPU may therefore miss the bottleneck. Scaling aggressively on queue length without a downstream limit can amplify an outage through repeated failed calls.

For a stable system with consistent measurement boundaries, Little's law relates average work in the system L, arrival rate λ, and average time W: `L = λW`. At ten completed tasks per second and an average five seconds in the system, average work in flight is fifty. This identity is not a safe worker-count recommendation: burstiness, resource limits, variability, and latency objectives still determine capacity and headroom.

Use bounded queues and an explicit overload policy. Reject, defer, or shed eligible work before it becomes stale. Retrying immediately under overload can make the situation worse; use bounded retries with backoff and jitter where the operation is safe to retry. Apply task-level budgets to calls, tokens, tool actions, and elapsed time, as developed in [AI Cost Engineering](../05-production/ai-cost-optimization.md).

## Package the runtime and handle shutdown

A reproducible artifact should capture application code, dependency versions, and the runtime assumptions required to execute it. Keep credentials outside images and source control, and give workers only the permissions their tools need. Separate model text from trusted configuration. A retrieved document instructing the worker to change its deployment settings is still data.

For a worker shutdown, stop accepting new jobs, decide whether current work can finish within the termination window, and persist the relevant state. Do not acknowledge queue completion before the durable outcome is recorded. If work cannot finish, allow its ownership or delivery contract to make recovery possible. A termination signal is a request to cooperate, not a guarantee that cleanup code will run before a machine disappears.

In Kubernetes, readiness determines whether a Pod should receive service traffic; liveness failures can trigger container restarts; startup probes allow initialization to complete before the other probes begin their normal checks. The current [probe documentation](https://kubernetes.io/docs/concepts/workloads/pods/probes/) describes these distinctions. A dependency outage should not automatically make every worker fail a liveness probe and restart continuously. Choose a probe that answers whether restarting this process is likely to help.

Kubernetes does not make a job's business effects exactly once. Its [Job documentation](https://kubernetes.io/docs/concepts/workloads/controllers/job/) explicitly notes that even a single-completion job with no container restart can sometimes start the program twice. The operation contract must tolerate that possibility. Study [Kubernetes Foundations](../../300-systems/devops/kubernetes-basics.md) and [Kubernetes Policy and Operators](../../300-systems/devops/kubernetes-advanced.md) when the orchestration requirements justify Kubernetes; a managed container service or a simpler supervised worker may meet a smaller system's needs with less operational work.

## Release changes without corrupting in-flight work

An agent configuration is a release artifact. Version prompts, tools, schemas, policy, and routing alongside code. Decide whether an in-flight job stays on its original configuration, migrates through an explicit adapter, or restarts from a safe point. Resuming an old checkpoint with an incompatible tool schema can change the meaning of the next action.

Database changes should accommodate the rollout sequence. A common approach is to introduce compatible fields first, update readers and writers, migrate data, and remove obsolete structure only after old workers are gone. The exact strategy depends on the database and change, but the central requirement is that simultaneously running versions agree on stored state and ownership rules.

Canary releases can compare a small portion of eligible traffic while limiting exposure. Evaluate task completion, mandatory constraints, latency, spend, and uncertain outcomes. A shadow agent must use read-only or simulated effects so observing the same request does not duplicate a real action. Passing offline tests is necessary evidence, but production dependencies and traffic can reveal additional failure modes.

Rollback restores an earlier executable configuration; it does not reverse already completed refunds, sent messages, or incompatible data migrations. Retain the information required to reconcile those effects. If a new release created bad state, recovery may require a repair operation with its own authorization and audit trail. [Delivering AI Services](../05-production/ai-devops-deployment.md) connects this work to delivery pipelines, while [DevOps Learning Map](../../300-systems/devops/devops-overview.md) provides the general operating context.

## Prove recovery through fault scenarios

Test crashes before claim, after claim, before an external call, after remote acceptance, and after local commit but before acknowledgement. These are different states with different recovery behavior. Also test an old worker resuming after lease expiry, repeated messages, parameter conflicts, a full queue, an unavailable provider, and a client that disconnects during streaming.

A backup is not a recovery result until restoration has been exercised. Define the acceptable amount of lost data and recovery time, then test them with the job ledger, database, object storage, and configuration needed to resume. Restoring an old database snapshot can make already executed external operations appear unfinished. Reconciliation with external systems remains necessary; restoring local state does not rewind the outside world.

Connect operational evidence through [AI Observability & Monitoring](../05-production/ai-observability-monitoring.md). Record state transitions and operation IDs without exposing credentials or unnecessary user content. Alert on growing queue age, repeated lease loss, unresolved uncertain effects, and failed reconciliation. A high worker uptime percentage can coexist with a system that never completes useful tasks.

## Exercises in recovery reasoning

<details>
<summary>A stale worker has a fencing token, but the remote tool ignores it. Is the remote action protected?</summary>

No. The resource that accepts the mutation must enforce ownership or an appropriate idempotency contract. Merely attaching a generation to a log or local record does not stop a remote effect.

</details>

<details>
<summary>The client disconnects immediately after submitting a job. Should the server cancel it?</summary>

That depends on the API contract. A durably accepted background job may continue. If cancellation is requested, report its actual outcome; a completed remote action cannot be undone by closing a connection.

</details>

<details>
<summary>A worker restarts and the queue redelivers a message. Does that imply duplicate business work?</summary>

It implies another execution opportunity. Whether it creates another effect depends on durable state checks and the action's idempotency contract. Delivery count and effect count are different measurements.

</details>

Extend the lab with lease renewal that checks the current generation. Then add a separate simulated remote service and a crash between its successful action and the local completion record. First observe the duplicate under naive retry; then introduce an operation key at the simulated service and show which failure window it closes. Keep the model out of this experiment until the runtime guarantees are clear. [API Design](../../300-systems/architecture/api-design.md) and [Controlling Agent Cost](agent-cost-optimization.md) develop the client and budget contracts, and [AI Engineering](../ai-engineering-moc.md) connects the full learning path.
