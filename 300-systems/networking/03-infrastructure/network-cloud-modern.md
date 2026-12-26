---
title: "Cloud Networking: Paths, Private Access, Load Balancers, Caches, and Cost"
created: 2025-12-18
modified: 2026-10-30
technical_review: 2026-10-30
type: concept
status: published
lang: en
tags:
  - topic/networking
  - networking/cloud
  - devops/infrastructure
  - type/concept
  - level/intermediate
related:
  - "../../cloud/cloud-platforms-essentials.md"
  - "../../devops/infrastructure-as-code.md"
  - "../01-fundamentals/network-ip-routing.md"
  - "../02-protocols/network-dns-tls.md"
  - "network-kubernetes-deep-dive.md"
  - "../../../400-ai-ml/05-production/ai-cost-optimization.md"
prerequisites:
  - "../01-fundamentals/network-ip-routing.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../02-protocols/network-dns-tls.md"
difficulty: 6
---

# Cloud Networking: Paths, Private Access, Load Balancers, Caches, and Cost

A private application may reach a public API through translation, a managed service through a private endpoint, and another application through a proxy. The same application can remain unreachable from an unsolicited Internet connection. Meanwhile a CDN can answer requests without reaching it at all. “The service is in a VPC” explains none of those paths by itself. You need the caller, destination, route, translation, policy, authenticated identity and observation boundary.

Cloud networking packages these mechanisms into managed resources. That reduces some operational work while adding provider-specific scope, controllers, quotas, failure modes and billing units. This chapter follows an application from address planning through private access and public delivery, then examines cache correctness, service connectivity, deployment verification and cost. [Network Ip Routing](../01-fundamentals/network-ip-routing.md), [Network Transport Layer](../01-fundamentals/network-transport-layer.md) and [Network Dns Tls](../02-protocols/network-dns-tls.md) provide the underlying packet, connection and trust contracts.

Provider documentation was checked on October 30, 2026. The runnable exercises use local Python planning models and actual loopback HTTP proxy/cache exchanges. They do not provision cloud resources, invoke provider accounts or establish a production architecture through a copied configuration block. The distinction is useful: arithmetic can reject a bad address plan, and a local cache can demonstrate a data leak, without pretending to validate an AWS route table or CloudFront distribution.

## Control, forwarding and service ownership

