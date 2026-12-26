---
title: "Physical and Link Layers: Signals, Ethernet, VLANs, and Wi-Fi"
created: 2025-01-15
modified: 2026-10-30
technical_review: 2026-10-30
lang: en
type: concept
tags:
  - topic/networking
  - ethernet
  - wifi
  - mac
  - physical-layer
  - layer2
  - type/concept
  - level/intermediate
related:
  - "networking-overview.md"
  - "network-ip-routing.md"
  - "../03-infrastructure/network-cloud-modern.md"
prerequisites:
  - "network-fundamentals-for-developers.md"
status: published
---

# Physical and Link Layers: Signals, Ethernet, VLANs, and Wi-Fi

Two computers have addresses in the same IPv4 prefix, but one cannot reach the other. The cable is connected and both interfaces report link up. That combination is possible: the endpoints may belong to different VLANs, a switch may be filtering traffic, neighbour resolution may fail or the physical link may carry errors despite remaining up. A link-state indicator establishes less than an application outcome.

This chapter follows signals into frames and frames through a local network. It separates physical capacity, Ethernet switching, VLAN membership and wireless access before connecting them to IP routing. Start with [Network Fundamentals For Developers](network-fundamentals-for-developers.md) for addresses, sockets and protocol boundaries. The linked Linux exercise demonstrates actual virtual link behavior; it does not measure a copper cable, optical budget or radio channel.

## Signals, symbols, and useful information are different rates

The physical layer represents information through electrical, optical or radio signals. A symbol can represent more than one bit, while coding, synchronization and error protection can consume part of the transmitted representation. A negotiated PHY rate is therefore not the application's goodput. Framing overhead, contention, retransmission, processing and competing traffic can reduce the useful rate further.

Bandwidth in hertz describes a frequency range; a rate in bits per second describes information transfer under a different definition. In an ideal noiseless baseband model, the Nyquist signaling argument gives up to `2B` symbols per second under its assumptions, and `2B * log2(M)` bits per second for M distinguishable levels. This is not a statement that `2B` is the maximum sampling frequency. Sampling a band-limited signal and constructing a zero-interference signaling system are related but different questions.

Shannon's [*A Mathematical Theory of Communication*](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf) develops channel capacity under specified probabilistic models. For the familiar additive white Gaussian noise model, `C = B * log2(1 + S/N)`, where the power ratio is linear. A decibel value must be converted before using the formula:

```python
import math
bandwidth_hz = 2_000
snr_db = 20
snr_linear = 10 ** (snr_db / 10)
capacity_bits_s = bandwidth_hz * math.log2(1 + snr_linear)
assert snr_linear == 100
assert math.isclose(capacity_bits_s, 13_316.4229655, rel_tol=1e-9)
```

This is a theoretical model calculation, not a prediction for a particular Ethernet or Wi-Fi product. Signal constraints, channel conditions, implementation, coding and permitted spectrum still matter. Peter Dordal's [encoding and framing chapter](https://intronetworks.cs.luc.edu/current2/html/links.html) provides a practical textbook route into the representations beneath packets.

## A PHY includes more than a cable category

Copper channels, multimode optical links, single-mode optical links and radio each have different loss, interference, distance, connector and equipment requirements. A medium name alone does not specify a supported distance at every rate. Check the exact PHY, transceiver, channel construction and installation requirements rather than attach one “40km” value to all single-mode fiber or one “550m” value to every multimode link.

