---
title: "Bluetooth: Profiles, BLE Data, and Reliable Client Lifecycles"
created: 2025-12-18
modified: 2026-10-30
type: concept
status: published
tags:
  - topic/networking
  - networking/wireless
  - networking/bluetooth
  - type/concept
  - level/intermediate
related:
  - "network-wireless-iot.md"
  - "../01-fundamentals/network-physical-layer.md"
  - "../../../200-platforms/android/08-data/android-networking.md"
  - "../04-operations/network-security-fundamentals.md"
  - "network-realtime-protocols.md"
prerequisites:
  - "../01-fundamentals/network-physical-layer.md"
  - "../01-fundamentals/network-fundamentals-for-developers.md"
reading_time: 65
difficulty: 6
lang: en
---

# Bluetooth: Profiles, BLE Data, and Reliable Client Lifecycles

A phone finds a nearby heart-rate sensor, connects, and reports success. No measurements arrive. Discovery, a link connection, service discovery, local notification routing, the remote subscription setting, and the first usable measurement are different events. A client that treats any early event as completion can appear connected while the intended operation has never become available.

Bluetooth is a family of radio, link, host, security, and application specifications. Bluetooth Classic, Low Energy, audio profiles, GATT services, and Bluetooth Mesh have related infrastructure but different behavior. This chapter connects them to the actual data and lifecycle boundaries a developer must handle. Its runnable examples parse constructed bytes and test the same GATT control state used by an Android adapter; no radio scan, pairing, or device connection occurs during verification.

Use [Network Physical Layer](../01-fundamentals/network-physical-layer.md) for link and signal concepts, [Network Wireless Iot](network-wireless-iot.md) for Thread/Zigbee/Matter/NFC/LoRa comparisons, and [Network Security Fundamentals](../04-operations/network-security-fundamentals.md) for the distinction between reachability, authenticated peers, and application permission.

## 1. Start with the required profile and roles

Bluetooth Classic uses BR/EDR technology for several established profiles, including audio, input, and serial-style uses. Bluetooth LE supports low-energy discovery, connections, data services, and newer capabilities such as LE Audio. Low energy does not mean “must disconnect after every reading,” and Bluetooth audio is no longer exclusively a Classic function. A product's implemented profiles and features matter more than its headline version number. [Bluetooth technology and security context](https://www.bluetooth.com/learn-about-bluetooth/key-attributes/bluetooth-security/), [LE Audio](https://www.bluetooth.com/learn-about-bluetooth/feature-enhancements/le-audio/).

| Application need | Relevant concepts | Compatibility question |
|---|---|---|
| Classic media playback | A2DP and AVRCP roles | Which endpoint supplies audio, receives it, and controls playback? |
| Hands-free voice | HFP and negotiated behavior | Which call/control roles and audio capabilities are implemented? |
| Input device | Relevant HID profile and transport | Does the host support that device's profile and security needs? |
| Serial-style accessory | RFCOMM and Serial Port Profile (SPP) | Does this selected peer actually offer the intended service? |
| Sensor readings | GAP discovery plus GATT/profile semantics | Are the required service, characteristic, format, and subscription supported? |
| LE audio broadcast | LE Audio and Auracast capabilities | Do both the source and receiver support the required audio/broadcast roles? |

