---
title: "Kubernetes Networking: Pod Identity, Services, DNS, Policy, and Traffic Ownership"
created: 2025-01-15
modified: 2026-10-30
technical_review: 2026-10-30
type: deep-dive
status: published
lang: en
tags:
  - topic/networking
  - topic/kubernetes
  - k8s
  - cni
  - service-mesh
  - topic/devops
  - type/deep-dive
  - level/advanced
related:
  - "os-networking.md"
  - "network-docker-deep-dive.md"
  - "network-cloud-modern.md"
  - "../04-operations/network-observability.md"
  - "../../devops/kubernetes-basics.md"
  - "../../devops/kubernetes-advanced.md"
prerequisites:
  - "../01-fundamentals/network-ip-routing.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "os-networking.md"
  - "../../devops/kubernetes-basics.md"
difficulty: 8
---

# Kubernetes Networking: Pod Identity, Services, DNS, Policy, and Traffic Ownership

An application can resolve a Service name while that Service has no usable endpoints. A Pod can become unready while an existing connection continues to reach it. A NetworkPolicy can be accepted by the API while the installed network implementation leaves traffic flowing. These outcomes are consistent because naming, endpoint selection, connection state and policy enforcement are separate mechanisms with separate convergence times.

This chapter follows one client request through those mechanisms. It builds on [Network Ip Routing](../01-fundamentals/network-ip-routing.md), [Network Transport Layer](../01-fundamentals/network-transport-layer.md) and [Os Networking](os-networking.md), then connects the workload model in [Kubernetes Basics](../../devops/kubernetes-basics.md) to actual traffic. [Network Docker Deep Dive](network-docker-deep-dive.md) provides useful Linux/container prerequisites, but Kubernetes networking is not defined as Docker bridge networking with extra names. Its runtime, Pod network implementation, Service dataplane, DNS and external traffic controllers have distinct responsibilities.

Current primary documentation was checked on October 30, 2026. The [native exercise](../examples/kubernetes_network_contract.py) uses an owned one-node kind cluster with Kubernetes **1.37.0**. It tests local Pod/Service/EndpointSlice/DNS/HTTP behavior and an ingress-policy matrix with allowed and denied paths. It does not migrate a production CNI, test cross-node routing, establish general policy conformance, provision a cloud load balancer or certify a mesh. Those boundaries matter when translating a working local demonstration into deployment evidence.

## A Pod supplies a shared network context

For an ordinary Pod, containers share a network namespace, IP address context and port space. One container can reach another's loopback listener, and two processes cannot independently claim the same conflicting address/port merely because they live in different containers. The [Pod model](https://kubernetes.io/docs/concepts/workloads/pods/) describes this shared context. In the fixture, a sidecar reaches the application through `127.0.0.1`, and both containers report the same network namespace inode. Two separate fixture Pods receive distinct addresses.

Pod identity also has a lifecycle. A replacement Pod has a new UID even if a controller supplies a familiar name or the allocator later reuses an address. Restarting a container inside an existing Pod and replacing that Pod are different operations. A Pod IP is therefore a current endpoint, not durable application identity. A database connection pool, application session or authorization decision needs a suitable higher-level contract rather than treating an address as permanent proof of which workload it represents.

