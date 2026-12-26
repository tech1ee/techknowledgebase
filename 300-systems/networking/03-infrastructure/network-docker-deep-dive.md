---
title: "Docker Networking: Endpoint Identity, Publication, Isolation, and Recovery"
created: 2025-01-15
modified: 2026-10-30
technical_review: 2026-10-30
type: deep-dive
status: published
lang: en
tags:
  - topic/networking
  - topic/docker
  - containers
  - linux
  - topic/devops
  - type/deep-dive
  - level/advanced
related:
  - "os-networking.md"
  - "network-kubernetes-deep-dive.md"
  - "../01-fundamentals/network-ip-routing.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "network-cloud-modern.md"
prerequisites:
  - "../01-fundamentals/network-ip-routing.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../../devops/docker-for-developers.md"
  - "os-networking.md"
difficulty: 7
---

# Docker Networking: Endpoint Identity, Publication, Isolation, and Recovery

A browser reaches `localhost:8080`, but a container cannot reach the API using that same address. Two services exchange requests without any published ports, yet a third service cannot connect even when given the destination's IP. After replacement, the API's name still resolves but a pooled connection remains broken. Each result is consistent once the endpoint, network namespace, route, policy and connection lifetime are named separately.

Docker networking composes operating-system mechanisms and daemon-managed configuration. It does not replace the transport and trust contracts in [Network Transport Layer](../01-fundamentals/network-transport-layer.md) and [Network Dns Tls](../02-protocols/network-dns-tls.md). An attached network establishes a possible path; a published port adds an exposure path; neither authenticates an application caller. This chapter follows those paths from one Linux host to Compose and multi-host designs, with an actual local fixture for the distinctions that are easy to mistake.

Read [Docker For Developers](../../devops/docker-for-developers.md) for image and container lifetimes and [Os Networking](os-networking.md) for descriptors, namespaces, bridge primitives and Netfilter ordering. Here you will learn to identify which localhost a process uses, explain publication without confusing it with listening, handle service replacement without static-IP assumptions, and choose a network model by its required semantics. Current documentation was checked on October 30, 2026. The owned native experiment uses Engine **27.4.0** and Compose **2.39.1**; newer backend behavior is explicitly source-reviewed rather than attributed to that older engine.

## Start with the endpoint that actually exists

Consider an API process listening on TCP port 8080 inside a normal Linux bridge container. It owns a socket in that container's network namespace. Binding to `127.0.0.1` makes the listener local to that stack. Binding to `0.0.0.0` covers its IPv4 interfaces, including the bridge-facing interface, but does not automatically publish anything on the host. The process's binding and the daemon's port mapping are different configurations applied at different boundaries.

A peer container on the same user-defined bridge can normally reach the destination's bridge address and listening container port, subject to policy and the chosen network configuration. The peer does not need to use a host port first. By contrast, `127.0.0.1:8080` from that peer refers to the peer's own loopback stack. If the API is in a different namespace, it is not reached by wishing that localhost meant “my application's other service.”

```mermaid
flowchart LR
    C[Peer on the same bridge] -->|container port 8080| A[API bridge interface]
    H[Client using Docker host address] -->|published host port| P[Daemon managed forwarding path]
    P --> A
    A --> L[API listener bound to bridge interface or wildcard]
    X[Peer localhost] --> Y[Peer own loopback stack]
```

