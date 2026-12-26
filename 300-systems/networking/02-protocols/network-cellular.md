---
title: "Cellular networks: from GSM to 5G-Advanced"
created: 2025-12-18
modified: 2026-10-30
type: concept
status: published
confidence: high
sources_verified: true
tags:
  - topic/networking
  - networking/wireless
  - networking/cellular
  - type/concept
  - level/intermediate
related:
  - "network-wireless-iot.md"
  - "../01-fundamentals/network-physical-layer.md"
prerequisites:
  - "../01-fundamentals/network-physical-layer.md"
  - "../01-fundamentals/network-fundamentals-for-developers.md"
reading_time: 113
difficulty: 6
lang: en
---

# Cellular networks: from GSM to 5G-Advanced

A sensor wakes in a basement, registers with an operator, opens a connection and sends a reading. The modem reports success, but the dashboard still shows yesterday's value. Nothing in that sequence is contradictory. Registration concerns access to a mobile network; sending concerns a particular interface or protocol; updating the dashboard requires an application to accept and commit the reading. Learning cellular networking means understanding how these promises fit together.

Start with [Network Physical Layer](../01-fundamentals/network-physical-layer.md) for spectrum, signal and interference, then [Network Fundamentals For Developers](../01-fundamentals/network-fundamentals-for-developers.md) for addressing and transport. The opening sections explain the mobile system without assuming familiarity with its acronyms. The later sections connect its architecture to Android clients, low-power devices, server transactions, operational diagnosis and migration decisions. [Network Wireless Iot](network-wireless-iot.md) supplies the comparison with locally operated wireless networks.

## What makes a network cellular

A cellular system divides radio coverage into cells. A base station serves devices in a coverage area, schedules their access to shared radio resources and connects them to the operator's wider network. A cell is a logical radio coverage unit, not necessarily a tower: one physical site can host multiple sectors, frequencies and technologies. Reusing spectrum across suitably separated cells makes a large network possible without assigning every subscriber a permanent frequency.

A device, called user equipment or **UE**, needs more than a strong signal. It must support the relevant radio bands and procedures, have an eligible subscription and satisfy the serving network's access rules. The radio access network (**RAN**) connects it to a **core network**, which authenticates subscriptions, manages mobility and sessions, applies policy and forwards traffic to data networks. A data network might be the public Internet, an enterprise network or an operator service.

This division explains a common failure. A phone can detect a nearby cell yet be unable to register, because hearing the broadcast is easier than completing an authorized two-way exchange. It can also register successfully while lacking a usable data session. Even with an IP address, a private access point or firewall may permit only selected destinations. Treat each observation as evidence about its own boundary.

```mermaid
flowchart LR
    A["Radio coverage<br/>Can the device exchange signals?"] --> B["Registration<br/>Is this subscription admitted?"]
    B --> C["Data session<br/>Address, route and policy"]
    C --> D["Application exchange<br/>TLS, authorization and response"]
    D --> E["Committed result<br/>Receipt for the intended operation"]
```

The arrows represent dependencies rather than a permanent guarantee. A device can lose coverage after registration, or an application token can expire while the data session remains healthy. This is why an application needs deadlines and recovery even on a network described as reliable.

## Generations describe architectural changes

Early analog mobile systems primarily carried voice. Digital second-generation systems, including GSM, improved spectrum use and introduced digital services such as SMS; GPRS and EDGE added packet-data capabilities to the GSM family. Third-generation systems made mobile packet services more capable. These transitions explain the historical vocabulary, but a table assigning one speed and one latency to each generation hides the distinctions that matter to a developer.

LTE brought a radio access network and an Evolved Packet Core built around packet connectivity. **VoLTE** carries operator voice through the IP Multimedia Subsystem, or IMS. LTE data service alone does not establish that a device has a provisioned, supported VoLTE service. Older deployments could use circuit-switched fallback to another access technology. A shutdown of that fallback network can therefore break calls even when a device still transfers LTE data. The service, subscription and device's IMS support must be checked together.

