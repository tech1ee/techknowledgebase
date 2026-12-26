---
title: "GitOps with Argo CD and Flux: Desired State, Promotion, and Recovery"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - gitops
  - argocd
  - flux
  - topic/kubernetes
  - type/concept
  - level/intermediate
related:
  - "devops-overview.md"
  - "kubernetes-basics.md"
  - "ci-cd-pipelines.md"
prerequisites:
  - "kubernetes-basics.md"
  - "ci-cd-pipelines.md"
  - "git-workflows.md"
---

# GitOps with Argo CD and Flux: Desired State, Promotion, and Recovery

A reviewed configuration change reaches Git, but the application is still serving the previous version. The repository may be correct while the controller cannot fetch it, rendering fails, admission refuses the objects or the new Pods fail readiness. GitOps makes these stages observable and repeatable through reconciliation; it does not turn a successful push into proof of a successful deployment.

Start with [Git Workflows](git-workflows.md) for commit identity and reviewed changes, [Ci Cd Pipelines](ci-cd-pipelines.md) for artifact evidence, and [Kubernetes Basics](kubernetes-basics.md) for controller behavior. This chapter follows one desired-state change through source selection, rendering, application and operational recovery. A runnable offline Git/Kustomize exercise makes source and rendered-object identities concrete before introducing controller-specific configuration.

## GitOps separates declaration, retrieval, and convergence

