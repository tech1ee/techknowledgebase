---
title: "CI/CD Pipelines: Trusted Builds, Artifacts, and Delivery"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - devops/ci-cd
  - automation/pipelines
  - tools/github-actions
  - type/concept
  - level/intermediate
related:
  - "docker-for-developers.md"
  - "../architecture/technical-debt.md"
  - "git-workflows.md"
prerequisites:
  - "git-workflows.md"
---

# CI/CD Pipelines: Trusted Builds, Artifacts, and Delivery

A developer merges a change after tests pass, then the release job rebuilds it with a newly resolved dependency. Production receives different bytes from those tested earlier. Both jobs can be green while the claim “we deployed what we tested” is false. A useful pipeline connects a selected source revision, controlled build inputs, an identifiable artifact, trustworthy check results and a defined delivery decision.

Automation makes that connection repeatable and inspectable. It does not automatically make every operation safe, idempotent or reversible. Publishing a package, applying a schema change and sending an external notification have different retry and recovery rules. This chapter develops those boundaries before presenting a small GitHub Actions check workflow and local artifact-promotion experiments.

Start with [Git Workflows](git-workflows.md) and basic shell commands. Containers can help package a build environment, but are not a prerequisite for CI. [Docker For Developers](docker-for-developers.md) adds that mechanism later; [Auth Api Service Patterns](../security/auth-api-service-patterns.md) explains service credentials, and [Microservices Vs Monolith](../architecture/microservices-vs-monolith.md) develops deployment compatibility.

## Integration, delivery, and deployment describe different practices

