---
title: "Kubernetes Policy and Operators: Authority, Isolation, and Reconciliation"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - topic/kubernetes
  - rbac
  - topic/security
  - operators
  - type/concept
  - level/advanced
related:
  - "kubernetes-basics.md"
  - "devops-overview.md"
  - "../security/security-overview.md"
prerequisites:
  - "kubernetes-basics.md"
  - "docker-for-developers.md"
  - "infrastructure-as-code.md"
---

# Kubernetes Policy and Operators: Authority, Isolation, and Reconciliation

A team has deployed two healthy replicas and wants to give a support tool access to configuration, restrict incoming traffic and automate application maintenance. These are three different control problems. The support tool needs an identity with bounded API permissions. Network traffic needs an enforced connectivity policy. Maintenance needs a controller that understands application state and failures. A namespace name or an accepted manifest cannot establish all three properties.

This chapter builds on the object identities, probes and controller ownership in [Kubernetes Basics](kubernetes-basics.md). It follows a request from identity through API policy, then follows application traffic and custom reconciliation. The accompanying [native runner](examples/kubernetes_runtime_contract.py) executes real API, admission, authorization and controller experiments in an owned one-node cluster. It deliberately distinguishes those experiments from network-policy enforcement and a continuously running operator.

## Identify the boundary before choosing a policy

[Admission controllers](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/) operate on applicable API requests after authentication and authorization. Configured admission can mutate or reject an object before persistence. Schema validation provides another constraint on accepted object shapes and values. Neither step proves that the declared application is healthy or that a network implementation enforces every desired connection rule.

```mermaid
flowchart TB
    I[Credential and authenticated identity] --> R[API authorization]
    R --> A[Admission and validation]
    A --> O[Stored object]
    O --> C[Controllers and node execution]
    P[Application packet] --> N[Network implementation and policy]
    N --> W[Selected workload endpoint]
```

An API permission to create Pods can confer much more practical authority than its verb suggests. A Pod may mount available Secrets, use a ServiceAccount or access resources exposed to its node. Review the capabilities that a permitted object can exercise, alongside the direct API permission. For general identity and least-privilege reasoning, continue to [Security Overview](../security/security-overview.md).

## RBAC grants actions to identities within a scope

Kubernetes [role-based access control](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) connects subjects to permission rules through bindings. A rule identifies API groups, resources and verbs; optional resource names narrow some operations. A Role defines permissions within a namespace. A ClusterRole is cluster-scoped as an object, but a RoleBinding can use its rules within the binding's namespace. A ClusterRoleBinding grants the referenced ClusterRole's applicable permissions across the cluster. The word “ClusterRole” alone does not tell you where a particular binding grants access.

RBAC rules are additive grants. There is no RBAC deny rule that cancels a permission granted by another binding. If a supposedly restricted reader can obtain Secrets, removing a single grant may leave another role, group membership or authorization mechanism permitting the action. Inspect the effective identity and full authorization configuration rather than reading one YAML file in isolation.

The lab creates a ServiceAccount named `reader`, a Role permitting `get` on ConfigMaps and a RoleBinding in its private namespace. The API authorization review answers yes for ConfigMaps and no for Secrets. These checks use the administrator's permitted impersonation facility; they test effective authorization for that named subject, not token issuance, audience validation or an application login flow.

A ServiceAccount supplies a workload identity. Whether a Pod receives a token, which audience the token targets, its expiry and rotation, and the API permissions granted to that identity are separate questions. Applications that do not need the Kubernetes API can set `automountServiceAccountToken: false`, as the lab workload does. Applications that need it should use the supported [ServiceAccount token mechanisms](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) and limited bindings, rather than copying a broad administrator kubeconfig into the image.

Built-in roles are starting points to inspect, not universal job descriptions. The documented `view` role omits Secret access and RBAC objects; extension mechanisms can add permissions for other resource types. The `edit` role can access Secrets and run Pods as ServiceAccounts in its namespace, which can enable additional authority. A namespace administrator and a cluster administrator also have very different scopes. A cluster-wide Secret reader is not a harmless substitute for an application-specific configuration reader.

A useful review exercise is to trace one concrete operation: which principal asks to read which named configuration in which namespace, through which credential and binding? Then change one condition. Moving the object to another namespace, using another ServiceAccount or adding a second binding should produce an explainable authorization result. This makes permissions a system behavior rather than a table of role names.

## Namespace organization and traffic isolation are different

A [namespace](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) scopes many API objects and supports organizing policy and quotas. It does not automatically create a firewall around its Pods, and some resources remain cluster-scoped. In the default local test network, a client in a second namespace successfully calls the lesson Service through its cluster DNS name. This is a counterexample to the claim that namespaces alone isolate tenants.

[NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) describes supported Pod-level connectivity rules. Enforcement requires a network implementation that supports the API. A policy object can be accepted and stored even when the installation does not enforce its intended traffic restrictions. The lab therefore validates the following complete illustration through API dry-run only; it does not install an enforcing implementation or count a connectivity refusal as tested.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: frontend-to-lesson
spec:
  podSelector:
    matchLabels:
      app: lesson
  policyTypes: [Ingress]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: lesson-front
          podSelector:
            matchLabels:
              role: frontend
      ports:
        - protocol: TCP
          port: 8000
```

The top-level Pod selector chooses destination Pods in the policy's own namespace. Within the single `from` peer, the namespace and Pod selectors combine: the source must be a `role: frontend` Pod in the selected namespace. Splitting these selectors into two separate peer entries would describe alternatives and permit a broader set of sources. That small indentation change alters the access relationship, not merely formatting.

Ingress and egress isolation are independent. A selected ingress policy changes the allowed incoming connections; it does not automatically isolate outgoing traffic. Policies selecting the same Pod contribute allowed traffic by union. A restrictive-looking policy cannot subtract access already allowed by another applicable policy. Where both source egress and destination ingress are isolated, both sides must allow the connection. Reply traffic and existing-connection behavior need to be understood through the documented semantics and chosen implementation.

A default-deny design needs an explicit dependency inventory. A DNS-dependent client may need access to the actual resolver over both UDP and TCP port 53; node-local DNS and installation-specific routing can change the relevant endpoint. Database, telemetry and external API traffic need their own decisions. Test allowed and refused paths from actual selected and unselected Pods, including namespace boundaries, DNS and the network implementation's handling of address translation. Standard NetworkPolicy is not a general application-layer authorization or portable domain-name firewall.

Selectors also depend on control over labels. If an untrusted principal can attach the trusted source label or create workloads in a trusted namespace, the traffic rule can cease to express the intended trust boundary. Networking, workload admission and API authorization therefore need to support the same ownership model.

## Secret representation, storage, and delivery each need protection

A Kubernetes [Secret](https://kubernetes.io/docs/concepts/configuration/secret/) is an API object for sensitive values. Its `data` field uses base64 representation, which is reversible encoding. The lab reads an explicitly public fixture value from the API and decodes it. That observation says nothing about encryption on disk, backup protection or permission to read a real credential.

Protect the complete delivery path. Limit API access and workload creation authority, configure and verify the cluster's [encryption-at-rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) policy where required, protect encryption keys and backups, and consider the node and process that ultimately consume the value. A process authorized to use a credential normally has some opportunity to expose it through logs, debug endpoints or an unsafe dependency. Putting the value in a Secret object does not make those paths disappear.

Environment delivery and mounted-file delivery also have different update behavior. An existing process's environment does not automatically change when the Secret object changes. A volume update and the application's decision to reload it are separate events; `subPath` mounts have additional update limitations. Rotation needs a tested sequence that includes the external system, Kubernetes delivery and consumers. Restarting all Pods without checking connection and credential overlap can turn rotation into an outage.

An external secret controller changes where the authoritative value comes from. [External Secrets Operator](https://external-secrets.io/latest/api/externalsecret/) describes a provider-backed resource that can populate a Kubernetes Secret, with refresh policies that affect when synchronization happens. The reviewed documentation uses `external-secrets.io/v1`; an old copied `v1beta1` example should not be presented as a timeless installation contract. Provider authentication, controller permissions, target Secret access and application reload still need independent design. Synchronization is not evidence that the value never exists in Kubernetes storage.

[Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets) instead supports storing an encrypted representation that its controller can decrypt into a Secret. Its documented strict, namespace-wide and cluster-wide scopes bind ciphertext differently; they are not interchangeable sharing policies. Controller private-key backup and recovery matter when restoring a cluster. Choosing between these approaches depends on the authority, distribution and recovery requirements, rather than an invented company-size threshold. Neither product was installed in the local exercise.

## Admission policy and disruption budgets constrain specific actions

[Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) define profiles of Pod security restrictions. [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) can enforce, audit or warn using namespace labels and a selected policy version. These modes have different effects: a warning is not a refusal. Pinning a version makes the intended profile explicit, but requires reviewing it during upgrades.

The lab namespace enforces `restricted` at `v1.37`. A server dry-run rejects a privileged Pod. Another Pod with the required restrictions and a writable root filesystem passes. This is intentional evidence: `readOnlyRootFilesystem` is a useful additional control, but it is not mandated by the documented Restricted profile. The main workload chooses a read-only root and declared writable volumes for its own application contract. Policy compliance still does not establish freedom from application vulnerabilities or full hostile-tenant isolation.

A [PodDisruptionBudget](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) limits applicable voluntary disruptions through the eviction mechanism. With two healthy replicas and `minAvailable: 2`, the lab's eviction request is refused. A direct Pod deletion still succeeds, and the Deployment replaces the Pod. Involuntary node failures are not prevented by a budget, and workload rolling updates are governed by their own controller behavior rather than universally blocked by a PDB.

This distinction matters during maintenance. A budget can make a drain wait for available capacity, but cannot create another node, repair a broken readiness probe or save an application whose replicas share one failure domain. Readiness definitions, placement, spare capacity and application recovery belong in the availability argument. The budget is one constraint in that argument.

## A custom API does not implement its own behavior

A [CustomResourceDefinition](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/) registers a custom resource type, including its schema, versions and subresources. It does not by itself install a reconciliation algorithm. The lab creates a deliberately owned `learning.example` API group, rather than defining a lookalike type under a real operator's group. The [complete CRD](examples/kubernetes-lab/crd.yaml) accepts objects such as:

```yaml
apiVersion: learning.example/v1
kind: LessonConfig
metadata:
  name: render
