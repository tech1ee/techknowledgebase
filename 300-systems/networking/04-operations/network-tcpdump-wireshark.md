---
title: "Packet Analysis with tcpdump and Wireshark"
created: 2025-12-26
modified: 2026-10-30
type: tutorial
status: published
tags:
  - topic/networking
  - packet-analysis
  - tcpdump
  - wireshark
  - debugging
  - type/tutorial
  - level/intermediate
related:
  - "network-debugging-basics.md"
  - "network-tools-reference.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../02-protocols/network-dns-tls.md"
  - "../03-infrastructure/os-networking.md"
  - "../../security/security-https-tls.md"
prerequisites:
  - "network-debugging-basics.md"
  - "../01-fundamentals/network-transport-layer.md"
reading_time: 40
difficulty: 5
lang: en
---

# Packet Analysis with tcpdump and Wireshark

An HTTP request stalls. The application log contains a timeout, and the service dashboard looks normal. A packet trace can reveal whether a TCP connection formed, whether either side sent data, and which bytes were visible at a particular interface. It cannot establish that an order committed to a database, explain every encrypted response, or show traffic that never reached the capture point. Learning packet analysis means connecting recorded evidence to a specific question while keeping those boundaries visible.

Begin with [Network Debugging Basics](network-debugging-basics.md) for the investigation method and [Network Transport Layer](../01-fundamentals/network-transport-layer.md) for sequence numbers, acknowledgments, and flow control. This chapter develops the next skill: collecting a useful trace, reading it without inventing missing evidence, and testing an explanation against another observation. The accompanying exercise generates its own traffic and includes deliberately incomplete recordings so that the mistakes are observable.

## 1. Decide what observation would change the diagnosis

Suppose a client reports a five-second request timeout. Three explanations remain plausible: it never established a connection, it established one but received no response, or it received part of a response and stalled. Capture at the client and reproduce one bounded request. The relevant evidence is the connection setup and the subsequent data, aligned with that request's timestamps. A successful handshake rules out “no TCP connection” for that connection; it does not rule out a later TLS failure, an overloaded handler, or a downstream dependency timeout.

Write down the caller, destination name and resolved address, port, time window, interface, and expected path. In a container, the application's loopback, its virtual interface, the host bridge, and the external interface are different observation points. A reverse proxy also creates separate connections. An HTTP request on the client-to-proxy connection and a connection to the origin must be correlated; matching a source port across them is usually insufficient. [Network Docker Deep Dive](../03-infrastructure/network-docker-deep-dive.md) and [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md) develop these namespace and service boundaries.

```mermaid
flowchart LR
    A[Application operation] --> C[Client capture point]
    C --> P[Proxy terminates connection]
    P --> O[Origin capture point]
    O --> D[Handler and database]
    C -. Shows this connection .-> E[Handshake and recorded bytes]
    D -. Requires application evidence .-> R[Commit and business result]
```

A capture file is a record produced by a measurement system. Its filter, start time, snapshot length, buffering, interface, and timestamp source all affect what it contains. Keep that context beside the file. When comparing two machines, account for clock offset and capture location before subtracting timestamps. A one-sided timestamp difference is an interval at that observer, not automatically one-way network delay.

There is no reliable rule that most incidents can be solved from the first twenty packets. Setup packets are valuable when setup failed; a stalled upload or an idle connection expiring after ten minutes requires a different window. Choose the window from the hypothesis and retain enough surrounding context to challenge it.

## 2. Understand the capture path