[Continuous integration](https://martinfowler.com/articles/continuousIntegration.html) combines frequent integration into a shared main line with fast feedback from automated build and verification. Running tests on isolated feature branches is valuable but does not establish that independently passing changes work together. The Git chapter's conflict-free broken merge demonstrates why the selected integrated revision matters.

[Continuous delivery](https://continuousdelivery.com/) is the capability to release changes safely and sustainably on demand. It does not mean merely deploying to staging, and it does not require a production release after every commit. A manual business decision can precede a repeatable deployment. Continuous deployment automates release of changes that satisfy the defined policy; documentation edits, failed candidates or changes outside the product's release scope need not all become production deployments.

A **workflow** responds to events and coordinates jobs. A **job** runs steps in a runner environment. Dependencies between jobs form an execution graph. Jobs may run concurrently when their inputs permit it. An **artifact** is an output intended to be retained or delivered: a package, binary, container image, site bundle or report. A **cache** reuses inputs or intermediate work for speed. A **gate** decides whether evidence meets a policy for a particular candidate.

A pipeline graph does not make every step idempotent. Re-running a pure calculation may reproduce a result; re-running an unguarded publication or migration may create another effect. Assign stable operation identities where appropriate, define what a retry means, and retain receipts or reconciliation paths for uncertain outcomes. See [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) before treating a failed job as proof that no external change occurred.

## Bind evidence to the candidate you intend to release

Record the selected source revision and repository, relevant build definition, toolchain/dependency inputs, artifact digest, producing run and intended checks. A mutable branch or tag name alone is insufficient to identify bytes. A commit identifies source history, but a build can also depend on environment, resolved packages, generated files and configuration. “Same source” therefore does not guarantee “same artifact.”

Prefer building a candidate once and promoting those exact bytes through relevant environments. Environment-specific configuration should have an explicit interface and its own identity. If a stage transforms the artifact, it produces a new subject whose verification needs to be tracked. Rebuilding for production and assuming equivalence requires stronger reproducibility evidence than matching a branch name.

```mermaid
flowchart LR
    S[Selected source and build definition] --> B[Controlled build]
    B --> A[Artifact identified by digest]
    A --> T[Checks bound to exact artifact]
    T --> P[Policy and environment decision]
    P --> D[Promote same bytes]
    D --> O[Observe health and retain receipt]
```

A digest detects a mismatch against an expected digest; it does not identify who supplied that expectation. If an attacker replaces both artifact and metadata, a perfectly computed checksum can agree with the malicious content. [SLSA build provenance](https://slsa.dev/spec/v1.2/build-provenance) describes build information and artifact subjects; [GitHub artifact attestations](https://docs.github.com/en/actions/concepts/security/artifact-attestations) provide signed claims. Verification still needs an intended producer identity, source/build constraints and a trust policy. A valid signature from the wrong workflow is not an approval to deploy.

The [local artifact model](examples/pipeline_artifact_lab.py) makes that distinction explicit. Its caller supplies already trusted evidence with source, builder, run, digest and successful-check names. The gate refuses mismatched identities, altered bytes and missing required checks. It does not authenticate that evidence or prove that a declared check ran. One test deliberately substitutes a payload and its matching forged record; the gate accepts it, demonstrating why external evidence authentication is necessary.

```mermaid
flowchart LR
    A[Artifact bytes] --> D[Check subject digest]
    E[Evidence record] --> D
    E --> V[Authenticate intended producer]
    T[Trusted identity and verification policy] --> V
    D --> G[Release gate]
    V --> G
    P[Expected source run and successful checks] --> G
    G --> R[Accept or refuse candidate]
```

The local model checks byte and field binding after its caller establishes trust. It does not implement the producer-authentication step in this diagram. Keeping that step visible prevents a matching checksum from being mistaken for a complete provenance policy.

## Start with a small check workflow

The following workflow checks this chapter's standard-library exercise. Save it under `.github/workflows/ci.yml` in a repository containing the linked example files. It has no deployment or upload step. The checkout action is pinned to the commit returned for its v6 tag by the [upstream repository reference](https://api.github.com/repos/actions/checkout/git/ref/tags/v6) on October 29, 2026; review and update pins deliberately rather than copying a mutable tag indefinitely.

```yaml
name: Artifact contract checks
on:
  push:
    branches: [main]
  pull_request:
  merge_group:
permissions:
  contents: read
concurrency:
  group: artifact-checks-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
jobs:
  contract-tests:
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803
        with:
          persist-credentials: false
      - name: Check artifact policy model
        run: python3 -m unittest discover -s 300-systems/devops/examples -p 'test_pipeline_artifact_lab.py' -v
      - name: Exercise exact-byte promotion
        run: python3 300-systems/devops/examples/pipeline_promotion_contract.py
```

[Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) defines triggers, permissions, timeouts and concurrency. This check-only example cancels superseded checks to reduce stale work. Applying the same cancellation policy to a production migration could interrupt an operation whose external effects persist. Keep deployment concurrency and interruption rules explicit instead of copying the policy across every job.

The [event documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) distinguishes PR merge references, PR head revisions and other trigger contexts. Know which revision a job checked out, and bind its evidence to that revision. A merge queue needs appropriate `merge_group` checks as explained in [Git Workflows](git-workflows.md). A required check also needs a deliberate policy for filtered paths, skipped jobs, cancellation and failures; a missing result is not automatically success.

The pinned [checkout documentation](https://raw.githubusercontent.com/actions/checkout/d23441a48e516b6c34aea4fa41551a30e30af803/README.md) defines credential persistence behavior. Full action pins improve dependency control but do not freeze the hosted runner image, Python patch version, external services or transitive tool downloads. This is a minimal check workflow, not a complete hermetic-build specification. Its YAML was locally checked with actionlint; its two commands were executed locally. No GitHub-hosted run is inferred from those checks.

## Jobs, matrices, and reusable workflows need explicit contracts

Parallelize independent checks when the runner and downstream resources can support them. A matrix can test declared operating systems, language versions or dependency configurations. The selected runner must actually use the matrix OS value, and the tool setup must use the selected version. Listing six combinations while running all jobs on one platform gives misleading coverage. Choose combinations from product support obligations rather than an obsolete runtime-version list.

Fail-fast behavior is a choice about feedback and resource use. Stopping sibling checks can save minutes, but can also hide independent failures useful for diagnosis. A final gate should distinguish succeeded, failed, skipped and cancelled required work. Do not convert a failed check into success with a broad exception handler or `continue-on-error` unless the policy explicitly treats that check as advisory.

Reusable workflows can centralize repeated behavior and controls. Their inputs, permissions, secrets and outputs are interfaces that need versioning and review. A parameter naming an environment should not let untrusted input select arbitrary privileged deployment targets. Prefer narrow inputs and explicit policy mapping. Keep evidence of which reusable definition ran when interpreting a release record.

Run cheap, relevant checks early, while retaining integration tests for behaviors a unit test cannot establish. Sharding can reduce elapsed time when work is balanced and independent, but introduces setup duplication and result aggregation. Measure queue time, setup, execution, upload and critical-path waits separately before concluding that more jobs will help. [Performance Optimization](../architecture/performance-optimization.md) supplies the measurement discipline.

## Caches accelerate work; artifacts carry release identity

[Dependency caching](https://docs.github.com/en/actions/using-workflows/caching-dependencies-to-speed-up-workflows) can reuse downloaded packages or build intermediates. Keys should reflect relevant platform, toolchain and dependency inputs. Restore prefixes are broader matches, so a hit is not proof that the inputs are correct or trusted. A lockfile constrains dependency selection; the package manager must still verify integrity and execute under the intended policy.

Cache misses should affect speed rather than correctness. Do not store credentials in caches, and inspect who can populate or read a cache in the relevant PR/fork context. GitHub's documentation explicitly warns about sensitive cache contents. Self-hosted runner caches and workspace leftovers can create additional cross-job trust paths. “It is cached” does not mean it was produced by the intended source or build.

[Workflow artifacts](https://docs.github.com/en/actions/using-workflows/storing-workflow-data-as-artifacts) have different retention and transfer purposes. A report, source bundle and release package are not interchangeable just because each was uploaded. Preserve subject identity and permissions, and verify the bytes actually consumed by the next stage. Current GitHub documentation says an upload/download digest mismatch produces a warning; do not assume that a warning is your fail-closed deployment gate. If refusal is required, implement and verify that policy explicitly.

The local promotion runner builds one deterministic fixture zipapp, copies its exact bytes into private staging and production directories, and executes each copy in a fresh Python process. It then modifies the production copy and verifies refusal against the original record. This proves the fixture's byte binding and execution behavior. It does not prove real-world reproducible builds, environment equivalence, atomic installation or a healthy service deployment.

## The runner executes code with a security boundary

A change can modify build scripts, dependencies, tests and workflow-controlled behavior. Treat execution of untrusted change code accordingly. [GitHub's security-hardening guidance](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions) covers action pinning, permissions and runner concerns. Restrict the job's token and credential scope, and separate verification from privileged release operations where their trust differs.

A private repository does not automatically make every contributor, dependency or compromised account safe. A self-hosted runner can retain state or reach internal services beyond the job's intended boundary. Hosted runners also require correct workflow permissions and input handling. Choose isolation, ephemeral execution where appropriate, network access and cleanup according to the code that can run and the resources it could reach. Public versus private visibility alone is not a complete runner-security policy.

Avoid interpolating untrusted PR text, branch names or similar fields directly into executable shell source. Passing a value through an environment variable can separate data from shell syntax when the command also quotes and handles that value correctly. Merely moving a secret into an environment variable does not protect it from the code being executed. Do not run untrusted PR code in a privileged trigger context simply because the desired report needs write access.

Stored secrets, short-lived tokens and workload identity solve different parts of authentication. [OIDC federation](https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect) can avoid duplicating long-lived cloud keys, but the cloud trust policy must restrict issuer, audience and relevant repository/workflow/environment claims. Permission to request an identity token is not permission to deploy to any resource. [Auth Oauth2 Oidc](../security/auth-oauth2-oidc.md) and [Auth Api Service Patterns](../security/auth-api-service-patterns.md) develop those distinctions.

## Release gates connect checks to environment conditions

An environment name alone does not require human approval. [Deployment environments and protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) have to be configured, and capability availability depends on the account/repository context. Verify the intended rules, reviewers, bypass permissions and credential scope. A workflow that says `environment: production` is not evidence that those controls exist.

Define a candidate identity and required evidence, then evaluate compatibility and operational conditions. Database expansion may need to precede a new reader; contraction may need to wait until old readers retire. An application rollback can fail against data already written in a new format. A canary or staged rollout needs observable success criteria, a decision owner and a response when evidence is inconclusive. A manual approval cannot substitute for those missing facts.

Keep deployment receipts and outcomes separate from command exit status where necessary. A timed-out client may leave the service updated. A retry may duplicate a publication or interrupt another deployment unless there is a stable release identity and appropriate serialization or reconciliation. Cancellation stops a workflow's local progress; it does not establish that the cloud or database undid completed work.

[Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md), [Cloud Databases Complete](../databases/cloud-databases-complete.md) and [Databases Backup Recovery](../databases/databases-backup-recovery.md) explain ambiguity, cutover and recovery in more depth. The exercise here is deliberately a local artifact contract, not a production release manager or rollback protocol.

## Quality gates need meaningful evidence and failure handling

Linting, static typing, unit tests, adapter contracts, security analysis, dependency review and secret detection answer different questions. A secret scanner can identify exposed material, but deletion of the text alone does not revoke a live credential. Static-analysis coverage depends on configured languages, extraction/build setup and rules. An action called “analyze” is not proof that a complete scan ran with the intended inputs.

Coverage is execution evidence, not a direct measure of assertion quality. Choose thresholds and exceptions according to critical behaviors, and retain examples that fail for the relevant reason. Treat flaky tests as defects in the product, fixture or execution environment to investigate. Re-running until green or deleting the failing test can erase useful evidence. Quarantine needs an owner, visible risk and a repair path.

Bundle-size or latency budgets need explicit units and populations. A cross-platform Python file-size check differs from a macOS-specific shell `stat` option on a Linux runner. Fix the actual check environment rather than assuming the YAML makes commands portable. A byte budget can guard artifact growth but cannot establish good responsiveness or correct behavior by itself.

## Measure the delivery system and choose tools by constraints

Track feedback delay, queue/setup time, reliable-check duration, reruns, deployment outcomes, repair work and infrastructure usage. [DORA's current guide](https://dora.dev/guides/dora-metrics/) uses five delivery metrics; it does not prescribe an eternal elite/low table for every service or establish universal multipliers from installing CI. Compare the actual service and process over time while preserving workload and outcome context.

Small projects can benefit from a modest automated check; a complex production release pipeline may not be justified for a disposable prototype. Begin with a repeatable build or test command and add controls that address actual delivery obligations. Team size alone does not decide whether automation is useful. Avoid optimizing pipeline minutes by removing the checks that establish the behavior you need.

[GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [GitLab CI/CD](https://docs.gitlab.com/ci/) and [Jenkins Pipeline](https://www.jenkins.io/doc/book/pipeline/) provide different integration and operation contexts. Evaluate repository fit, event and identity semantics, runner isolation, artifact/evidence retention, review controls, extensibility and the team's operating capacity. Pricing, entitlements and integration behavior need direct current verification for the intended installation. An arbitrary star rating or a generic “enterprise only” label does not select a trustworthy delivery design.

## Run and extend the local artifact exercise

```bash
python3 -m unittest discover -s 300-systems/devops/examples -p 'test_pipeline_artifact_lab.py' -v
python3 300-systems/devops/examples/pipeline_promotion_contract.py
```

The fourteen model tests cover deterministic fixture inputs, distinct artifacts from changed inputs, exact evidence binding, altered bytes, source/builder/run mismatch, missing or skipped required checks, empty policies, extra checks and forged evidence. The six separate runtime checks cover acceptance of the explicit fixture declaration, exact-byte copies and actual zipapp execution in both directories, and refusal after alteration. All data is temporary; there is no account or cloud access.

For practice, identify the source revision, artifact subject and trusted producer of one real release. Explain what authenticates the record and what the gate refuses. Then trace a cache hit, a skipped required check, a rebuild between environments and a deployment timeout. For each case, state what evidence is missing and how the system should respond. Continue through [Docker For Developers](docker-for-developers.md), [Infrastructure As Code](infrastructure-as-code.md), [Gitops Argocd Flux](gitops-argocd-flux.md) and [Devops Incident Management](devops-incident-management.md) to connect this foundation to packaging, desired-state control and operations.