The primary [OpenGitOps principles](https://raw.githubusercontent.com/open-gitops/documents/main/PRINCIPLES.md) describe declarative desired state, versioned immutable storage, automatic pulling and continuous reconciliation. Git is a common versioned source. The important operational property is that an agent can retrieve an identified declaration and repeatedly attempt to reconcile it with observed state.

A branch is a moving reference. A commit identifies a particular repository state, but complete deployment inputs can include image tags, Helm dependencies, remote bases, values, secrets, controller settings and rendering tools. A commit containing `image: lesson:latest` does not freeze the image bytes behind that tag. Conversely, pinning an image digest does not freeze every configuration value or make that image trustworthy. Establish the identities and evidence required for the decision you are making.

```mermaid
flowchart LR
    S[Application source] --> B[Build and candidate evidence]
    B --> I[Image digest]
    I --> G[Reviewed environment declaration]
    G --> F[Controller fetches selected revision]
    F --> R[Render and policy checks]
    R --> A[Apply desired objects]
    A --> H[Observe health and user outcomes]
    H -. compare and reconcile .-> A
```

CI commonly builds and tests the candidate and proposes an update to the environment declaration. The deployment controller obtains the approved desired state and uses its own authority to apply it. This can reduce the need to give a build job broad cluster credentials, but the controller still needs credentials for private sources, registries or target clusters as applicable. Pulling changes where authority resides; it does not remove that authority or its attack surface.

Push-based delivery can also use declarative objects, scoped identities, audit records and drift detection. GitOps is useful because it organizes desired-state retrieval and reconciliation into a persistent control loop. Avoid choosing it through a caricature in which every alternative is unaudited and every pull controller is automatically secure.

## Render a specific source before discussing deployment

[Kustomize](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/) assembles and transforms Kubernetes configuration. Its local `kustomization.yaml` is a rendering instruction, distinct from Flux's Kubernetes resource named `Kustomization`. The [complete local fixture](examples/gitops-lab/base/kustomization.yaml) contains a Deployment and a generated ConfigMap. Its [production overlay](examples/gitops-lab/overlays/production/kustomization.yaml) is:

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: lesson-production
resources:
  - ../../base
replicas:
  - name: lesson
    count: 3
```

Render from the vault root with a compatible kubectl, without contacting a cluster:

```bash
kubectl kustomize 300-systems/devops/examples/gitops-lab/overlays/production
```

The output has the overlay's namespace and three desired replicas. The ConfigMap generator includes content in its generated name, and the Deployment's reference is rewritten to that name. Changing the message therefore changes both the generated ConfigMap name and the Pod template reference. In an appropriate applied Deployment, a template change can drive a rollout; rendering those objects alone does not execute one.

The [native exercise](examples/gitops_render_contract.py) copies the fixture to a private temporary Git repository. It renders the initial commit, changes configuration without committing, then commits and reverts the change. The uncommitted change alters the rendered objects while `HEAD` remains the same. This is a concrete reason to validate the exact submitted source rather than attach a commit ID to arbitrary working-directory output.

The revert creates another commit whose rendered objects equal the original objects. It does not move history backward. A second counterexample replaces the digest reference with `:latest`: rendering still succeeds, because Kustomize is not an image-immutability policy engine. A missing declared resource does refuse rendering. Each observation identifies a different contract: source identity, transformation behavior or input validity.

The image uses `example.invalid` deliberately; this is an offline rendering fixture, not an application to deploy. Install the PyYAML dependency from [requirements](examples/kubernetes-lab/requirements.txt), then run:

```bash
python3 300-systems/devops/examples/gitops_render_contract.py
```

All **14 actual checks** pass with Git2.52.0, kubectl1.37.0 and embedded Kustomize5.8.1. The private repository is removed, global/system Git configuration is excluded and no remote or Kubernetes API is used. The [execution record](../../900-system/_audits/gitops-render-checks-2026-10-29.json) separates these results from live controller, health and pruning behavior.

## Argo CD relates an Application to its source and destination

[Argo CD's architecture](https://argo-cd.readthedocs.io/en/stable/operator-manual/architecture/) separates API/UI access, repository rendering and application reconciliation. An [Application](https://argo-cd.readthedocs.io/en/stable/user-guide/application-specification/) describes the source, destination, project and synchronization policy. Helm and Kustomize are supported rendering approaches, but they do not make every input equivalent or every installation a Helm-managed release.

This source-reviewed configuration illustrates the relationship. The repository URL is a placeholder, and the `lesson` AppProject, destination namespace and installed controllers must exist under reviewed policies before use. The example is not an installation recipe:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: lesson
  namespace: argocd
spec:
  project: lesson
  source:
    repoURL: https://example.invalid/learning/gitops-manifests.git
    targetRevision: main
    path: apps/lesson/overlays/production
  destination:
    server: https://kubernetes.default.svc
    namespace: lesson-production
  syncPolicy:
    automated:
      enabled: true
      prune: false
      selfHeal: true
```

Here, `main` intentionally represents a moving desired-state stream. Review the revision Argo CD actually observed and the source parameters used for rendering; use a selected immutable revision when that is the release contract. [AppProjects](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/) constrain permitted sources, destinations and resource kinds. The default project begins permissively, so merely setting `project: default` is not evidence of tenant isolation. Project policy, Argo CD authorization and Kubernetes permissions all matter.

[Automated synchronization](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/) has several independent settings. Enabling automation does not by itself enable pruning. `selfHeal` enables correction of applicable live-state drift under the controller's documented behavior. `allowEmpty` changes protection around an empty desired resource set when pruning; it is not a general guarantee against deleting the wrong resource. Retry, comparison and reconciliation settings also affect what happens after a failure. The current docs explicitly distinguish unique revision/parameter combinations and failed attempts rather than promising an unlimited successful retry loop.

[Sync options](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-options/) can alter creation, apply and deletion behavior, sometimes with destructive consequences. [Diff customization](https://argo-cd.readthedocs.io/en/stable/user-guide/diffing/) can suppress comparison noise from fields legitimately managed elsewhere, but overly broad exclusions can also hide meaningful drift. Give each exclusion an owner and an explanation tied to a real field-management conflict.

## Flux composes source and reconciliation resources

Flux separates source acquisition from downstream work through its controllers. A [GitRepository](https://fluxcd.io/flux/components/source/gitrepositories/) selects a repository and revision and publishes an artifact. A Flux [Kustomization](https://fluxcd.io/flux/components/kustomize/kustomizations/) consumes that artifact, builds the selected path and reconciles resources. A [HelmRelease](https://fluxcd.io/flux/components/helm/helmreleases/) belongs to the Helm controller's release lifecycle, which has its own remediation and drift settings.

The corresponding source-reviewed Flux shape is shown below. As in the Argo CD illustration, the URL is a placeholder. The source/controller installation, target namespace, and appropriately bound `lesson-reconciler` ServiceAccount are prerequisites. Choose one reconciliation owner for a resource set; do not point both examples at the same objects and expect their writes to coordinate automatically.

```yaml
apiVersion: source.toolkit.fluxcd.io/v1
kind: GitRepository
metadata:
  name: lesson
  namespace: flux-system
spec:
  interval: 1m
  url: https://example.invalid/learning/gitops-manifests.git
  ref:
    branch: main
---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: lesson
  namespace: flux-system
spec:
  interval: 5m
  path: ./apps/lesson/overlays/production
  sourceRef:
    kind: GitRepository
    name: lesson
  targetNamespace: lesson-production
  serviceAccountName: lesson-reconciler
  prune: false
  wait: true
  timeout: 2m
```

The ServiceAccount reference scopes reconciliation through impersonation when configured with appropriate permissions; its name alone grants nothing. Source authentication is a separate concern. For [multi-tenancy](https://fluxcd.io/flux/installation/configuration/multitenancy/), also inspect cross-namespace reference settings, default controller identities and who can create or edit these resources. A shared cluster-admin controller acting on untrusted declarations is not made safe by a directory layout.

`wait` requests readiness checking for the applied resources, subject to the controller's supported health evaluation and timeout. `dependsOn` can hold one reconciliation behind another's readiness. Cycles can prevent progress, and a dependency's Ready condition may be weaker than the business invariant you need. Flux's Kustomization and HelmRelease conditions should be interpreted for the appropriate observed source revision and generation, rather than treated as timeless green badges.

The reviewed current HelmRelease API is `helm.toolkit.fluxcd.io/v2`; old `v2beta1` snippets and historical chart versions should not be copied as current setup guidance. [Image update automation](https://fluxcd.io/flux/guides/image-update/) can select image information and write changes back to Git. That adds another writer requiring credentials, policy and review. Automatically selecting a newer tag is not evidence that the candidate passed the tests or compatibility checks required for production.

## Promotion should preserve evidence and identify changed inputs

An environment promotion usually changes a declaration to refer to an already evaluated candidate. If production rebuilds from source rather than using the staged digest, the resulting bytes need their own evidence. If the digest stays the same but values, resources, migration settings or permissions change, those changes still need review. Promotion preserves selected evidence; it does not prove that every environment-dependent behavior is identical.

```mermaid
flowchart LR
    C[Evaluated candidate digest] --> S[Staging declaration and observed result]
    S --> P[Review production values and authority]
    P --> G[Commit production intent]
    G --> O[Observe selected revision and convergence]
    O --> U[Check user and data outcomes]
    U -. failure .-> R[Choose compatible recovery action]
    R --> N[New reviewed declaration or recovery operation]
```

A monorepo can make related source and deployment changes easier to review together. Separate repositories can support distinct ownership and release cadence. Neither layout automatically grants the intended permissions, ensures an atomic cross-repository change or prevents a compromised generator from producing dangerous objects. Put the review and write boundaries where the real operational ownership lies. Keep shared bases, environment overlays and cluster-level prerequisites understandable without forcing every reader through a giant generated YAML file.

[Argo CD sync waves and hooks](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/) or Flux dependencies can establish parts of an ordering relationship. They do not make a schema migration, application rollout and external publication one transaction. A hook that times out after committing a database operation can leave an ambiguous outcome. Apply the idempotency and recovery reasoning in [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) and the compatibility work in [Microservices Vs Monolith](../architecture/microservices-vs-monolith.md).

## Drift correction, pruning, and recovery need explicit ownership

A horizontal autoscaler, admission mutation or operator may legitimately manage fields also present in a repository. Decide which controller owns which fields. Repeatedly forcing every value back to Git can create a control-loop conflict instead of restoring a healthy system. Conversely, a dashboard edit that “fixes” a field may be reverted during the next reconciliation because the desired declaration still contains the old value.

Pruning deletes applicable tracked resources absent from the current desired set. It is not a database backup or a universal garbage collector for external assets. Flux documents resource inventory, prune exclusions and deletion-policy choices for the Kustomization itself; Argo CD has its own tracking and deletion controls. Treat removing a namespace, persistent claim, secret source or operator resource as an operational change with an explicit consequence. Test its actual retention and finalizer behavior before relying on it during recovery.

A Git revert is a new desired-state change. It can request older application objects but cannot undo customer writes, restore deleted data, reverse an external email or guarantee that an old binary understands a migrated schema. Argo CD's current automated-sync documentation also states that its rollback operation cannot be performed while automated sync is enabled. Choose a recovery procedure that coordinates automation, current state and compatibility; blindly issuing a rollback command can fight the active desired-state stream.

During an emergency, identify which source and controller will overwrite a manual change. A scoped suspension or altered sync policy can create space for an authorized intervention, but it also creates a divergence that must be recorded and resolved. Reintroducing the old declaration without that resolution can undo the repair. Connect the runbook to [Devops Incident Management](devops-incident-management.md) and retain the observed revision, errors and user impact.

## Secrets and health must survive the control-plane design

Do not commit plaintext credentials in Helm values or substitute base64 for secret management. Argo CD's [secret-management guidance](https://argo-cd.readthedocs.io/en/stable/operator-manual/secret-management/) warns that injecting secrets during manifest generation can expose them through generated-manifest caches and APIs. A secret controller, encrypted source or external provider changes the exposure paths and recovery obligations; none removes the need to protect the consumer.

Flux's [SOPS integration](https://fluxcd.io/flux/guides/mozilla-sops/) can decrypt protected configuration during reconciliation when the controller has the required key access. That makes key policy, workload identity, cache/log handling and disaster recovery part of the design. Keep encrypted data and key authority distinct, and test restores without assuming the original cluster's keys will remain available. [Kubernetes Advanced](kubernetes-advanced.md) develops the delivery and storage boundaries.

Finally, synchronization and health answer different questions. [Argo CD health evaluation](https://argo-cd.readthedocs.io/en/stable/operator-manual/health/) and Flux readiness checks interpret resource-specific signals. A Synced application can still be unhealthy; a healthy-looking resource can still serve incorrect results if its checks omit the relevant behavior. Observe reconciliation errors alongside latency, error rates, meaningful synthetic requests and data-integrity signals in [Observability](observability.md).

The primary documentation and release records were reviewed on October29,2026, including Argo CD3.5.6 and Flux2.10.0 release metadata. The examples illustrate current documented resource shapes; those controllers were not installed in the offline exercise. When extending the lesson to a disposable cluster, test permitted and refused authority, a broken render, unhealthy Pods, an intentional drift, a prune with retained data and a recovery after partial effects. Each result should identify the exact controller revision, selected source and boundary it actually establishes.
