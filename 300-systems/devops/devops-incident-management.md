---
title: "Incident Response: Coordinating Mitigation, Recovery, and Learning"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - sre
  - incidents
  - on-call
  - post-mortem
  - type/concept
  - level/intermediate
related:
  - "devops-overview.md"
  - "observability.md"
  - "../security/security-incident-response.md"
prerequisites:
  - "observability.md"
---

# Incident Response: Coordinating Mitigation, Recovery, and Learning

Checkout requests are timing out after a configuration release. A responder sees a connection queue and considers increasing the database pool; another wants to add application replicas. Either action might increase pressure on the same database. Meanwhile, support needs an accurate impact statement, and the deployment controller may revert a manual repair. Incident response organizes those decisions while evidence is incomplete and time matters.

The immediate goal is to reduce harm and restore an acceptable service outcome. Finding a durable explanation and preventing recurrence are related work, but they need not finish before mitigation. This chapter builds on [Observability](observability.md), [Architecture Resilience Patterns](../architecture/architecture-resilience-patterns.md) and [Gitops Argocd Flux](gitops-argocd-flux.md). Google's primary [incident-management chapter](https://sre.google/sre-book/managing-incidents/) describes coordination practices; its [emergency-response chapter](https://sre.google/sre-book/emergency-response/) develops preparation and recovery.

## Declare impact and uncertainty before naming a cause

An incident is an operational situation requiring coordinated response under the organization's policy. Service interruption, data-integrity risk, security concerns or rapidly growing degradation can justify declaration before a complete diagnosis. Waiting for certainty can delay useful coordination. Equally, an isolated failed background task does not automatically justify the highest severity.

Severity describes the response needed for observed or credible impact. Teams should define examples, escalation paths and who can revise a classification. A practical local scale might distinguish broad critical user harm, substantial degradation and limited nonurgent impact. Those labels and response times are organizational choices, not universal meanings of SEV1 through SEV4. A lightly used critical financial operation may deserve more urgency than a large volume of harmless errors.

Start a shared record with the affected service, environment, user behavior, first observed time, evidence source and current uncertainty. Distinguish “checkout timed out for these measured attempts” from “the database caused a complete outage.” An operational hypothesis should identify observations that could support or refute it. Log silence and a green process-health endpoint are weak evidence about a user-visible transaction.

For suspected compromise, evidence handling, credential exposure and containment may require a different response path. Follow [Security Incident Response](../security/security-incident-response.md) and the designated security lead. A routine restart or log deletion can destroy useful evidence, while continued operation can expose more data. The authorized incident process needs to resolve that tradeoff for the actual situation.

## Coordination creates room for technical work

An incident commander coordinates priorities, ownership, escalation and decisions. An operations lead organizes technical investigation and changes; a communications lead maintains accurate updates for the appropriate audiences. A scribe or planning function keeps the timeline, hypotheses, outstanding work and divergence from normal configuration visible. Small teams can combine roles, but responders should know who currently holds each responsibility.

```mermaid
flowchart LR
    E[Observed impact or credible risk] --> D[Declare and assign coordination]
    D --> T[Investigate bounded hypotheses]
    T --> M[Choose scoped mitigation]
    M --> V[Observe user and data outcomes]
    V -. insufficient recovery .-> T
    V --> R[Stabilize and reconcile temporary changes]
    R --> L[Review and verify improvements]
```

One person cannot safely be the sole coordinator, deepest debugger and constant update writer during a complex event. Delegate bounded questions with a result and next checkpoint: for example, determine whether connection wait rose before or after request failures using a named time range. Avoid several people independently changing the same deployment while nobody knows which hypothesis each change tests.

A handoff transfers the current impact, authority, selected evidence, actions already taken, rejected hypotheses, risks and next decision. The incoming owner should explicitly acknowledge the transfer; a note posted into a quiet channel does not establish that someone accepted command. Record timezone and timestamp uncertainty, and identify which configuration changes are temporary so the next shift does not accidentally erase a useful mitigation.

Communication should separate facts, hypotheses and planned actions. A concise fictional update might say: “Checkout timeouts remain elevated in the measured region. We have limited new background work while checking database connection wait. The next update will report whether user success and backlog age improve.” Do not promise a recovery time unsupported by the evidence. These are writing examples, not instructions to send messages without the relevant authority.

## On-call is an operational capability, not permanent availability

