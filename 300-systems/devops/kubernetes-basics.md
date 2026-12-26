---
title: "Kubernetes Foundations: Reconciliation, Pods, and Service Readiness"
created: 2025-11-24
modified: 2026-10-29
technical_review: 2026-10-29
lang: en
type: concept
status: published
tags:
  - topic/devops
  - devops/kubernetes
  - infrastructure/orchestration
  - containers/k8s
  - type/concept
  - level/beginner
related:
  - "docker-for-developers.md"
  - "infrastructure-as-code.md"
  - "ci-cd-pipelines.md"
  - "../networking/01-fundamentals/networking-overview.md"
prerequisites:
  - "docker-for-developers.md"
  - "infrastructure-as-code.md"
---

# Kubernetes Foundations: Reconciliation, Pods, and Service Readiness

A container runtime can start an application process. A larger system also needs to decide where processes run, how many instances should exist, which instances can receive requests and what happens after they fail. Kubernetes provides APIs and controllers for expressing and reconciling those decisions. It does not infer every application's recovery, scaling or availability requirements from an image.

Suppose a service should have two replicas. One process becomes unresponsive; another instance's configuration changes. The useful questions are which controller reacts, whether a container restarts or a Pod is replaced, when routing changes and which data survives. This chapter follows those boundaries using a real local cluster and an application with deliberately separate health controls.

Start with [Docker For Developers](docker-for-developers.md) for images, processes and storage, and [Infrastructure As Code](infrastructure-as-code.md) for desired state and observed outcomes. No cloud account is required for the local exercise. A one-node learning cluster demonstrates API and controller behavior; it cannot establish resilience to node loss or a production availability target.

## The control plane coordinates several independent loops

The [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/) include an API server, state storage, scheduling and controllers. The API server authenticates and authorizes requests and applies configured admission and validation behavior. Accepted objects provide a shared interface for desired configuration and observed status. Controllers watch relevant objects and attempt to move their part of the system toward the declared state.

The scheduler selects a suitable node for a Pod that needs placement, subject to declared constraints and available allocatable resources. A node's kubelet coordinates container execution and reports status through its runtime integration. Networking, DNS, storage and cloud integrations add other components. A single command's success does not imply that every controller, node and external system has completed the requested work.

```mermaid
flowchart LR
    U[Reviewed API request] --> A[API server and stored objects]
    A --> D[Deployment and ReplicaSet controllers]
    D --> P[Pod objects]
    P --> S[Scheduler selects a node]
    S --> K[Kubelet and container runtime]
    K --> O[Observed status and probe results]
    O --> A
```

Reconciliation is eventual work under changing conditions. Desired replicas can exceed currently ready replicas because of scheduling constraints, image errors, failed probes or unavailable nodes. Controllers also have retry and observation delays. The goal of a desired-state API is to make that gap visible and manageable, rather than promise that it never exists.