The [Kubernetes network model](https://kubernetes.io/docs/concepts/services-networking/) describes connectivity expected of Pod networking while allowing different implementations. It is useful to think of an ordinary Pod address as directly usable by other permitted Pods without users manually allocating host ports for every process. It is misleading to turn that into “all traffic everywhere is flat, unfiltered and never translated.” Service translation, external egress, host networking, policy and implementation-specific paths introduce other behavior. Dual-stack Pods can have addresses from both families; `hostNetwork` changes the normal relationship to the node stack.

The fixture's client runs in a separate Kubernetes Namespace and reaches a direct Pod address. That demonstrates why Namespace objects alone are not packet firewalls. An RBAC grant controls API actions; it does not by itself deny a TCP request to an application. Network restrictions need an appropriate enforcing implementation, and application authentication still has its own role. [Auth Api Service Patterns](../../security/auth-api-service-patterns.md) connects workload reachability to authenticated service identity.

## Separate runtime networking from the Service dataplane

The container runtime participates in Pod sandbox setup and integrates network configuration with a plugin implementation. [CNI](https://www.cni.dev/docs/spec/) defines an interface between a runtime and network plugins, including configuration, results, version negotiation and operations for resource lifecycle. The currently published specification is **1.1.0**, so a frozen “CNI 1.0 means ADD/DEL/CHECK only” summary misses later lifecycle details. Consult the version actually supported by the runtime, configuration and plugins; not every implementation enables every optional operation identically.

CNI does not prescribe that every plugin must create exactly one veth/bridge/NAT topology, or that the plugin itself invents the sandbox's network namespace. IPAM can be a delegated component. Chained plugins can add functionality, but their order, result propagation and cleanup requirements form a contract. The [Kubernetes network-plugin documentation](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/) explains the runtime integration. Saying “kubelet calls CNI to create the Pod namespace” hides important ownership and recovery steps.

A Service implementation solves another problem: translating a Service abstraction into a usable traffic path to eligible endpoints. The traditional Linux implementation is kube-proxy, but other systems can provide the Service dataplane. DNS answers questions about names. EndpointSlice controllers publish target information. An Ingress or Gateway controller implements an external/application routing configuration. One product can supply several of these pieces, yet they remain different responsibilities to inspect during failure.

```mermaid
flowchart LR
    P[Pod sandbox and network plugin] --> A[Pod endpoints and routes]
    S[Service selector] --> E[EndpointSlice controller output]
    E --> D[Service dataplane]
    N[DNS implementation] -->|Service name resolution| C[Client destination]
    C --> D
    D --> A
    A --> L[Application listener and authorization]
```

This division prevents a common diagnostic shortcut. If direct Pod traffic fails, the Service selector is not the only candidate. If direct traffic works but the Service fails, inspect target selection, port resolution and dataplane state. If a Service IP works while its name does not, inspect resolver context and DNS delivery. A Pod being Running does not establish any of those outcomes, and an accepted configuration object does not prove a controller has implemented it.

## A Service selects endpoints, not container processes

A normal Service has a stable API identity and a ClusterIP for its lifetime. Its selector identifies eligible Pod labels; its ports describe the client-facing port and the target-port mapping. The controller reconciles selector matches into EndpointSlices, and the dataplane consumes those endpoint records. A selector does not authenticate the selected application, create its listener, or prove the target understands HTTP. The [Service reference](https://kubernetes.io/docs/concepts/services-networking/service/) defines these pieces.

The following is the exact Service JSON applied by the fixture. JSON is valid Kubernetes manifest input as well as a useful way to make names and values unambiguous. The application container declares a port named `http` with value 8000. Clients use Service port 80; the EndpointSlice port resolves the named target to 8000.

```json
{
  "apiVersion": "v1",
  "kind": "Service",
  "metadata": {"name": "lesson"},
  "spec": {
    "selector": {"app": "network-lesson"},
    "ports": [{"name": "http", "port": 80, "targetPort": "http"}]
  }
}
```

The fixture checks the actual returned ClusterIP, controller ownership of selector-derived EndpointSlices, resolved endpoint port, and HTTP identity received through the Service. These establish a working local path. They do not establish even per-request distribution, production capacity or application authorization. A persistent HTTP connection can send many requests through one selected backend; packet-level or connection-level dispatch does not automatically balance individual application operations.

A selector mismatch is instructive. The fixture changes the selector to a nonexistent application label, waits for endpoints to disappear, and confirms that the Service UID and ClusterIP remain unchanged. An EndpointSlice object can remain without any endpoint entries, so counting Slice objects is not a count of usable backends. DNS still returns the normal Service's ClusterIP. Restoring the correct selector restores HTTP through the same Service. “DNS works” therefore does not mean “the Service has a backend.” Likewise, a valid targetPort name must be declared and resolve to the listener expected by the selected Pods.

A Service without a selector needs separately managed endpoint information. It does not select all Pods by default. The fixture creates a selectorless Service, verifies no endpoints are synthesized, then supplies an explicitly owned `discovery.k8s.io/v1` EndpointSlice and reaches its declared Pod target. Such an integration requires endpoint ownership, validity, lifecycle and trust; an arbitrary address list is not proof of healthy backends. [EndpointSlice documentation](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) also explains why the legacy Endpoints API, deprecated since **1.33**, is no longer the preferred inspection/integration model.

## Readiness changes eligibility; draining is a larger protocol

Readiness expresses whether a workload should receive ordinary Service traffic under the configured mechanism. A failed readiness probe does not necessarily kill the process, close its listener or delete the Pod. [Probe semantics](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/) separate readiness from liveness and startup checks. Endpoint controllers and dataplanes then need time to observe and apply the changed state. An API read, DNS answer and connection attempt taken at different moments need not describe an instantaneous global snapshot.

The exercise opens an actual HTTP/1.1 connection through the Service, records the selected Pod, and leaves that socket open. It makes that Pod unready through a fixture-only control endpoint and waits until its normal Service endpoint is no longer ready. The next request on the retained socket still reaches the same Pod UID. A direct request to its Pod address also succeeds. Fresh Service connections in the controlled test go to the other ready endpoint. These are different contracts, not contradictory results.

```mermaid
flowchart LR
    R[Readiness becomes false] --> E[Controller updates endpoint eligibility]
    E --> D[Dataplane converges for new selection]
    D --> N[Fresh connection chooses eligible target]
    O[Existing connection to old target] --> A[May continue while application is alive]
    T[Application drain protocol] --> O
    T --> G[Stop admission finish or cancel owned work close by deadline]
```

A production drain therefore coordinates readiness, endpoint propagation, external load balancers/proxies, application admission, existing connections and termination deadlines. A long-running stream, upgraded connection or in-flight write needs its own finish/cancel/recovery behavior. Readiness alone is not proof that all callers have stopped. The native test demonstrates connection persistence; it does not certify a complete rollout or drain protocol. [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) and [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md) explain why cancelling a caller also does not roll back a completed remote effect.

EndpointSlice conditions add detail for ready, serving and terminating state. Their interpretation belongs to the consumer and feature behavior; do not flatten them into one universal “healthy” flag. `publishNotReadyAddresses` deliberately changes publication behavior for cases such as peer discovery. In the fixture, an ordinary headless Service's DNS converges to exclude the unready address, while a headless Service configured to publish not-ready addresses retains both. That option does not force the application to be useful or authorized.

## DNS answers depend on the Service form and caller context

A normal Service DNS name commonly resolves to its ClusterIP. A headless Service, declared with `clusterIP: None`, does not allocate that virtual IP; for the supported selector-backed case its DNS records expose endpoint addresses. [The DNS specification for Pods and Services](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) describes address and SRV records, readiness publication and naming conditions. A headless Service does not provide ordinary ClusterIP load balancing merely because clients use a familiar name.

The cluster DNS suffix is configurable. `cluster.local` is the default used by this fixture, not a suffix to hardcode into every product. A short name is interpreted through the calling Pod's search configuration and namespace context. Resolver options such as search domains and `ndots`, plus language/library caching, influence which questions are sent and when fresh records are observed. `dnsPolicy`, `dnsConfig`, host networking and node-local caches can change the actual path. Inspect the client's resolver configuration instead of assuming every request reaches the same CoreDNS instance directly.

The fixture compares actual address sets for normal and headless Services. An `ExternalName` Service then aliases the normal Service's DNS name: resolution reaches the existing ClusterIP, but the alias has no separately allocated ClusterIP or selector-derived EndpointSlice. ExternalName is DNS indirection, not a TCP reverse proxy. HTTP Host and TLS service identity remain the client's intended names unless explicitly changed by the application; aliasing an external name does not issue a matching certificate or rewrite protocol headers.

Stateful workload names need additional context. A headless Service plus appropriate workload hostname/subdomain configuration can supply stable per-Pod DNS identities; creating any headless Service does not automatically make `<arbitrary-pod-name>.<service>` a valid record. SRV records also depend on named ports and the documented record form. [CoreDNS's Kubernetes plugin](https://coredns.io/plugins/kubernetes/) explains its API watches, supported record modes and cache-related settings. Do not enable broad query logging or edit the shared Corefile merely to prove a lookup from one owned test Pod.

When diagnosing DNS, distinguish timeout from NXDOMAIN, NODATA, stale data and a successful answer to the wrong search-expanded question. An egress policy may block resolver traffic; a resolver may answer correctly while all application endpoints are unavailable. UDP and TCP DNS can both matter. Node-local caching or a managed resolver changes the peer/port policy required. The [DNS debugging guide](https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/) and [Network Dns Tls](../02-protocols/network-dns-tls.md) provide the corresponding observation and trust boundaries.

## Service types and traffic policies add distinct exposure paths

| Service form | Main behavior | A guarantee to avoid inferring |
|---|---|---|
| ClusterIP | A stable Service address for the configured lifetime | Reachable only by trusted identities, or always unreachable from outside |
| Headless | Endpoint discovery without an allocated ClusterIP | Built-in request balancing or universal per-Pod hostname records |
| NodePort | Node-address/port access under implementation and traffic policy | Reachability from every external network or address |
| LoadBalancer | Requests integration with a load-balancer implementation | An external address or working cloud path exists immediately |
| ExternalName | DNS aliasing | Application proxying, header rewrite or matching TLS identity |

The fixture creates a NodePort and reaches it from the owned in-cluster client through the node's internal address. This proves that local path, not public exposure from the laptop, LAN or Internet. It also creates a LoadBalancer Service whose status has no external ingress address because this cluster has no provisioning implementation. The API resource is valid while the external path is absent. Provider controllers, load-balancer classes, health checks and address assignment need their own evidence.

The [Service reference](https://kubernetes.io/docs/concepts/services-networking/service/) covers configurable NodePort ranges, load-balancer integration and optional node-port allocation behavior. Do not define every LoadBalancer as obligatorily “NodePort plus cloud controller” across all implementations. Similarly, an externally routable Pod/Service network can make reachability broader than the friendly word ClusterIP suggests. Routes and policy, not a service-type label alone, establish who can actually connect.

`externalTrafficPolicy` and `internalTrafficPolicy` affect endpoint selection and locality. A Local policy can preserve particular path properties but leave a node without eligible local targets; a Cluster policy can use broader endpoint sets. Source-address preservation depends on the complete path, including proxies and external infrastructure. Session affinity and topology preferences affect distribution differently from a strict locality restriction. The current [traffic-policy documentation](https://kubernetes.io/docs/concepts/services-networking/service-traffic-policy/) includes versioned fields and preferences; no universal cross-zone cost or latency improvement is established by enabling one field.

[Network Cloud Modern](network-cloud-modern.md) extends this into load-balancer controllers, cloud routing and billed path boundaries. Before making a performance or cost decision, identify connection reuse, endpoint placement, node/zone routes, source translation and health behavior. A one-node test has no remote zone or node and cannot validate a multi-node locality/failover claim.

## Current Service proxy implementations

A ClusterIP is a virtual service address, but its concrete representation depends on the dataplane. Some implementations use translation rules; others maintain additional interface/address or kernel state. Therefore “the VIP never exists on an interface and is only an iptables rule” is not a platform-independent definition. [Virtual IP and proxy documentation](https://kubernetes.io/docs/reference/networking/virtual-ips/) describes Linux modes and Windows behavior, as well as non-kube-proxy implementations.

Current guidance differs from the old recommendation to switch universally to IPVS above 1,000 Services. Kubernetes documents **IPVS mode as deprecated since 1.35** and explains mismatches between that kernel API and Service semantics. The same source notes substantial iptables synchronization improvements since **1.28**, and describes nftables mode as a replacement path with kernel requirements and behavioral differences. A simplistic O(n)/O(1) table does not capture update convergence, rule sharing, connection state, correctness edges or workload cost.

Linux nftables proxy mode requires suitable kernel support; current docs list kernel **5.13 or later** and migration differences in NodePort/address/firewall behavior. This kube-proxy mode is separate from Docker Engine's native nftables backend in [Network Docker Deep Dive](network-docker-deep-dive.md). Selecting one does not migrate the other's rules or validate plugin compatibility. Review the exact cluster version, network plugin, host firewall and supported feature set before a migration. Do not change a shared cluster's proxy mode as a tutorial side effect.

Systems such as [Cilium](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/) can supply Service handling through eBPF-based mechanisms and additional components. This is an implementation with prerequisites and operational state, not a guarantee of infinite scale or universal zero-copy performance. The exercise records its installed daemonsets and kube-proxy configuration. It tests traffic, but does not claim to inspect every rule or prove that the same behavior holds for a different dataplane.

## NetworkPolicy: select, combine, enforce and observe

The standard [NetworkPolicy API](https://kubernetes.io/docs/concepts/services-networking/network-policies/) specifies selected Pod ingress and egress allowances. Enforcement requires a compatible implementation. Creating a resource is not the enforcement mechanism itself. The fixture checks enforcement separately from acceptance. In this owned cluster, ingress deny blocks fresh Service and direct-Pod connections; an additive allow restores the specified client. Changing either the client Pod label or namespace label removes the allowance, restoring it recovers traffic, and removing the allow returns to denial. Removing the owned policies restores baseline reachability. These contrasts establish the tested ingress behavior without assuming every kind release or CNI has the same implementation.

With an enforcing implementation, ingress and egress isolation are independent. Applicable policies combine allowed traffic rather than executing as an ordered firewall list where a final deny wins. For a connection between isolated peers, source egress and destination ingress must both permit the relevant flow. A selected Pod's policy describes network reachability, not which container user or HTTP principal is authorized. Namespace labels, Pod labels, protocol/ports and supported address matching need to be understood at the implementation's actual translation boundary.

The following JSON is an API-validated illustration, not an enforced policy from this cluster. It allows selected clients to contact DNS endpoints matching both the designated namespace and Pod labels on UDP/TCP 53. The labels must match the actual deployment; node-local DNS, managed resolvers or other paths may require a different policy. It does not permit the clients' application egress. It is not a universally correct cluster DNS allowlist.

```json
{
  "apiVersion": "networking.k8s.io/v1",
  "kind": "NetworkPolicy",
  "metadata": {"name": "dns-egress-example"},
  "spec": {
    "podSelector": {"matchLabels": {"role": "client"}},
    "policyTypes": ["Egress"],
    "egress": [{
      "to": [{
        "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "kube-system"}},
        "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}}
      }],
      "ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}]
    }]
  }
}
```

Both selectors belong to **one peer item**, so they are conjunctive. If they were separate items in the `to` array, they would be alternatives: all matching namespace peers, or matching Pod peers in the policy's own namespace. That is broader and different from the intended cross-namespace DNS selection. This syntax difference was incorrect in the old chapter. The corrected file passes strict API dry-run; the separately tested ingress matrix does not establish this DNS egress example's packet behavior. Its resolver path and both transport protocols need their own enforcement tests.

| Candidate destination | One peer with namespace AND Pod selector | Two peer alternatives |
|---|---|---|
| Matching DNS Pod in kube-system | Matches both selectors | Matches namespace alternative |
| Unrelated Pod in kube-system | Does not match the Pod selector | Matches namespace alternative |
| Matching DNS-labeled Pod in the policy's own other namespace | Does not match namespace selector | Matches same-namespace Pod alternative |

Standard policy also has limits: host-network behavior, node traffic, non-TCP/UDP/SCTP traffic, translated addresses and changes to existing connections need implementation-specific interpretation. It is not an HTTP routing, TLS identity or workload certificate API. Policy application is asynchronous, and the specification does not make a universal promise to terminate every already established connection after an update. The [policy guide](https://kubernetes.io/docs/concepts/services-networking/network-policies/) states these boundaries.

A useful enforcement test needs a matrix of allowed and denied source/destination/port/family combinations, fresh and relevant existing connections, and verification after policy and workload changes. Include DNS and required control/dependency traffic based on the real resolver path. Check intended denials as well as successful requests; a system allowing everything can otherwise pass every positive-only check. Run that matrix with the actual selected implementation, not just a YAML parser or a different local CNI.

## Choosing a network implementation without invented rankings

[CNI requirements](https://www.cni.dev/docs/spec/), Pod routing, Service behavior, NetworkPolicy, IPAM, observability, encryption, platform support and operational recovery are different selection axes. A product can implement some itself and integrate other components. Compare explicit requirements and supported versions; then test representative traffic, convergence, upgrades and recovery. Fixed Gbit/s, CPU-percent or “production maturity” rankings without a reproducible workload are not evidence.

[Flannel's project documentation](https://github.com/flannel-io/flannel) distinguishes its network transport role from NetworkPolicy enforcement. [Calico](https://docs.tigera.io/calico/latest/networking/determine-best-networking) documents choices among routing/encapsulation and dataplanes. [Cilium's replacement guide](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/) defines required kernel and configuration behavior. These are architectural capabilities with different deployments, not a universal ordering from basic to professional. A cluster can combine a transport implementation with a separate policy engine.

Cloud integration has its own resource constraints. The [AWS VPC CNI policy guide](https://docs.aws.amazon.com/eks/latest/userguide/cni-network-policy.html) documents NetworkPolicy support and associated requirements, so “AWS networking only uses security groups and has no NetworkPolicy” is outdated. VPC addresses, interface quotas, routing and provider security mechanisms still need separate design. Do not infer current managed-platform capabilities from an old feature-comparison table or from a local kind cluster.

## Ingress, Gateway API and meshes need controllers

An Ingress resource describes supported HTTP(S) routing rules; it does not itself open an external listener. A controller, class, exposure path, DNS and certificates must exist. The [Ingress documentation](https://kubernetes.io/docs/concepts/services-networking/ingress/) says the API is frozen while remaining supported. That is different from every Ingress controller remaining maintained. The official [Ingress NGINX retirement announcement](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/) ended best-effort maintenance in March 2026 and states there are no subsequent fixes or security updates. Existing artifacts working does not make that project a current default recommendation.

[Gateway API](https://gateway-api.sigs.k8s.io/docs/concepts/api-overview/) separates infrastructure and route responsibilities through resources such as GatewayClass, Gateway and routes, with attachment and cross-namespace reference rules. A route object needs an installed, compatible implementation. Inspect relevant acceptance, reference-resolution and programming conditions, then test traffic; an accepted parent reference is not enough to prove the entire external path. Route types, filters and features have distinct release/support status rather than one blanket “everything is v1” guarantee. This chapter does not install Gateway CRDs or a controller and makes no native route-validation claim.

A service mesh adds workload identity, traffic handling and telemetry through its chosen architecture. [Istio's dataplane documentation](https://istio.io/latest/docs/overview/dataplane-modes/) distinguishes sidecar and ambient modes. In [ambient mode](https://istio.io/latest/docs/ambient/overview/), ztunnel supplies the L4 secure overlay while L7 waypoints provide additional HTTP-level functions. “Sidecarless” does not mean there are no proxies or resource costs. [Linkerd's overview](https://linkerd.io/2/overview/) describes another architecture; comparing it with invented fixed overhead percentages is not a defensible selection method.

Mesh mTLS can authenticate workloads on a configured path, but application user identity, authorization, business invariants and credential lifecycle still need explicit handling. Retries in proxies and clients can multiply attempts, and encrypted traffic is not automatically observable at every inspection point. Choose a mesh for demonstrated requirements, supported platform/operational ownership and measurable tradeoffs, not a universal minimum service count. [Ai Service Boundaries](../../../400-ai-ml/05-production/ai-service-boundaries.md), [Auth Api Service Patterns](../../security/auth-api-service-patterns.md) and [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) connect those features to application effects and recovery.

## Reproduce the observations and follow one failing request

The [complete fixture](../examples/kubernetes_network_contract.py) uses an explicitly owned `kind-tech-kubenet-*` context and private kubeconfig with a loopback API address. Its [HTTP server](../examples/kubernetes-network-lab/app.py) returns Pod name/UID and exposes unauthenticated readiness controls solely for the local lesson. Build and load its [image](../examples/kubernetes-network-lab/Dockerfile) into that disposable cluster before running. No image pull, cloud identity or shared user kubeconfig is part of the exercise.

```bash
# Prerequisites: a separately owned local kind cluster and loaded fixture image.
python3 300-systems/networking/examples/kubernetes_network_contract.py \
  --kubeconfig "$LESSON_KUBECONFIG" \
  --context "$LESSON_KIND_CONTEXT" \
  --image "$LESSON_IMAGE"
```

The [execution record](../../../900-system/_audits/kubernetes-network-checks-2026-10-30.json) lists exact versions, named checks, convergence observations and cleanup. Owned namespaces and the held exec process are removed before deleting the cluster and VM/profile/context/private credentials. The node image is pinned by digest; the local kind binary matches a previously verified official-release hash. Those identities improve reproducibility without claiming a full supply-chain signature or production security audit.

For troubleshooting, identify the actual client stack, namespace, destination name/address, port, protocol and time budget. Inspect Pod listener and readiness, Service selector and target port, EndpointSlice addresses/conditions, resolver configuration and the installed dataplane. Test direct Pod, Service address, DNS name and external path as distinct steps. A successful result at one step narrows the problem but does not certify the others. The primary [Service debugging guide](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/) supplies corresponding inspection techniques.

When one boundary fails, collect evidence specific to it before changing several layers. A missing EndpointSlice is different from a stale dataplane, a DNS timeout differs from an empty endpoint set, and a denied path differs from an application 403. Read-only inspections and narrow owned traffic can distinguish these hypotheses. Captures and counters need an interface/layer definition because tunnels, offload, proxying and encryption change the observed units. [Network Observability](../04-operations/network-observability.md) and [Network Troubleshooting Advanced](../04-operations/network-troubleshooting-advanced.md) extend this process.

<details>
<summary>A normal Service's DNS returns a ClusterIP but its selector matches no Pods. Is DNS broken?</summary>

Not necessarily. The Service address can remain valid while its endpoint set is empty. Inspect the selector, Pod labels/readiness and EndpointSlices before changing the DNS server.

</details>

<details>
<summary>A Pod became unready. Why did a retained HTTP connection still reach it?</summary>

Endpoint eligibility for new selection and an existing connection's state differ. Application draining and termination must handle retained connections and in-flight work explicitly.

</details>

<details>
<summary>The API accepted default-deny but a fresh request succeeds. What was actually verified?</summary>

The resource was accepted and the observed path remains reachable. The intended denial was not established. Verify the installed enforcement mechanism and the relevant selector, direction, address and protocol semantics.

</details>

<details>
<summary>Why are namespaceSelector and podSelector in one NetworkPolicy peer different from two peer entries?</summary>

One peer combines them with AND. Separate entries are alternatives, with a standalone Pod selector referring to Pods in the policy's namespace. The difference can widen the allowed destination population.

</details>

Continue to [Network Cloud Modern](network-cloud-modern.md) for provider paths and external ownership, then the protocol and operations routes in [Networking Overview](../01-fundamentals/networking-overview.md). For deeper work, extend the test with a genuinely enforcing policy implementation and a multi-node failure schedule. Keep the new evidence scoped to that implementation and workload rather than promoting the current single-node results into cluster-wide guarantees.
