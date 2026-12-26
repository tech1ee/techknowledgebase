---
title: "IP Addressing and Routing: Prefixes, Next Hops, Translation, and MTU"
created: 2025-01-15
modified: 2026-10-30
technical_review: 2026-10-30
lang: en
type: concept
tags:
  - topic/networking
  - ip
  - routing
  - ipv4
  - ipv6
  - icmp
  - arp
  - nat
  - type/concept
  - level/intermediate
related:
  - "networking-overview.md"
  - "network-transport-layer.md"
  - "../03-infrastructure/network-cloud-modern.md"
prerequisites:
  - "network-fundamentals-for-developers.md"
  - "network-physical-layer.md"
status: published
---

# IP Addressing and Routing: Prefixes, Next Hops, Translation, and MTU

A host can reach its gateway but not a remote service. Its address looks correct, and a default route exists. The next questions are whether forwarding is enabled, which route wins, whether the return path exists, how local neighbour resolution works and whether the packet fits the outgoing link. None of those is answered by the address string alone.

This chapter develops those questions from address bits to actual forwarding. The shared local Linux exercise gives observable examples of bridge membership, IPv4 and IPv6 neighbours, longest-prefix selection, source NAT, hop limits and MTU. It uses documentation addresses and isolated virtual links, not Internet or cloud infrastructure. Start with [Network Fundamentals For Developers](network-fundamentals-for-developers.md) and [Network Physical Layer](network-physical-layer.md) for the application and link boundaries underneath it.

## An address needs a prefix and a network context