For historical context, [Google's 2015 Borg paper](https://research.google/pubs/large-scale-cluster-management-at-google-with-borg/), by Abhishek Verma and colleagues, describes large-scale cluster-management experience. It is useful background on scheduling and operations, not evidence that a particular Kubernetes manifest inherits every property of Google's internal systems.

## Pod identity, process lifetime, and ownership

A [Pod](https://kubernetes.io/docs/concepts/workloads/pods/) groups containers that need shared placement and a closely related lifecycle. Its containers share a network context, including a Pod IP and port space. They can share declared volumes, but do not automatically share every file in their separate container filesystems. A sidecar belongs in that boundary when its coupling to the application justifies it.

A Pod has an object UID. A container can restart while the Pod keeps that UID. Replacing the Pod creates a new object with a different UID, even if a controller gives it a related name. A process is not picked up and moved intact to another node. Node failure and eviction can lead to replacement work when ownership, controller policy, storage and scheduling allow it. The [Pod lifecycle documentation](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) describes these distinctions.

A [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) manages ReplicaSets for a Pod template. A [ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) maintains its selected Pod population under the applicable ownership rules. The local experiment inspects the actual owner references: the Pod's controller is a ReplicaSet, whose controller is the Deployment. Matching a label is not a license for arbitrary controllers to take over every already-owned Pod.

```mermaid
flowchart TB
    D[Deployment] --> R[ReplicaSet]
    R --> A[Pod UID A]
    R --> B[Pod UID B]
    A --> C[Container may restart within UID A]
    A -. Pod removed .-> N[Replacement Pod UID C]
```

Avoid overlapping controller selectors unless you understand the ownership consequences. Labels are selectors and organization metadata, not private capabilities. A standalone Pod can be useful for a bounded diagnostic or learning task, but does not acquire a Deployment's replacement behavior merely because it looks similar. Choose the owner for the workload: Deployment for suitable interchangeable replicas, [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) for stable identity/storage relationships, or [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) for completion-oriented work. Those controllers do not themselves supply database replication or exactly-once external effects.

## A complete local workload, with small views of its important parts

The [workload file](examples/kubernetes-lab/workload.yaml) contains a ConfigMap, a two-replica Deployment and a ClusterIP Service. The [application](examples/kubernetes-lab/app.py) reports identity and configuration and has separate readiness and liveness endpoints. Its unauthenticated `/control/*` routes exist only to inject failures into this private lab. They are not an application interface to publish in production.

The Deployment uses a preloaded local image, matching labels, explicit resource settings and a non-root security context. It has a startup probe, readiness probe and liveness probe with different jobs. A projected ConfigMap supplies a file and an environment variable; an `emptyDir` supplies temporary data. The complete file is the runnable source, so the surrounding explanations do not depend on filling in an incomplete manifest.

This is the complete Service from that file:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: lesson
spec:
  selector:
    app: lesson
  ports:
    - port: 80
      targetPort: http
  type: ClusterIP
```

The selector identifies the intended Pod labels in that namespace. The named target port `http` refers to the container's declared port name, which is 8000 in the fixture. The application still has to listen on that socket; a `containerPort` declaration does not start a server or publish a host port. Likewise, image metadata such as Docker `EXPOSE` is not a Kubernetes routing policy.

## A Service is a routing abstraction, not application readiness itself

A [Service](https://kubernetes.io/docs/concepts/services-networking/service/) provides stable addressing and service discovery under its configured type and implementation. For a selector-based Service, controllers maintain [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) describing candidate addresses and conditions. A selected Pod can remain represented with a non-ready condition; “unready” need not mean the address vanishes from every API object.

In the local experiment, two ready targets initially exist. Making one application fail readiness leaves one ready target, and an actual Service HTTP request reaches that remaining target. This is a controlled observation, not a load-balancing benchmark. Readiness is routing input rather than a firewall: direct Pod access, existing connections, propagation delays and endpoint-consumer behavior still matter.

Within the chosen cluster's DNS configuration, a Service can be reached by a short name in its own namespace or by a qualified name from elsewhere. The native cross-namespace client uses `lesson.<namespace>.svc.cluster.local`; the cluster domain is configurable. A namespace is not automatically a network isolation boundary. [Kubernetes Advanced](kubernetes-advanced.md) explains the additional policy and data-plane requirements.

ClusterIP, NodePort and LoadBalancer express different access arrangements. A LoadBalancer Service requests the relevant integration; it does not guarantee that a local cluster has a controller or infrastructure capable of providing an external address. HTTP ingress and Gateway routing also require their corresponding implementation and configuration. Do not equate an accepted Service object with a reachable and authorized public application.

## Probes distinguish startup, readiness, and recovery actions

[Probe configuration](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) binds an observable check to a kubelet decision. A probe can use HTTP, TCP, exec or supported gRPC behavior under its own constraints. A TCP success establishes a listening endpoint, which may be weaker than useful application readiness. An exec probe needs an executable that actually exists in the image.

| Probe | Question being tested | Relevant failure behavior |
|---|---|---|
| Startup | Has this container completed the declared startup condition? | Startup checks gate the configured readiness/liveness checks until success; repeated failure can trigger a restart |
| Readiness | Should this instance receive the relevant traffic now? | Failure changes readiness; it does not itself restart the container |
| Liveness | Is restarting this container the intended response to this failure? | Repeated failure can trigger container termination and restart under the applicable policy |

The fixture demonstrates readiness failure without an increased restart count, then liveness failure with a container restart under the same Pod UID. A replacement process starts with fresh in-memory health flags. Its explicit SIGTERM handler closes the server, which lets the experiment inspect graceful termination rather than relying on a forced kill after the grace period.

A Pod can be Running without being Ready. Without a liveness probe, Kubernetes can still observe that a process exited, but it cannot infer every kind of application deadlock from that observation. Liveness checks also need care: restarting every instance because one remote dependency is temporarily unavailable can amplify a dependency incident. Prefer a check whose failure justifies the configured action, and account for startup duration and temporary resource contention.

Request draining, connection termination, background work and external effects remain application and delivery concerns. A rollout or restart does not cancel a previously accepted payment or make an acknowledged queue item reappear safely. [Architecture Resilience Patterns](../architecture/architecture-resilience-patterns.md) and [Distributed Transactions 2Pc Saga](../architecture/distributed-transactions-2pc-saga.md) connect those outcomes to deadlines, retries and recovery.

## Requests, limits, and scheduling describe different constraints

[Resource requests and limits](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) influence placement, allocation and enforcement through different mechanisms. The scheduler accounts for requests against a node's allocatable resources and other constraints. A request is not a promise of end-to-end application latency or a guarantee that every required external resource is available.

CPU is expressed in CPU units; `250m` is a quarter of one CPU unit. Memory quantities can use binary units such as `Mi` or decimal units such as `M`, which are not interchangeable. CPU limits commonly lead to throttling. Memory enforcement can lead to OOM termination under the kernel's behavior; an instantaneous usage threshold is not a universal deterministic kill rule. Application memory estimates and headroom still matter.

The experiment requests 1,000 CPU units for a separate Pod on a small node. The object is accepted, but scheduling remains Pending with an Unschedulable condition. This separates schema admission from available placement. [Scheduling rules](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) can impose additional requirements involving labels, affinity, taints, topology and storage. Examine the scheduling reason instead of assuming that a Pending Pod needs a process restart.

Kubernetes does not automatically scale every Deployment when traffic grows. [Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) needs a configured policy and suitable metrics. [Node autoscaling](https://kubernetes.io/docs/concepts/cluster-administration/node-autoscaling/) is another integration that addresses node capacity under its rules. More replicas can remain Pending, and more nodes do not necessarily remove a database or external-service bottleneck. Neither autoscaler is exercised by the local lab.

## Rollouts manage templates under available capacity

Changing a Deployment's Pod template can create a new ReplicaSet and a rollout. Scaling its replica count is a different operation. For RollingUpdate, `maxSurge` and `maxUnavailable` constrain the rollout's intended progression; they are not a guarantee that external failures, bad readiness criteria or application incompatibility cannot cause an outage.

The fixture sets surge to one and unavailable to zero, then requests a nonexistent locally preloaded image. The controlled rollout fails to make progress while the two old ready replicas remain usable. Once its progress deadline is exceeded, the Deployment reports that condition. The template still names the failing image: Kubernetes has not automatically performed a rollback. An explicit undo restores the earlier working template in the experiment.

That undo does not restore database contents, revert an external publication or validate a protocol downgrade. A successful rollout status also says little about business correctness if the probe is too weak. [Ci Cd Pipelines](ci-cd-pipelines.md) and [Microservices Vs Monolith](../architecture/microservices-vs-monolith.md) explain candidate identity, old/new compatibility and operational decisions beyond the controller's replica accounting.

For availability planning, also distinguish voluntary eviction from other disruption. A PodDisruptionBudget constrains applicable eviction requests rather than every direct deletion, rollout action or involuntary failure. The advanced experiment demonstrates both a refused eviction and a successful direct Pod deletion. Replica count alone does not establish independent failure domains or a restore capability.

## Configuration and storage have separate update lifecycles

A [ConfigMap](https://kubernetes.io/docs/concepts/configuration/configmap/) can supply environment values or mounted content. An existing process's environment does not automatically change when the object changes. A normal projected file can update eventually, but the application must read or reload it appropriately; update timing and mount details matter. A `subPath` mount has different update behavior and should not be assumed to behave like a normal projection.

The native test changes the message from v1 to v2. The projected file eventually reports v2 while the existing environment still says v1, and the Pod UIDs remain unchanged. A newly created Pod reads v2 into its environment. This is why changing configuration and changing a Deployment template are different events. An application that caches a configuration file once at startup can still need a restart or a deliberate reload mechanism.

A [Secret](https://kubernetes.io/docs/concepts/configuration/secret/) represents sensitive configuration, with different policy expectations. Base64 in the API's `data` representation is reversible encoding. It is not a substitute for authorization, protected storage or credential rotation. The advanced chapter separates API permissions, workload exposure and optional encryption at rest, using fake data in the native checks.

[Volumes](https://kubernetes.io/docs/concepts/storage/volumes/) also have distinct lifetimes. The fixture's `emptyDir` retains a marker across a container restart in the same Pod, but a replacement Pod gets a new empty directory. Persistent volumes can outlive a particular Pod, subject to their ownership, access mode and retention behavior. They do not automatically provide backup, application consistency or replication. [Databases Backup Recovery](../databases/databases-backup-recovery.md) develops those stronger data guarantees.

## Diagnose the boundary that has not converged

Start with the intended context and namespace, then inspect the desired workload, Pod conditions, container state and ownership. A waiting container with an image error differs from an unscheduled Pod; a Running-but-unready instance differs from both. Events and previous-container logs can explain a recent transition, but are observations with retention limits rather than a permanent audit trail.

For an explicitly selected learning context, useful scoped commands include:

```bash
kubectl --kubeconfig "$KUBECONFIG" --context "$LAB_CONTEXT" -n "$LAB_NAMESPACE" get deployments,pods,services,endpointslices
kubectl --kubeconfig "$KUBECONFIG" --context "$LAB_CONTEXT" -n "$LAB_NAMESPACE" describe pod "$POD_NAME"
kubectl --kubeconfig "$KUBECONFIG" --context "$LAB_CONTEXT" -n "$LAB_NAMESPACE" logs "$POD_NAME" --previous
```

`--previous` is useful when a prior container instance exists; it is not guaranteed to have data for a never-restarted container. Inspect API error and condition details before deleting anything. Restarting a workload can destroy evidence or repeat external work, and dumping an object through the API is not the same as reading its raw stored bytes from etcd.

## Reproduce the learning experiment

Use an explicitly owned local Docker engine and a separate kind cluster. Install a compatible kubectl and [kind](https://kind.sigs.k8s.io/docs/user/quick-start/) from their intended sources; the linked Python runner uses the pinned PyYAML dependency in [requirements](examples/kubernetes-lab/requirements.txt). The review used kind 0.33.0, a release-pinned Kubernetes 1.37.0 node image and a matching kubectl client.

The [native runner](examples/kubernetes_runtime_contract.py) requires a private kubeconfig, an owned `kind-tech-kube-*` context and a preloaded image built from the linked [Dockerfile](examples/kubernetes-lab/Dockerfile). It generates a unique namespace and validates the complete manifests against the server. It also runs the advanced policy/API experiments described in the next chapter. It does not use a global kubeconfig or create cloud infrastructure.

For an already owned Docker context, the preparation sequence below creates a uniquely named cluster and preloads the application. Run from the vault root after setting `LAB_DOCKER_CONTEXT` to that engine's context. The temporary directory holds both the private kubeconfig and Python environment. The pinned node and Python base digests identify the artifacts used in this review; another architecture or release requires a compatible, independently verified selection.

```bash
: "${LAB_DOCKER_CONTEXT:?Set an explicitly owned local Docker context}"
export DOCKER_CONTEXT="$LAB_DOCKER_CONTEXT"
export KIND_EXPERIMENTAL_PROVIDER=docker
export BUILDX_BUILDER="$LAB_DOCKER_CONTEXT"
LAB_WORK=$(mktemp -d)
LAB_CLUSTER="tech-kube-$(python3 -c 'import uuid; print(uuid.uuid4().hex[:8])')"
export KUBECONFIG="$LAB_WORK/kubeconfig"
LAB_CONTEXT="kind-$LAB_CLUSTER"
LAB_IMAGE="$LAB_CLUSTER:app"
python3 -m venv "$LAB_WORK/venv"
"$LAB_WORK/venv/bin/pip" install -r 300-systems/devops/examples/kubernetes-lab/requirements.txt
kind create cluster --name "$LAB_CLUSTER" --kubeconfig "$KUBECONFIG" --image kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5 --wait 120s
docker --context "$LAB_DOCKER_CONTEXT" build --build-arg BASE=python@sha256:cd89c30eda26ee911a4611b18680086e0ea42e6f5f8cbe653d07fa7958c9cec8 -t "$LAB_IMAGE" 300-systems/devops/examples/kubernetes-lab
kind load docker-image "$LAB_IMAGE" --name "$LAB_CLUSTER"
```

Invoke the runner with that environment's Python:

```bash
"$LAB_WORK/venv/bin/python" 300-systems/devops/examples/kubernetes_runtime_contract.py --kubeconfig "$KUBECONFIG" --context "$LAB_CONTEXT" --image "$LAB_IMAGE"
```

The runner cleans up its generated namespaces and owned CRD. Remove the cluster afterward with `kind delete cluster --name "$LAB_CLUSTER" --kubeconfig "$KUBECONFIG"`, then remove the uniquely tagged application image and temporary directory when no longer needed. Keep the private context and directory paths available until cleanup succeeds. If preparation or a check fails, inspect the owned cluster before removing it; do not substitute a global context or broad Docker prune.

The local results establish the tested one-node workload, API, routing and lifecycle behavior. They do not demonstrate node-failure recovery, high availability, cloud load balancers, network-policy enforcement, production storage or real operator installation. The control routes, fake Secret and disposable data are learning instruments. Remove the owned cluster and its temporary credentials when finished, while preserving other contexts and resources.

As practice, predict which identity and data survive a container restart versus Pod replacement. Explain why an API-accepted Pod can stay Pending, why readiness changes routing without being a security boundary, and why a failed rollout needs an explicit operational response. Continue to [Kubernetes Advanced](kubernetes-advanced.md), [Gitops Argocd Flux](gitops-argocd-flux.md), [Observability](observability.md) and [Devops Incident Management](devops-incident-management.md) to connect those foundations to policy, reconciliation ownership and operations.