The [SRE on-call guidance](https://sre.google/sre-book/being-on-call/) treats sustainable response, workload and escalation as engineering concerns. Define primary and backup ownership, contact methods, access prerequisites and what happens when an alert is not acknowledged. Practice receiving a test notification through the real authorized route; a dashboard alert state does not prove that the intended responder can receive it.

A page should require timely action by the recipient. Less urgent investigation belongs in a ticket or review queue under the team's policy. Frequent actionable pages can reveal underlying service fragility or insufficient staffing; suppressing them to meet an “alerts must be rare” quota does not solve that problem. Review unnecessary signals and recurring operational toil while preserving coverage for real user harm.

Prepare scoped access and recovery procedures before the incident. A responder who can read dashboards but cannot inspect the relevant environment may be blocked at the critical moment. Broad permanent administrator credentials create another risk. Use the organization's supported access and emergency procedures, and verify that responders know the affected environment and controller ownership before changing it.

## A runbook is a sequence of decisions with observable exits

A useful runbook names its owner, revision, trigger, scope, required access, evidence to collect, decision branches, stop conditions and escalation. Each intervention needs an expected result, an observation interval appropriate to the system, and a reversal or recovery plan where possible. “Restart the service” without a target or success criterion is not a complete procedure.

For the checkout connection example, first confirm the user signal and affected scope. Compare request success, deadline failures, connection acquisition wait, active connections, lock waits, queue depth and release/configuration identity over the same interval. Distinguish application-pool saturation from database CPU saturation, lock contention and a failed network path. They can share symptoms while requiring different actions.

The earlier version of this runbook labelled an RDS configuration field, [`PerformanceInsightsEnabled`](https://docs.aws.amazon.com/cli/latest/reference/rds/describe-db-instances.html), as CPU usage. That field is an enabled/disabled setting, not a utilization sample. Use the intended [monitoring metric](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-metrics.html) with its dimensions, period and timestamp; [Databases Monitoring Security](../databases/databases-monitoring-security.md) provides the database observation route. A metric's label in an output object cannot change what the underlying field measures.

Likewise, a PostgreSQL [`SET statement_timeout`](https://www.postgresql.org/docs/current/sql-set.html) affects the applicable current session; running it in a separate diagnostic connection does not impose a timeout on every application pool. Session, transaction, role/database configuration and application connection behavior have different scopes. A runbook must name the intended scope and rollout path, then verify the actual application behavior rather than assume a one-line command configured every worker.

## Interventions should address the constrained resource

If excess noncritical background work is consuming the same database budget as checkout, limiting that work may reduce pressure without adding load. If a recent release expanded connection demand, reverting the compatible configuration may help. If a lock holder blocks critical work, identify its owner, transaction and consequences before choosing cancellation or termination. Cancelling one statement and ending an entire connection are different operations, and rollback can itself take time.

Scaling application replicas can increase the number of possible database connections. This simplified bound makes that risk visible:

```python
replicas = 50
maximum_connections_per_replica = 20
application_connection_ceiling = replicas * maximum_connections_per_replica
available_database_budget = 400  # Illustrative allocation, not a vendor limit.
assert application_connection_ceiling == 1000
assert application_connection_ceiling > available_database_budget
```

The ceiling is a configuration bound, not proof that every connection is simultaneously open. Other services, administrative sessions, connection proxies and database behavior also matter. Nevertheless, adding fifty more replicas without changing the shared constraint can worsen overload. A minimum pool size of twenty is not a universal safety invariant; the permitted total depends on the system's workload and capacity.

A new read replica does not instantly repair a writer lock, make every query safely routable or guarantee immediate capacity. Adding a cache needs correct key scope, freshness and invalidation; increasing a cache Deployment's replica count does not automatically configure those properties. Retries can amplify an overloaded dependency. Connect these choices to [Caching Strategies](../architecture/caching-strategies.md), [Databases Replication Sharding](../databases/databases-replication-sharding.md) and [Architecture Rate Limiting](../architecture/architecture-rate-limiting.md).

Query investigation also needs caution. [`EXPLAIN ANALYZE`](https://www.postgresql.org/docs/current/using-explain.html) executes the statement, so a diagnostic can create load or perform mutations. Index creation, even when a database supports a concurrent form, has workload, lock, storage and failure implications. Prefer the reviewed procedure for the actual engine and version; [Database Design Optimization](../databases/database-design-optimization.md) explains plans and schema choices without treating incident-time DDL as a default repair.

## Mitigation, recovery, and closure are separate milestones

A mitigation reduces harm. A fix addresses a mechanism that produced the problem. Recovery restores the required user and data outcomes. Closure is the team's decision that immediate incident coordination can end with residual risks and owners recorded. A lower error rate after traffic was disabled may be an effective containment step, but it does not establish that normal user operations have recovered.

A deployment rollback only requests an earlier application/configuration state under the relevant delivery mechanism. It does not reverse customer writes, rebuild a deleted queue or make a migrated schema compatible with an old binary. A GitOps controller may overwrite a manual change unless the desired source or scoped automation policy is coordinated. [Ci Cd Pipelines](ci-cd-pipelines.md) and [Gitops Argocd Flux](gitops-argocd-flux.md) connect candidate identity to that recovery decision.

Verify recovery with the affected population, not just a process restart. Check useful synthetic operations, user success, latency and backlog age where relevant. Investigate duplicate, lost or uncertain external effects under their own protocol. A queue's depth can fall because items expired or were discarded; that is different from successful completion. [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) explains why a lost acknowledgement can leave an operation unknown rather than failed.

Keep temporary workarounds visible: disabled features, throttles, suspended reconciliation, relaxed protections and emergency credentials need explicit owners and follow-up. A stable service with recorded residual risk can be handed back deliberately; quietly leaving the system in an undocumented emergency mode invites the next incident.

## Measure a timeline without hiding its definitions

The following fictional UTC timeline is a learning dataset, not a report of a real outage:

| Time | Evidence or decision |
|---|---|
| 10:00 | Retrospective telemetry shows affected checkout attempts beginning |
| 10:03 | User-impact alert fires |
| 10:05 | Responder acknowledges and coordinates the incident |
| 10:11 | Background-work admission is reduced as a mitigation |
| 10:16 | Defined checkout success and backlog criteria recover |
| 10:35 | Sustained verification completes; immediate coordination closes |

Observed onset-to-detection is three minutes. Detection-to-recovery is thirteen minutes, while acknowledgement-to-recovery is eleven. Closure occurs later than the chosen recovery boundary. Calling all of these “MTTR” loses the definition; a single event is not a mean across incidents. The onset is retrospective and may be uncertain if early telemetry was missing. Preserve such uncertainty rather than fabricate second-level precision.

Suppose 4,000 of 20,000 eligible attempts during the affected interval failed. The measured interval failure fraction is 20%, not necessarily 4,000 distinct customers or 4,000 lost orders. If the full 30-day population contains exactly 1,000,000 eligible requests under a 99.9% request-success SLO, its budget is 1,000 bad requests. These 4,000 alone consume four times that budget. They do not establish a downtime-minutes figure or a revenue estimate without additional data.

```mermaid
flowchart LR
    O[Observed or inferred onset] --> D[Detection]
    D --> A[Acknowledgement]
    A --> M[Mitigation applied]
    M --> R[Defined recovery criteria met]
    R --> C[Closure after verification]
    R --> F[Follow-up risks and owners]
```

## A review should explain conditions and test improvements

The primary [postmortem-culture chapter](https://sre.google/sre-book/postmortem-culture/) describes learning without blaming individuals for an account of the system they could not fully see. This does not erase responsibility, evidence or professional expectations. It asks how information, tooling, constraints and incentives shaped the actions that seemed reasonable at the time.

A useful review connects impact, evidence, timeline, triggering change, contributing conditions, response effectiveness and unresolved questions. Avoid forcing every incident into one root-cause sentence. “A human made a typo” omits why the configuration accepted the value, which workload assumptions failed, why the rollout did not expose impact and what limited the response. A list of unrelated contributing factors is also incomplete unless the explanation shows how they interacted.

For the fictional connection incident, an action such as “require all pools to be at least twenty” can encode the wrong lesson. A stronger candidate is to validate the total connection envelope against a declared shared budget, test the limit under the relevant workload and verify the rollout signal. Give the action an owner, priority, completion evidence and a review date chosen by the team. A merged ticket is not proof that the operational risk was reduced.

Game days can rehearse a failure hypothesis, detection, escalation and recovery in a controlled scope. Define the expected steady-state signals, authorized target, stop conditions and reversal before injecting a fault. Killing random production Pods without that preparation is not a complete learning experiment. The private Kubernetes exercise in [Kubernetes Basics](kubernetes-basics.md) is a suitable starting point for lifecycle observations; it does not certify a production disaster-recovery plan.

For further reading, *Site Reliability Engineering*, edited by Betsy Beyer, Chris Jones, Jennifer Petoff and Niall Richard Murphy, and the *Site Reliability Workbook* provide the source chapters cited here. Read them as practices to adapt to a specific service and organization. The chapter's timeline and arithmetic are executed examples; no real service intervention, notification, on-call rota, cloud configuration or database termination was performed.