The [networking overview](https://docs.docker.com/engine/network/) and [bridge driver guide](https://docs.docker.com/engine/network/drivers/bridge/) distinguish container connectivity, discovery and host publication. The fixture confirms them with a small HTTP server returning an explicit identity. A peer reaches its unpublished port by network alias. A second server bound only to its own loopback answers local requests but refuses a peer's bridge-address connection. These are actual endpoint observations, not an inferred security score.

Image metadata adds another separate layer. Dockerfile [`EXPOSE`](https://docs.docker.com/reference/dockerfile/#expose) describes intended ports; it does not create a listener, authenticate traffic or publish a host binding. The fixture image exposes 8080, but inspection shows an empty host port-binding configuration until publication is requested. Its server happens to listen because the image's command starts it. A different image can expose a port while its process is failed, configured elsewhere or not listening at all.

## What a bridge network composes

For an ordinary Linux bridge endpoint, Docker typically creates an interface in the container namespace and connects its peer into a Linux bridge on the daemon host. A [`veth` pair](https://man7.org/linux/man-pages/man4/veth.4.html) links two virtual interfaces; the [Linux bridge](https://docs.kernel.org/networking/bridge.html) forwards Ethernet frames among attached ports according to its configuration and forwarding database. IP addresses, routes, DNS behavior and filtering are additional pieces. A bridge does not by itself know which application request a user is authorized to make.

Do not treat the familiar name `docker0` as a universal architecture. It commonly identifies the default bridge on Linux. User-defined bridges have their own daemon-managed interfaces and names, and their subnets come from configuration or address allocation. `172.17.0.0/16` is a common default, not a law or a subnet to assume in scripts. A physical NIC does not have to be an Ethernet port enslaved to the Docker bridge for routed container traffic to leave the host. Inspect the actual namespace, bridge attachment, gateway and route.

Same-bridge traffic and outbound traffic need different explanations. A direct peer exchange can stay on virtual links and bridge forwarding without a host-port translation. Traffic to a destination outside the subnet can pass through the bridge's gateway, routing and forwarding policy, with source masquerading under a typical NAT configuration. Published ingress introduces its own destination-forwarding path. Rootless networking, Docker Desktop, gateway modes and daemon options can change the implementation. “Bridge always means every packet traverses NAT” is therefore inaccurate.

A user-defined bridge gives the application an explicit network resource with scoped endpoints, aliases and options. Containers can be [connected to a network](https://docs.docker.com/reference/cli/docker/network/connect/) or disconnected during their lifetime. One container can have endpoints on multiple networks. The fixture attaches a second bridge to the server, confirms a peer on that bridge can reach its new alias, then disconnects it and checks the endpoint disappears. Changing attachment is a runtime topology change, not merely changing a name in a document.

IPAM allocates addresses from configured pools. Subnet overlap with a VPN, local network, another Docker network or cloud route can select an unintended path or prevent configuration. Static addresses require a suitable configured subnet and remain a lifecycle obligation. A requested static endpoint address requires a user-configured subnet rather than only an automatically allocated address pool. The fixture declares its private front subnet so it can hold a retired address during replacement; this is a controlled address-lifetime experiment, not a recommendation to hardcode application addresses.

## Default bridge DNS and user-defined service discovery

“The default bridge has no DNS” merges two questions. Containers can still have resolver configuration for ordinary DNS lookups. What the default bridge lacks is the user-defined bridge's automatic container-name discovery model, apart from legacy linking behavior. The [bridge guide](https://docs.docker.com/engine/network/drivers/bridge/) recommends user-defined bridges for their discovery and isolation properties. It does not claim that every default-bridge container is incapable of resolving any Internet name.

On custom networks, Docker provides an embedded DNS service, conventionally visible as `127.0.0.11` in the container's resolver configuration. That address belongs to the container's networking environment; it is not a public resolver endpoint to configure on arbitrary machines. The [network overview](https://docs.docker.com/engine/network/) documents how embedded resolution and forwarding work. The fixture observes that resolver address on its custom-network client and a different resolver configuration on its default-bridge client. It uses private aliases only and does not send public DNS queries.

A network alias is scoped to its network. It is useful to give clients a service-oriented name instead of coupling them to a particular generated container name. Multiple containers can share an alias in supported configurations, so a returned address set should not be mistaken for unique application identity. Nor does multiple-address DNS prove fair per-request balancing: clients choose addresses, cache results, retry differently and often reuse established connections. TLS service identity and application authorization still need explicit design.

A stable name and a stable connection are different lifetimes. The [Compose networking guide](https://docs.docker.com/compose/how-tos/networking/) explains replacement: a new container can obtain a different address while retaining its service name. Clients must detect broken old connections, re-resolve when appropriate, and reconnect. DNS does not move a live TCP stream to another container. It also does not make retrying an ambiguous payment or write safe; [Api Design](../../architecture/api-design.md) and [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) explain the higher-level repeatability and deadline contracts.

```mermaid
flowchart LR
    N[Stable service name] --> O[Original endpoint]
    O --> D[Container removed]
    D --> R[Replacement endpoint with a different address]
    N -->|fresh lookup| R
    C[Old connection or cached address] --> F[Detect failure or expiration]
    F --> B[Apply bounded reconnect and operation retry policy]
    B -->|new lookup and connection| R
```

The exercise makes address replacement deterministic rather than hoping an allocator chooses a new IP. It removes the first service, gives the old address to a non-listening holder, and creates a new container under the same network alias. A fresh lookup returns the new address, a new request returns the second service identity, and a connection attempt to the retired address does not reach the replacement. This proves name-to-current-endpoint discovery under the fixture. It does not validate every language's DNS cache, database pool or retry implementation.

`extra_hosts` and static hosts-file entries are different from live service discovery. They can be useful for a deliberately stable endpoint but do not acquire automatic replacement behavior by resembling a hostname. A custom DNS server also needs an actual reachable address, route, configuration and lifecycle; putting a service's friendly name into a field that expects DNS server IP addresses does not bootstrap that system. Additional caching should follow an observed resolver bottleneck and a defined invalidation policy, rather than a universal TTL claim about the embedded resolver.

## Publication creates a host-facing path

`-p 127.0.0.1:18080:8080/tcp` describes a host address, host port, container port and transport protocol. It does not tell the application inside the container to listen on 8080; the process must already do that on a reachable interface. TCP and UDP mappings are distinct. Omitting the host address commonly binds on all host addresses, so a convenient development mapping can widen exposure. The [port-publishing reference](https://docs.docker.com/engine/network/port-publishing/) is the primary source for defaults, address families and gateway-mode differences.

The fixture asks Docker to allocate an available host port while explicitly binding VM-host loopback. Inspection records the resulting host IP and port. A host-network client reaches that endpoint and receives the published server identity; a normal peer's request to its own localhost at that number fails. The two clients are using different loopback stacks. An attempted second publication of the same host TCP binding fails, demonstrating why several replicas cannot all claim one fixed host address/port without another dispatch mechanism.

Version matters to exposure claims. Docker's current docs explicitly warn that in releases **older than 28.0.0**, hosts on the same L2 segment could reach ports published to localhost. The native fixture uses **27.4.0**, inside an owned disposable VM, and checks local binding and reachability only. It does not certify external isolation on that old version, attempt a LAN exploit or validate a current engine's fix. Choose a supported deployment version and verify the real ingress path; a successful local curl cannot establish who else can connect.

Publishing is also distinct from routing to container addresses. Current Docker [gateway modes](https://docs.docker.com/engine/network/port-publishing/) include `nat`, `nat-unprotected`, `routed` and `isolated` with documented differences. Routed mode can preserve direct addressing without NAT while still applying port filtering. `nat-unprotected` permits broader direct-routed access for compatibility. Host address/port fields do not have identical meaning across modes and address families. These modes are current documentation review here, not a claim that the older fixture engine implements every current behavior.

IPv6 needs its own address, route, binding and policy review. A dual-stack listener, a container's IPv6 address and an IPv6 host publication are not interchangeable facts. Docker documents circumstances in which a host IPv6 publication maps to an IPv4-only container through the userland proxy. Inspect the actual address-family behavior rather than declaring “IPv6 is protected because the IPv4 rule is correct.” The fixture is explicitly IPv4; it makes no dual-stack reachability claim.

## Network separation is a topology tool

A common Compose topology has a frontend network shared by edge and API services, plus a backend network shared by API and storage. A frontend-only process lacks direct attachment to the backend. That reduces accidental direct paths, but it does not mean the API authenticates frontend requests or that storage authenticates API requests. A dual-attached API also has an application path to backend data; an unintended proxy or vulnerable handler can carry requests across that boundary.

```mermaid
flowchart LR
    E[Edge fixture] --- F[Front bridge]
    F --- A[API fixture]
    A --- B[Internal back bridge]
    B --- S[Store fixture]
    E -. no direct back attachment .-> X[Direct backend path absent in tested topology]
```

The following is the exact Compose file exercised by the native runner. All three services run the same tiny HTTP fixture with different returned identities; `store` is not a database or an authenticated service. The explicit DNS override sends unknown names to a non-listening local address rather than forwarding public lookups. Embedded service discovery still supplies the names needed within each custom network. No host ports are published.

```yaml
services:
  edge:
    image: ${LESSON_IMAGE:?set an already built local fixture image}
    environment:
      LESSON_ID: edge
    networks: [front]
    dns: [127.0.0.1]
  api:
    image: ${LESSON_IMAGE:?set an already built local fixture image}
    environment:
      LESSON_ID: api
    networks: [front, back]
    dns: [127.0.0.1]
  store:
    image: ${LESSON_IMAGE:?set an already built local fixture image}
    environment:
      LESSON_ID: store-fixture
    networks: [back]
    dns: [127.0.0.1]
networks:
  front: {}
  back:
    internal: true
```

The runner parses this file through Compose, starts the project from an already built local image, waits for each fixture's actual listener, and checks real HTTP paths. Edge reaches API by service name; API reaches store by service name; edge cannot directly connect to the tested store address. All remain unpublished on the host. This is a tested topology, not a production authorization policy or a high-availability demonstration.

An [`internal` network](https://docs.docker.com/reference/compose-file/networks/) restricts external connectivity; it does not disable peer communication. The fixture confirms same-network requests still succeed and the internal-only client has no IPv4 default route. A Docker-host-network process can nevertheless reach the internal bridge endpoint in this tested configuration. Current gateway-mode documentation also describes host/bridge reachability and the stronger `isolated` mode's differences. “Internal means inaccessible to the host” is not a defensible general rule.

A container attached to both an internal and an external network has the capabilities of that combined topology. Its presence does not automatically convert it into an IP router for every peer, but an application can deliberately or accidentally relay traffic. Model the required paths and control application credentials, binding, forwarding and proxy behavior. A diagram that says “database only reachable from API” must also state host access, publication, shared networks and application relay assumptions.

Compose [service options](https://docs.docker.com/reference/compose-file/services/) distinguish creation order, health conditions, network mode and publication. Basic `depends_on` ordering is not an application readiness guarantee; supported health conditions require a meaningful health check and do not solve later dependency failure. The fixture's explicit listener waits belong to test setup, not to a claim that Compose continually certifies application health. Likewise, scaling a service requires appropriate dispatch, state and binding behavior; a fixed `container_name` or fixed host port can constrain the design.

An [`external` network](https://docs.docker.com/reference/compose-file/networks/) is owned outside that Compose project's creation lifecycle. It does not mean “connected to the public Internet.” Reusing one can intentionally connect projects, but it also joins their discovery and reachability domain. Explicit network names and aliases can collide across projects. Track who may attach containers, who owns deletion and whether project cleanup should remove the network. The runner creates and removes only its uniquely named project and resources.

## Host, shared-container and none modes

A normal bridge container has a distinct network namespace, but “each container always has its own namespace” is false. `--network container:<target>` shares the target's stack. The fixture compares namespace inodes and reaches the target's loopback-only listener from a second container sharing that namespace. The containers still have separate identities and other configured isolation mechanisms. Some network options, including separate DNS configuration, conflict with sharing that existing stack; the runner does not pass incompatible options to the shared-network container.

Linux [`host` mode](https://docs.docker.com/engine/network/drivers/host/) uses the daemon host's network stack. It removes the normal container network-namespace separation and host-port translation step; it does not remove every mount, process, user or security boundary. A service can collide with another host listener, and published-port flags are discarded in host mode. Avoid calling it “no isolation” without specifying the network dimension, or “zero overhead” without a measured workload and comparison.

The platform claim also needs updating. Docker documents host networking on Linux Engine and an opt-in feature for Docker Desktop **4.34 and later**. Desktop's feature operates at TCP/UDP layer 4 and has limitations distinct from native Linux interface sharing; it is not support for every lower-layer protocol or Windows-container configuration. This chapter's VM is a Colima-hosted Linux Engine, not a tested Docker Desktop feature. Local native observations do not validate a different desktop product's forwarding implementation.

The [`none` driver](https://docs.docker.com/engine/network/drivers/none/) gives the container no ordinary external network attachment. The fixture observes only loopback in its interface list. That is a useful controlled starting point for offline tasks or explicitly managed networking, not complete process isolation or a promise that a privileged process with other resources can never communicate. Files, inherited resources, mounted sockets, capabilities and shared host facilities remain separate design questions. A container with the Docker daemon socket is not confined by a friendly network label.

Rootless Docker changes the privilege and networking architecture. Its [official guide](https://docs.docker.com/engine/security/rootless/) explains that the daemon and containers run through user-namespace mechanisms, in contrast with merely remapping container users while a rootful daemon persists. Supported ports, drivers and forwarding behavior depend on that environment. Rootless reduces particular privilege risks; it does not prove that a compromised container has no useful host access or credentials. No rootless daemon is installed or tested by this chapter's fixture.

## Network permissions and application credentials

Attaching an endpoint is a permission granted by the daemon's management plane. A user able to create containers, join sensitive networks or share another container's stack can alter the intended topology. Protecting that management authority is part of the network design; a diagram's separation assumes the operator and controller permissions preserve it. Application authentication and authorization remain necessary when a caller can reach a listening port.

Ordinary TCP clients and the fixture's high-port HTTP listener do not need unrestricted network administration. The runner drops all container capabilities for its application fixtures; it does not give them NET_ADMIN to make a failed route disappear. Changing interfaces, inspecting privileged packet data and making ordinary application calls are different operations. Scope a diagnostic tool to what it needs, and remember that a mounted daemon socket grants a different kind of authority than the container's packet capabilities alone.

Network policy also does not prevent credential disclosure through logs, images, process environment or overbroad file access. Compose [service secret grants](https://docs.docker.com/reference/compose-file/services/) control which services receive a configured secret file. They do not establish application key rotation, protect an already compromised authorized process, or automatically turn a local source file into an encrypted secret store. Grant credentials by service responsibility, verify how the application consumes them, and distinguish standalone Compose delivery from a Swarm-managed secret lifecycle. The networking fixture uses no real secrets and demonstrates no secret-store guarantees.

TLS identity, request authorization and least-privilege data access complete boundaries that a bridge cannot supply. A backend network with no public publication can still contain an unauthorized peer or a compromised dual-attached service. [Auth Api Service Patterns](../../security/auth-api-service-patterns.md), [Auth Authorization Models](../../security/auth-authorization-models.md) and [Databases Monitoring Security](../../databases/databases-monitoring-security.md) develop those checks. Use the reachability matrix as one input to that design, then test the application decisions separately.

## Multi-host and physical-network drivers

Choose a [driver](https://docs.docker.com/engine/network/drivers/) by connectivity and operational requirements. A single-host bridge is a sensible model for local peers; it is not a multi-host control plane. Host mode shares network resources. Macvlan and ipvlan integrate with an underlay in different ways. An overlay adds cross-host encapsulation and membership. None provides an authenticated application session merely by selecting it.

Docker's [`overlay` driver](https://docs.docker.com/engine/network/drivers/overlay/) uses Swarm membership even when connecting standalone containers across daemon hosts. An attachable overlay allows standalone containers as well as services to join. Hosts require working underlay reachability and the documented control, discovery and datapath communication: commonly TCP 2377, TCP/UDP 7946 and UDP 4789, with documented configurability. Opening those ports to arbitrary untrusted sources is not the goal; they belong to the cluster communication design. This chapter does not initialize a Swarm or contact another host.

Overlay encapsulation and encryption are separate properties. The docs describe explicitly enabling encrypted overlay application traffic through IPsec and list platform limitations, including Windows-container constraints. Swarm's control-plane protection does not imply that every overlay application's payload is encrypted by default. Encapsulation also consumes path MTU and CPU resources. A fixed MTU of 1450 or a universal 10–15% throughput penalty is not appropriate for every underlay, IP family, encryption choice and path. Measure the full encapsulation stack and path-MTU behavior described in [Network Ip Routing](../01-fundamentals/network-ip-routing.md).

[Swarm ingress routing mesh](https://docs.docker.com/engine/swarm/ingress/) is another layer above network attachment: a published service port can be accepted on cluster nodes and routed to a task, while host-mode service publication has different placement and binding requirements. DNS service discovery, a virtual service address, client connection reuse and ingress load distribution are related but independent mechanisms. A one-host bridge HTTP check cannot establish multi-node failover, encryption, fair balancing or readiness convergence.

[`macvlan`](https://docs.docker.com/engine/network/drivers/macvlan/) assigns endpoints distinct MAC identities under a chosen parent, making them appear on an appropriate physical network. The underlay must permit the address and MAC behavior; many cloud environments restrict it. MAC-table and IP address capacity, VLAN configuration and operator ownership matter. A VLAN subinterface is one supported mode, not a requirement that every macvlan endpoint use 802.1Q tagging. Docker documents Linux-only and rootless/platform restrictions.

A macvlan container normally cannot communicate directly with the parent host through that parent interface, a kernel behavior described in the driver docs. A deliberately configured host-side macvlan endpoint or additional bridge attachment can supply another path. Treat that as a designed topology with addresses and policy, not a reason to add random privileged interfaces to a shared machine. [`ipvlan`](https://docs.docker.com/engine/network/drivers/ipvlan/) offers L2/L3-oriented modes with different routing behavior and shared parent MAC use; “no MAC address” is not an accurate explanation of Ethernet transmission.

These driver families are documented here to preserve the architectural breadth. The local experiment does not configure physical underlay interfaces, macvlan, ipvlan, Swarm, overlay encryption or remote hosts. Before selecting them, establish required reachability, underlay support, ownership, version support and a failure/recovery plan. A universal performance ranking is not a substitute for that analysis.

## Docker-managed firewall rules have an owner and backend

Docker [creates firewall rules](https://docs.docker.com/engine/network/packet-filtering-firewalls/) to implement bridge isolation, port publication and related forwarding behavior. Editing its generated chains directly can conflict with daemon expectations and later reconciliation. The relevant path is often forwarding after destination translation rather than an ordinary host INPUT path. This explains why a UFW rule covering host input may not enforce the intended policy for a published container port; the exact backend and packet path matter more than saying “Docker bypasses all firewalls.”

For the [iptables backend](https://docs.docker.com/engine/network/firewall-iptables/), Docker provides the `DOCKER-USER` integration chain for applicable forwarded traffic. By that point destination translation may already have occurred, so matching a current container destination and matching the original host destination are different tasks. Conntrack can expose original tuple information with its own costs. Current docs also describe earlier raw-table filtering that can prevent a packet from reaching DOCKER-USER at all. An ACCEPT there is not a universal override for every earlier or later policy decision. Revisit [Os Networking](os-networking.md) for chain and hook ordering.

Current [native nftables documentation](https://docs.docker.com/engine/network/firewall-nftables/) says support introduced in **Engine 29.0.0** is experimental. It describes `ip docker-bridges` and `ip6 docker-bridges` tables owned by Docker, while warning their internals may change. There is no equivalent native `DOCKER-USER` chain; user policy belongs in separate tables/base chains with appropriate hooks and priorities. Swarm overlay rules have not migrated to this backend, so the documented implementation cannot be enabled in Swarm mode. These are current source-backed capabilities and limits, not native results from the fixture's 27.4.0 daemon.

Backend migration is not just a configuration-string change. Docker's docs distinguish whether the backend enables IP forwarding itself and describe how an existing iptables FORWARD DROP can still affect traffic accepted by nftables. Rule ownership, forwarding configuration, mixed backends and recovery access need review together. A tested nftables batch's atomic installation does not establish compatibility with a daemon's desired state. Do not modify a shared host's daemon backend as an incidental troubleshooting experiment.

Disabling Docker's firewall management is not a general UFW fix. The [firewall guide](https://docs.docker.com/engine/network/packet-filtering-firewalls/) warns that disabling automatic rules without a complete replacement can break masquerading and expose bridge ports through unintended paths. Host networking changes the exposure model again rather than restoring the missing policy automatically. Diagnose and design the policy at its actual forwarding path; retain explicit application authentication even when network restrictions are correct. The native fixture observes Docker-managed behavior but never edits daemon firewall policy.

## A reproducible local exercise

The [fixture image](../examples/docker-network-lab/Dockerfile) starts a small [HTTP identity server](../examples/docker-network-lab/app.py). It has no application credentials, external dependencies or database. The [runner](../examples/docker_network_contract.py) requires a separately owned `colima-tech-dockernet-*` context, builds no hidden trust in the active context, and operates on unique resource names. Build the image in that disposable VM, then pass its actual local tag. The Compose fixture uses the same image and does not pull application images during execution.

```bash
# Prerequisite: an explicitly owned disposable Linux Docker VM/context.
# The image must already be built from examples/docker-network-lab in that VM.
python3 300-systems/networking/examples/docker_network_contract.py \
  --context "$LESSON_DOCKER_CONTEXT" \
  --image "$LESSON_IMAGE"
```

The native checks cover unpublished same-network access, embedded resolver configuration, private loopback binding, shared and separate namespace identities, none/internal/host modes, bridge attachment changes, publication and port conflict, deterministic endpoint replacement, and an actual Compose front/back topology. The [execution record](../../../900-system/_audits/docker-network-checks-2026-10-30.json) keeps named assertions, observations, versions and cleanup. These checks test endpoint contracts; they do not use the HTTP fixture to certify a production ingress policy or performance claim.

Cleanup stops the owned Compose project, removes the exact containers and networks it created, and verifies none of those uniquely named resources remain. The outer owner then removes the disposable VM/profile/context/workspace. It does not run global prune, remove the default daemon's networks, flush host rules or stop another session's resources. That ownership discipline is part of a reusable networking experiment, not incidental administrative detail.

## Diagnose by following one path

Start by writing the caller, destination, protocol and execution environment. “Host” can mean the physical machine, the Linux VM running Docker, a Desktop forwarding process or a host-network container. A diagnostic sidecar sharing a target's network namespace sees that target's network stack, but not automatically the same mount namespace, files, environment or process identity. A tool working in one context does not establish that the application uses the same resolver, proxy settings, trust store or credentials.

Inspect the process listener and binding first, then network membership and service-name resolution from the actual client context. Resolve to the intended network's endpoint, inspect the selected route, and distinguish connection refusal from timeout. For published traffic, inspect host IP/port/protocol bindings and the relevant forwarding path. Follow with TLS identity, HTTP behavior, application authorization and downstream state. A successful ping, a returned DNS address and an open TCP connection each answer a narrower question than successful service operation.

Read-only commands such as container/network inspection and namespace-local socket or route inspection are useful because they show actual runtime state. Packet capture requires choosing the interface and layer; offloads, tunnels and encryption affect what is visible. A debug image has its own provenance and tools, and adding capabilities should follow the needed operation rather than a reflexive privileged run. Use a minimal owned fixture when a production trace cannot distinguish hypotheses safely.

Performance work starts with a representative request population and resource observations. Compare bridge and host paths only when their exposure and policy semantics are acceptable for the comparison. Measure latency distributions, completed throughput, CPU and drops under stated packet sizes, connection reuse and payloads. DNS cache hit rate, retransmission counts, connection churn, conntrack pressure, MTU errors and application queueing can explain different bottlenecks. No fixed microsecond difference or percentage improvement applies universally.

Cost analysis needs the same path discipline. Count bytes, encapsulation, replication and connections at named boundaries, then apply the actual platform's current billing rules. Container interface bytes alone do not tell you the cost of a managed gateway, cross-zone path or external egress; encrypted and encapsulated traffic can change the byte population. [Network Cloud Modern](network-cloud-modern.md), [Performance Optimization](../../architecture/performance-optimization.md) and [Ai Cost Optimization](../../../400-ai-ml/05-production/ai-cost-optimization.md) connect path measurement to deployment constraints and useful completed work. This chapter makes no cloud-price forecast from its local fixture.

## Check your explanation before choosing a driver

<details>
<summary>Two containers share a user-defined bridge. Must they publish ports to call each other?</summary>

No. They normally use the destination's container port and network-scoped name or address. A listener and applicable policy are still required. Publication adds a host-facing path and can widen exposure.

</details>

<details>
<summary>A service name now resolves to the replacement container. Why does an existing pooled connection still fail?</summary>

DNS lookup and connection lifetime are separate. Detect and discard the broken connection, refresh resolution as appropriate, and reconnect within a bounded deadline. Retry the application operation only under its own repeatability contract.

</details>

<details>
<summary>Does an internal backend network mean only the API can ever reach the store?</summary>

Not without further assumptions. Attached peers can communicate; host access, gateway mode, publication, dual attachment and application relays matter. The fixture tests one topology and demonstrates host access rather than claiming complete authorization.

</details>

<details>
<summary>Does the current native nftables backend contain a DOCKER-USER chain?</summary>

The current Docker docs describe no such chain. User policy uses separate tables/base chains with appropriate hooks and priorities. Backend migration, forwarding settings and pre-existing iptables policy need review together.

</details>

Extend the fixture by adding a bounded client connection pool, then replace the server and observe which failures occur before and after fresh resolution. Give writes stable operation identities and inject response loss after a fake durable effect before allowing retries. Those exercises connect endpoint recovery to [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) and [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md), where a working network path is only one part of correctness.

Continue to [Network Kubernetes Deep Dive](network-kubernetes-deep-dive.md) for Pod network identity, Services, endpoints and policy implementations. Kubernetes networking is not simply a Docker bridge with another name: the [current runtime documentation](https://kubernetes.io/docs/setup/production-environment/container-runtimes/) describes CRI runtimes and the removal of built-in dockershim in Kubernetes 1.24. [Network Cloud Modern](network-cloud-modern.md) adds underlay/provider ownership; [Network Observability](../04-operations/network-observability.md) and [Network Troubleshooting Advanced](../04-operations/network-troubleshooting-advanced.md) develop the evidence needed to distinguish those layers. Their editorial review status remains independent in [Networking Overview](../01-fundamentals/networking-overview.md).