The [IEEE 802.3 working group](https://www.ieee802.org/3/) maintains Ethernet standards covering many PHY families. The archived [1000BASE-T project](https://www.ieee802.org/3/ab/) and [10GBASE-T project](https://www.ieee802.org/3/an/) concern specific twisted-pair PHY work, not universal properties of every gigabit or ten-gigabit interface. A completed standards project, equipment support and the installed channel's qualification are separate evidence.

Line coding, scrambling, multilevel modulation and forward-error correction depend on the PHY. Do not describe all gigabit Ethernet as using 8b/10b or apply a fiber encoding diagram to 1000BASE-T. Dordal's [Ethernet chapter](https://intronetworks.cs.luc.edu/current2/html/ethernet1.html) distinguishes historical shared Ethernet and later families. Likewise, a simple Manchester example is an introduction to transition-based coding rather than a description of every modern Ethernet link.

Even coding overhead needs a denominator. Mapping eight information bits into ten transmitted bits gives 80% information efficiency, 20% redundancy as a share of the encoded stream, and 25% extra transmitted bits relative to the original eight. These are compatible descriptions of the same simple code,not contradictory measurements. Actual PHY efficiency also includes its other mechanisms;the block-code ratio alone does not predict application throughput.

A useful diagnosis records negotiated speed/duplex, link transitions, error/discard counters and changes over time. On hardware, inspect the intended transceiver and cable path before forcing speed or disabling negotiation. A changed command can hide a fault or create a mismatch. The native exercise below uses veth devices, so it cannot validate auto-negotiation, cable distance, optical power or physical error counters.

## MAC addresses identify link-layer traffic, not trusted people

Ethernet commonly uses 48-bit MAC addresses, conventionally displayed as six hexadecimal octets. The [IETF's IEEE 802 addressing guidance](https://www.rfc-editor.org/rfc/rfc9542.html) explains group and local-administration bits and relevant assignments. An address can be locally assigned, randomized, moved or duplicated. It is not a permanent authenticated serial number for a person or device.

In the first octet, the least-significant bit distinguishes an individual address from a group address; the next bit indicates local versus universal administration under the applicable format. The exercise deliberately uses locally administered unicast addresses beginning with 02:

```python
first_octet = int("02", 16)
assert first_octet & 1 == 0       # Individual/unicast bit.
assert first_octet & 2 != 0       # Locally administered bit.
```

A vendor-prefix lookup can be informative for an applicable registered allocation, but a locally assigned address does not establish that vendor or an authenticated workload. All-ones is the Ethernet broadcast address. Multicast addresses describe groups with protocol-specific behavior; delivery and filtering need to be understood in the actual switch/host configuration.

## Frames carry link addresses and protocol payload

An ordinary untagged Ethernet frame contains destination and source MAC addresses, a length/type field, payload/padding and a frame check sequence. The familiar minimum 64-byte and maximum 1518-byte frame sizes include the FCS but exclude the preamble/start delimiter and interframe gap; tag formats and supported larger frames change the accounting. Avoid mixing frame bytes on the medium with an IP packet's MTU or a TCP application's payload.

For the common Ethernet II interpretation, an EtherType such as 0x0800 identifies IPv4 and 0x86DD identifies IPv6. [RFC 894](https://www.rfc-editor.org/rfc/rfc894.html) describes IPv4 encapsulation on Ethernet, including the conventional 1500-octet IP limit for that mapping. A VLAN tag adds fields to the link frame; it does not increase the application data limit by magic.

```mermaid
flowchart LR
    D[Destination MAC six bytes] --> S[Source MAC six bytes]
    S --> V[Optional VLAN tag four bytes]
    V --> T[Type or length two bytes]
    T --> P[Payload including IP and padding]
    P --> F[FCS four bytes on applicable wire frame]
```

FCS detects accidental corruption under its design; it does not authenticate the sender or encrypt the payload. A normal host capture can omit the FCS and preamble. Offload and capture placement can also change which checksums, segments or tags appear in a trace. The lesson's virtual capture inspects MAC, IP and TTL fields, without claiming to measure wire CRC behavior.

## A bridge learns sources and forwards within a context

A learning bridge records source MAC information associated with an ingress port and VLAN context. It can then use destination information to forward a known unicast to the applicable port. Unknown unicast and broadcast forwarding depend on eligible ports, VLAN membership, topology state and configured filters. “Send every unknown frame to every physical port” is too broad.

The [Linux bridge documentation](https://www.kernel.org/doc/html/latest/networking/bridge.html) describes its forwarding and VLAN machinery. In the native exercise, endpointA and peerP share VLAN 10. After traffic passes, the forwarding database associates P's source MAC with port`vp` and VLAN 10. This is an actual kernel observation, not a claim that a switch learned a remote IP route from the destination MAC.

```mermaid
flowchart LR
    A[Endpoint A] ---|access VLAN10| B[Bridge filters by VLAN]
    P[Peer P] ---|access VLAN10| B
    Q[Peer Q] ---|access VLAN20| B
    B ---|VLAN10| R[Router interface]
    R --- X[Other IP prefix]
```

FDB entries can age or change when a device moves, and static/configured entries have different lifetimes. Duplicate or spoofed source addresses can confuse simplistic identity assumptions. A useful troubleshooting question is which entry, VLAN, port and topology state the switch actually uses, rather than whether an address appeared in a vendor database.

Layer2 loops can circulate frames and amplify broadcast or unknown-destination traffic. IP TTL does not solve an Ethernet forwarding loop because a bridge is not decrementing the IP hop counter as a router does. Spanning-tree mechanisms select forwarding topology under their protocol and configuration; rapid or multiple-spanning-tree variants add their own behavior. The lesson explicitly disables STP for its loop-free topology and does not test convergence or loop protection.

## VLAN membership partitions forwarding without providing encryption

An802.1Q tag carries priority/dei information and a12-bit VLAN identifier under the applicable bridge standard. Ordinary usable VLAN identifiers exclude reserved values. A port's treatment of untagged traffic, PVID, admitted tagged traffic and egress tagging are configuration decisions. “Access” and “trunk” are useful operational names, but inspect what the device actually admits and emits.

The native bridge has VLAN filtering enabled with no default PVID. A and P have untagged membership in VLAN 10; Q starts in VLAN 20 while using an IPv4 address from the same prefix. A can reach P but cannot directly resolve/reach Q across that VLAN boundary. Changing Q's port membership to 10 and clearing the fixture neighbour state restores the intended same-link communication. The test does not claim instantaneous convergence for arbitrary live switches.

This illustrates link-level segmentation. It does not make VLAN membership an authenticated capability, encrypt traffic or prohibit a configured router from forwarding between the segments. Management permissions, host attachment, allowed tags, routing and firewall policy must support the intended trust boundary. [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md), [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md) and [Network Security Fundamentals](../04-operations/network-security-fundamentals.md) extend that reasoning to other deployments, with their own review status.

## Wi-Fi adds radio conditions and shared-medium coordination

Radio communication depends on signal levels, noise/interference, channel use, distance, obstacles, antennas, device capabilities and local spectrum rules. A strong received signal is not proof of uncontested airtime or low latency. A high advertised PHY rate can coexist with lower application goodput because of overhead, retries, contention, power saving or a slower upstream path.

Classic CSMA/CA coordinates access using carrier sensing, contention/backoff and applicable acknowledgements. It does not guarantee that collisions never occur. Hidden transmitters and interference can still cause loss. Modern 802.11 mechanisms also include scheduled or coordinated transmissions, so it is misleading to reduce every current Wi-Fi exchange to one “polite conversation” analogy. By contrast, point-to-point full-duplex Ethernet does not use the shared half-duplex collision procedure of classic CSMA/CD.

| Familiar name | Associated family or scope | What to check rather than assume |
|---|---|---|
| Wi-Fi 4/5 | 802.11n/ac generations | Band, channel width, streams and peer support |
| Wi-Fi 6/6E | 802.11ax;6E denotes use of 6 GHz capabilities | Device/AP support and local spectrum availability |
| Wi-Fi 7 | 802.11be/EHT | Supported features, negotiated operation and actual workload |
| Wi-Fi 8 work | 802.11bn/UHR project | Draft/approval status rather than assumed deployed capability |

As checked October 30, 2026, the [IEEE 802.11 working-group page](https://www.ieee802.org/11/) reports 802.11bn draft work; it is not equivalent to a completed deployment guarantee. The [802.11be task-group history](https://www.ieee802.org/11/Reports/tgbe_update.htm) records final standards-board approval in September 2024. A marketed generation name, standards publication, certification profile and a product's implemented subset are different facts. Compare performance through the actual client/AP/path and workload.

Wireless link authentication/encryption also has its own configuration. [Wi-Fi Alliance security guidance](https://www.wi-fi.org/discover-wi-fi/security) describes current certification approaches such as WPA3. Personal and enterprise deployments have different identity arrangements; a shared network password is not the same as a per-user application permission. Link encryption does not replace HTTPS, and a successful association does not prove that every peer on the network is trustworthy.

## MTU and frame size connect this chapter to routing

An interface MTU constrains the applicable network-layer packet, while the surrounding link header, tags and FCS have separate accounting. Encapsulation can reduce available inner-packet space. There is no universal VPN MTU of 1400 or universal jumbo setting that every hop accepts. Inspect the actual path and encapsulation rather than copy a tuning value.

The lab starts with 1500-byte virtual interfaces, then reduces the router's outgoing link and destination link to 1280. An oversized IPv4 packet with Don't Fragment set cannot cross unchanged and produces the applicable error. With fragmentation permitted, the IPv4 case can complete. IPv6 reports Packet Too Big instead of having the router fragment the packet. [Network Ip Routing](network-ip-routing.md) explains these IP/path-MTU mechanisms and their limits.

A small successful ping does not establish that a larger application exchange will succeed. Conversely, a failed large probe depends on its flags, payload, protocol and error path. Diagnose size-dependent behavior with a declared packet construction and capture point before changing MTU across unrelated interfaces.

## Read configuration and counters before changing the link

The [bridge command reference](https://man7.org/linux/man-pages/man8/bridge.8.html) and Linux link tools expose VLAN and FDB state; their availability and output shape depend on the platform/version. Hardware tools such as ethtool inspect a different device path from a macOS Wi-Fi interface or a container veth. Do not present Linux commands as universal macOS instructions.

A useful record names the interface, namespace/device, timestamp and relevant counters or membership. Compare deltas rather than interpret one lifetime error count without context. Distinguish administrative state, physical/link state, bridge forwarding state, neighbour state and application health. Each can be healthy while another blocks progress.

For a link-up/slow symptom, investigate negotiated operation, errors/retries, duplex where relevant, queueing and traffic population. For same-subnet/unreachable, investigate VLAN membership, bridge state, neighbour resolution and policy. For intermittent wireless behavior, compare contention/interference, association/roaming events, power state and the upstream path. The goal is a discriminating hypothesis, not a ritual sequence of forced settings.

## Reproduce the virtual mechanism within its declared scope

The [Linux namespace script](../examples/link-routing-lab/linux_link_contract.py), [image definition](../examples/link-routing-lab/Dockerfile) and [owned-VM runner](../examples/linux_link_runtime.py) provide one shared exercise for this chapter and IP routing. It requires a separately owned disposable Linux VM and a fresh privileged container with `--network none`; it must not be pointed at a production host or given a host Docker socket/network/proc mount. The runner checks its dedicated context/workspace convention and the inner script refuses an initial namespace containing anything except loopback.

The [execution record](../../../900-system/_audits/link-routing-checks-2026-10-30.json) records 20 actual Linux checks spanning bridge/VLAN,FDB,ARP/NDP,forwarding,prefix lookup,NAT,TTL/link headers and MTU. It does not establish physical cable quality,radio throughput,STP convergence,hardware switching behavior or security isolation. The scripts are teaching instruments with explicit authority and cleanup,not a complete production network controller.

After the exercise, explain why the same IP prefix did not overcome a VLAN boundary, why a learned MAC entry is not authentication and why a router changes link headers without necessarily changing the end-to-end IP source. Continue to [Network Ip Routing](network-ip-routing.md) for address/prefix/next-hop decisions,then [Network Transport Layer](network-transport-layer.md) for the service applications build above them.
