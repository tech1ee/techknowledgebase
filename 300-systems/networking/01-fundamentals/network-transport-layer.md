---
title: "Transport Protocols: TCP Lifecycle, UDP Datagrams, and QUIC Streams"
created: 2025-01-15
modified: 2026-10-30
technical_review: 2026-10-30
lang: en
type: concept
tags:
  - topic/networking
  - networking/transport
  - networking/protocols
  - networking/tcp
  - networking/udp
  - networking/quic
  - type/concept
  - level/intermediate
related:
  - "networking-overview.md"
  - "network-ip-routing.md"
  - "../02-protocols/network-http-evolution.md"
  - "../../../100-foundations/operating-systems/os-processes-threads.md"
  - "../../../100-foundations/operating-systems/os-synchronization.md"
  - "../../../200-platforms/jvm/languages/kotlin/kotlin-coroutines.md"
prerequisites:
  - "network-fundamentals-for-developers.md"
  - "network-ip-routing.md"
status: published
---

# Transport Protocols: TCP Lifecycle, UDP Datagrams, and QUIC Streams

A connection succeeds, but the request still times out. A process reports CLOSE_WAIT sockets while another reports TIME_WAIT. A sender's write pauses even though its local CPU is idle. These are different transport and lifecycle observations, and they lead to different investigations. Treating all of them as “the network is slow” hides the mechanism.

This chapter builds on [Network Fundamentals For Developers](network-fundamentals-for-developers.md) and [Network Ip Routing](network-ip-routing.md). It follows TCP's byte stream and connection states, separates receiver capacity from network congestion, and then compares UDP and QUIC. The new Linux exercise observes actual socket states and bounded I/O behavior; protocol loss recovery and QUIC features are explained from primary sources rather than inferred from a loopback test.

## Define the service at each endpoint