On common systems, tcpdump uses libpcap to obtain packets from an operating-system capture mechanism. A filter can reject irrelevant traffic before copying it into the analyzing process; accepted records are buffered and written or decoded. Exact placement, permissions, supported interfaces, and drop statistics depend on the platform. The original BSD Packet Filter paper by Steven McCanne and Van Jacobson explains why reducing copying and evaluating filters efficiently mattered. Its hardware-specific performance results are historical measurements, not estimates for a modern server. [libpcap reference](https://www.tcpdump.org/manpages/pcap.3pcap.html), [original BPF paper](https://www.tcpdump.org/papers/bpf-usenix93.pdf).

The familiar libpcap filter language compiles into a packet-filter program. `tcpdump -d` shows the compiled instructions on the installed platform. Classic BPF and modern eBPF are related developments with different execution environments and uses; an ordinary tcpdump expression is not an eBPF tracing program. Avoid describing every filter as constant-time or every capture as zero-copy. Work depends on the expression, implementation, packet representation, and capture path.

Promiscuous mode asks an adapter to deliver frames it receives even when their destination does not match the usual host filter. It does not make an Ethernet switch forward another port's unicast traffic to that adapter. Observing a different host's exchange may require an authorized mirror port or a tap, whose own capacity and configuration affect completeness. A saturated mirror can lose observations even when the destination receives the original traffic. [Switched Ethernet capture guidance](https://wiki.wireshark.org/CaptureSetup/Ethernet).

Wi-Fi monitor mode is a separate capability. Adapter, driver, operating system, channel, channel width, and location determine which radio frames and metadata can be received. Capturing on one channel does not observe every channel, and receiving encrypted wireless frames does not imply access to their plaintext. Enabling monitor mode can disrupt an adapter's normal association. Use [Network Physical Layer](../01-fundamentals/network-physical-layer.md) for the distinction between a radio observation and an application connection; consult the platform-specific [WLAN capture guidance](https://wiki.wireshark.org/CaptureSetup/WLAN) before changing a real adapter.

## 3. Keep capture and display filters separate

A **capture filter** selects traffic while recording. Rejected packets cannot be recovered from that file. A **display filter** selects already recorded packets for analysis. Hiding UDP in the viewer does not remove it from the original file. These languages have different parsers and different information available to them. [Capture-filter syntax](https://www.tcpdump.org/manpages/pcap-filter.7.html), [display-filter syntax](https://www.wireshark.org/docs/man-pages/wireshark-filter.html).

| Question | Capture expression | Wireshark or TShark display expression |
|---|---|---|
| TCP involving port 443 | `tcp port 443` | `tcp.port == 443` |
| IPv4 traffic involving one address | `ip host 192.0.2.10` | `ip.addr == 192.0.2.10` |
| TCP between that address and port 443 | `ip host 192.0.2.10 and tcp port 443` | `ip.addr == 192.0.2.10 && tcp.port == 443` |
| Decoded HTTP requests | No equivalent general TCP port filter | `http.request` |
| Records shortened during capture | Not a display-field expression | `frame.cap_len < frame.len` |
| Analyzer's retransmission candidates | Not a stateless header test | `tcp.analysis.retransmission` |

Quote a whole expression so that the shell does not interpret parentheses, redirection, or logical operators. Parenthesize compound alternatives explicitly: `host 192.0.2.10 and (tcp port 443 or tcp port 8443)` states the intended grouping. A destination port is only a traffic selector; TCP 443 does not prove that TLS, HTTP, or a particular application is present. IPv4-specific primitives also exclude IPv6; choose that scope deliberately.

Advanced byte-offset expressions require the correct link type, protocol layout, and fragmentation assumptions. For example, `tcp[tcpflags] & tcp-syn != 0` is a libpcap header test, not a Wireshark field expression. VLAN encapsulation and IPv6 extension headers complicate offset-based assumptions. Prefer documented primitives and validate the compiled expression against a known trace before relying on it to exclude evidence. The full pcap-filter manual explains these constraints in more detail than a memorized command list can.

The exercise checks both directions of the syntax error: tcpdump rejects `tcp.port == PORT`, and TShark rejects `tcp port PORT` when given as `-Y`. It then filters the same file correctly and verifies that the original file hash and its UDP records remain unchanged. This is the difference between selecting evidence and destroying evidence.

## 4. Record a bounded, interpretable trace

Inspect interface choices with `tcpdump -D`; choose the interface from the actual route and namespace. On Linux, `any` is convenient for broad discovery but uses a cooked capture representation rather than promising raw Ethernet from one physical link. Multiple interfaces and observation paths can make an exchange appear more than once. Inspect the recorded link type before interpreting link-layer offsets or comparing lengths. [tcpdump manual](https://www.tcpdump.org/manpages/tcpdump.1.html).

The following is a source-reviewed Linux pattern for an owned local service. The interface, port, path, and limits are parameters, not a request to capture all host traffic:

```bash
# Own service on loopback; stop sooner with Ctrl-C after reproducing once.
sudo tcpdump -i lo -nn -s 0 -U -c 200 \
  -w /tmp/owned-service.pcap 'tcp port 8080'

# Read the saved records without new capture privileges.
tcpdump -nn -tttt -r /tmp/owned-service.pcap
```

`-nn` suppresses address and port-name resolution, reducing distracting lookups. `-w` writes packet records rather than formatted text. `-U` makes save-file output packet-buffered; it does not promise that every packet is already on durable storage. It also does not make the operating system deliver capture buffers immediately. The Linux fixture uses `--immediate-mode` for its short exchanges. During fixture development, a buffered reader stopped before delivery and reported zero saved packets despite 44 packets received by the filter and zero reported kernel drops. Capture readiness, delivery buffering, save-file flushing, and durable storage are separate boundaries. `-c` limits matching packets, so a quiet or unmatched capture can still wait indefinitely. Use an operator-controlled end or the capture tool's supported duration limit when time must be bounded.

Snapshot length limits bytes retained **per record**. In current tcpdump documentation, `-s 0` selects the default snapshot length, 262,144 bytes; it is not an infinite retention guarantee. A smaller value can preserve headers while omitting payload or higher-layer fields. Compare captured length with original reported length instead of assuming every file contains complete packets. Separately inspect end-of-capture drop counters: a kernel capture drop describes the measurement path, not necessarily a packet lost between sender and receiver. Zero reported drops does not establish end-to-end completeness.

The successful Linux recording contains 22 packet records while its filter counter reports 44 received packets. Those numbers describe different stages. Libpcap 1.10.5 discards the outgoing loopback copy so the same local packet is not delivered twice to its reader. Dividing those two counters would invent a 50% network-loss result. Read the platform-specific [capture-statistics semantics](https://www.tcpdump.org/manpages/pcap_stats.3pcap.html) and, when needed, the [tested libpcap implementation](https://raw.githubusercontent.com/the-tcpdump-group/libpcap/libpcap-1.10.5/pcap-linux.c) before interpreting a ratio.

For a bounded rotating capture, TShark supports a ring buffer. This source-reviewed pattern stops after sixty seconds and caps retained file count; adapt capture privileges through the platform's dumpcap setup rather than running the entire graphical analyzer as root:

```bash
tshark -i lo -f 'tcp port 8080' \
  -a duration:60 -b filesize:1024 -b files:3 \
  -w /tmp/owned-ring.pcapng
```

The filesize threshold is a rotation setting, not an exact total-byte guarantee. Ring rotation overwrites older evidence; record that retention policy. For a live incident, separate lightweight capture from expensive dissection and keep the capture window proportional to the question. [TShark manual](https://www.wireshark.org/docs/man-pages/tshark.html).

Packets can contain credentials, user data, and identifiers even when the application is yours. Work from an owned synthetic fixture when learning. For a real investigation, select the relevant endpoints and window, protect the files, and share the smallest evidence that still supports the conclusion. A pcapng file can even contain embedded TLS secrets; changing its extension or hiding packets with a display filter does not sanitize it.

## 5. Inspect the file before diagnosing the network

Classic pcap records packets with timestamps, captured and original lengths, and a file-level link type. Pcapng supports richer structure, including interfaces and optional metadata. Extra metadata is useful only when the writer supplied it accurately. Neither format proves that clocks were synchronized or that the trace contains every packet. The [pcap format draft](https://datatracker.ietf.org/doc/draft-ietf-opsawg-pcap/) and [pcapng format draft](https://datatracker.ietf.org/doc/draft-ietf-opsawg-pcapng/) describe the on-disk structures; the tracked revisions on October 30, 2026 are pcap-09 and pcapng-06, both Internet-Drafts.

Use capinfos to inspect file type, encapsulation, record count, duration, and snapshot information. Wireshark's capture-file properties provide related context. Preserve the original and perform transformations on separately named outputs. Converting a file to pcapng does not reconstruct truncated bytes, recover rejected packets, or create a missing interface's observations. [capinfos manual](https://www.wireshark.org/docs/man-pages/capinfos.html), [editcap manual](https://www.wireshark.org/docs/man-pages/editcap.html).

The retained synthetic fixtures make this distinction concrete. From this chapter's directory, after installing the command-line Wireshark tools:

```bash
CAP=../../../900-system/_audits/packet-fixture-2026-10-30
capinfos -c -E -l "$CAP/plain.pcap" "$CAP/truncated.pcap"
tshark -n -r "$CAP/truncated.pcap" \
  -Y 'frame.cap_len < frame.len' \
  -T fields -e frame.number -e frame.cap_len -e frame.len
```

In the exercise, the application receives its complete response while the short-snapshot recording lacks the body. That counterexample disproves “the body is absent from the trace, so the server did not send it.” Another datagram reaches the application **before** recording begins and is absent from the file. These are two different causes of absent evidence: bytes omitted within a recorded packet and an event outside the capture window.

```mermaid
flowchart TD
    A[Byte or event absent from trace] --> B{Inside capture scope?}
    B -->|Wrong point, filter, or time| C[Recording cannot answer]
    B -->|Expected within scope| D{Record complete?}
    D -->|Captured length is shorter| E[Snapshot omitted bytes]
    D -->|Other capture gaps possible| F[Check drops and second observation]
    F --> G[Compare application and peer evidence]
    G --> H[Only then narrow the network hypothesis]
```

Host offload adds another boundary. Outbound checksum calculation can occur after the host's capture point, so a displayed checksum warning may describe an unfinished host representation. Segmentation and receive coalescing can also make host records differ from physical wire packets. A giant TCP record on a host is not by itself proof that a giant frame crossed the link. Compare observation points and documented offload behavior before changing settings; disabling offload changes the experiment and may affect performance. [Wireshark offload guidance](https://wiki.wireshark.org/CaptureSetup/Offloading), [Linux segmentation offloads](https://docs.kernel.org/networking/segmentation-offloads.html), [Linux socket-buffer representation](https://docs.kernel.org/networking/skbuff.html).

## 6. Read TCP as a sequence of evidence

Start with one connection, then expand. Wireshark's Conversations view helps locate endpoint pairs; applying a conversation filter limits the packet list. A `tcp.stream` index groups the analyzer's conversation within that file. It is not a durable identifier that can be copied into a different capture and assumed to designate the same connection. Use endpoints, times, direction, and application correlation when aligning files.

Inspect the handshake when present. A SYN followed by SYN/ACK and the final ACK supports connection establishment as observed there. Repeated SYNs with no visible response leave several possibilities: remote or path loss, policy, a missing return path, or incomplete visibility. An RST supports an explicit TCP reset at that point; it does not identify the responsible human or prove that the intended application deliberately refused the request. Correlate with listeners, policy, and proxy behavior in [Os Networking](../03-infrastructure/os-networking.md).

Wireshark often displays relative sequence numbers to make a conversation readable. TCP sequence space counts data bytes; SYN and FIN each also consume one sequence number. An ACK generally reports the next expected sequence number, while SACK can describe additional received ranges. An ACK for bytes establishes transport-level acknowledgment by that peer's TCP implementation, not a successful JSON parse or durable business transaction. [TCP specification, RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html).

Window advertisements describe receiver flow control. A zero window can explain a sender pausing because the peer advertises no receive capacity; investigate why the receiving application is not draining data. A small advertised window and congestion control are different constraints. Window scaling is negotiated during setup, so a midstream capture may lack context needed to interpret effective windows. Use [Network Transport Layer](../01-fundamentals/network-transport-layer.md) to connect the trace to socket buffers and congestion-control behavior.

### Retransmission labels are analysis results

Wireshark's TCP analysis tracks previously observed sequence and acknowledgment state. “Previous segment not captured” means the current sequence exceeds the next expected sequence in that analysis. “ACKed unseen segment” means an acknowledgment advances beyond what the analyzer observed in the reverse direction. These descriptions concern the trace. Capture loss, starting late, filtering, reordering, duplicate observations, and actual network loss can produce different combinations of symptoms. [Wireshark TCP-analysis rules](https://www.wireshark.org/docs/wsug_html_chunked/ChAdvTCPAnalysis.html).

The exercise first transfers two separated server writes successfully. It saves the full trace, then uses editcap to remove one data record from a copy. TShark reports unseen-segment analysis in the edited copy even though the application received both chunks. No packet was deliberately dropped from the running connection. The altered **recording** creates a gap sufficient for that analysis result.

The full trace's server-data records contain these relative sequence ranges:

| Original frame | First byte sequence | Payload bytes | Next sequence after this payload |
|---|---:|---:|---:|
| 15 | 1 | 17 | 18 |
| 19 | 18 | 18 | 36 |

The second payload continues where the first ends. Removing original frame 15 hides bytes 1 through 17 from the analyzer, while later sequence and acknowledgment values still refer to that sequence space. The edited file also renumbers subsequent frames; its frame numbers must not be treated as stable identifiers from the original. This is why the exercise retains both files and records which original frame was removed.

Repeated data in sequence space is worth investigating, but counting analyzer flags is not a universal packet-loss percentage. Flags can overlap or depend on the available history and dissector settings. Duplicate ACKs and SACK ranges help reconstruct what a receiver appears to be missing; their presence alone does not locate the failing link. Compare sender and receiver captures, capture drops, sequence ranges, and application timing. Separate “the sender retransmitted these bytes” from “this router lost them.”

Color rules and Expert Information are navigation aids. Read the actual fields and the corresponding sequence of events before adopting the label as the root cause. A healthy control connection can help distinguish a path-wide issue from one stalled stream, but a short trace with no warnings cannot certify the application.

### Reassembly does not preserve application writes

TCP is a byte stream. One application write can span multiple segments; several writes can be combined into one observed record or read. “Follow TCP Stream” reconstructs the bytes the analyzer can assemble from captured segments. Missing segments or truncated records can leave holes; encrypted stream bytes remain encrypted without suitable secrets. The stream view also aggregates a conversation, so it can obscure timing that was visible in the packet list.

For slow HTTP, separate connection setup, TLS negotiation, request transfer, server response start, and body completion. A long delay before the first response byte is compatible with slow application work, an upstream dependency, or a buffering proxy. A trace at one point rarely identifies which internal operation consumed the interval. Pair it with [Network Tools Reference](network-tools-reference.md) timing measurements and application traces. HTTP/2 multiplexes streams on one TCP connection; selecting one TCP stream still includes several HTTP exchanges. HTTP/3 uses QUIC over UDP and needs the appropriate dissector and decryption context; a TCP-only filter misses it. Continue with [Network Http Evolution](../02-protocols/network-http-evolution.md).

## 7. Interpret TLS visibility and decryption correctly

A TLS trace is useful before decryption. It can show TCP setup, TLS records, visible ClientHello fields, some negotiation information, alerts when visible, and subsequent traffic direction and sizes. It cannot reveal an encrypted HTTP status merely because the server uses port 443. Server Name Indication can be visible in an ordinary ClientHello, but [Encrypted ClientHello](https://www.rfc-editor.org/rfc/rfc9849.html) changes that visibility. Do not generalize this fixture's clear SNI to every modern client.

In TLS 1.3, handshake messages after ServerHello are protected, including the server Certificate message. This differs from a common TLS 1.2 capture. Seeing an encrypted record after ServerHello is not evidence that the certificate was omitted. A passive trace without secrets also cannot validate the client's trust-store decision; inspect the client result or instrument a controlled reproduction. [TLS 1.3, RFC 8446](https://www.rfc-editor.org/rfc/rfc8446.html), [Network Dns Tls](../02-protocols/network-dns-tls.md).

An RSA certificate does not imply RSA key exchange. TLS 1.3 removes the older RSA key-transport mechanism. A server RSA private key alone cannot decrypt a TLS 1.3 capture, and it cannot generally decrypt TLS 1.2 sessions using ephemeral Diffie–Hellman either. Legacy private-key decryption has narrower protocol, key-exchange, and capture requirements. Traffic-secret logging is the more useful approach for an application you control. It still requires the right secrets, supported protocol handling, and adequate packet context. [Wireshark TLS guidance](https://wiki.wireshark.org/TLS).

```mermaid
flowchart LR
    A[TLS 1.3 capture] --> B[Without matching traffic secrets]
    B --> C[Visible ClientHello context and ciphertext]
    A --> D[Matching temporary traffic secrets]
    D --> E[Decrypt protected handshake and HTTP]
    K[Server RSA private key alone] -.->|Cannot supply session keys| B
```

Python exposes `SSLContext.keylog_filename` for controlled secret logging. Set it on the context that actually creates the tested connection, before the handshake. It appends secrets to a sensitive file; it does not cause unrelated processes to log theirs. Environment-variable support varies by application and TLS library, so setting `SSLKEYLOGFILE` globally is not a guarantee of usable output. [Python SSL documentation](https://docs.python.org/3/library/ssl.html#ssl.SSLContext.keylog_filename).

The native fixture creates a temporary RSA certificate with the expected hostname, trusts it explicitly in the client, negotiates only TLS 1.3, and exports traffic secrets only inside its temporary container directory. Without those secrets, TShark sees the ordinary ClientHello name but no HTTP request or decoded Certificate message. Supplying the server RSA key still yields no HTTP request. Supplying the matching key log reveals the request, certificate handshake, and expected response body. The retained `tls.pcap` deliberately excludes the key and key log.

For your own separate reproduction, TShark accepts a TLS key-log preference and an explicit decoder selection when the service uses a nonstandard port:

```bash
# Set TLS_PORT to your owned test listener's actual port.
tshark -n -r /tmp/owned-tls.pcap \
  -d "tcp.port==${TLS_PORT},tls" \
  -o tls.keylog_file:/tmp/owned-traffic-secrets.txt \
  -Y 'http.request' -T fields -e http.request.method -e http.request.uri
```

This pattern assumes HTTP/1.1 inside TLS and is exercised in that form by the fixture. Choosing “Decode As” does not convert arbitrary traffic into HTTP or defeat encryption. Protect and delete traffic-secret logs after their authorized use; sharing one alongside a trace changes the confidentiality of the recording. Pcapng can embed such secrets, so inspect export settings before distributing captures.

## 8. Use TShark to make questions reproducible

A saved command makes a selection easier to repeat than an unexplained screenshot. Use `-n` to avoid name resolution, `-r` for offline reading, `-Y` for display filtering, and `-T fields` with explicit `-e` fields for a small evidence table. An absent field can mean that the dissector did not recognize a protocol, data was encrypted or incomplete, or that field does not occur in the selected record. It does not automatically mean the network omitted it. [TShark reference](https://www.wireshark.org/docs/man-pages/tshark.html), [TCP field reference](https://www.wireshark.org/docs/dfref/t/tcp.html).

```bash
CAP=../../../900-system/_audits/packet-fixture-2026-10-30
# This synthetic HTTP file has one GET /owned request.
tshark -n -r "$CAP/plain.pcap" -Y 'http.request' \
  -T fields -e frame.number -e http.request.method -e http.host -e http.request.uri

# The edited recording has a deliberately omitted server-data record.
tshark -n -r "$CAP/omitted.pcap" \
  -Y 'tcp.analysis.ack_lost_segment || tcp.analysis.lost_segment' \
  -T fields -e frame.number -e tcp.stream -e tcp.seq -e tcp.ack

# Summaries answer different questions from a list of application requests.
tshark -n -r "$CAP/plain.pcap" -q -z conv,tcp
```

Fields can repeat in a packet and records can carry several decoded protocol elements. Treat field output as a declared schema rather than assuming one row equals one business request. Specify output occurrence and aggregation settings when downstream parsing needs them; retain the tool version and field names with the result. Request counts, packet counts, and TCP connection counts have different denominators.

Two-pass analysis with `-2` lets TShark use later packets for fields requiring forward knowledge, such as some request/response relationships. It requires a seekable input and delays output. A read filter `-R` in a two-pass workflow removes packets before later analysis; it can deprive a conversation of context. Prefer an ordinary display filter when the purpose is to present selected results while keeping the underlying dissection history. Neither a second pass nor a stronger filter repairs an incomplete capture.

In Wireshark, follow the same reasoning interactively: inspect file properties, locate the conversation, apply a display filter, expand protocol fields, examine sequence/ACK analysis, then compare stream bytes and timing. Save a short explanation of the selected frames and what would falsify it. A screenshot of red rows without capture context or a causal narrative is weak incident evidence. The [official user guide](https://www.wireshark.org/docs/wsug_html_chunked/) is the maintained reference for menus and analysis features.

## 9. Reproduce the controlled exercise

The [outer runtime](../examples/linux_packet_runtime.py), [Linux fixture](../examples/packet-analysis-lab/linux_packet_contract.py), and [Dockerfile](../examples/packet-analysis-lab/Dockerfile) form one experiment. They require a separately owned disposable Linux VM with its own Docker context and a dedicated mounted workspace. The container has only loopback, no external network, and only the NET_ADMIN/NET_RAW capabilities needed to bring up its own loopback and capture its own traffic. It never captures a host interface or imports a production certificate.

Build and invoke the runtime using the explicit context, image, mounted workspace, and a **new** capture-output directory. The wrapper rejects other context prefixes and refuses to overwrite an existing destination. The VM must be created and removed as a separate owned resource; the wrapper handles only its uniquely named container and temporary mounted files. The recorded execution includes exact versions, capture statistics, observations, exported artifacts, and teardown evidence in the [verification record](../../../900-system/_audits/packet-analysis-checks-2026-10-30.json).

With those owned resources already provisioned, run from this chapter's directory. The variables must name that VM's context, image tag, and mounted workspace; `CAPTURE_OUTPUT` must be a new directory. Package installation during the image build needs network access, while the lesson container itself runs with networking disabled except its own loopback.

```bash
: "${LAB_CONTEXT:?Set the owned colima-tech-packet-* context}"
: "${LAB_IMAGE:?Set a unique image tag in that VM}"
: "${LAB_WORKSPACE:?Set its mounted tech-packet-owned-* directory}"
: "${CAPTURE_OUTPUT:?Set a new capture-output directory}"
docker --context "$LAB_CONTEXT" build -t "$LAB_IMAGE" ../examples/packet-analysis-lab
python3 ../examples/linux_packet_runtime.py \
  --context "$LAB_CONTEXT" --image "$LAB_IMAGE" \
  --shared-workspace "$LAB_WORKSPACE" --capture-output "$CAPTURE_OUTPUT"
```

The recorded run uses Linux 6.8.0-50, Python 3.14.10, tcpdump 4.99.5 with libpcap 1.10.5, TShark/editcap 4.4.19, and OpenSSL 3.5.7. These identify the tested installation; the Dockerfile pins its Python base digest but fetches packages from the configured Debian repository, so it is not a complete package snapshot.

The checks test recording and interpretation, not physical network reliability. They cover accepted and rejected filter syntax, an event before capture, per-record truncation, display filtering without mutation, pcapng conversion, an omitted-record counterexample, and TLS 1.3 decryption with matching temporary secrets. Ordinary capture summaries and conversation tables are additional observations, not independent packet-loss measurements. Current official documentation supplies the physical adapter, offload, GUI, and protocol guidance; those capabilities are not simulated by the loopback fixture.

## 10. Practice conclusions that another engineer can assess

Work through the files without starting a new live capture. In `plain.pcap`, identify the HTTP request and its connection. Explain why the datagram received before recording is absent. In `truncated.pcap`, compare the two length fields and predict which application fields cannot be decoded. In `omitted.pcap`, find the unseen-segment analysis and explain why the application's successful two-chunk transfer prevents treating that flag as proof of injected wire loss.

Next open `tls.pcap` without secrets. Identify what you can establish about the visible handshake and what remains protected. Explain why an RSA certificate does not provide TLS 1.3 session keys. Finally, compare `plain.pcap` and `plain.pcapng`: the container format changes while the experiment's recorded packet population remains the same.

A useful written conclusion names the scope, the positive evidence, the alternatives still compatible with it, and the next discriminating observation. For example: “At the client loopback capture, TCP established and the request was recorded. No complete response was recorded before the client deadline. This does not locate the delay inside the server. Correlate the handler span and an origin-side trace for the same reproduction.” That narrative teaches more than a packet dump because it shows how the evidence changes the investigation.

Continue with the advanced troubleshooting and observability notes in [Networking Overview](../01-fundamentals/networking-overview.md). Those notes have their own review status; a link does not imply that every surrounding chapter has already completed editorial and technical review.