5G introduces **New Radio**, or NR, and the **5G Core**, or 5GC. They are distinct components. In a common non-standalone deployment, EN-DC or Option 3, NR supplements LTE radio while the core remains EPC. Standalone NR connects to 5GC. A 5G indicator consequently cannot establish that an application is using a standalone core, a local edge server or a particular quality of service. [3GPP's system overview](https://www.3gpp.org/technologies/5g-system-overview) explains these deployment options and their interfaces.

As checked on **October 30, 2026**, Release 18 is the first 5G-Advanced release; Release 19 is the second. The [Release 19 page](https://www.3gpp.org/specifications-technologies/releases/release-19) says fully implementable specifications were available at the end of December 2025. This is a statement about specifications, not universal operator deployment or every optional feature in a modem.

The [Release 20 work plan](https://www.3gpp.org/specifications-technologies/releases/release-20) combines continuing 5G-Advanced work with 6G studies. Its published 5G-Advanced protocol freeze target is March 2027, followed by ASN.1/OpenAPI in June 2027. The [Release 21 schedule](https://www.3gpp.org/specifications-technologies/releases/release-21), agreed in June 2026, targets normative 6G work alongside 5G-Advanced, with Stage 3 in December 2028 and ASN.1/OpenAPI in March 2029. These are dated planning milestones. They do not make a 2026 product a deployed, standardized 6G network.

### Why a generation is not a performance measurement

An advertised peak data rate assumes particular spectrum, bandwidth, modulation, spatial layers, device capability and scheduling conditions. The user shares resources with other traffic and may be limited by transport, backhaul, a remote server or a subscription policy. More radio bandwidth cannot accelerate a database query whose lock wait dominates the request.

The familiar service families—enhanced mobile broadband (**eMBB**), ultra-reliable low-latency communications (**URLLC**) and massive machine-type communications (**mMTC**)—describe different demands. They do not promise that every connection maximizes throughput, minimizes delay and supports enormous device density simultaneously. A claim of “1 ms” requires endpoints, direction, payload, load, reliability criterion and percentile. It cannot be substituted for an application's Internet request deadline. The 3GPP overview itself discusses distinct service requirements with different end-to-end budgets.

For an interactive request, include the wait to activate radio resources, uplink scheduling and transmission, transport to the core, any external network path, server processing and the return path. DNS and connection establishment add work when needed. Some stages overlap and some are absent on a reused connection; blindly adding unrelated round-trip measurements double-counts work. [Network Latency Optimization](../04-operations/network-latency-optimization.md) develops the critical-path method, while [Network Performance Optimization](../04-operations/network-performance-optimization.md) separates latency from throughput and capacity.

## Following control and user traffic

### LTE: the radio and Evolved Packet Core

The LTE base station, **eNodeB** or eNB, performs radio scheduling, link adaptation and radio mobility functions. On the core side, the **Mobility Management Entity** or MME handles control procedures such as attachment and mobility management. The **Home Subscriber Server** or HSS supplies subscriber and authentication-related information. Neither is a mandatory forwarding hop for every application payload.

The **Serving Gateway** or S-GW and **Packet Data Network Gateway** or P-GW carry user traffic in the traditional EPC architecture. They support forwarding and anchoring functions; the P-GW provides connectivity toward packet data networks and participates in policy and charging enforcement. The **Policy and Charging Rules Function**, PCRF, supplies policy decisions. Real deployments can separate control and user components or combine functions in products. The architectural names describe responsibilities, not a required number of physical boxes.

This separation helps diagnose a partial failure. A subscriber database problem can prevent new access procedures while already established traffic continues for some time. A forwarding fault can stop packets even when authentication succeeds. Inspect the failing procedure and path instead of treating “the core” as one undifferentiated service.

### 5GC: services coordinate a packet path

The 5GC uses a service-based architecture for interactions among many control functions. Its modular interfaces do not turn every Internet packet into a request through all those services. The main responsibilities are:

| Function | Responsibility that explains its place in the system |
|---|---|
| AMF, Access and Mobility Management Function | Access and mobility control; the UE's core-side control relationship |
| SMF, Session Management Function | Establishing and managing PDU sessions, including control of user-plane behavior |
| UPF, User Plane Function | Forwarding user traffic toward data networks and applying relevant forwarding policy |
| AUSF and UDM | Authentication services and subscriber-related data management |
| PCF | Policy decisions affecting access and sessions |
| NRF | Registration and discovery of network-function services |
| NEF | Controlled exposure of network capabilities to permitted consumers |

A **PDU session** provides connectivity between a UE and a data network. In a simplified IP example, application bytes pass through the radio access network and UPF toward the destination. The AMF and SMF coordinate the conditions under which that path exists. [The system overview](https://www.3gpp.org/technologies/5g-system-overview) describes the N2 control and N3 user-plane interfaces and the distinction between network functions and user traffic.

```mermaid
flowchart LR
    UE["UE"] --> RAN["gNB<br/>radio access"] --> UPF["UPF<br/>user traffic"] --> DN["Data network<br/>application server"]
    RAN -. "access control" .-> AMF["AMF"]
    AMF -. "session coordination" .-> SMF["SMF"]
    SMF -. "forwarding control" .-> UPF
```

Placing a UPF and application near a factory can shorten the external path. **Multi-access edge computing**, or MEC, only helps if the session actually reaches the intended edge service and the remaining radio, scheduling and application delays fit the budget. A nearby compute node with overloaded application workers is still slow. Private 5G similarly gives an organization different control over deployment and policy; it still needs spectrum arrangements, supported devices, operations and a working application architecture.

### Network slicing and its limits

A slice provides a logical network arrangement with selected capabilities and characteristics. [3GPP's slicing description](https://www.3gpp.org/technologies/network-slicing) explains how different needs can share infrastructure. A deployment may use dedicated or shared functions and resources. Naming something a slice does not by itself demonstrate reserved radio capacity, independent fault domains or resistance to contention elsewhere in the path.

For a factory control service, ask which resources are isolated, which are shared, how admission works, where the latency is measured and what happens during overload or failure. The answer must cover the RAN, transport, core and application. Three marketing labels for eMBB, URLLC and mMTC do not imply that every deployment contains exactly three slices or a complete end-to-end guarantee. The same reasoning connects to [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md): a logical boundary needs an implementation and a tested failure behavior.

## Spectrum, coverage and compatibility

A radio **band** identifies an operating allocation and associated parameters. A device supporting one band does not thereby support every band in the same broad frequency range. Carrier aggregation and dual connectivity also require supported combinations. A phone can work on an operator's basic service yet lack combinations needed for its highest rates or particular coverage layers.

The current retrieved UE radio specifications define **FR1 as 410–7125 MHz**, **FR2-1 as 24,250–52,600 MHz**, and **FR2-2 as 52,600–71,000 MHz**. See [TS 38.101-1 v19.7.0](https://www.etsi.org/deliver/etsi_ts/138100_138199/13810101/19.07.00_60/ts_13810101v190700p.pdf) and [TS 38.101-2 v19.5.0](https://www.etsi.org/deliver/etsi_ts/138100_138199/13810102/19.05.00_60/ts_13810102v190500p.pdf), section 5.1. “Sub-6 GHz” is therefore an imperfect shorthand for current FR1. These definitions neither allocate every frequency to every operator nor guarantee that a product supports the entire range.

Lower frequencies often help coverage and building penetration under comparable conditions. Higher-frequency deployments can have wider channels but face different blockage, antenna and link-budget constraints. Frequency alone does not set range or speed: transmit power limits, antenna design, bandwidth, interference, building materials and deployment geometry matter. Beamforming and MIMO improve particular aspects of the link; they do not remove obstruction or shared capacity.

**FDD** separates uplink and downlink by frequency, while **TDD** separates their transmissions in time. TDD configuration can affect available uplink capacity, an important consideration for cameras and telemetry gateways. OFDM organizes radio resources across subcarriers and time, allowing scheduling and adaptation to channel conditions. It is a resource mechanism, not a promise that every user owns all subcarriers. [Network Physical Layer](../01-fundamentals/network-physical-layer.md) explains the underlying modulation and propagation tradeoffs.

Licensed and unlicensed operation also have different access rules. LTE LAA and NR-U should not be described as ordinary cellular service automatically available on any Wi-Fi channel. The specified band, device support and regional conditions control what can operate. A product decision needs the actual deployment's approved bands and modes, rather than an international generation label.

## Mobility, identity and application continuity

A connected device can transfer its serving radio relationship between cells through **handover**. An idle device can perform **cell reselection** without the same connected-mode procedure. These are different mechanisms. A moving sensor is not necessarily performing a continuous stream of connected handovers, and a stationary device may still reselect after network conditions change.

The network can preserve an IP session across a radio handover. The application might observe a short delay or loss burst without seeing a new IP address or operating-system network object. Conversely, changing from Wi-Fi to cellular can change addressing, routing and transport viability. TCP may need a new connection; QUIC has migration mechanisms, but their availability and success depend on endpoint support and path validation. [Network Http Evolution](network-http-evolution.md) explains why a protocol capability is not universal seamless continuity.

A SIM or eSIM profile holds credentials and subscription information used in the operator's authentication system. A **PLMN** identifies a public land mobile network; an **APN** in EPC, or **DNN** in 5GC, identifies the requested data-network arrangement. These identifiers do not authenticate the human using an application. Cellular access security also does not replace TLS identity verification, application authorization or protection of data at rest.

Roaming requires more than a modem that can hear another operator. Check the subscription's permitted networks, supported bands and access technologies, service agreements, data routing, voice and IoT capabilities, and commercial restrictions. A consumer phone's successful roaming test is insufficient evidence for an NB-IoT fleet. An eSIM can simplify profile provisioning; switching or downloading a profile still requires the relevant platform, connectivity, credentials and supported provisioning workflow. It does not create an unrestricted worldwide subscription.

## Android clients should react to capabilities

Android's default network is the route selected for ordinary application traffic. It is a software connectivity abstraction rather than a cell-tower identifier. Its transports can include cellular, Wi-Fi and VPN arrangements. Use capabilities to decide whether an operation is eligible; a transport label alone does not establish validated Internet access or whether bytes are metered.

[Android's connectivity guide](https://developer.android.com/develop/connectivity/network-ops/reading-network-state) says to consume `onCapabilitiesChanged` and `onLinkPropertiesChanged` after `onAvailable`. Synchronous property lookups inside `onAvailable` can race. For a default-network callback, `onLost` means loss of default status; the network might still be connected. Such callbacks are not a reliable observer for every radio handover.

The [complete default-route example](../examples/cellular-client-demo/AndroidDefaultRoute.java) uses one owner `Handler` and a shared [policy controller](../examples/cellular-client-demo/NetworkGate.java). It waits for `INTERNET` and `VALIDATED`; its bulk-transfer policy also requires `NOT_METERED`. A capability transition can invalidate a previously acquired operation lease. A late loss callback for an old network cannot discard the replacement. An interactive request can use a different, explicit metering policy.

```java
// On the controller's owner Handler, after capability callbacks:
NetworkGate.Lease<Network> lease = route.acquire();
if (lease != null) {
    // Give lease.network to an owned worker if explicit per-network I/O is needed.
    // Post the result back;call route.accepts(lease) before accepting it.
}
```

The policy gate does not perform the request or cancel its worker. The caller must own the connection, deadline and cancellation lifecycle. The [Network API](https://developer.android.com/reference/android/net/Network) provides per-network connection operations when explicit routing is needed; normal hostname verification and application authorization still apply. Binding the entire process to a network has wider effects and is unnecessary for this example.

`VALIDATED` means Android's validation succeeded, not that a particular backend is authorized, healthy or returning the required data. It is also intentionally a public-Internet eligibility policy: a private industrial endpoint may be useful without public Internet validation and needs a different readiness test. [NetworkCapabilities](https://developer.android.com/reference/android/net/NetworkCapabilities) defines these signals. Android's [5G guidance](https://developer.android.com/develop/connectivity/5g) similarly treats metering and bandwidth information separately from the network label.

The example requires `ACCESS_NETWORK_STATE`; requests also need `INTERNET`. The Handler overload used here is available from API 26. The runner compiles the actual adapter against the installed API 37 jar and executes **27 pure JVM controller checks**. It does not build an APK, deliver Android callbacks, access SIM identifiers, request cellular service or change radio settings. Closing unregisters its own callback; if unregistering throws, the retained registration flag allows an explicit cleanup retry.

## Choosing a cellular IoT service

A meter reporting a few bytes daily, a moving tracker and a camera have different requirements. Define the useful payload, reporting interval, freshness deadline, acceptable gaps, mobility, downlink availability, update size and expected service lifetime before choosing a radio. The power budget must include access attempts and failures as well as successful uploads.

| Candidate | Why it may fit | What must be established for the actual fleet |
|---|---|---|
| NB-IoT | Small, intermittent data with low-complexity devices and coverage-oriented operation | Operator deployment, bands, mobility behavior, downlink latency and update feasibility |
| LTE-M, including Cat-M devices | Telemetry and mobile devices needing capabilities between narrowband service and broadband | Supported categories, handover and roaming service; voice only where device and network support it |
| NR RedCap | Reduced-capability NR devices between low-complexity IoT and high-performance broadband | Actual modem, network features, bands, power behavior and service availability |
| Broadband LTE or NR | Larger uploads, gateways and richer interactive traffic | Uplink performance, antenna and thermal design, energy, data plan and supported combinations |
| Locally operated wireless with a gateway | A site can supply coverage and own the gateway/backhaul | Local coverage, gateway availability and operations; see [Network Wireless Iot](network-wireless-iot.md) |

NB-IoT is not restricted to physically immobile objects. Distinguish idle reselection and re-establishment from connected-mode handover support and its evolution. A tracker that tolerates gaps may work where a continuous interactive session would not. Do not select it from a slogan such as “no mobility,” or select LTE-M from an assumed universal roaming footprint. The modem category, release features and deployed service must match the experiment.

[3GPP's RedCap work map](https://www.3gpp.org/technologies/redcap) identifies the Release 17 foundation and Release 18 enhancements. RedCap reduces selected UE capabilities and complexity; it is not a software setting that turns an arbitrary NB-IoT modem into NR. Fixed claims such as “half the cost” or one universal downlink rate require a named product and configuration. Standard support does not establish a local commercial service.

[3GPP's NTN overview](https://www.3gpp.org/technologies/ntn-overview) describes non-terrestrial work across releases, including NR and NB-IoT/eMTC developments. “Direct to device” can refer to materially different spectrum, payload and device arrangements. Satellite visibility, service timing, supported hardware and subscription conditions still govern availability. A satellite fallback is not interchangeable with a terrestrial data session merely because both are described as cellular.

### Power saving trades immediate availability for energy

In **Power Saving Mode**, or PSM, a registered device can become unreachable for normal paging while preserving its registration context under the applicable procedures. It can wake for mobile-originated work and periodic updates. **Extended discontinuous reception**, or eDRX, changes paging observation cycles and windows. Neither should be taught as keeping the application continuously reachable at negligible power.

For a meter that uploads once daily, accepting delayed downlink can be reasonable. For a valve that must react to a remote command within seconds, long sleep intervals can violate the requirement even if the uplink battery estimate looks excellent. MQTT keepalive values cannot force a sleeping radio to receive packets; a server or middlebox may time out the idle connection. After waking, the device may need to reconnect, restore protocol state and reconcile outstanding work.

Requested settings and granted behavior are distinct. `AT+CPSMS` asks for parameters for the applicable GERAN/UTRAN/E-UTRAN procedures; the retrieved TS 27.007 explicitly says this command is not applicable to NG-RAN UEs in that release. For its supported access modes, the operator may grant different values or not enable the requested mode. `AT+CEDRXS` also has access-technology-specific parameters. Inspect the applicable readback, registration information and real current trace. A successful `OK` does not prove that the requested sleep schedule was accepted by the serving network.

The timer fields illustrate why binary examples need an explanation. [TS 24.008 v19.5.0](https://www.etsi.org/deliver/etsi_ts/124000_124099/124008/19.05.00_60/ts_124008v190500p.pdf), sections 10.5.7.3–10.5.7.4a, defines several timer encodings. The same eight bits need not represent the same duration in Timer 2 and Timer 3. In the Timer 3 encoding used for the requested extended periodic update value, `10000010` has a 30-second multiplier and value two: **60 seconds**. It is not one hour.

```python
import sys
sys.path.insert(0, "300-systems/networking/examples")
from cellular_models import timer_seconds

assert timer_seconds("10000010", "timer3") == 60
assert timer_seconds("00100001", "timer3") == 3600
assert timer_seconds("00000001", "timer2") == 2
assert timer_seconds("00100001", "timer2") == 60
```

The [decoder](../examples/cellular_models.py) is an octet model, not a complete NAS implementation. Timer 3's `110` unit has message/timer applicability and integrity/S1-mode conditions: the specified extended case means 320 hours, while other cases fall back to one hour. The caller must establish that context before selecting `extended_320_hours=True`. The raw `111` marker also has timer-specific rules; for T3412 extended, the specification says to treat that information element as absent. A generic “deactivated” result cannot be blindly applied to every timer.

Battery life needs measured charge per activity and a workload model. If registration takes longer in weak coverage or repeated transmission is needed, the radio can dominate consumption despite a tiny payload. Include sensor, MCU, regulator, leakage, battery temperature and usable capacity. [Network Wireless Iot](network-wireless-iot.md) provides a supplied-current calculation and explains why it does not certify a ten-year lifetime.

## From AT response to a committed reading

AT commands form an interface between an application and a modem. [TS 27.007 v19.6.0](https://www.etsi.org/deliver/etsi_ts/127000_127099/127007/19.06.00_60/ts_127007v190600p.pdf) standardizes many commands; vendors add their own socket, TLS and filesystem interfaces. A `Q...` command from one vendor is not a portable cellular networking API. Its required parameters and behavior depend on the particular module firmware. Keep command echo, solicited replies and unsolicited result codes separate in the serial dispatcher.

A diagnostic session might check command responsiveness with `AT`, SIM readiness with `AT+CPIN?`, and EPS registration with `AT+CEREG?`. These are illustrative observations, not a script that selects an operator or changes a data plan. The complete connection procedure additionally needs the authorized APN/DNN, session configuration, network acceptance and the modem's documented data interface. A socket-open indication is still earlier than an authenticated application exchange.

```python
import sys
sys.path.insert(0, "300-systems/networking/examples")
from cellular_models import cereg_query

state = cereg_query('+CEREG: 2,1,"ABCD","00001234",9')
assert state["registered_home_or_roaming"]
assert state["optional"][-1] == "9"
# This establishes a parsed registration status;it does not test DNS or the server.
```

The example deliberately parses a **query response** with `n,stat` fields. An unsolicited registration notification has a different context, so a single `+CEREG: 1` must not be fed into a parser expecting the query form. The current specification also includes restricted and disaster-related registration states; the example recognizes only home/roaming status 1 or 5 as that named observation, without inferring general data access. The bounded parser preserves optional fields rather than pretending to interpret every release-specific extension. Inspect the [published TS 27.007 v19.6.0](https://www.etsi.org/deliver/etsi_ts/127000_127099/127007/19.06.00_60/ts_127007v190600p.pdf) and the module's matching command manual before extending it.

### Protocol acknowledgements have different meanings

CoAP's base header is four bytes, followed as needed by tokens, options and payload. UDP, IP and security protection add their own overhead. Comparing that header alone with a whole TCP/IP exchange mixes layers. CoAP's confirmable messaging supports retransmission and duplicate handling, but an empty ACK is not an application result; a response may arrive separately. [RFC 7252](https://www.rfc-editor.org/rfc/rfc7252.html) defines these distinctions. A modem may expose only sockets, leaving the application to implement CoAP and its security profile.

MQTT is useful when publish/subscribe delivery and broker-managed sessions fit the product. The broker's receipt, subscriber receipt and subscriber's durable business effect remain separate events. QoS applies to the protocol exchange and session rules; it does not make a payment, actuator action or database transaction happen exactly once across arbitrary crashes. PSM, reconnection, session expiry and retained messages affect what the application sees. The [Paho client documentation](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html) explains its network loop and completion APIs; a returned publish handle alone is not a committed remote effect.

Consider a server that commits sample `meter-17/0042`, then loses the connection before returning its receipt. The device cannot infer whether the operation happened from the timeout. A retry must preserve the identity of that sample. Allocating a fresh identifier for each attempt turns transport recovery into duplicate business operations.

```python
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, "300-systems/networking/examples")
from cellular_models import ReceiptStore

with tempfile.TemporaryDirectory() as owned:
    store = ReceiptStore(Path(owned) / "readings.sqlite")
    try:
        store.commit("meter-17/0042", {"litres": 125})  # response is lost
        assert store.commit("meter-17/0042", {"litres": 125}) == "already committed"
        assert store.count() == 1
    finally:
        store.close()
```

Here the reading row is both the example's effect and its receipt, so one SQLite transaction can make them durable together. Reusing the same identifier for different data is rejected. Tests close and reopen the database before retrying to demonstrate persistence beyond an in-memory set. A production service must also define authenticated identity scope, concurrent access, key retention and expiry. An external physical actuator cannot be made atomic by inserting a local row. See [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md) for boundaries involving several systems.

The runnable suite exercises **36 standard-library tests**, including real SQLite commits and reopen/retry behavior. The timer and AT cases are constructed offline models. No modem, SIM, operator, broker or carrier billing system participates. Run the checks from the vault root:

```bash
python3 -m unittest discover -s 300-systems/networking/examples -p test_cellular_models.py -v
python3 300-systems/networking/examples/check_cellular_java.py \
  --android-jar /path/to/installed/android-37/android.jar
```

The second command requires an installed JDK and an explicit SDK jar; omitting `--android-jar` runs only the native JVM controller checks. Neither command requests a mobile connection.

## Designing and operating a fleet

### Measure the stage that is failing

Record enough context to distinguish registration, session setup, name resolution, transport, TLS and application behavior. Useful radio measurements include **RSRP**, reference-signal received power; **RSRQ**, a quality measure involving received power and total received strength; and **SINR**, signal relative to interference and noise. Their interpretation depends on technology, measurement procedure and modem reporting. A single RSSI value is insufficient to distinguish weak coverage from interference or congestion.

A strong downlink measurement can coexist with a weak uplink, overloaded scheduling, unavailable backhaul or a failing server. Correlate radio and session changes with application deadlines, retry counts, payload sizes and server receipts. Avoid storing permanent subscriber or device identifiers when an appropriately scoped fleet identifier is sufficient. [Network Observability](../04-operations/network-observability.md) explains why a healthy exporter and a successful target request are different observations.

```mermaid
flowchart TB
    A["Reading is late"] --> B["Registration/session failed?<br/>Check modem and operator evidence"]
    A --> C["Session exists, request failed?<br/>Check DNS, transport, TLS and policy"]
    A --> D["Request accepted, result missing?<br/>Check receipt, commit and freshness"]
```

For controlled network tests, specify payload, direction, duration, rate, location and server. A broadband `iperf3` run can consume significant data and wake a low-power device; it is not a routine health check for every narrowband sensor. ICMP may be filtered or treated differently from the application protocol. Packet capture can reveal retransmissions and protocol timing at its observation point, but a gateway capture is not a complete view of radio scheduling. [Network Tcpdump Wireshark](../04-operations/network-tcpdump-wireshark.md) explains capture omissions and inference limits.

### Make retries bounded and useful

Persist an outbox entry before transmitting important data. Keep the same intent identifier across attempts, attach acquisition time and sequence information, and remove or mark the entry only after the relevant application receipt. After reconnection, reconcile outstanding work rather than assuming every prior send failed. A later reading may supersede a stale dashboard update, while a billing event may require durable delivery even when old; define that policy explicitly.

Use exponential backoff with jitter and a total retry or energy budget. A large fleet waking and reconnecting on the same second can overload access procedures and application services. Outages should spread recovery over time. Backoff also needs a freshness deadline: delivering a temperature alarm tomorrow is not a successful implementation of a requirement to alert within a minute. [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) connects retry policy to admission and failure containment.

### Plan firmware updates as a recovery workflow

A firmware update needs an authenticated manifest or equivalent policy, image verification, compatible bootloader behavior and a recovery path. A successful download does not prove successful installation or a healthy boot. [RFC 9019](https://www.rfc-editor.org/rfc/rfc9019.html) describes the architecture and roles of firmware updates for constrained devices. Define rollback and anti-rollback policies together: recovering from an interrupted update and refusing an unauthorized downgrade solve different problems.

Support interrupted-transfer recovery where appropriate, bound retries, check available storage and power, and stage deployment across a small cohort before a fleet rollout. Delta updates may reduce transferred bytes but require the correct base image and a verified reconstruction process. A bandwidth calculation must include failed downloads, repeated handshakes and any billing granularity. PSM and eDRX must leave a feasible maintenance window; an unreachable sleeping device cannot receive an immediate rescue command.

### Model costs from an explicit workload

Separate module, antenna and integration costs from recurring subscription and data costs. Add certification, manufacturing tests, provisioning, support, fleet observability and service migration. Prices depend on provider, country, term, fleet size, roaming rules and billing units. A technology name cannot establish a monthly price or a universal project budget.

For a first application-byte model, let a reading contain 20 payload bytes and 80 bytes of caller-supplied application overhead. Three attempts transfer 300 bytes under that model. This excludes network/security overhead, access signaling, downlink traffic and the provider's accounting rules. Multiplying only the 20-byte sensor value by reports per month substantially understates even this simple workload. The supplied `upload_bytes` function makes those assumptions visible; it does not calculate a carrier bill.

Compare candidate services using a representative trace: successful reports, reconnects, outages, roaming, provisioning and firmware updates. Record the operator's rounding and charging rules beside the estimate. A cheap subscription with unsuitable roaming or downlink behavior can create more operational cost than it saves. [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md) applies the same method to cloud paths, gateways and traffic charges.

### Certify the actual product and migration path

A certified modem can reduce integration work, but its certification scope is not automatically the scope of the finished product. Antennas, bands, firmware, enclosure and target networks can matter. [GCF](https://www.globalcertificationforum.org/) describes industry certification and interoperability programs; operators and target markets impose their own applicable acceptance and approval processes. Obtain the actual requirements before estimating cost and schedule. A universal “six months and a fixed dollar amount” is not a reliable engineering plan.

For long-lived products, track operator-specific shutdown notices, module firmware support, SIM/profile lifecycle, available replacement modules and remote-update capability. Do not assume that LTE, NB-IoT or any other service has one worldwide retirement date. Nor does a specification roadmap establish when a particular country or operator will deploy a successor. Plan a migration experiment that covers antennas, power, session behavior, backend compatibility and recovery before committing a fleet.

## Practice the distinctions

A tracker works on a desk but fails after several kilometres. First distinguish connected handover from idle reselection and access re-establishment; collect registration and application timestamps before concluding that mobility is unsupported. A meter wakes every hour but misses server commands: inspect the granted power-saving behavior and downlink requirement, rather than increasing an MQTT keepalive blindly.

A phone reports 5G while an upload stalls. Identify the actual endpoint, uplink direction, session state, loss and server delay. Neither an NSA/SA label nor a good RSRP isolates the bottleneck. If a bulk Android download pauses despite a usable connection, inspect its metering policy and capability lease; the gate may be enforcing the user's data policy correctly.

A server shows duplicate readings after an outage. Replay one sample identifier after a deliberately lost response using the SQLite exercise, then try the same identifier with different content. Explain why one case is a retry and the other is a conflict. Finally, specify what would change if the effect were an external valve action rather than the reading row itself.

For broader grounding, [Kurose and Ross's *Computer Networking: A Top-Down Approach* companion site](https://gaia.cs.umass.edu/kurose_ross/index.php) connects mobile access to the Internet's layers, transport and applications. Use versioned 3GPP/ETSI specifications for exact procedures and current platform documentation for client APIs. The October 2026 release discussion is a dated source check; the architectural reasoning and runnable models remain useful when those schedules change.

Continue to [Network Security Fundamentals](../04-operations/network-security-fundamentals.md) for trust boundaries, [Network Latency Optimization](../04-operations/network-latency-optimization.md) for application budgets and [Network Wireless Iot](network-wireless-iot.md) for alternative device networks. These connections turn a modem selection into a complete system design: useful data, a feasible path, an owned recovery process and evidence that the intended result happened.