spec:
  message: one
```

Creating that object produces no application ConfigMap until the lab calls its reconciliation function. The schema independently rejects an invalid `spec.replicas: 0`. Schema acceptance and operational effects are therefore visibly separate. The schema's replica field is only a validation/defaulting illustration; this small reconciler renders the message and does not claim to scale a workload.

```mermaid
flowchart LR
    S[CRD schema admits custom object] --> I[Desired message and generation]
    I --> R[Explicit reconcile call]
    R --> C[Owned child ConfigMap]
    R --> T[Status records observed generation]
    C -. observed state informs next pass .-> R
    I -. owner UID permits child cleanup .-> C
```

The one-shot reconciler reads the current custom object, refuses to take over an existing foreign child, applies the desired ConfigMap and updates status through the status subresource. Repeating the call preserves the child's UID and desired data. After changing the requested message, another explicit pass updates the child and its `observedGeneration`. That generation records which desired revision the controller reports processing; the field's presence alone is not independent proof of application health.

[Server-side apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/) tracks field ownership for cooperating managers. The lab gives another manager a conflicting message and observes a conflict refusal. Forcing ownership would be a deliberate takeover, not a routine cure for every conflict. Ownership policy must also cover deletion: the owner reference allows Kubernetes garbage collection to remove the lab child when its parent is deleted. Resources outside Kubernetes do not automatically acquire that cleanup behavior.

## An operator must encode recovery knowledge

The [operator pattern](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) applies controllers to application-specific operations. The lab function is a small step toward understanding that pattern, not an installed resilient operator. It runs under the lab's administrator context and only when called. A real implementation needs appropriately scoped credentials, watches or other triggers, retries, conflict handling, convergence after restart and useful status when progress fails. [Kubebuilder's architecture](https://book.kubebuilder.io/architecture) provides a framework-oriented route into those components.

External effects make the recovery problem harder. Creating a database backup can succeed before its status update fails. A retry must identify and reconcile the prior operation rather than blindly create another expensive artifact. [Finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) can keep a resource pending deletion while a controller performs cleanup, but an unavailable controller or failed cleanup can leave deletion stuck. Removing the finalizer manually can abandon the very resource it was meant to protect. Connect this reasoning to [Infrastructure As Code](infrastructure-as-code.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) for ownership, observations and recoverable multi-step effects.

Evaluate an operator through demonstrated workflows: installation, supported upgrades, interrupted reconciliation, backup creation and verified restore, credential rotation, partial external failure and deletion. Leader election can coordinate active replicas of a controller; it does not alone make external actions exactly once. A maturity label or a list of dashboards does not certify these behaviors for your version and environment.

Real operators also have distinct API contracts. [cert-manager's Certificate resource](https://cert-manager.io/docs/usage/certificate/) describes certificate intent, while its installed controllers and issuers perform issuance and renewal. The [Prometheus Operator](https://prometheus-operator.dev/docs/developer/getting-started/) uses monitoring resources whose discovery depends on configured selectors and a working deployment. Installing a CRD or writing a ServiceMonitor does not establish that metrics are being scraped, retained or alerted on. Follow each product's compatible release and actual installation configuration instead of mixing unrelated example manifests.

## Use observed behavior to explain the system

The shared runner passes **36 native checks** on Kubernetes client and server `v1.37.0` in kind `v0.33.0`. The [execution record](../../900-system/_audits/kubernetes-workload-checks-2026-10-29.json) separates workload lifecycle results from authorization review, admission refusal, PDB behavior, custom schema validation, apply conflicts and garbage collection. The one-node environment does not test node-loss resilience, a cloud load balancer, NetworkPolicy enforcement, encryption at rest or an external secret provider.

To extend the lesson, first predict an outcome and identify the mechanism responsible. Then collect both a permitted example and a refusal or failure case. A manifest accepted by the API, a controller reporting a processed generation and a successful user request are different observations. Relating them explicitly is what turns a collection of Kubernetes objects into an explainable application platform.