[TCP's current base specification](https://www.rfc-editor.org/rfc/rfc9293.html) describes a reliable ordered byte-stream service. TCP detects and recovers from some transport loss, orders received bytes and exposes connection failure under its mechanisms. It does not guarantee that an unreachable peer will eventually become available, preserve application-message boundaries or prove that the receiving application committed a business effect.

An endpoint description needs protocol and network context as well as address/port. A listening TCP socket and an accepted connection are different objects. Multiple established connections can share a server port while differing in peer endpoints. A source-port shortage, a process file-descriptor limit, an application connection pool and a NAT mapping limit are also different constraints.

The native fixture establishes a connection and inspects it before the server application calls `accept()`. The kernel already reports ESTABLISHED. That demonstrates transport establishment without application acceptance or business handling. Closing the listener afterward leaves the accepted connection usable. [Os Processes Threads](../../../100-foundations/operating-systems/os-processes-threads.md) connects these kernel objects to process ownership and I/O waiting.

## Read the header as stream metadata

The ordinary TCP header is 20 bytes without options and can extend to 60 bytes under its data-offset field. Source/destination ports, sequence/acknowledgement numbers, flags, advertised window and checksum describe transport behavior. TCP options add negotiated features. The checksum includes a pseudo-header relationship to IP, but it is not cryptographic authentication or an application-integrity proof.

A sequence number identifies a position in TCP's modular byte-sequence space, not “packet number five.” SYN and FIN consume sequence space under the protocol. A cumulative acknowledgement identifies the next expected sequence position; it is not a durable application receipt. Segment boundaries can change independently of application sends/reads, and PSH is not a general message delimiter.

For example, five data bytes beginning at sequence 1000 occupy positions 1000 through 1004 under that simplified non-wrapping description. A cumulative ACK 1005 says which sequence position is expected next; it does not identify an application request or say those bytes were committed to a database. Real sequence arithmetic is modular, and reordered/duplicate acknowledgements require the protocol's full rules.

MSS concerns TCP segment payload under the negotiated/path conditions. It is not an application's total request size or a universal replacement for IP path-MTU handling. Window Scale and timestamps have their own negotiation and interpretation; [RFC 7323](https://www.rfc-editor.org/rfc/rfc7323.html) describes these extensions. [Selective Acknowledgment](https://www.rfc-editor.org/rfc/rfc2018.html) can report received ranges beyond a cumulative gap, helping loss recovery without converting TCP into unordered application messages.

[Network Fundamentals For Developers](network-fundamentals-for-developers.md) already supplies a native length-framing exercise. Its exact-read loop refuses an incomplete frame at EOF. Build an application parser with explicit maximum lengths, byte accounting, encoding and deadlines; do not assume one `read()` matches one `write()` or use an unbounded buffer because TCP is described as reliable.

## Establishment, half-close, and termination have different meanings

The familiar SYN, SYN-ACK, ACK exchange establishes TCP sequence/state relationships for a new connection. It is not a universal fixed count of elapsed round trips for a complete secure request: connection reuse, retransmission, TLS, Fast Open, application behavior and path conditions change the wider interaction. [TCP Fast Open](https://www.rfc-editor.org/rfc/rfc7413.html) permits particular early-data behavior under its protocol, not a blanket “all new TCP requests take zero time.”

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server application/socket
    C->>S: Connection established and bytes delivered
    Note over C,S: Kernel transport establishment precedes business completion
    C->>S: FIN for client send direction
    Note over S: CLOSE_WAIT until local application closes its side
    S->>C: Reverse-direction reply still possible
    S->>C: FIN for server send direction
    Note over C: Active closer can retain TIME_WAIT after exchange
```

The familiar four-message termination picture is a teaching pattern for independent directions, not a rule that every orderly close produces exactly four separate packets. FIN and ACK can be combined, and simultaneous close or resets follow different paths.

A TCP connection has two directions. `shutdown(SHUT_WR)` ends the caller's sending direction while allowing reads of the peer's remaining data. In the fixture, the peer observes EOF, enters CLOSE_WAIT and can still send a reply. This is orderly half-close, not proof that the entire bidirectional interaction vanished.

CLOSE_WAIT generally means the peer's sending side has ended while the local application still has its side open. Many long-lived instances can therefore point toward application cleanup/ownership issues, subject to the actual service behavior. TIME_WAIT is a different protocol state retained after an orderly close sequence to handle delayed traffic and closure semantics. It is not automatically a file-descriptor leak or proof that every source port is exhausted.

An abortive close can produce a reset instead of orderly EOF. The native fixture sets its own connection's linger behavior to observe that difference. A reset is transport evidence, not a complete account of which application effects occurred before it. Graceful service shutdown also needs admission stop, request draining, deadlines and dependency/effect handling; a FIN alone cannot implement those responsibilities.

Ilya Grigorik's [High Performance Browser Networking](https://hpbn.co/) is a useful open book for transport/round-trip intuition. Read its historical material alongside current RFCs and implementation docs; its publication era does not make it a complete current QUIC or HTTP/3 specification.

Before changing reuse or timeout sysctls, identify which state, endpoint tuple, owner, namespace and resource is constrained. The [Linux TCP manual](https://man7.org/linux/man-pages/man7/tcp.7.html) and [kernel sysctl documentation](https://www.kernel.org/doc/html/latest/networking/ip-sysctl.html) describe version-specific settings. The lesson does not change global socket settings, port ranges or kernel reuse policy.

## Backpressure begins with bounded ownership

A successful local send means the interface accepted the relevant bytes under its API contract. It is not proof of remote processing or persistence. Blocking writes can wait for buffer availability; nonblocking writes can accept a prefix or report that the operation would block. Applications must handle those outcomes without dropping or duplicating stream bytes.

The native fixture pauses a receiver and submits nonblocking writes with deliberately small configured buffers until backpressure occurs. After receiving resumes, the peer observes the accepted prefix. The exact accepted byte count is recorded as an observation, not presented as a universal default. Kernel autotuning and implementation accounting can differ from the requested buffer sizes.

Backpressure can bound one queue while an application continues accumulating unbounded work in another. Decide who owns queued bytes, requests and cancellation. [Performance Optimization](../../architecture/performance-optimization.md), [Architecture Rate Limiting](../../architecture/architecture-rate-limiting.md) and [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) connect buffer behavior to admission, memory and deadlines. An unlimited retry queue does not become safe because the socket eventually blocks.

```mermaid
flowchart LR
    A[Application work and byte ownership] --> Q[Bounded send queue]
    Q --> F[Receiver flow-control limit]
    Q --> C[Network congestion-control limit]
    F --> S[Eligible transmission]
    C --> S
    S --> R[Peer bytes and later application work]
```

## Flow control and congestion control protect different resources

The receiver advertises flow-control information about its ability to accept more data under TCP's rules. The sender also maintains a congestion-control state intended to manage its load on the network. Receiver window and congestion window are not interchangeable names for one buffer, and the application can be limited by either or by something else.

| Situation | What constrains progress | Why a generic tuning action can miss it |
|---|---|---|
| Receiver cannot accept ordinary new data |Advertised receive-side capacity |More path bandwidth does not make the consumer process bytes |
| Sender's congestion allowance is small |Network-control state under the algorithm |A larger receiver buffer does not itself authorize more network load |
| Application has no ready bytes |Application/dependency/scheduling work |Large transport windows do not manufacture application progress |

A simplified bandwidth-delay product helps reason about in-flight data. At 100 megabits per second and 40 milliseconds RTT, the corresponding amount is 500,000 bytes. A 256,000-byte in-flight bound would imply at most 51.2 megabits per second under a simple continuously occupied window/RTT model:

```python
bandwidth_bits_s = 100_000_000
rtt_seconds = 0.040
bdp_bytes = bandwidth_bits_s * rtt_seconds / 8
window_bytes = 256_000
ideal_window_bound_bits_s = window_bytes * 8 / rtt_seconds
assert bdp_bytes == 500_000
assert ideal_window_bound_bits_s == 51_200_000
```

Those calculations are not a throughput forecast. Loss recovery, ACK behavior, pacing, queues, application stalls, path capacity and changing RTT alter the system. A bottleneck may also be elsewhere, such as encryption CPU or disk access. Measure the workload and distributions rather than infer that increasing one buffer will improve every request.

[RFC 5681](https://www.rfc-editor.org/rfc/rfc5681.html) explains classic TCP congestion-control behavior such as slow start and congestion avoidance. Growth depends on ACK and algorithm behavior rather than a universal “double forever” rule. [CUBIC](https://www.rfc-editor.org/rfc/rfc9438.html) defines another control law. [Retransmission-timer guidance](https://www.rfc-editor.org/rfc/rfc6298.html) uses measured timing and variance under its rules; recovery is not simply “wait exactly two RTTs.”

[Explicit Congestion Notification](https://www.rfc-editor.org/rfc/rfc3168.html) provides a way to signal congestion through applicable marking/feedback rather than relying only on loss. Negotiation, endpoint algorithms and network support determine the behavior. A packet loss is not always congestion, and a congestion signal need not wait for a packet to be lost. The local exercise neither enables ECN nor benchmarks marking behavior.

Google's [BBR repository](https://github.com/google/bbr) and [v3 release documentation](https://raw.githubusercontent.com/google/bbr/v3/README.md) describe model-based work and an explicit Linux code/research branch. Availability and production support depend on the actual kernel/vendor/deployment. The tested kernel reports `reno` and `cubic`, with `cubic` selected on the fixture connection. That observation does not establish a BBR benchmark or universal Linux default.

## A read timeout is not necessarily a total deadline

A timeout parameter must be interpreted at its API boundary. A per-read inactivity timeout can reset in effect as an application makes later read calls. A peer that sends occasional bytes may keep those individual operations succeeding while total elapsed time exceeds the application's intended budget. DNS, connection acquisition, redirects and retries can add other waits outside one socket option.

The fixture sends four bytes at controlled intervals. Each read completes within its configured timeout, while the whole operation lasts longer than that timeout. A second run uses an absolute monotonic deadline to stop the multi-read operation. This is a deliberate waiting-pattern experiment, not a latency benchmark.

The native-tested helper owns exclusive I/O on its fixture socket and changes that socket's timeout for the next read:

```python
def read_deadline(connection, count, deadline):
    chunks = []
    while count:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("operation deadline expired")
        connection.settimeout(remaining)
        data = connection.recv(count)
        if not data:
            raise EOFError("incomplete stream")
        chunks.append(data)
        count -= len(data)
    return b"".join(chunks)
```

The complete [Linux source](../examples/tcp-lifecycle-lab/linux_tcp_contract.py) imports `time` and manages the socket lifecycle. Production code must also validate lengths, define timeout ownership and coordinate cancellation with shared/asynchronous I/O. Ending a local wait does not roll back remote work; [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md) explains unknown effect outcomes and recovery.

Nagle, delayed acknowledgements, buffering and scheduling can affect small-write latency under specific conditions. Setting TCP_NODELAY changes one behavior; it is not proof of a performance win or a substitute for appropriate message batching. The fixture verifies the socket option only, and makes no latency claim from that setting.

## UDP is a datagram substrate with application responsibilities

UDP preserves message/datagram units, without TCP's ordered byte-stream and retransmission service. A small send API or header does not make the whole operation inherently faster. A protocol using UDP still needs to consider congestion, message size, loss, reordering, duplication, authentication and useful completion. [RFC 8085](https://www.rfc-editor.org/rfc/rfc8085.html) gives application guidelines for those responsibilities.

UDP checksum rules also depend on IP version and defined exceptions. Do not generalize an IPv4 option into “UDP has no integrity check” or treat a checksum as encryption. Large datagrams can encounter fragmentation/path-MTU problems; the [Network Ip Routing](network-ip-routing.md) exercise demonstrates how packet construction and IP version change the outcome.

The earlier developer-foundations runner already observes empty and truncated UDP datagrams, so this chapter does not count those tests again. Real-time protocols may prefer timely useful data over recovering every old unit, while reliable protocols above UDP may recover selected information. Choose the actual protocol rather than assign all applications the properties of the UDP header alone.

## QUIC separates streams while sharing connection resources

[QUIC](https://www.rfc-editor.org/rfc/rfc9000.html) defines a secure multiplexed transport over UDP, with [TLS integration](https://www.rfc-editor.org/rfc/rfc9001.html) and [loss/congestion mechanisms](https://www.rfc-editor.org/rfc/rfc9002.html). It is not simply TCP packets placed inside UDP. Connections, stream identifiers, packet-number spaces, flow control and path validation have their own rules.

Within a reliable QUIC stream, delivery is ordered. Loss affecting one stream need not force transport delivery on another stream to wait for that stream's missing bytes. Streams still share network capacity, congestion state, connection-level limits and application dependencies. HTTP/3 header compression can introduce its own dependencies, as discussed in [Network Http Evolution](../02-protocols/network-http-evolution.md).

```mermaid
flowchart LR
    A[Reliable stream A ordered bytes] --> C[Shared QUIC connection resources]
    B[Reliable stream B ordered bytes] --> C
    D[Optional unreliable DATAGRAM extension] --> C
    C --> T[TLS protection and packet/path machinery]
    T --> N[Shared network capacity and congestion]
```

The [QUIC DATAGRAM extension](https://www.rfc-editor.org/rfc/rfc9221.html) adds unreliable datagram support under negotiation; it does not make reliable stream data unreliable. Connection IDs can help preserve connection identity across some address/path changes, but migration depends on validation, endpoint support and policy. A changed mobile network is not guaranteed to preserve every operation uninterrupted.

Fresh establishment and resumed early data also differ. TLS/QUIC 0-RTT requires suitable prior state and acceptance policy; zero round trips refers to when certain data can be sent, not zero network latency or immediate confirmed completion. Early data has replay concerns and can be rejected. An application needs an explicit replay-safe effect policy, not merely a verb named GET or a remembered packet number.

Implementation choices such as quic-go, quiche, MsQuic or other maintained stacks need language/platform, protocol-version, feature and operational review. Avoid a fixed speed-ranking table without a workload. The reviewed HTTP chapter contains separate native HTTP/2 and HTTP/3 fixtures; this segment does not rerun or certify all QUIC features or those projects' current releases.

## Reproduce the lifecycle observations and diagnose the right state

The [owned runner](../examples/linux_tcp_runtime.py) and [image definition](../examples/tcp-lifecycle-lab/Dockerfile) use a separate disposable `colima-tech-transport-*` VM/context and `tech-transport-owned-*` shared directory. The container runs with `--network none --cap-drop ALL`; only its loopback sockets are used. The Linux script refuses an initial interface set containing anything beyond loopback.

With those explicitly owned inputs prepared and the image built from a reviewed compatible base:

```bash
python3 300-systems/networking/examples/linux_tcp_runtime.py --context "$LAB_CONTEXT" --image "$LAB_IMAGE" --shared-workspace "$LAB_SHARED_DIRECTORY"
```

The [execution record](../../../900-system/_audits/transport-dns-checks-2026-10-30.json) retains 14 actual checks and the observed ESTABLISHED, CLOSE_WAIT and TIME_WAIT tuples, selected/available congestion algorithms and controlled buffer/deadline results. No sysctl, host route, Internet path or production service was modified. Owned containers, VM resources and socket/thread lifetimes were cleaned up.

Use `ss` or the platform's actual socket tools to connect a symptom to a tuple, state, owner and interval; the [ss manual](https://man7.org/linux/man-pages/man8/ss.8.html) describes the Linux interface. A count without endpoint/population context cannot distinguish expected turnover from a leak or a different bottleneck. Continue to [Network Dns Tls](../02-protocols/network-dns-tls.md) for naming, secure peer selection and the additional trust decisions above transport.
