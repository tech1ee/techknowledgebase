---
title: "DevOps Learning Map: Delivering, Operating, and Improving Software"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: moc
status: published
tags:
  - topic/devops
  - ci-cd
  - infrastructure
  - operations
  - type/moc
  - level/beginner
related:
  - "../cloud/cloud-overview.md"
  - "../architecture/architecture-overview.md"
  - "../security/security-overview.md"
---

# DevOps Learning Map: Delivering, Operating, and Improving Software

A program that works on a developer's computer still needs a reliable path to the people using it. Someone must build a known artifact, decide which changes can proceed, configure its environment, observe its behavior and recover when assumptions fail. DevOps brings development and operations into that shared feedback system. Tools can automate parts of the work, but responsibility, evidence and recovery decisions remain design problems.

This map connects the nine technical chapters in this directory. Start with a small service and follow it from a reviewed change to an observed user outcome. You do not need Kubernetes, a cloud account or every product in a toolchain diagram to begin. Add a mechanism when you can explain the problem it solves and the new authority, cost or operational burden it introduces.

## Follow the service through a complete delivery loop

A source commit identifies a repository state. A build produces an artifact whose identity and evidence need to be retained. A release decision selects that candidate and the configuration needed for an environment. Runtime controllers and infrastructure then attempt to establish the requested state. Monitoring and investigation determine whether users received the intended result, and incidents feed changes back into the system.

```mermaid
flowchart LR
    G[Reviewed source change] --> B[Build one identified candidate]
    B --> E[Validate relevant behavior and authority]
    E --> D[Select environment and deploy]
    D --> O[Observe user and data outcomes]
    O --> R[Recover and learn when needed]
    R --> G
```

Each arrow can fail independently. A passing build does not prove production permissions; an accepted Kubernetes object does not prove placement; a successful rollout does not prove business correctness; a Git revert does not restore a database. The chapters repeatedly use an example and a counterexample to make those boundaries visible. Learning them is more useful than memorizing one vendor's button sequence.

## Start with versions, artifacts, and a repeatable local service

| Chapter | What to understand | Evidence to produce |
|---|---|---|
| [Git Workflows](git-workflows.md) | Commit/reference identity, review, integration and recovery from a bad change | A small history showing the difference between a merged result, reverted effect and rewritten local branch |
| [Docker For Developers](docker-for-developers.md) | Image/layer identity, process lifecycle, kernel boundary and storage | A reproducible image plus an explanation of which data survives process/container replacement |
| [Ci Cd Pipelines](ci-cd-pipelines.md) | Candidate provenance, useful checks, promotion and job authority | One identified artifact evaluated before promotion, with a refusal when its bytes change |

Begin with a service whose behavior you can test locally. Keep the source and build instructions understandable, declare runtime dependencies and separate configuration from embedded credentials. Reproduce the behavior in a fresh process. This creates a foundation for interpreting later failures rather than explaining every problem as “the environment.”

A container can make packaging repeatable while still depending on an architecture, kernel, network, external service and configuration. A pipeline can repeat a flawed check. Before introducing more automation, identify what the current check establishes and a failure it would miss. [Api Design](../architecture/api-design.md), [Authentication Authorization](../security/authentication-authorization.md) and [Database Design Optimization](../databases/database-design-optimization.md) supply the application contracts that delivery tools cannot invent.

## Learn desired state before extending the control plane

| Chapter | What to understand | Evidence to produce |
|---|---|---|
| [Infrastructure As Code](infrastructure-as-code.md) | Intent, provider observations, state identity, plans, locking and recovery | A saved-plan/state exercise showing what becomes stale and what locking actually protects |
| [Kubernetes Basics](kubernetes-basics.md) | API/controller responsibilities, Pod identity, probes, routing and scheduling | Explain a container restart, Pod replacement, failed readiness and Pending placement from observed conditions |
| [Kubernetes Advanced](kubernetes-advanced.md) | API authority, admission, traffic policy, Secrets and custom reconciliation | Distinguish an API-accepted policy from enforcement, and a CRD from an installed controller |
| [Gitops Argocd Flux](gitops-argocd-flux.md) | Versioned desired sources, rendering, ownership, promotion and compatible recovery | Identify the selected source and generated objects, then explain a drift or rollback boundary |