A radio chip or a “Bluetooth 6” label does not answer every row. Operating-system support, controller capabilities, firmware, codecs, profiles, and product qualification form a larger compatibility contract. A cached service list is also not a definitive current-capability test. [Android profiles](https://developer.android.com/develop/connectivity/bluetooth/profiles).

### Connection roles and data roles differ

The Generic Access Profile (GAP) helps organize discovery and connection behavior. On a LE connection, central/peripheral roles concern link establishment and management. Generic Attribute Profile (GATT) client/server roles concern access to an attribute database. A phone acting as a central often acts as a GATT client, but that common product pattern does not make those roles identical. A device can expose a local attribute database while accessing a peer's database.

The host and controller can be separate components connected through the Host Controller Interface (HCI), with a transport such as USB or UART depending on the implementation. The controller handles radio/link responsibilities, while the host supplies higher protocol behavior. L2CAP provides logical-channel and adaptation functions; the Attribute Protocol (ATT) supplies attribute-access procedures used by GATT; the LE Security Manager Protocol (SMP) has its own security responsibilities. A Classic audio path is not simply another GATT characteristic. These layers help identify whether a problem belongs in application state, host software, controller firmware, or the radio path.

Services group related attributes. A characteristic includes a declaration and a value with defined properties, and may have descriptors describing or configuring behavior. A UUID identifies a type or service context; an attribute handle identifies a particular attribute within that server's database. Several instances can share a UUID, so identifying a value by UUID alone can be ambiguous. [GATT/ATT context](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Core_v6.3/out/en/host/attribute-protocol--att-.html), [Android GATT connection guide](https://developer.android.com/develop/connectivity/bluetooth/ble/connect-gatt-server).

```mermaid
flowchart TD
    A[Application operation] --> P[Required profile and data contract]
    P --> G[GAP discovery and link roles]
    P --> D[GATT or another profile data path]
    G --> C[Central and peripheral responsibilities]
    D --> S[Client and server responsibilities]
    A --> T[Peer trust and application permission]
```

## 2. Interpret discovery as evidence, not identity

Advertising announces selected information under the configured advertising procedures. Scanning observes advertisements that the device and platform can receive and expose. Some data may be in a scan response, extended advertising, or another supported path; finding one advertisement is not equivalent to retrieving a complete device inventory.

An absent result can reflect filters, timing, radio conditions, sleep, platform restrictions, permissions, or unsupported procedures. A visible local name, manufacturer field, service UUID, or address is not by itself proof that the advertiser is an approved accessory. Addresses can also change under privacy mechanisms, so a raw address is not a universal durable user identity. Choose an authenticated association suitable for the application. [Bluetooth security](https://www.bluetooth.com/learn-about-bluetooth/key-attributes/bluetooth-security/), [Android BLE discovery](https://developer.android.com/develop/connectivity/bluetooth/ble/find-ble-devices).

### Advertising data has typed byte boundaries

An Advertising Data (AD) structure starts with a length, then an AD type, then that field's data. The length includes the type byte; it is not simply the payload length. A parser must reject a length extending past the supplied bytes rather than reading another field or fabricating missing content. Unknown types can be preserved without pretending to understand them. [Advertising data-type definitions](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/CSS_v12/out/en/supplement-to-the-bluetooth-core-specification/data-types-specification.html).

The [bounded byte model](../examples/bluetooth_bytes.py) parses constructed AD structures, preserves unknown fields, and decodes supported 16-bit service lists in their byte order. It snapshots mutable input rather than retaining a caller's mutable buffer. Its 512-byte bound and its rejection of nonzero content after a zero-length terminator are declared model policies; this is not a decoder for every Link Layer or encrypted advertising format.

```python
import sys
sys.path.insert(0, "../examples")
from bluetooth_bytes import advertising_fields, service_uuids16

fields = advertising_fields(bytes.fromhex("02010603030d18"))
assert fields[0].type == 0x01 and fields[0].data == b"\x06"
assert service_uuids16(fields[1]) == (0x180D,)
print(service_uuids16(fields[1]))
```

The first field's length is 2: one type byte and one flags byte. The second field's length is 3: its type plus the two bytes of service identifier `0x180D`. The little-endian bytes `0D 18` are not an ASCII string or a complete 128-bit UUID. Bluetooth's assigned-number conventions and profile definitions supply the meaning; a locally invented field with the same bytes does not prove the service is genuine. [Assigned numbers](https://www.bluetooth.com/specifications/assigned-numbers/), [Heart Rate Service](https://www.bluetooth.com/specifications/specs/heart-rate-service-1-0/).

## 3. Separate pairing, bonding, encryption, and permission

Pairing establishes security material and the selected association behavior. Bonding retains relevant material for future use. A link's encryption and authentication properties depend on the actual procedure, device I/O capabilities, key handling, and policy. These terms are not interchangeable with “the user authorized every command.” [Bluetooth security overview](https://www.bluetooth.com/learn-about-bluetooth/key-attributes/bluetooth-security/).

An association without the necessary authenticated comparison cannot acquire strong peer-authentication guarantees simply because a connection is encrypted. A displayed name is not a certificate, and a PIN printed on an accessory is still secret material that can be copied or mismanaged. Use the intended platform pairing and consent path rather than hidden APIs, automatic confirmation, or a permanently hard-coded PIN.

Access to a GATT attribute can require particular security conditions. Reading one public attribute does not establish permission to write a protected control attribute. A product may also need a separate application authorization protocol, particularly for an actuator, credential, firmware update, or private data. [Authentication Authorization](../../security/authentication-authorization.md) explains why a known peer and an allowed operation remain different decisions.

A remembered bond is not proof that the peer is currently reachable, its service database is unchanged, or the same user should retain access after ownership transfer. Define reset, unpairing, replacement, credential renewal, and recovery behavior. Retrying a failed operation without understanding its security state can create confusing loops instead of completing setup.

## 4. Understand GATT interactions and their acknowledgments

Read operations, writes with response, writes without response, notifications, and indications have different protocol contracts. A write response concerns the attribute operation; it does not necessarily prove a physical actuator completed its work. Notifications do not have the same ATT confirmation procedure as indications. An indication's confirmation still does not establish an arbitrary business or physical outcome. [ATT procedures](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Core_v6.3/out/en/host/attribute-protocol--att-.html).

For measurement notifications, a client commonly needs both local routing of notifications in its host API and the appropriate remote Client Characteristic Configuration Descriptor (CCCD) setting. Calling one local method is not a substitute for completing the remote descriptor operation. Check the characteristic's supported properties, descriptor, initiation result, and completion callback. [Android data transfer](https://developer.android.com/develop/connectivity/bluetooth/ble/transfer-ble-data).

A robust client serializes the operations that its selected platform and bearer require. It does not issue discovery, MTU exchange, several writes, and subscription setup simultaneously merely because each API is asynchronous. Enhanced bearers and platform internals can have their own concurrency support, but they do not justify an arbitrary application's untracked overlapping requests.

Handles and object references also have lifetimes. A service-database change can invalidate cached assumptions. Re-discover or rebuild the intended session under the platform's supported behavior; do not rely on an undocumented “refresh” method to make a stale object graph correct. A callback from an old connection must not mutate a replacement connection merely because the UUID matches.

## 5. Build one explicit subscription lifecycle

The complete [subscription controller](../examples/bluetooth-gatt-demo/SubscriptionFlow.java) is shared between the Android adapter and its native event tests. It owns a generation and an explicit phase, then requests one next action. It does not report readiness merely because `connectGatt` returned an object or `writeDescriptor` accepted a request.

```mermaid
flowchart LR
    I[Own one generation] --> C[Wait for connection callback]
    C --> D[Discover and validate expected service]
    D --> S[Route locally and initiate CCCD write]
    S --> W[Wait for successful CCCD completion]
    W --> R[Ready: accept current-session values]
    X[Failure, cancellation or deadline] --> F[Close owned client; reject stale callbacks]
```

The [event tests](../examples/bluetooth-gatt-demo/SubscriptionFlowCheck.java) pass 32 checks. They establish correct progression, refusal of an overlapping start, rejection of early or duplicate callbacks, failure at the relevant initiation/completion stages, deadline handling, cancellation, service-database invalidation, and generation isolation. A late disconnect for an old generation does not close its replacement.

The [Android adapter](../examples/bluetooth-gatt-demo/AndroidGattSubscription.java) uses the controller with actual API types. Its callbacks run through an owned serialized `Handler`, check the active ` BluetoothGatt`instance and generation, and use the expected characteristic/descriptor instances. It requires a notification-capable Heart Rate characteristic and the relevant CCCD; a different profile or an indication-only characteristic needs its own supported setup.

This adapter deliberately targets **API 37**. It uses `BluetoothGattConnectionSettings` and the executor-based ` connectGatt`interface, which current Android documentation identifies as added in API 37. It chooses LE transport, disables automatic reconnect and automatic MTU exchange for this small subscription lesson, and makes each setup step explicit. An application supporting older Android versions needs an appropriate versioned adapter rather than invoking this class unchanged. [Connection settings](https://developer.android.com/reference/android/bluetooth/BluetoothGattConnectionSettings), [settings builder](https://developer.android.com/reference/android/bluetooth/BluetoothGattConnectionSettings.Builder), [connection API](https://developer.android.com/reference/android/bluetooth/BluetoothDevice).

The descriptor write passes an explicit byte value through the modern overload. The notification callback also receives a value snapshot, which the adapter copies before handing it to the application. Older mutable characteristic/descriptor-value overloads are deprecated in the current API because their underlying values can change outside the method. [BluetoothGatt](https://developer.android.com/reference/android/bluetooth/BluetoothGatt), [callback API](https://developer.android.com/reference/android/bluetooth/BluetoothGattCallback).

The supplied five-second setup deadline is an exercise budget, not a production recommendation or a guarantee that a blocked handler executes on time. It covers the pending connection/setup phases and is removed once the subscription is ready. The caller still owns the established session's lifetime and must close it. Permission revocation is reported as a terminal failure; if platform cleanup is denied, the example retains the owned handle and reports that condition. A later explicit close can retry after permission recovery, and a replacement start is blocked until pending cleanup succeeds. It does not claim that the radio stopped.

This is a deliberately narrow controller, not a complete GATT library or a retry engine. It drops values before setup readiness under its declared policy; an application needing loss-free startup or durable measurements needs buffering, sequence/replay, or another suitable application contract. Native tests cover the shared control state. Android compilation covers API use, not actual controller timing, remote descriptor behavior, or RF delivery.

## 6. Request permissions for the actual operation

On current Android, scanning, connecting to or communicating with relevant devices, and advertising are separately permissioned operations. Android 12/API 31 introduced the modern nearby-device permission split. Older-version and location requirements depend on target/runtime behavior and how scan results are used. Do not request every Bluetooth and location permission for an application that only accesses an already selected device. [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions).

A `neverForLocation` assertion is a claim about the application's use, not a generic performance option. The Android guide also notes that it can filter some BLE beacons. If the product derives location, its declarations and permission path must reflect that behavior. A manifest entry alone does not grant a runtime permission or establish that the adapter is enabled.

Check device and adapter availability, permission results, and the actual operation's failure callbacks. An enablement request belongs to a user-visible platform flow; the teaching code does not turn on the adapter, bypass permission decisions, or repeatedly prompt until the user accepts. A foreground UI and long-running/background work also have different lifecycle and platform constraints. [Android setup](https://developer.android.com/develop/connectivity/bluetooth/setup), [background BLE work](https://developer.android.com/develop/connectivity/bluetooth/ble/background).

The [bounded scanner](../examples/bluetooth-gatt-demo/BoundedHeartScan.java) accepts an explicitly supplied scanner after the caller has handled permissions and adapter state. It uses a Heart Rate service filter, an owned callback, and a bounded observation timer. It stops that callback on the first observed match, a failure, timeout, or caller close; it never automatically connects to a discovered peer. A matching advertisement remains an untrusted claim to present under the product's device-selection policy.

A scan timeout means that no matching result was observed through that path and interval. It does not prove that a physical device is absent or broken. Excessively repeated scans can consume power and encounter platform restrictions. Keep the user's action, callback ownership, and retry policy explicit rather than scanning indefinitely in the background. [BLE scan guidance](https://developer.android.com/develop/connectivity/bluetooth/ble/find-ble-devices).

## 7. Keep MTU, link payload, PHY, and application framing separate

An ATT Maximum Transmission Unit (MTU) sets a protocol-unit boundary for a selected bearer. It does not directly equal the application's payload, the radio packet length, or the usable throughput. Different ATT procedures have different overhead. A common short write or value notification has three bytes of ATT procedure overhead, while other procedures require other calculations. The maximum attribute-value length is also 512 octets in the reviewed ATT specification. [ATT value limits and procedures](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Core_v6.3/out/en/host/attribute-protocol--att-.html).

```python
import sys
sys.path.insert(0, "../examples")
from bluetooth_bytes import short_att_value_budget

assert short_att_value_budget(23) == 20
assert short_att_value_budget(247) == 244
assert short_att_value_budget(517) == 512
print(short_att_value_budget(23), short_att_value_budget(247), short_att_value_budget(517))
```

The model covers the named short-value procedures, not signed writes, prepared writes, read responses, or every multi-value procedure. Simply splitting a large application object into these byte counts does not supply fragment identifiers, ordering, integrity, retransmission, duplicate handling, or atomic application. Those need an explicit application or supported higher-level transfer protocol.

Android's current `requestMtu` documentation has a specific version caveat: from Android 14, the stack requests 517 when the first GATT client requests an MTU and ignores subsequent requests as described by that API. Read the actual completion callback and negotiated outcome rather than assuming the requested number was accepted. “Every BLE write is limited to 20 bytes” and “requesting 517 means 514 application bytes for every operation” are both misleading shortcuts. [Android MTU behavior](https://developer.android.com/reference/android/bluetooth/BluetoothGatt).

Data length, physical-layer (PHY) selection, connection-event scheduling, retransmissions, host/controller buffering, and application pacing can constrain transfer independently. LE 2M does not promise a twofold end-to-end application improvement; a coded PHY trades signaling choices against other goals without guaranteeing a fixed distance. Measure the operation and its power/resource costs under actual device support and conditions.

For sustained writes without response, define pacing and completion semantics rather than flooding an unbounded host queue. An initiation return value is not an end-to-end receipt. A bootloader or actuator update usually needs chunk identity, validated content, progress and recovery behavior beyond successful attribute transport. [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) and [Ci Cd Pipelines](../../devops/ci-cd-pipelines.md) connect that work to effect safety and artifact identity.

## 8. Decode a characteristic according to its schema

A Heart Rate Measurement is not always a two-byte value with the reading at offset 1. Flags choose an 8-bit or 16-bit heart rate, describe contact support/status, and indicate optional energy and RR interval fields. The fields must be decoded in order with bounds checks and the profile's byte order and units. [Adopted Heart Rate Service](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/HRS_v1.0/out/en/index-en.html), [SIG characteristic data description](https://bitbucket.org/bluetooth-SIG/public/raw/main/gss/org.bluetooth.characteristic.heart_rate_measurement.yaml).

```python
import sys
sys.path.insert(0, "../examples")
from bluetooth_bytes import heart_rate

sample = heart_rate(bytes.fromhex("1f2c0134120004"))
assert sample.bpm == 300
assert sample.contact is True
assert sample.energy_kj == 4660
assert sample.rr_seconds == (1.0,)
print(sample)
```

This is a constructed byte example, not a health measurement or clinical interpretation. The flags select a 16-bit little-endian heart rate; bytes `2C 01` encode 300. Bytes `34 12` encode the energy field, and `00 04` represents an RR interval of 1024 units, or one second at the field's 1/1024-second resolution. Contact is reported only when its support flag says that interpretation is available.

The adopted HRS description explicitly describes accumulated energy in kilo Joules. The retrieved machine-readable GSS entry names a joule unit family; this model follows the adopted field description for its `energy_kj` label rather than inferring scale solely from that registry name. Normative profile text and an informative data-description file have different authority when a unit interpretation needs resolution.

The parser rejects truncated optional fields, odd or missing RR data under a set flag, undeclared trailing fields, and reserved flags outside the declared HRS model. It snapshots input and returns immutable structured values. Successful decoding does not authenticate the sensor, establish observation time, guarantee every interval was delivered, or decide whether a numeric value is medically meaningful.

## 9. Use the right Classic or audio data path

RFCOMM provides a serial-style stream for supported services. A stream can split one application message across reads or combine several writes, so a product must define its framing. The [line-oriented client](../examples/bluetooth-gatt-demo/RfcommLineClient.java) uses a specifically selected SPP peer, bounded ASCII lines, and a newline delimiter. EOF before a complete line is failure; a successful write is not proof that the peer executed a command. [Android connections](https://developer.android.com/develop/connectivity/bluetooth/connect-bluetooth-devices), [BluetoothSocket](https://developer.android.com/reference/android/bluetooth/BluetoothSocket).

Its connect/read operations are blocking and belong on an owned worker, with an explicit cancellation/deadline strategy and `close()` for cleanup. The helper does not change global adapter discovery or retry indefinitely. A board supporting only BLE does not acquire SPP because an application uses the familiar serial-port UUID. Validate the actual accessory firmware and its service, framing, security, and response contract.

Classic audio has separate media and control roles. A2DP and AVRCP are not interchangeable names for arbitrary application bytes, and HFP adds another voice/control context. The operating system's audio stack, profile routing, and negotiated codecs determine behavior; sending a media key through an API is not a test that a chosen headset supports a profile. [Android profile integration](https://developer.android.com/develop/connectivity/bluetooth/profiles).

LE Audio introduces another architecture using its specified transport, profiles, and LC3 codec framework. Auracast broadcast audio adds a broadcast-oriented use case; a compatible receiver and source still need the relevant capabilities and configuration. Core-version support alone does not establish every audio role, codec, synchronized multi-stream behavior, accessibility feature, or broadcast experience. [LE Audio](https://www.bluetooth.com/learn-about-bluetooth/feature-enhancements/le-audio/), [Auracast](https://www.bluetooth.com/auracast/), [Network Realtime Protocols](network-realtime-protocols.md).

Android's A2DP documentation discusses a Classic codec baseline and optional codec integration; the selected codec still depends on endpoint support and negotiation. Its codec-integration discussion is framed around Android 8.0; that historical integration context is not a complete current-device capability list. A codec name is not a new Bluetooth radio generation. [AOSP Bluetooth services](https://source.android.com/docs/core/connect/bluetooth/services).

Codec bitrate alone is also not total latency. Capture, buffering, scheduling, encoding, retransmission policy, decoding, and output hardware contribute to the user's experience. Compare the same end-to-end media boundary rather than ranking every headset by one advertised codec name or theoretical PHY rate. [Network Latency Optimization](../04-operations/network-latency-optimization.md) explains those observation boundaries.

## 10. Read current features through capability negotiation

The reviewed adopted core is **Bluetooth Core 6.3**. Its specification page also names mandatory specification updates for a compliance claim; “version 6.3” is not a substitute for those conditions. The official technical overview is informative and explicitly does not replace the core specification. [Core 6.3 adoption page](https://www.bluetooth.com/specifications/specs/core-specification-6-3/), [technical overview](https://www.bluetooth.com/bluetooth-core-6-3-technical-overview/).

The 6.3 overview describes Channel Sounding Inline Phase Correction Term (PCT) Transfer, PHY-specific RTT accuracy declarations, expanded HCI command/event support discovery, and harmonized BR/EDR RF requirements. These are concrete developments beyond an old chapter ending at 5.4. They concern particular procedures and implementation support, not a universal new application throughput or distance guarantee.

Channel Sounding supplies mechanisms for ranging-related measurements rather than deriving a reliable distance from a Received Signal Strength Indicator (RSSI) alone. The new inline phase-transfer path needs negotiated/configured support from the participating devices; the overview describes the relevant counterpart capabilities. Antennas, environment, implementation, application interpretation, and the security model still matter. [Channel Sounding](https://www.bluetooth.com/learn-about-bluetooth/feature-enhancements/channel-sounding/).

Periodic Advertising with Responses (PAwR) and Encrypted Advertising Data (EAD) also illustrate why feature names need contracts. Scheduled response opportunities differ from a permanently connected GATT stream, and encrypted advertising requires the intended key distribution and recipient behavior. Encryption does not itself grant resource permission or make every broadcast anonymous. Check actual feature support and the selected application specification before promising that an existing fleet gains a new mode. [Current Link Layer procedures](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Core_v6.3/out/en/low-energy-controller/link-layer-specification.html), [advertising data formats](https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/CSS_v12/out/en/supplement-to-the-bluetooth-core-specification/data-types-specification.html).

A host/controller interface boundary matters too. Host software, controller firmware and supported HCI commands/events must fit together. An application framework can expose a subset of controller capability or add platform policy. New HCI bitmask capacity does not install new radio hardware or make an older peer support an optional procedure. Keep each version and capability source in the compatibility evidence.

## 11. Distinguish Bluetooth Mesh from a GATT connection graph

Bluetooth Mesh defines its own provisioning, addressing, models, security, and message-delivery responsibilities. It is not simply a collection of arbitrary GATT links, and it is not an IP mesh interchangeable with Thread. Relevant roles include relaying, low-power nodes with friendship, and proxy behavior, depending on implemented support. Not every node forwards every message. [Mesh overview](https://www.bluetooth.com/learn-about-bluetooth/feature-enhancements/mesh/), [Mesh Protocol 1.1](https://www.bluetooth.com/specifications/specs/mesh-protocol-1-1/).

Managed flooding, configured relays, message lifetime/replay controls, and supported directed-forwarding capabilities concern how traffic reaches model participants. Repetition can improve reception under some conditions while consuming airtime and increasing contention. A dense network is not automatically better when every product is configured to relay aggressively.

Provisioning and network/application key scopes need explicit ownership and lifecycle. Receiving a network message is not a substitute for the intended application model and permission. Define what an acknowledgment means, how duplicate commands are treated, and how a node is securely removed, replaced, or transferred. A nearby unprovisioned beacon is an invitation to a protocol procedure, not consent to add an unknown device to an administrative domain.

Choose the architecture for the operation. A wearable reading service, a synchronized audio system, and a building-lighting mesh have different traffic and power contracts. [Network Wireless Iot](network-wireless-iot.md) compares those choices with Thread, Zigbee, and Matter without treating every mesh as an automatic compatibility layer.

## 12. Investigate security, power, and failures at the correct layer

A low duty cycle can save energy, but radio transitions, connection timing, wakeups, MCU work, transmit power, scanning, retransmissions, and application traffic all contribute. A coin-cell lifetime is a measured product/workload result, not a BLE definition. Increasing scan duration, PHY rate, or concurrency can improve one observation while increasing energy or contention. Reuse [Network Wireless Iot](network-wireless-iot.md)'s complete-cycle arithmetic with measured hardware states when estimating a product budget.

Bluetooth operates in shared spectrum, so placement, coexistence, airtime use, antenna behavior, and interference need evidence. RSSI is an observation with substantial context, not a universal centimeter ruler or proof that a device belongs to the user. A stale service cache, missing descriptor completion, permission denial, database change, and actual link loss can all produce “no values”through different paths.

Keep security advisories tied to their affected implementation. The CVE-2024-45431 through 45434 records concern **OpenSynergy BlueSDK**, not every device using a Bluetooth 6 core. The records describe distinct validation/control-flow/lifetime defects. BlueSDK's product version and the Bluetooth Core version are different axes. [CVE-2024-45431](https://cveawg.mitre.org/api/cve/CVE-2024-45431), [45432](https://cveawg.mitre.org/api/cve/CVE-2024-45432), [45433](https://cveawg.mitre.org/api/cve/CVE-2024-45433), [45434](https://cveawg.mitre.org/api/cve/CVE-2024-45434).

The CVE-2025-20700/20701/20702 records concern specified **Airoha Bluetooth audio SDK products and version ranges**. They describe permission/consent/protocol-access problems under their recorded conditions; they do not establish that every branded headset is affected or updated. Use the vendor/CNA record and the actual product's firmware evidence rather than extrapolating from a chipset family or a security headline. [CVE-2025-20700](https://cveawg.mitre.org/api/cve/CVE-2025-20700), [20701](https://cveawg.mitre.org/api/cve/CVE-2025-20701), [20702](https://cveawg.mitre.org/api/cve/CVE-2025-20702).

Patch and deployment evidence belongs with exact SDK, firmware, product, and operation conditions. A current core label does not prove an implementation is free of vulnerabilities, while an old headline does not prove a particular updated product remains vulnerable. Review exposed debug/update services, command authorization, key storage, and ownership transfer as application responsibilities alongside the stack.

For debugging, distinguish application callbacks, host/controller HCI traffic, and radio observations. An HCI trace can explain host/controller exchanges without proving everything about over-the-air interference. It can also contain sensitive application or security material. Use controlled owned test devices and an explicit collection scope; no HCI logging or physical packet capture is enabled by this chapter's verification. [Network Tcpdump Wireshark](../04-operations/network-tcpdump-wireshark.md) supplies the general capture-versus-interpretation discipline.

```mermaid
flowchart LR
    S[Observed no usable measurement] --> P[Permission and adapter state]
    P --> A[Advertising observed under the intended filter/window]
    A --> C[Connection and peer security outcome]
    C --> D[Expected service database and characteristic]
    D --> N[Local routing and completed remote subscription]
    N --> B[Valid bytes, sequence and application acceptance]
```

## 13. Reproduce the byte and control examples

From this chapter's directory:

```bash
python3 -m unittest discover -s ../examples -p test_bluetooth_bytes.py -v
python3 ../examples/check_bluetooth_java.py
```

The suite passes 34 standard-library tests for AD length/byte-order/snapshot boundaries, Heart Rate flags/optional fields/units, and declared ATT value budgets. The JDK runner passes 32 event-control checks against the same `SubscriptionFlow` used by the Android adapter. To also compile the Android examples with an explicitly installed API 37 platform jar:

```bash
: "${ANDROID_PLATFORM_JAR:?Set the absolute installed API 37 android.jar}"
python3 ../examples/check_bluetooth_java.py --android-jar "$ANDROID_PLATFORM_JAR"
```

The recorded run uses JDK 17.0.12 and the read-only local API 37 SDK jar. The scanner, GATT adapter, and RFCOMM helper compile without deprecation diagnostics. This does not build an Android app, grant permissions, enable Bluetooth, run a radio scan, connect/pair to a device, test codecs or mesh, or capture private traffic. The pure control tests request actions; they do not prove that physical cleanup occurred on a phone. Temporary Java output is removed. The [execution record](../../../900-system/_audits/bluetooth-checks-2026-10-30.json) retains those distinctions.

For primary reading, follow the current SIG core/profile/assigned-number documents alongside the platform's API and lifecycle guidance. [BlueZ's GATT API](https://bluez.readthedocs.io/en/latest/gatt-api/) and [Apache NimBLE host documentation](https://mynewt.apache.org/latest/network/ble_hs/ble_hs.html) show different host/embedded integration contexts. They are choices to evaluate against the intended environment, not a ranked universal stack list.

Apple's current [Core Bluetooth framework documentation](https://developer.apple.com/documentation/corebluetooth.md) describes communication with both LE and BR/EDR devices. That current framework description should replace an unqualified claim that Core Bluetooth can only concern LE. The actual supported OS version, API path, profile, permissions and device behavior still need verification; Android classes and permission flows do not transfer directly to Apple's platform.

Robin Heydon's [*Bluetooth Low Energy: The Developer's Handbook*](https://www.informit.com/store/bluetooth-low-energy-the-developers-handbook-9780132888363) provides historical conceptual context from 2012. The publisher identifies it as out of print. Read it as an early-LE foundation alongside current adopted specifications, rather than as documentation for API 37, LE Audio, Mesh, or Core 6.3 features. A bibliography's date and scope are part of its usefulness.

Explain why a central can also expose a GATT server, why one local notification call does not finish subscription setup, why an old generation's disconnect must not close a replacement, and why an adopted 6.3 core does not establish every product's ranging or audio feature. Then connect the client lifecycle to [Android Networking](../../../200-platforms/android/08-data/android-networking.md), the broader IoT models, and the remaining [Network Cellular](network-cellular.md) access-network discussion.