[IPv4](https://www.rfc-editor.org/rfc/rfc791.html) defines a connectionless datagram service with 32-bit source and destination addresses. [IPv6](https://www.rfc-editor.org/rfc/rfc8200.html) uses 128-bit addresses and a different header/extension architecture. IP does not provide TCP's ordered byte stream or an application-level completion receipt. Delivery, loss and policy depend on the path and supporting protocols.

An interface can have several addresses, and an address can change as a host moves or configuration changes. It is not a permanent user identity. A network namespace, VRF, routing policy, tunnel or administrative domain can also change how the same numerical address is interpreted or reached. A Docker container's loopback address is not automatically the host's loopback listener.

CIDR notation combines an address with a prefix length. In `192.0.2.129/26`, the first 26 bits describe the prefix under the intended interpretation. A network and an interface address are different objects: strict parsing of a network can refuse nonzero host bits, while an interface object retains the host address and provides its containing network. The [CIDR specification](https://www.rfc-editor.org/rfc/rfc4632.html) replaces historical classful assumptions with explicit prefixes.

```python
from ipaddress import ip_interface, ip_network
interface = ip_interface("192.0.2.129/26")
network = interface.network
assert str(network) == "192.0.2.128/26"
assert network.num_addresses == 64
assert str(network.broadcast_address) == "192.0.2.191"
assert len(list(network.hosts())) == 62
assert len(list(ip_network("192.0.2.0/31").hosts())) == 2
assert len(list(ip_network("192.0.2.7/32").hosts())) == 1
```

For an ordinary IPv4 broadcast subnet, subtracting network and directed-broadcast addresses gives the familiar host count. It is not a universal formula for every prefix. [RFC 3021](https://www.rfc-editor.org/rfc/rfc3021.html) specifies `/31` use on point-to-point links, and `/32` denotes a single address/host route. Whether a particular interface arrangement is operationally valid still depends on the device and design; a library's iterator is not a deployment approval.

Historical class A/B/C terminology can explain old allocations, but the first octet does not determine a modern route's actual mask. Prefixes can be divided with variable lengths to fit requirements. Plan address space with room for routing, growth, attachments and provider reservations rather than allocate only the theoretical number of application hosts.

## Address categories are not access-control rules

[RFC 1918](https://www.rfc-editor.org/rfc/rfc1918.html) reserves `10.0.0.0/8`, `172.16.0.0/12` and `192.168.0.0/16` for private internets. These addresses can be routed within an organization's networks. They are not intrinsically trusted, and they can overlap across independently managed networks. Connecting two organizations or virtual networks with the same range requires an explicit plan; private naming does not resolve the collision.

The examples use [IPv4 documentation ranges](https://www.rfc-editor.org/rfc/rfc5737.html) such as `192.0.2.0/24` and `198.51.100.0/24`. Do not copy them as globally assigned production space. Loopback, link-local, multicast, shared-use and other special ranges also have distinct meanings. A route or filter should match the category actually intended, not treat all unusual addresses as one private block.

Python's [ipaddress documentation](https://docs.python.org/3/library/ipaddress.html) defines classification properties with reference to special-purpose reachability rules. `is_private` is broader than “belongs to RFC 1918,” which is a useful counterexample when writing policy:

```python
from ipaddress import ip_address, ip_network
rfc1918 = [ip_network(x) for x in
           ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]]
example = ip_address("192.0.2.1")
assert not any(example in block for block in rfc1918)
assert example.is_private  # Current Python classification is not RFC 1918 membership.
```

Validate the exact library/version and policy definition when using such flags. A boolean classification does not verify destination ownership, prevent DNS rebinding or authorize a request. [Auth Authorization Models](../../security/auth-authorization-models.md) and [Auth Api Service Patterns](../../security/auth-api-service-patterns.md) provide the broader policy connection where applicable; application/resource authorization remains separate from address selection.

## IPv6 changes more than the address width

An IPv6 address is written in hexadecimal groups with permitted zero compression. A prefix length still selects leading bits, and a `/128` can identify a host route. Avoid enumerating every address in a large prefix just to inspect it; use counts, boundaries and bounded iteration. Equivalent textual forms should be parsed and compared as addresses rather than treated as different identities because their strings differ.

```python
from ipaddress import IPv6Address, IPv6Network
address = IPv6Address("2001:0db8:0010:0000:0000:0000:0000:0002")
assert str(address) == "2001:db8:10::2"
assert address in IPv6Network("2001:db8:10::/64")
assert IPv6Network("2001:db8:10::/64").num_addresses == 2 ** 64
```

The [IPv6 documentation prefix](https://www.rfc-editor.org/rfc/rfc3849.html) is `2001:db8::/32`. Link-local addresses need link/interface context, so the same link-local next-hop value can require a scope/zone to identify the intended interface. [Unique-local addressing](https://www.rfc-editor.org/rfc/rfc4193.html) provides another scope with allocation rules; it is not a substitute for a firewall or a guarantee against every independently chosen prefix collision.

IPv6 uses multicast for functions that differ from IPv4 broadcast behavior. Anycast uses an address served from multiple locations, with routing deciding where packets go; “nearest” is a routing/policy result rather than a promise of minimum physical distance or latency. A global IPv6 address does not require unrestricted inbound access. Equally, the absence of an IPv4-style address-conservation need does not mean address translation can never appear in an IPv6 deployment.

IPv6's fixed base header and extension headers differ from the IPv4 header, including fragmentation and checksum arrangements. TTL's analogous forwarding field is Hop Limit. Host configuration may use static settings, Router Advertisements, SLAAC, DHCPv6 or combinations under the design. The local fixture assigns addresses explicitly with `nodad`; it does not test Duplicate Address Detection, Router Advertisements or automatic address configuration.

The header fields also need version-specific interpretation:

| Field/accounting | IPv4 | IPv6 |
|---|---|---|
| Base/header size | 20 bytes without options; up to 60 with options | 40-byte base header;extension headers add to it |
| Length field |Total Length includes the IPv4 header |Ordinary Payload Length excludes the 40-byte base header |
| Forwarding budget | TTL | Hop Limit |
| Upper-layer identification | Protocol field | Next Header can identify an extension or upper-layer protocol |
| Fragment information | Identification,flags and fragment offset in the IPv4 header | Source fragmentation uses a separate fragment header |
| Header checksum | Covers the IPv4 header,not arbitrary application content | No checksum in the IPv6 base header;other integrity mechanisms have their own scope |

A transport port is not a field of either base IP header. A capture's displayed length must be interpreted at its selected layer. The lab's ordinary echo request has 56 data bytes plus an 8-byte ICMP header and 20-byte IPv4 header: 84 IP bytes. Its untagged virtual Ethernet capture reports 98 bytes with the 14-byte Ethernet header and no claim of captured FCS. This concrete accounting connects the header model to the observed packet instead of treating every “packet size” as the same number.

## Find the next hop before resolving its link address

A host first determines the applicable route and outgoing interface. For an on-link IPv4 destination, it may need the destination's link address. For an off-link destination, it normally resolves the next-hop gateway's link address while keeping the remote destination IP in the packet. The [ARP specification](https://www.rfc-editor.org/rfc/rfc826.html) describes address resolution for the relevant local-link context.

```mermaid
flowchart LR
    P[Packet for remote IP] --> R[Selected route and interface]
    R --> G[Next-hop gateway IP]
    G --> A[ARP or IPv6 neighbour discovery]
    A --> F[Frame addressed to next-hop MAC]
    F --> N[Router repeats forwarding decision]
```

In the native topology, A is `192.0.2.2/24`, its router is `192.0.2.1`, and B is `198.51.100.2/24` behind another router interface. After communication, A has a neighbour entry for `192.0.2.1` and no direct ARP entry for the remote B address. The captured routed packet retains A and B as IP endpoints before NAT, while the outgoing Ethernet frame uses the router's other interface MAC and B's MAC.

ARP cache state is temporal and implementation-dependent. A failed or incomplete resolution can persist briefly while probes or queued packets are handled. The VLAN exercise clears only its own fixture neighbour entries after changing membership so the next observation is not confused by prior failed resolution state. This is not an instruction to flush production caches indiscriminately.

[IPv6 Neighbour Discovery](https://www.rfc-editor.org/rfc/rfc4861.html) uses ICMPv6 messages and includes address-resolution, reachability and router-related functions. The lab observes an IPv6 neighbour mapping without using ARP. Neither a conventional ARP entry nor a plain neighbour-advertisement exchange is equivalent to an authenticated user/workload permission. [Network Security Fundamentals](../04-operations/network-security-fundamentals.md) develops the enforcement and threat context.

## Route selection has both control and forwarding decisions

A routing system learns or configures candidate routes, selects paths under policy and installs information used for forwarding. The RIB/FIB distinction is useful here: route knowledge and the actual forwarding lookup are related without being identical. A source route, policy rule, VRF or selected table can affect which lookup context applies.

Within an applicable IP forwarding table, longest-prefix matching selects the most specific matching destination prefix under its semantics. A default route is a `/0` fallback, not an override for every more-specific route. Preference and metrics help choose among relevant candidates, but a lower metric on a broader prefix does not generally defeat a more-specific forwarding match. Protocol selection, administrative preference and implementation-specific tie-breaking should not be collapsed into one universal metric formula.

The [Linux route reference](https://man7.org/linux/man-pages/man8/ip-route.8.html) distinguishes route types, metrics and lookup behavior. The exercise first forwards through a connected `/24`. Adding a more-specific `/25` blackhole makes the chosen destination unreachable; adding a still-more-specific `/32` link route restores it despite metric 999. This demonstrates actual Linux forwarding behavior in one selected policy context, not every vendor's full control-plane selection algorithm.

```mermaid
flowchart TB
    D[Destination 198.51.100.2] --> T[Applicable table and policy]
    T --> A[Connected 198.51.100.0/24]
    T --> B[Blackhole 198.51.100.0/25]
    T --> C[Host 198.51.100.2/32 metric 999]
    A --> L[Longest applicable prefix wins]
    B --> L
    C --> L
    L --> H[Host route when present]
```

A router also needs forwarding enabled, valid neighbour resolution and a usable return path, plus permission under applicable filters. The fixture's routes alone do not deliver the packet while IPv4 forwarding is disabled. Enabling it permits the intended path. Seeing one forward-route entry therefore does not prove an end-to-end connection.

Equal-cost multipath, flow hashing and convergence can send different flows or later packets along different paths under the implementation. Forward and return traffic can also be asymmetric. A firewall or stateful translator may impose additional path requirements. Diagnose the actual source, table, destination, time and return path before claiming a route is correct for every client.

## Subnet allocation and aggregation must preserve the intended set

Subnetting divides a prefix into more-specific prefixes. For example, a `/26` divides into four `/28` networks, not sixteen. Aggregation combines compatible coverage into fewer prefixes. A broader summary that also covers unintended ranges can attract traffic for addresses the system cannot actually reach.

```python
from ipaddress import ip_network, collapse_addresses
parent = ip_network("192.0.2.128/26")
children = list(parent.subnets(new_prefix=28))
assert len(children) == 4
assert sum(n.num_addresses for n in children) == parent.num_addresses
assert list(collapse_addresses(children)) == [parent]
```

Use the result as an address-set calculation, then review ownership, holes, overlapping attachments and actual route advertisements. A host's ability to parse a prefix does not grant authority to announce it. Address planning for a cloud subnet also needs the provider's actual reservation and attachment rules, which are not encoded in generic CIDR math. [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md) and [Cloud Overview](../../cloud/cloud-overview.md) connect those deployment details.

## Dynamic routing exchanges reachability under protocol and policy

Static routes are explicit configuration, useful when the design and recovery responsibilities justify them. Dynamic protocols exchange reachability and react to changing topology under their own policy, timers and failure assumptions. Neither approach automatically proves availability or removes the need for route ownership and observation.

[OSPF](https://www.rfc-editor.org/rfc/rfc2328.html) is a link-state interior routing protocol with topology and area concepts. [BGP](https://www.rfc-editor.org/rfc/rfc4271.html) exchanges reachability and path attributes between participating speakers, commonly across autonomous-system boundaries and within associated routing designs. BGP is policy-driven; it is not simply “choose the shortest physical path” or a universal minimum-AS-count oracle.

[RPKI origin validation](https://www.rfc-editor.org/rfc/rfc6811.html) can assess a route's origin/prefix authorization under the validation system. A Valid result is not a cryptographic proof of every AS-path hop, confidentiality, forwarding availability or application identity. Operational filtering, export policy and recovery still matter. These protocols are primary-source explanations here: the namespace lab does not run OSPF, BGP or an RPKI validator.

## NAT rewrites addresses; policy decides access

[Traditional NAT](https://www.rfc-editor.org/rfc/rfc3022.html) includes address/port translation arrangements that change the visible packet endpoints. Source NAT changes source information on the relevant direction; destination NAT changes the selected destination. Port multiplexing can allow several internal flows to share an address through distinct mappings. Mapping lifetime and state become operational dependencies.

The native UDP exchange first reaches B with source `192.0.2.2`. After a scoped source-NAT rule on the router, a fresh flow reaches B with the router's outgoing address, `198.51.100.1`. B replies to that observed endpoint, and the configured state handles the translation for the fixture. This does not demonstrate every NAT mapping/filtering behavior, hairpin case, failover or arbitrary transport protocol.

```mermaid
flowchart LR
    A[A 192.0.2.2] --> R[Router source NAT for selected flow]
    R --> B[B observes source 198.51.100.1]
    B --> S[Reply follows mapping state]
    S --> A
```

Address translation can affect reachability, but it is not a complete authorization policy. A port-forward rule can expose an internal service; an IPv6 network without address conservation can still enforce inbound stateful policy. [RFC 4864](https://www.rfc-editor.org/rfc/rfc4864.html) separates local-network protection concerns from an assumption that NAT is the security mechanism. Name which flow, principal and enforcement rule are intended rather than infer trust from address hiding.

Large or layered translations can also complicate logs, source attribution, idle timeouts and connection capacity. A shared external address is not one user. NAT traversal and real-time systems have their own protocols and assumptions; see [Network Realtime Protocols](../02-protocols/network-realtime-protocols.md). The basic address-rewrite example does not certify a public exposure or traversal design.

## ICMP and hop limits carry useful but bounded evidence

[ICMPv4](https://www.rfc-editor.org/rfc/rfc792.html) and [ICMPv6](https://www.rfc-editor.org/rfc/rfc4443.html) support control/error functions, including information used by diagnosis and path mechanisms. Echo requests are only one use. Filtering every ICMP message can break useful control feedback, while accepting arbitrary traffic without a defined policy is another mistake. Select messages and scope according to the actual protocol and design.

A forwarding router decrements the relevant IPv4 TTL or IPv6 Hop Limit. The fixture sends an IPv4 probe with TTL 8 and captures TTL 7 on the router's outgoing interface; a TTL 1 probe expires at that router. This is a hop-budget observation, not an elapsed-time deadline or proof of which application consumed the data. [Network Transport Layer](network-transport-layer.md) develops transport and application timing separately.

Traceroute varies probe hop limits and interprets returned messages under a chosen method. Missing responses can reflect filtering or rate limiting; the return route can differ; load balancing can expose different responders. A displayed hop sequence is not a complete immutable topology or a latency attribution for every user operation. [Network Troubleshooting Advanced](../04-operations/network-troubleshooting-advanced.md) and [Network Tcpdump Wireshark](../04-operations/network-tcpdump-wireshark.md) deepen capture and path investigation.

## MTU and fragmentation differ between IPv4 and IPv6

A link MTU limits the applicable network-layer packet on that link. A path can have a smaller limit than the sender's initial interface. Additional encapsulation changes how much space remains for an inner packet, and the reverse path can have a different constraint. A universal “set every VPN to 1400” instruction ignores that design.

An IPv4 sender can set Don't Fragment and learn a smaller path limit from the resulting ICMP feedback, as described in [RFC 1191](https://www.rfc-editor.org/rfc/rfc1191.html). Without that prohibition, a router can fragment an IPv4 packet, leaving the destination to reassemble it with associated state and costs. IPv6 instead requires a forwarding router to reject an oversized packet with Packet Too Big; it does not create fragments on the sender's behalf. [RFC 8201](https://www.rfc-editor.org/rfc/rfc8201.html) explains the host's path adaptation, while source fragmentation is a separate mechanism. [Packetization-layer discovery](https://www.rfc-editor.org/rfc/rfc8899.html) offers another approach under its protocol assumptions.

In the lab, the outgoing router/destination link is reduced to MTU 1280. A 1400-byte ICMP payload plus headers does not fit unchanged. The IPv4 DF case reports the smaller MTU; the permitted-fragmentation case can complete; the IPv6 case reports Packet Too Big rather than router fragmentation. The execution record retains the actual error and capture text. The experiment is not an Internet PMTU black-hole simulation or throughput benchmark.

IPv6 specifies a minimum link-MTU service of 1280 octets;links unable to supply it directly need adaptation below IPv6. That minimum does not make every path 1500 or every application payload 1280 bytes.

Small probes may pass while larger exchanges fail. TCP MSS influences TCP segment construction, not every UDP datagram or every encapsulated packet's complete path limit. Diagnose protocol, packet size, DF/fragment behavior and feedback location before changing broad settings. [Network Latency Optimization](../04-operations/network-latency-optimization.md) connects such failures to client deadlines and user-visible symptoms.

## Reproduce and interpret the isolated exercise

The [runner](../examples/linux_link_runtime.py) accepts a dedicated `colima-tech-link-*` Docker context, an image built from the [Dockerfile](../examples/link-routing-lab/Dockerfile) and a dedicated `tech-link-owned-*` host directory mounted into that VM. Prepare those owned inputs rather than reuse the default host network. The Dockerfile requires an explicit reviewed Python base reference and installs the named Linux tools; a base digest does not freeze future package repositories.

On the reviewed macOS host, a preparation sequence with the locally installed Colima and Docker CLIs is shown below. It creates a uniquely named VM and a private shared directory. The base digest identifies the image used in this review; the package-install step still depends on the selected repositories and date. Preserve the directory spelling supplied to the mount when invoking the runner.

```bash
LAB_SHARED_DIRECTORY=$(python3 -c 'import tempfile; print(tempfile.mkdtemp(prefix="tech-link-owned-"))')
LAB_PROFILE="tech-link-$(python3 -c 'import uuid; print(uuid.uuid4().hex[:8])')"
LAB_CONTEXT="colima-$LAB_PROFILE"
LAB_IMAGE="$LAB_PROFILE:lab"
BASE_IMAGE="python@sha256:cd89c30eda26ee911a4611b18680086e0ea42e6f5f8cbe653d07fa7958c9cec8"
colima start --profile "$LAB_PROFILE" --runtime docker --vm-type vz --cpu 2 --memory 2.5 --disk 16 --activate=false --ssh-config=false --ssh-agent=false --mount "$LAB_SHARED_DIRECTORY:w"
docker --context "$LAB_CONTEXT" build --build-arg BASE="$BASE_IMAGE" -t "$LAB_IMAGE" 300-systems/networking/examples/link-routing-lab
python3 300-systems/networking/examples/linux_link_runtime.py --context "$LAB_CONTEXT" --image "$LAB_IMAGE" --shared-workspace "$LAB_SHARED_DIRECTORY"
```

After the run, stop and delete only the owned `LAB_PROFILE`, then remove its private shared directory when no process needs it. Check that the original Docker context remains selected;some teardown/environment combinations can change it. Preserve shared caches and other profiles. The execution record includes the actual teardown result for this run.

The actual container has no external interface and no host Docker socket, host network/PID namespace, credentials or host-proc mount. It needs privileged namespace operations inside the disposable VM. The inner script refuses pre-existing namespaces and an initial interface set beyond loopback. The generated namespaces, bridge, packet-capture files and container are removed; VM-level cleanup remains part of the caller's ownership contract.

The [execution record](../../../900-system/_audits/link-routing-checks-2026-10-30.json) reports 20 actual Linux checks and their kernel/tool versions. Mathematical Python examples execute separately and do not inflate the native or standard-library suite counts. The lab does not certify physical media, radio, firewall isolation, routing-protocol convergence, cloud infrastructure or a production recovery plan.

As practice, predict the next-hop MAC versus remote IP, the winner among the `/24`, `/25` and `/32` routes, the source B observes before and after NAT, and the error caused by the smaller outgoing link. Then explain which additional evidence would be needed for the actual application operation. Continue to [Network Transport Layer](network-transport-layer.md) and [Network Dns Tls](../02-protocols/network-dns-tls.md) before extending the path into container/cloud networking.