Infrastructure as code and orchestration are related desired-state techniques with different objects, effects and recovery semantics. A state lock does not freeze an entire cloud account. A Kubernetes controller cannot infer database consistency from a replica count. A GitOps controller still needs credentials and can amplify a bad declaration through its granted authority. Treat every new control loop as another component to understand and operate.

Kubernetes is useful for workloads whose placement, lifecycle and operational needs justify it. A simpler managed service or single-host process can be an appropriate deployment when it meets the requirements with a smaller operational surface. Conversely, avoiding orchestration does not remove the need for identity, observability, backup and recovery. Make the comparison against actual constraints rather than a fixed company-size threshold.

The local chapters use disposable resources to demonstrate bounded mechanics. Some experiments execute actual engines; other product-specific behavior is reviewed against primary documentation and marked accordingly. A one-node cluster demonstrates controller behavior without demonstrating node-loss resilience. An offline render shows transformation and source identity without deploying Argo CD or Flux. Keep those scopes intact when reusing the examples.

## Add observability before relying on operational automation

[Observability](observability.md) connects instrumentation and population definitions to logs, metrics, traces, objectives and alerts. Its native Prometheus-rule exercise includes missing-data and aggregation counterexamples. Start by asking whether an eligible user operation succeeded within its relevant deadline, then find the resource and dependency evidence needed to investigate a failure.

[Devops Incident Management](devops-incident-management.md) turns those observations into coordinated decisions. It separates impact declaration, technical investigation, mitigation, recovery and closure. The runbook example explains why adding application replicas can overload a shared database, why a diagnostic session's timeout does not configure every application connection and why restoring a deployment revision is not complete data recovery.

Do not wait until a service is large to learn these skills. A small local exercise can introduce explicit event definitions, lifecycle boundaries, evidence gaps and a recovery note. Production readiness requires additional work in the actual environment: access, delivery, capacity, data protection, failure domains and tested operational ownership. Completing the chapter sequence provides a foundation for that work, not a universal certification.

## Measure delivery performance with current definitions

DORA's primary [software delivery performance guide](https://dora.dev/guides/dora-metrics-four-keys/) now describes five metrics. The historical “four keys” URL and older book tables should not be mistaken for the complete current model. Record the metric definition and period when comparing observations over time.

| Current metric | Boundary to define for your service |
|---|---|
| Change lead time | From a committed change to its deployment in production |
| Deployment frequency | Production deployments per period, or the intervals between them |
| Failed deployment recovery time | Recovery from a deployment that fails and requires immediate intervention |
| Change fail rate | Fraction of deployments requiring immediate intervention, such as rollback or hotfix |
| Deployment rework rate | Fraction of deployments that are unplanned because of a production incident |

Failed deployment recovery time is narrower than every possible use of “MTTR.” An unrelated dependency outage is not automatically a failed deployment, and a team's incident-closure timestamp need not equal service recovery. Define qualifying events, environment, counting unit and treatment of missing data before calculating a metric. [Devops Incident Management](devops-incident-management.md) gives a timeline that makes those distinctions concrete.

The guide organizes these measures into throughput and instability and emphasizes context at the application/service level. Do not transplant historical elite/high/medium/low bands into universal targets or rank individual engineers by them. Deploying more often is not useful if meaningless deployments are created to raise a score. A lower change fail rate is not useful if incidents are relabelled to keep the numerator small.

Metrics should help a team identify constraints and test improvements. For example, a long review queue suggests a different intervention from a slow build or a delayed approval. Smaller changes can make review and recovery easier, but their effect should be checked in the team's actual system. DORA's research reports associations; it does not guarantee that installing a particular CI product causes a particular organizational outcome.

## Shared responsibility needs concrete ownership

Shared development/operations responsibility does not mean everyone edits every production resource. Define who owns service behavior, infrastructure, data, access decisions, release criteria and incident coordination. Boundaries should make collaboration easier while preserving the authority needed for each action. A platform team can offer common capabilities without becoming an opaque queue that prevents service teams from learning how their software runs.

Review operational work as part of product and engineering work. Repeated manual deployments, noisy alerts, fragile environment setup and unowned recovery procedures consume time and create risk. Automating them is useful when the underlying procedure is understood and its outcomes remain inspectable. Automating an unsafe restart or a broad credential grant can make the wrong behavior faster.