[Software-defined networking terminology](https://www.rfc-editor.org/rfc/rfc7426.html) separates control decisions from the mechanisms that forward traffic. A cloud API describes desired configuration; controllers and distributed dataplanes implement it. Accepting a route, policy or endpoint resource is not an atomic promise that every relevant device, resolver and caller has already observed it. Troubleshooting must distinguish configuration, convergence and actual traffic.

SDN does not require every cloud to expose OpenFlow or use one centralized physical controller. Network function virtualization similarly concerns implementing network functions with software and virtualized resources; it does not tell you the exact packet path of a managed gateway. Public cloud abstractions should be explained through their documented contracts rather than invented internal implementations.

[VXLAN](https://www.rfc-editor.org/rfc/rfc7348.html) and [GENEVE](https://www.rfc-editor.org/rfc/rfc8926.html) provide encapsulation mechanisms with different metadata designs. Their existence does not establish that all AWS VPC and Azure VNet traffic uses the same overlay. AWS specifically documents GENEVE for [Gateway Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/gateway/introduction.html), where traffic steering through virtual appliances is the relevant service contract. Underlay routing, overlay segmentation, encryption and application authorization remain different properties.

A useful ownership model distinguishes tenant configuration from provider operation. You may own address ranges, routes, endpoint associations, policies and application listeners while the provider operates the distributed forwarding machinery. A managed service can still require tenant decisions about zone/region availability, identity, health and cost. “Managed” identifies an operational boundary, not a universal guarantee of correct configuration or zero failure.

## Provider scope changes the address plan

Similar product names hide different scopes. AWS [VPCs](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html) are regional, while [subnets](https://docs.aws.amazon.com/vpc/latest/userguide/configure-subnets.html) are placed in an Availability Zone. Azure [virtual networks and subnets](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-overview) span availability zones within their region. Google Cloud [VPC networks](https://cloud.google.com/vpc/docs/vpc) are global resources with regional subnets. Copying an AWS “one subnet per zone” diagram into every provider teaches the wrong resource model.

| Planning question | AWS | Azure | Google Cloud |
|---|---|---|---|
| Main virtual-network scope | Regional VPC | Regional VNet | Global VPC network |
| Subnet placement | One Availability Zone | Regional, spanning availability zones | Regional, spanning zones |
| What still needs separate design? | Routes, addresses, policies and managed-service paths | Routes, explicit outbound behavior and service connectivity | Regional subnet ranges, routing mode and private-service paths |

Plan for growth and failure, not only the current VM count. Interfaces, managed endpoint addresses, load balancers, rollout overlap, Kubernetes allocation modes and reserved space can consume addresses differently. A workload's CPU replica count is not always its interface/IP count. Provider-specific IPAM and quota rules determine whether a Pod, task or service consumes one address, a prefix, a shared interface capacity slot or something else.

For an ordinary AWS IPv4 subnet, [the documented sizing rules](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html) reserve five addresses from the range. That is a per-subnet rule, not “a VPC of any subdivision has exactly five unusable addresses.” BYOIP and other resource/address modes need their documented exceptions. The local model deliberately covers ordinary `/16` through `/28` IPv4 subnets rather than claiming every provider or IPv6 range shares this arithmetic.

Consider 24 address-consuming instances, 25% rollout surge and five extra endpoint addresses. The peak is 35, so an ordinary AWS `/27` with 27 usable addresses fails the plan even though the steady 24 fits. A `/26` with 59 usable addresses passes this address-only condition. Neither result certifies instance quotas, interface attachment limits, load-balancer subnet requirements or availability. The helper uses ceiling for fractional surge rather than silently rounding down.

```python
from cloud_path_models import aws_ipv4_slots, peak_addresses

peak = peak_addresses(24, '.25', 5)
assert peak == 35
assert peak > aws_ipv4_slots('10.0.0.0/27')
assert peak <= aws_ipv4_slots('10.0.0.0/26')
```

The [planning model and tests](../examples/cloud_path_models.py) also reject overlapping child subnets, children outside their parent and mixed address families. Check overlap with intended on-premises, VPN, peered, transit and container/Pod ranges before allocating a convenient RFC 1918 block. Private addressing does not make two equal ranges distinguishable when the networks later need to communicate. Renumbering can become an application and migration problem, not just a routing edit.

## A public subnet is not an Internet permission

In AWS terminology, a public subnet has a route to an Internet gateway. A particular IPv4 workload also needs appropriate addressing, a listener and allowed traffic paths before it is reachable. A subnet's name or route does not give every interface a public address. Conversely, a workload without a public address can initiate outbound requests through another configured path. [Route tables](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-route-tables.html) determine a forwarding decision; they do not authenticate the caller or create the destination service.

A private subnet can have a default route to a NAT gateway, specific routes to private endpoints and transit connections, or no public egress path at all. “Private” and “isolated” are useful design descriptions only when the actual routes and resource behavior are stated. A diagram calling a database isolated must account for peering, private endpoints, management paths, proxies and application-mediated access, not merely omit a line to the Internet.

```mermaid
flowchart LR
    U[Public client] --> E[CDN or public listener]
    E --> L[Load balancer routing and health]
    L --> A[Application listener and identity checks]
    A --> P[Private service endpoint path]
    A --> N[Configured outbound translation path]
    N --> X[Public dependency]
    P --> S[Managed service authorization]
```

Longest-prefix matching helps explain why a more specific service route can beat a default egress route. The local helper demonstrates only that choice within a supplied table. It does not simulate AWS route-origin precedence, propagated-route rules, provider policy or a real dataplane. It also keeps a selected blackhole target visible rather than skipping it and pretending a less-specific route automatically rescues the packet.

```python
from cloud_path_models import Route, select_prefix

routes = [Route('0.0.0.0/0', 'egress'),
          Route('10.0.0.0/8', 'transit'),
          Route('10.12.0.0/16', 'blackhole')]
assert select_prefix('10.12.3.4', routes) == 'blackhole'
assert select_prefix('203.0.113.9', routes) == 'egress'
```

Route selection is only one direction of a connection. The return path, source translation, firewalls and state must also be compatible. An asymmetric path can invalidate assumptions about stateful inspection. A successful route analysis does not prove the listener has capacity, TLS identity is correct, the user is authorized or an application operation committed. [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) connects those later stages to deadlines and recovery.

## Stateful groups, stateless ACLs and application identity

AWS [security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html) apply to associated resources/interfaces and use stateful allow rules. [Network ACLs](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html) apply at subnet boundaries with ordered allow/deny rules and stateless behavior. Allowed outbound requests and return packets therefore have different rule implications at these layers. A packet can satisfy one layer and fail another; neither replaces route selection or application authorization.

A stateless return rule must account for the client-side destination ports and actual direction of the flow. Copying a universal ephemeral range without identifying the client's OS, intermediary and translation behavior can either break traffic or permit more than intended. A stateful security-group allowance is not an HTTP principal or database role. Group references also follow documented resource/path semantics rather than proving the source remained authenticated through any possible proxy or middlebox.

`0.0.0.0/0` means all IPv4 sources in that rule's scope, not all IPv6 sources and not automatically a defect. A deliberately public HTTPS listener needs public clients to reach it. The important contrast is exposing the intended ingress resource while limiting backend paths and management authority. In an AWS-style design, the application's group can permit its listening port from the load balancer's supported group relationship rather than every source. That packet-level restriction still does not establish end-user authorization.

Track who can modify groups, attach interfaces, alter routes or associate networks. An otherwise correct rule can be defeated by an overbroad management principal changing the topology. IaC and policy review must include this management plane alongside the dataplane. [Auth Authorization Models](../../security/auth-authorization-models.md), [Auth Api Service Patterns](../../security/auth-api-service-patterns.md) and [Databases Monitoring Security](../../databases/databases-monitoring-security.md) develop identity, authorization and data-access responsibilities that a VPC cannot supply.

## NAT, regional gateways and explicit outbound access

NAT translates addresses and possibly ports under state. It is not the same as an HTTP proxy, a firewall permission, an authenticated service session or a generic way to initiate inbound connections. AWS [NAT gateway documentation](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html) distinguishes public and private connectivity and describes IPv4 plus DNS64/NAT64 use cases. IPv6 outbound-only designs can involve different resources; “all private egress requires IPv4 NAT” is too broad.

The older zonal public-NAT design places a public NAT gateway in an appropriate public subnet and routes private workload egress toward it. Zone affinity and failure/cross-zone paths matter. Current AWS docs also describe [regional NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateways-regional.html): one regional resource can expand across workload Availability Zones, with automatic or manual address/zone management. The docs state that it does not require a public subnet to host the gateway and does not support private NAT connectivity. Private-NAT cases retain zonal requirements.

This changes the design lesson. “Always create one NAT gateway in every zone” is no longer a universal prescription, yet “one regional NAT means no zonal considerations” is also wrong. AWS documents that expansion to a newly used zone can take up to 60 minutes, during which relevant traffic may be handled across zones. Review current availability, expansion mode, address/port capacity, routes, recovery and pricing for the deployment. A regional resource name alone does not prove every path is already local or free of cross-zone effects.

Google [Cloud NAT](https://cloud.google.com/nat/docs/overview) has a different architecture. Its docs describe distributed translation configured through Cloud Router, which supplies control-plane configuration rather than acting as a proxy VM forwarding every packet. Public/private NAT capabilities, address allocation and port capacity need their own regional/provider semantics. Replacing the product name in an AWS NAT diagram is not an adequate Google Cloud explanation.

Azure's [current default outbound guidance](https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/default-outbound-access) is version-sensitive. For APIs released after March 31, 2026, new virtual networks default to private subnets requiring an explicit outbound method; older API versions and existing virtual networks retain documented differences. This is not “all existing Azure VMs lost Internet access on one date.” Prefer explicit, reviewed egress design and verify the actual subnet/API configuration instead of depending on implicit default behavior.

NAT also has finite mapping resources. Many connections to a popular destination can pressure source-port allocations even when bandwidth looks low. Connection reuse, destination distribution, address allocations, timeouts and provider limits matter. Increasing retries can make mapping pressure worse. Observe the actual resource and scope before increasing capacity; do not interpret every connection timeout as a bandwidth problem.

## Private access is a service path, not universal network peering

AWS [PrivateLink](https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html) provides supported private service/resource connectivity through defined endpoint relationships. It is not a general promise that every address in two VPCs can route to every other address. Endpoint acceptance, supported service/region, interface placement, policy, DNS and application authorization form part of the path. A private IP does not replace TLS identity or an IAM/data policy.

An interface endpoint and an [S3 gateway endpoint](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html) are not interchangeable products. A gateway endpoint uses route-table integration for supported services and has different placement, policy and charging behavior from a per-zone interface endpoint. An application using an unexpected public hostname, proxy or DNS configuration may continue along a different path. Verify the resolved destination and effective routing before assuming a newly created endpoint removed NAT processing or public egress.

Azure [Private Link](https://learn.microsoft.com/en-us/azure/private-link/private-link-overview) and Google [Private Google Access](https://cloud.google.com/vpc/docs/private-google-access) likewise define particular connectivity mechanisms. They are not a provider-neutral synonym for peering. DNS-zone associations, permitted service addresses, endpoint/resource policy and on-premises integration differ. Explain the mechanism required for the exact service and client rather than saying “enable private access everywhere” and assuming one switch controls all paths.

[VPC peering restrictions](https://docs.aws.amazon.com/vpc/latest/peering/invalid-peering-configurations.html) include non-transitive relationships and overlapping-address constraints. Two existing peering links do not necessarily give their remote peers a transit path through a third VPC or its gateway. [Transit Gateway](https://docs.aws.amazon.com/vpc/latest/tgw/what-is-transit-gateway.html) supplies a different hub-style connectivity model with attachments and route tables. VPN and dedicated-connectivity paths introduce their own routing, encryption, bandwidth and operational contracts; a dedicated circuit is not automatically end-to-end application encryption.

Multi-cloud designs need deliberate route propagation, nonoverlapping ranges, DNS forwarding, MTU, asymmetric-path handling, identity and failure detection. A transit product can simplify some connectivity while adding a shared dependency and billable processing. The best design is the one whose required paths and recovery behavior are demonstrable under its constraints, not the one with the most network products in the diagram.

## Load balancing divides connections and trust boundaries

An L4-oriented balancer handles transport flows under its supported protocols; an L7 proxy understands application routing such as HTTP hosts, paths or gRPC methods. Those are categories, not a universal table of fixed microsecond latency or unlimited throughput. AWS [ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html), [NLB](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/introduction.html) and [Gateway Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/gateway/introduction.html) serve different protocol/path roles. Choose using listener/target support, source identity, failure behavior and operational requirements.

A proxy can terminate one client connection and create a distinct origin connection. Client HTTP/2, origin HTTP/1.1, target gRPC, TLS termination and TLS passthrough are separate capabilities. Verify both listener and target protocols; a client-facing protocol option does not prove identical framing reaches the application. [Network Http Evolution](../02-protocols/network-http-evolution.md) explains why multiplexing, connection reuse, transport blocking and application deadlines still matter.

TLS on both legs also does not guarantee the same authentication semantics. AWS's [ALB target-group documentation](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-target-groups.html) explicitly says it does not validate target certificates for HTTPS target connections. That is a provider-specific contract, not a TLS configuration to copy into an arbitrary reverse proxy. Distinguish encrypted transport, certificate validation, platform packet/path assurances and application identity when assessing the resulting trust boundary.

Health checks observe a configured path and criteria. A successful `/health` can coexist with failed authentication, exhausted dependencies or a broken user operation. Current [ALB health documentation](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html) describes fail-open behavior when all registered targets in the relevant group are unhealthy. Therefore “unhealthy targets never receive traffic” is not universally true. Health intervals, thresholds, registration, draining and caller connection reuse affect recovery. Test the application's useful outcome separately from the probe.

Forwarding headers need a trust model. `X-Forwarded-For`, `Forwarded` and scheme headers can be supplied by an arbitrary client unless an owned ingress validates, removes, appends or overwrites them under a defined policy. [RFC 7239](https://www.rfc-editor.org/rfc/rfc7239.html) and AWS's [ALB forwarding-header behavior](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/x-forwarded-headers.html) describe different syntax and processing choices. Treating the leftmost string as a verified identity without knowing the trusted proxy chain can misattribute requests or weaken access checks.

The local proxy exercise demonstrates the distinction. A direct client sends a fabricated forwarding address and `https` claim over plain HTTP; the origin receives those strings while its actual peer remains loopback. The owned proxy instead overwrites those claims with its observed client peer and incoming `http` scheme. That is one deliberate trust contract, not a claim that every ALB uses overwrite mode or that a header authenticates an end user. Origin access should be constrained to the intended ingress path when its identity claims are relied upon.

## CDN cache identity is a correctness boundary

A CDN can reduce origin traffic by serving stored representations near clients, but proximity is not necessarily geographic nearest and a cache hit is not automatically correct. The cache key, forwarded origin inputs, authorization, freshness, validation and invalidation must agree on which responses are interchangeable. [HTTP caching](https://www.rfc-editor.org/rfc/rfc9111.html) defines cache-control semantics; a managed CDN adds product-specific configuration and behavior.

A URL path alone is often insufficient. Query parameters, authority, selected headers and cookies can change the representation. Forwarding a representation-changing input to the origin without including the necessary distinction in the cache key can reuse the wrong response. Including every possible header/cookie can destroy reuse and increase cost. [CloudFront cache-key documentation](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/controlling-the-cache-key.html) separates key design from related origin-request configuration.

```mermaid
flowchart LR
    R[Request identity and representation inputs] --> K[Declared shared cache key]
    K --> H{Eligible fresh entry?}
    H -->|yes| C[Return stored representation]
    H -->|no| O[Origin request with required inputs]
    O --> A[Response admission and freshness policy]
    A -->|eligible for storage| K
    R -->|credentials or known private path| B[Bypass shared cache]
    A -->|private or no-store| B
```

The [actual loopback fixture](../examples/cloud_proxy_contract.py) includes a deliberately unsafe path-only proxy. Caller A's account response is reused for caller B, even though the origin marked it `private, no-store`. The counterexample shows a concrete data leak rather than merely advising “do not cache personal data.” The safer lesson proxy bypasses shared cache for supplied credentials, refuses its origin's no-store responses, separates authority/query/language variants, expires an entry and refetches it, and does not cache the tested failures.

That small proxy is not an RFC-compliant cache or CloudFront emulator. It implements a fixed one-second freshness contract solely to make the distinctions reproducible. It does not implement full `Vary` processing, conditional revalidation, `s-maxage`, stale allowances, range handling, distributed invalidation or every authorization rule. Product configuration must be validated against the actual CDN, not inferred from this local exercise.

One important product-specific counterexample comes from [CloudFront TTL behavior](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Expiration.html): a positive minimum TTL can make CloudFront cache content even when the origin sends `no-cache`, `no-store` or `private`. An origin header alone therefore does not establish the intended privacy behavior of an arbitrary cache policy. Review key/admission/TTL settings together, and verify intended bypasses as well as successful hits. Different directives also differ in meaning: `no-cache` generally requires validation before reuse rather than forbidding storage outright.

Public cacheable assets benefit from content-addressed or versioned names, explicit freshness and controlled invalidation. Personalized APIs often need bypass or a carefully justified identity partition. Cached errors have their own policy and can prolong an outage after the origin recovers. Measure origin fetches and correct user-visible outcomes, not just hit ratio. A cache that leaks an account can have an excellent hit rate.

Origin protection closes another path. Signed viewer URLs/cookies, CDN-to-origin authorization and storage access controls solve different relationships. CloudFront's [S3 origin-access control documentation](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) describes restricting the origin path; merely putting a CDN in front of a still-public origin does not force callers through the CDN's policy. Custom HTTP origins have different supported controls. Verify hostname/certificate configuration and avoid a DNS/origin configuration that routes the CDN back into itself.

## Service connectivity and serverless networking

AWS App Mesh's published support deadline, **September 30, 2026**, has passed. Its [official notice](https://docs.aws.amazon.com/app-mesh/latest/userguide/what-is-app-mesh.html) says App Mesh console/resources are unavailable after that date. It should not be taught as a new supported deployment choice. The notice does not justify invented adoption figures, claims about AWS's motives, or a universal one-to-one replacement architecture.

[ECS Service Connect](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-connect.html), [VPC Lattice](https://docs.aws.amazon.com/vpc-lattice/latest/ug/what-is-vpc-lattice.html) and independently operated meshes solve overlapping but different needs. Lattice supplies managed service/resource connectivity with supported associations and integrations; that is not generic network peering or a guarantee that every protocol receives the same authorization features. Its [listener documentation](https://docs.aws.amazon.com/vpc-lattice/latest/ug/listeners.html) distinguishes HTTP, HTTPS and TLS, including TLS passthrough behavior and WebSocket considerations. Calling it unlimited plain-TCP support erases those distinctions.

Lattice [auth policies](https://docs.aws.amazon.com/vpc-lattice/latest/ug/auth-policies.html) define service/service-network principal access with IAM-related evaluation requirements. Policy propagation, identity policies, signed-request handling, resource associations and supported request paths matter. The literal string `AWS_IAM` in a configuration is not proof that a request was authenticated and authorized. Resource connectivity and service-request authorization have distinct policy scopes; verify the intended relationship before copying a wildcard example.

A service mesh likewise has a control plane, dataplane, identity lifecycle and operational cost. Sidecar, per-node and waypoint architectures see different context and handle different functions. [Network Kubernetes Deep Dive](network-kubernetes-deep-dive.md) covers current ambient/sidecar roles and why “sidecarless” does not mean no proxies. Workload mTLS does not replace application-user authorization, and retries in meshes and clients can multiply ambiguous writes. Use a tested requirement and failure schedule rather than a fixed service-count threshold or invented overhead ranking.

Serverless execution does not remove networking. A [VPC-connected Lambda](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html) needs the documented paths to private resources and public dependencies; placing its configuration in a public subnet does not automatically give the function the Internet connectivity of a public-addressed VM. Interfaces, concurrency, DNS, egress and endpoint policies need analysis at the platform boundary.

Google [Cloud Run Direct VPC egress](https://cloud.google.com/run/docs/configuring/vpc-direct-vpc) is a current example of direct integration without assuming every workload needs the older connector architecture. Route selection, supported subnet/region configuration, network tags, scaling/address capacity and egress settings still matter. Do not translate a container's `localhost`, public endpoint or VPC setting into a guarantee about all managed-service paths. Check the platform's documented ingress and egress relationships separately.

## Cost follows the path and its billing units

Draw the actual path before estimating its cost. Gateway hours, processed data, cross-zone/region transfer, endpoint hours, public addresses, load-balancer capacity units, requests, logs and origin egress can have different populations and applicability. The same byte may incur several charges along a path, while another byte never visits the gateway because a cache or endpoint answers earlier. Summing interface counters without understanding duplication and encapsulation can double-count traffic or miss billable processing.

```mermaid
flowchart LR
    W[Workload byte population] --> P[Selected path and traversed resources]
    P --> N[Gateway hours and processed units]
    P --> E[Private endpoint hours and processed units]
    P --> C[CDN requests transfer and origin misses]
    N --> T[Applicable transfer and other path charges]
    E --> T
    C --> T
    T --> B[Region date tier currency and allocation model]
```

The current [AWS VPC pricing page](https://aws.amazon.com/vpc/pricing/), [PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/) and [Google Cloud NAT pricing](https://cloud.google.com/nat/pricing) describe their respective dimensions. Use the exact region, resource mode, direction, tier, billing unit and agreement for a quote. Neither a copied US-region rate nor a universal 730-hour month is a timeless property of networking. Decimal GB and binary GiB also differ; label the actual unit instead of silently substituting one for the other.

The following executable example uses **fictional rates**, not current provider prices. One gateway row charges ten hours plus two decimal GB of processing. A separate transfer row charges one decimal GB. The different byte populations are intentional. The model charges every supplied row, so duplicate path rows duplicate cost rather than being magically deduplicated by a shared name.

```python
from decimal import Decimal as D
from cloud_path_models import PathFee, path_total

fees = [PathFee('gateway', D(10), D('.02'), 2 * 10**9, 10**9, D('.03')),
        PathFee('transfer', D(0), D(0), 10**9, 10**9, D('.08'))]
assert path_total(fees) == D('.34')
```

This is linear arithmetic with caller-supplied applicable fees, not a complete tiered billing engine. It excludes discounts, minimum billable increments, taxes, currency conversion and provider exceptions unless explicitly represented. The tests distinguish idle hourly floors, invalid populations, decimal/binary units and independent processing/transfer rows. Use it to expose assumptions before consulting the actual pricing model, not to certify an invoice.

An endpoint can avoid one NAT path while adding endpoint-hour/data charges. A centralized egress design can reduce resource count while increasing transfer, failure concentration or cross-zone traffic. A CDN can reduce origin bytes but add request and edge-transfer charges. Regional NAT expansion changes locality over time. Choose a path satisfying reliability, security and latency requirements, then compare complete applicable costs per useful outcome. A lower gateway bill that breaks dependency access is not a successful optimization.

[Ai Cost Optimization](../../../400-ai-ml/05-production/ai-cost-optimization.md) connects this reasoning to useful completed tasks, retries and admission. An AI service uploading source documents, fetching models, calling providers and streaming responses can have very different traffic populations. Keep content governance, private access, cache identity, latency and cost in one workload analysis instead of treating network savings as independent of correctness.

## A deployable design needs relationships and evidence

A concrete AWS-oriented application design might place a public ingress resource across supported zones, private application endpoints behind it, and data resources on deliberately restricted paths. It would specify listener and origin protocols, application port/group relationships, a meaningful health check, resolver behavior, egress or service endpoints, and a deployment/drain policy. A current regional or zonal NAT choice would follow actual requirements, not an inherited template. Other providers need their own scope and resource mapping.

For CDN-backed assets, define which authority/path/inputs produce each representation, origin access restrictions, cache policy/TTL, error caching and certificate names. For a private API, define consumer identity, authorization, endpoint/DNS association and return path. These are reviewable relationships. A thousand-line Terraform example using mutable provider/module versions and broad policies can look complete while omitting one of them.

[Infrastructure As Code](../../devops/infrastructure-as-code.md) explains provider/schema versions, state ownership, plan identity, drift and sensitive data. A production configuration should pin supported provider/module versions, expose required environment-specific inputs, validate address/policy relationships, and preserve a reviewed plan-to-apply path. Syntax validation and a successful plan are useful but do not execute every data path, authorize every request or prove recovery. This chapter replaces unverified deployable-looking fragments with documented resource relationships and bounded runnable examples; no cloud apply or account action is performed.

The [planning tests](../examples/test_cloud_path_models.py) run entirely with the standard library. They cover address/surge and subnet boundaries, a declared longest-prefix model, blackhole/ambiguous-route counterexamples, billing-unit inputs and complete supplied path rows. The [HTTP fixture](../examples/cloud_proxy_contract.py) runs one origin and two owned loopback proxies, checks identity/key/freshness differences and closes its listeners and threads. Its intentionally unsafe mode exists to demonstrate the failure, not as a configuration to deploy.

```bash
python3 -m unittest discover \
  -s 300-systems/networking/examples -p test_cloud_path_models.py -v
python3 300-systems/networking/examples/cloud_proxy_contract.py
```

The [execution record](../../../900-system/_audits/cloud-network-checks-2026-10-30.json) records exact model/native checks, source receipts, example execution and scope. No private cloud data, account credentials, public application listeners, global proxy/resolver configuration or provider deployment is involved. These local results support the explanations without pretending to test a managed service that was never called.

## Diagnose with evidence at the right boundary

Start with the caller, resolved destination, source address, protocol and time budget. Follow selected routes and translation, security/policy decisions, load-balancer target state, TLS identity and application response. Then account for caches and connection reuse: a cache hit may not contact the origin, a proxy may use an existing origin connection, and a timed-out caller may have triggered a completed remote effect. Observe one controlled operation rather than changing several network layers at once.

AWS [Reachability Analyzer](https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html) analyzes supported network configuration paths and blocking components. That is different from executing a real authenticated application request. [VPC Flow Logs](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html) provide traffic metadata at configured resource/aggregation boundaries, not decrypted application payload or proof of business success. Load-balancer/CDN logs, origin traces and application outcomes answer additional questions. Correlate their clocks, identities and populations before concluding they contradict each other.

For an unexpected timeout, distinguish missing route, policy drop, mapping pressure, listener refusal, TLS failure, unhealthy/empty target set, proxy deadline and application queue. For wrong content, inspect cache identity, origin inputs, authorization and freshness before assuming a transport defect. For a bill increase, identify which path/resource population changed rather than attributing every byte to Internet egress. [Network Observability](../04-operations/network-observability.md), [Network Troubleshooting Advanced](../04-operations/network-troubleshooting-advanced.md) and [Performance Optimization](../../architecture/performance-optimization.md) extend these diagnostic methods.

<details>
<summary>Does a route to an Internet gateway make every IPv4 instance in the subnet publicly reachable?</summary>

No. Addressing, resource behavior, listener and policy must supply the rest of the path. The route describes forwarding, not authentication or automatic public addressing.

</details>

<details>
<summary>Why can a positive CDN minimum TTL invalidate a privacy assumption based only on origin no-store?</summary>

The product's cache policy may force retention despite the origin directives. Review admission, key and freshness together, then test the intended credential and variant bypasses against that actual product.

</details>

<details>
<summary>Why is an interface endpoint not just a cheaper peering link?</summary>

It exposes supported service/resource relationships under endpoint, DNS and policy contracts. General routed connectivity, address scope, charging and transitivity differ.

</details>

<details>
<summary>Why can one NAT row plus one transfer row charge different byte counts?</summary>

Their billing boundaries can observe different traffic populations. State what traverses each resource, its direction and unit; do not multiply every quote by one convenient global byte number.

</details>

Continue through the remaining protocol and operational routes in [Networking Overview](../01-fundamentals/networking-overview.md), applying these path, identity and evidence distinctions to clients, real-time streams, observability and recovery. Use current provider docs for the specific deployment and the foundational networking chapters for mechanisms that survive product renaming.