The practitioner framework often called the Three Ways emphasizes flow, feedback and learning. Use it as a way to ask where work waits, how failures become visible and how the system improves after them. It is not a maturity ladder that requires adopting a fixed product list. Local experiments and incident reviews should produce changes whose operational effect is subsequently checked.

## Choose a stack by its contracts and operating cost

Git hosting, CI runners, registries, secret systems, deployment controllers, infrastructure engines and telemetry backends solve different problems. Compare their identity model, policy support, artifact retention, compatibility, failure behavior and recovery procedures. Assess managed versus self-operated options using workload, staffing, integration and data requirements. An inexpensive license can coexist with a costly maintenance and on-call burden.

Tools also create trust relationships. A hosted runner may execute repository code, an image updater may write back to Git, a controller may decrypt configuration, and a monitoring exporter may collect sensitive data. Map what each component can read, write and impersonate. [Security Overview](../security/security-overview.md) and [Auth Api Service Patterns](../security/auth-api-service-patterns.md) provide the identity and authorization connections; [Cloud Overview](../cloud/cloud-overview.md) provides a route into infrastructure service choices whose remaining chapters have their own review status.

For AI services, add [Ai Evaluation Foundations](../../400-ai-ml/01-foundations/ai-evaluation-foundations.md), [Ai Cost Optimization](../../400-ai-ml/05-production/ai-cost-optimization.md) and [Agent Production Deployment](../../400-ai-ml/04-agents/agent-production-deployment.md). A successful HTTP response can contain an unsupported answer; a cancelled client request can leave external tool work running. Model/prompt/retrieval revisions and per-operation cost are release and observation inputs alongside application images. The same control-loop reasoning applies, but the evidence must include the AI system's actual quality and action boundaries.

## Use an evidence-based capstone rather than a fixed calendar

Build a small service that stores a value, exposes a useful health signal and performs an operation whose outcome is testable. Explain its source and artifact identity, configuration, required permissions and persistent data. Make one compatible change and show how the candidate's evidence follows it through the selected deployment arrangement.

Then introduce a bounded failure in an owned learning environment. Predict the signal, collect observations, identify whether the failure concerns placement, readiness, a dependency, data or telemetry, and choose a scoped recovery action. Record what the intervention changes and which state it cannot undo. Write an incident note that distinguishes observed facts, hypotheses and residual risk.

A stronger second iteration tests the explanation's weak point. Change a configuration without rebuilding the image; interrupt a workflow after a possible external effect; remove a telemetry input; or restore from an independently checked backup fixture. Use [Databases Backup Recovery](../databases/databases-backup-recovery.md), [Architecture Resilience Patterns](../architecture/architecture-resilience-patterns.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) to deepen that exercise. A successful capstone is one you can explain and reproduce within its declared scope, not a screenshot of a green dashboard.

There is no universal number of days from beginner to professional. Progress when you can predict a counterexample, produce appropriate evidence and describe the operational boundary accurately. Professional depth grows through application-specific design, real failure experience, review and continued practice, alongside the foundational exercises here.

## Read the research and practitioner roots critically

[*Accelerate*](https://itrevolution.com/product/accelerate/), by Nicole Forsgren, Jez Humble and Gene Kim, develops research on software delivery and organizational performance. Use the current DORA guide for metric definitions that have since evolved. [*The DevOps Handbook*, second edition](https://itrevolution.com/product/the-devops-handbook-second-edition/), by Gene Kim, Jez Humble, Patrick Debois, John Willis and Nicole Forsgren, develops practices across delivery and operations. The books offer reasoning and experience; they do not make every historical tool choice or threshold current.

Google's [SRE monitoring chapter](https://sre.google/sre-book/monitoring-distributed-systems/), [SLO workbook chapter](https://sre.google/workbook/implementing-slos/) and [incident-management chapter](https://sre.google/sre-book/managing-incidents/) connect service objectives to operational work. Read the linked primary tool documentation in each technical chapter when implementing the examples. Versions, enabled capabilities and local configuration remain part of their contracts.

All ten Markdown files directly in this DevOps directory now have substantive English review recorded in the vault audit. This is a directory-level milestone; linked cloud, network, security and craft material elsewhere retains its own inventory status. Continue through [Architecture Overview](../architecture/architecture-overview.md), [Databases Overview](../databases/databases-overview.md) and the adjacent section maps according to the system you are trying to build and understand.
