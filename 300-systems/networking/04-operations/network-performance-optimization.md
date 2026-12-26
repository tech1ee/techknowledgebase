---
title: "Network Performance Optimization"
created: 2025-12-26
modified: 2026-10-30
type: tutorial
status: published
tags:
  - topic/networking
  - performance
  - tcp-tuning
  - benchmarking
  - type/tutorial
  - level/advanced
related:
  - "network-latency-optimization.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../../architecture/performance-optimization.md"
  - "network-observability.md"
  - "network-security-fundamentals.md"
prerequisites:
  - "../01-fundamentals/network-transport-layer.md"
  - "network-debugging-basics.md"
  - "network-tcpdump-wireshark.md"
reading_time: 48
difficulty: 7
lang: en
---

# Network Performance Optimization

An engineer sees a slow download and increases TCP buffers. Another sees a high HTTP p99 and enables more parallel connections. Either change might help, do nothing, or increase waiting elsewhere. A useful performance investigation must connect an observed symptom to the resource and mechanism that constrain it. The output is a supported decision about useful completed work, rather than a collection of larger kernel parameters.

This chapter develops that connection from bandwidth and windows through queues, congestion control, connection reuse, representation size, and test design. Its runnable exercise uses an explicitly selected iperf3 binary and owned loopback endpoints. It verifies what the tool reports and how HTTP connection and encoding choices behave; it does not convert localhost timings into a WAN capacity claim.

Read [Network Transport Layer](../01-fundamentals/network-transport-layer.md) for transport mechanics and [Network Debugging Basics](network-debugging-basics.md) for disciplined evidence collection. [Network Observability](network-observability.md) supplies measurement populations and histogram semantics. The companion [Network Latency Optimization](network-latency-optimization.md) follows request paths and delay reduction in more detail; neither chapter is a universal server-versus-client division of the subject.

## 1. Define useful work and its boundary

Link capacity describes a rate at a specified layer and direction. A transport throughput result counts transferred payload over a measured interval. Application goodput counts the useful application data or completed operations that meet the chosen contract. These rates differ because framing, retransmissions, setup, CPU work, waiting, and rejected operations can consume resources without delivering that work.

For example, a bulk transfer can sustain a high payload rate while a database-backed endpoint spends most of each request waiting for a lock. Changing the transport's congestion controller does not remove that lock. Conversely, a fast handler does not make a receiver drain bytes faster than its own application permits. Check both endpoints and the path, including the load generator, before assigning the bottleneck to “the network.” [Network Troubleshooting Advanced](network-troubleshooting-advanced.md) demonstrates application-pool and database waits that can resemble connection trouble.

Specify the request class and offered load before setting a target. A 20 MiB object download, a small interactive request, and a bidirectional voice stream have different completion criteria. Include rejected, timed-out, and canceled work when deciding whether the service improved. A lower p99 among the few requests still accepted can coexist with worse service to the original user population.

| Observation | Questions it can support | Additional evidence needed |
|---|---|---|
| Bulk payload rate is below a desired rate | Is this transfer limited somewhere? | Endpoint CPU, windows, application supply/drain, path and competing load |
| Latency grows during a transfer | Is shared-resource waiting increasing? | Request population, queues, scheduling, concurrent traffic and path |
| More parallel streams produce a larger aggregate | Can several streams consume more resources? | Per-stream behavior, fairness, CPU and the original single-operation objective |
| Successful responses become faster | Did this measured success population improve? | Rejections, deadlines, offered load and useful completion counts |

There are no universal healthy RTT, loss, or p99-to-p50 thresholds for every application and geography. Derive the objective from the operation's deadline and acceptable failure policy. Treat a percentage improvement as evidence with uncertainty and operational value, rather than requiring every change to exceed an arbitrary ten-percent threshold. [Performance Optimization](../../architecture/performance-optimization.md) connects experiment design to broader system costs.

```mermaid
flowchart TD
    O[Define useful operation and offered load] --> B[Measure the same population at declared boundaries]
    B --> H[Form a mechanism-specific hypothesis]
    H --> E[Change one relevant factor with recovery available]
    E --> C[Compare completion, delay, errors and resource cost]
    C --> D{Evidence supports the intended tradeoff?}
    D -->|Yes| R[Retain result with versions and conditions]
    D -->|No| N[Revert or revise the hypothesis]
    N --> B
```

## 2. Relate bandwidth, flight size, and RTT

The bandwidth-delay product is a quantity of data: a target bit rate multiplied by an RTT, converted to bytes. It estimates how much data would be in flight at that rate under the supplied RTT. It is useful for reasoning about a single steady flow, but it does not prescribe one universal socket-buffer setting.

```python
rate_bits_s = 1_000_000_000
rtt_s = 0.050
bdp_bytes = rate_bits_s * rtt_s / 8
unscaled_window_bytes = 65_535
window_bound_bits_s = unscaled_window_bytes * 8 / 0.100
print(bdp_bytes / 1_000_000)       # 6.25 decimal MB
print(window_bound_bits_s / 1e6)  # 5.2428 Mbit/s at the separately supplied 100 ms RTT
assert bdp_bytes == 6_250_000
assert window_bound_bits_s == 5_242_800
```

The second calculation is a window/RTT bound under explicit assumptions, not a prediction that every unscaled flow achieves that rate. A sender is constrained by the receiver's advertised window, the congestion window, available data, and other limits. Increasing an allowed receive-buffer maximum cannot by itself increase a small congestion window or make an application produce bytes. [TCP specification](https://www.rfc-editor.org/rfc/rfc9293.html), [TCP congestion control](https://www.rfc-editor.org/rfc/rfc5681.html).

TCP window scaling enlarges the receive-window representation negotiated during connection setup. RFC 7323 permits a scale exponent up to 14, allowing a window on the order of 1 GiB. It does not make all memory or all path capacity available to the connection. Read the negotiated options and actual endpoint state when investigating a suspected window limit. Timestamps also support RTT measurement and protection against old duplicate segments; disabling them is not a general speed optimization. [High-performance TCP extensions](https://www.rfc-editor.org/rfc/rfc7323.html), [Network Tcpdump Wireshark](network-tcpdump-wireshark.md).

A receiver that stops reading can constrain the sender even on an otherwise idle path. A sender that writes little data may remain application-limited. A large capacity estimate also does not mean that short objects reach a steady-state rate before completing. These counterexamples explain why the same link can produce different bulk and interactive results.

### Socket capacity, allocated memory, and queued delay differ

Linux receive autotuning attempts to size TCP buffers within documented limits when enabled. The `tcp_rmem` and `tcp_wmem` triples, core socket limits, explicit socket options, and accounting rules interact. An application setting `SO_RCVBUF` can affect receive autotuning; Linux also accounts for buffer bookkeeping, so an observed value must be interpreted using that implementation's documentation. [Linux IP settings](https://docs.kernel.org/networking/ip-sysctl.html), [TCP socket behavior](https://man7.org/linux/man-pages/man7/tcp.7.html), [socket options](https://man7.org/linux/man-pages/man7/socket.7.html).

A maximum permitted buffer is not a promise that every connection immediately allocates that many bytes. Nevertheless, large populations of actively buffered sockets can create memory pressure. Measure actual allocations and the connection population, including rollout overlap and idle lifetimes. Do not multiply a configured ceiling by a connection count and present the result as measured resident memory.

Queue capacity is another distinction. If 1 MB is queued before a 10 Mbit/s serialization point, the simple serialization time is about 0.8 seconds, before other delays. That arithmetic does not show that a 1 MB socket cap always creates a 1 MB queue at that bottleneck. Bufferbloat concerns persistent excess queueing; its remedy is not simply “every buffer must equal BDP.”

## 3. Distinguish admission queues from established flows

A Linux listener has responsibilities before the application accepts an established socket. Its incomplete connection-request handling and completed accept queue are different stages. The application's `listen()` backlog is capped by `somaxconn` for the relevant completed-connection queue; the SYN queue has other controls. Raising one parameter does not make an application call `accept()` faster or give its workers more service capacity. [Linux listen semantics](https://man7.org/linux/man-pages/man2/listen.2.html), [kernel TCP controls](https://docs.kernel.org/networking/ip-sysctl.html).

```mermaid
flowchart LR
    S[Incoming connection attempts] --> I[Incomplete handshake state]
    I --> A[Completed connections awaiting accept]
    A --> W[Accepted sockets and application admission]
    W --> Q[Worker, pool or dependency queue]
    Q --> F[Useful operation completes]
```

A larger queue may absorb a legitimate burst, but it can also allow requests to wait beyond their useful deadlines. A timeout or refusal is not enough to identify which queue failed. Correlate appropriate listener counters with application admission, accept behavior, file-descriptor availability, CPU scheduling, and dependency waiting. [Architecture Rate Limiting](../../architecture/architecture-rate-limiting.md) and [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) explain why bounded admission is part of capacity management.

Connection lifetime has its own state machine. Linux `tcp_fin_timeout` concerns orphaned connections in `FIN_WAIT_2`; it is not a general TIME_WAIT duration control. Current kernel documentation gives `tcp_tw_reuse` explicit modes and cautions against changing it without expert justification. Old `tcp_tw_recycle` recipes do not belong in a current tuning profile. Prefer understanding connection churn, pooling, endpoints, and port pressure to copying old timeout settings. [Current kernel state/lifetime settings](https://docs.kernel.org/networking/ip-sysctl.html).

TCP keepalive probes, HTTP persistence, and a pool's idle-retirement policy are separate mechanisms. None substitutes for an operation deadline or an application health check. A reused connection can still fail after an idle peer or middlebox has closed it, and retries still need an effect-safety policy.

## 4. Evaluate congestion control and queue management together

Congestion control shares capacity among flows while responding to evidence about the path. CUBIC uses a cubic window-growth function and specified congestion responses; its current Standards Track specification is RFC 9438. Reno-style mechanisms remain useful foundations for understanding slow start, congestion avoidance, and recovery, without implying that every current implementation has identical behavior. [CUBIC](https://www.rfc-editor.org/rfc/rfc9438.html), [baseline congestion mechanisms](https://www.rfc-editor.org/rfc/rfc5681.html).

BBR estimates delivery rate and propagation-related timing to guide sending. Algorithm version and implementation matter. Google's BBR v3 repository is a specific research/testing distribution; an installed kernel whose version begins with 6 does not thereby prove it runs BBR v3. Check the implementation and distribution patches, not just the selected algorithm name. The reviewed current IETF document is **draft-ietf-ccwg-bbr-06, dated July 6, 2026, with intended Experimental status**. A draft is not a published RFC. [Google BBR v3 documentation](https://raw.githubusercontent.com/google/bbr/v3/README.md), [current BBR draft](https://datatracker.ietf.org/doc/draft-ietf-ccwg-bbr/), [reviewed mainline implementation](https://raw.githubusercontent.com/torvalds/linux/master/net/ipv4/tcp_bbr.c).

Avoid a table that declares BBR universally superior for Wi-Fi, WAN, or CDNs. Compare the actual versions under representative RTT variation, loss mechanisms, bottleneck queues, competing flows, and endpoint limits. Random wireless loss and congestion loss can have different causes, but neither a network label nor one iperf result establishes fairness, low delay, or production benefit. A test with several flows is a different workload from one with a single flow.

Active queue management addresses the bottleneck's queueing behavior. CoDel acts on delay-related evidence; FQ-CoDel combines flow queueing with CoDel; PIE uses a different AQM design. They are not interchangeable names for larger TCP buffers. Their effect also depends on where the bottleneck lies: a host queue discipline cannot directly manage every queue in an upstream access link. [CoDel](https://www.rfc-editor.org/rfc/rfc8289.html), [FQ-CoDel](https://www.rfc-editor.org/rfc/rfc8290.html), [PIE](https://www.rfc-editor.org/rfc/rfc8033.html).

Endpoint processing may constrain a high-rate test before link capacity does. Interrupt distribution, receive-side scaling, software steering, offloads, memory access, and application threads can change CPU and packet-processing behavior. Profile the constrained endpoint before selecting a tuning mechanism. Treat offload-related capture artifacts separately from physical wire behavior. [Linux scaling mechanisms](https://docs.kernel.org/networking/scaling.html), [Os Networking](../03-infrastructure/os-networking.md), [Network Tcpdump Wireshark](network-tcpdump-wireshark.md).

## 5. Understand what a transport test actually changes

Iperf3 creates a controlled transport workload. The [linked exercise](../examples/network_performance_contract.py) runs a newly built, SHA-256-verified **iperf3 3.22** binary, with each server explicitly bound to loopback and stopped after its test. Forward, reverse, parallel TCP, and a low-rate UDP case expose the meaning of the options and output. The owned server PID is checked before contacting its listener; no shared listener or public endpoint is tested. [Official release metadata](https://api.github.com/repos/esnet/iperf/releases/latest), [invocation manual](https://software.es.net/iperf/invoking.html).

Read output with its direction and population. `-R` reverses the payload direction relative to the ordinary client-to-server test. `-P` changes the number of streams. The `-b` target applies separately to each stream when parallel streams are selected; it is not automatically a cap on their sum. `-n` selects a transfer-byte condition rather than a duration condition. Preserve the actual arguments and JSON fields with each result.

Current iperf3 behavior also differs from old advice: since version 3.16, it uses a separate thread per test stream. Calling every iperf3 version single-threaded can misdiagnose the generator. The tool's FAQ distinguishes iperf2 and iperf3 rather than treating them as identical interfaces. [Iperf3 FAQ](https://software.es.net/iperf/faq.html), [current invocation behavior](https://software.es.net/iperf/invoking.html).

UDP target rate is offered load, not a reservation of delivered capacity. Receiver loss and jitter fields describe the test's packet population and estimator. They do not certify zero loss for future traffic or equal an application's deadline-miss distribution. Raising UDP offered load until a path drops packets is also a load-generating action that needs an appropriate environment and budget; it is not a passive diagnostic.

The exercise deliberately keeps its transfers small. It checks directions, stream counts, payload receipt, and UDP field presence, while retaining endpoint observations. These runs cannot rank congestion controllers, estimate an Internet path's capacity, validate NIC offloads, or establish a steady-state throughput number. A real capacity experiment needs suitable duration and repetitions based on convergence and variance, rather than a universal rule that every valid test lasts exactly sixty seconds.

## 6. Reuse connections with explicit ownership and limits

A new connection may require name resolution, transport establishment, authentication, and application setup. Their costs vary with caches, proximity, protocol, and resumption. Reusing a ready connection can avoid some setup, but it can introduce pool waiting, stale connections, or shared capacity. There is no fixed threefold gain or 300 ms saving for every reuse.

The HTTP portion of the exercise performs several framed HTTP/1.1 requests through one client connection and compares the server-assigned connection identity. It fully reads each response before reuse. It then asks the server to close the connection: the same client object reconnects for the next request, producing a different identity. Creating two fresh client objects produces two additional connections. These are directly observed lifecycle distinctions, independent of an unreliable elapsed-time comparison. [Python HTTP client lifecycle](https://docs.python.org/3/library/http.client.html).

For Requests, a `Session` provides connection reuse, but streamed responses must be consumed or closed appropriately. The adapter's `pool_connections` controls how many connection pools are cached; it is not a per-host active-connection ceiling. `pool_maxsize` describes saved connections, while blocking behavior is controlled separately by `pool_block`. Choose concurrency and queue limits deliberately, and keep an overall deadline alongside connect/read behavior. [Requests advanced usage](https://requests.readthedocs.io/en/latest/user/advanced/), [adapter parameters](https://requests.readthedocs.io/en/latest/api/#requests.adapters.HTTPAdapter).

Database pools have related ownership questions but different protocols and limits. HikariCP's connection timeout concerns waiting for a connection from the pool; its maximum size bounds that pool's connections. Neither property makes every database operation complete within that timeout. Account for replicas, rollout overlap, background clients, server limits, and the workload's actual service capacity. [Network Troubleshooting Advanced](network-troubleshooting-advanced.md) demonstrates a client waiting while its sole server connection is idle. [HikariCP configuration](https://github.com/brettwooldridge/HikariCP).

Nginx upstream keepalive settings cache idle connections and do not by themselves cap the total connections workers can open. Version-specific defaults matter: current upstream documentation records that **1.29.7 activates caching by default with local sharing behavior**. Read the selected version rather than copying an old “enable keepalive” block as an eternal requirement. Client-to-proxy and proxy-to-upstream persistence are separate hops, and cached connections are not irrevocable leases. [Upstream keepalive documentation](https://nginx.org/en/docs/http/ngx_http_upstream_module.html).

## 7. Reduce representation cost without changing meaning

Compression trades computation and memory for a different number of transmitted bytes. Its effect depends on content, algorithm, level, dictionary, streaming behavior, and reuse of precompressed assets. Repetitive JSON may shrink substantially; a tiny body can grow because of format overhead. Already compressed content often offers little further reduction, but a file-extension rule alone is not a complete cost measurement.

The exercise serves one known JSON representation as identity, gzip, or Zstandard content. Each response's `Content-Length` matches the transmitted encoded bytes, and decoding reproduces exactly the original payload. It advertises `Vary: Accept-Encoding` so that the selection dimension is visible. For this 4,483-byte payload, the observed gzip representation is 289 bytes and the Zstandard representation is 197 bytes. Both decode to the same JSON;gzip expands a separate one-byte example. These are content-specific results, not universal compression percentages or a browser-support survey. [HTTP representation and negotiation semantics](https://www.rfc-editor.org/rfc/rfc9110.html), [Python gzip](https://docs.python.org/3/library/gzip.html), [Python Zstandard module](https://docs.python.org/3/library/compression.zstd.html).

The fixture intentionally accepts only one exact coding token. A production negotiator must interpret the full field, including quality values, exclusions, and acceptable fallback behavior. Cache keys, validators, ranges, and any intermediary transformations also need correct representation semantics. Read [Caching Strategies](../../architecture/caching-strategies.md) before putting personalized responses into a shared compression/cache path.

Prefer precompression where it fits immutable assets, and measure dynamic compression's CPU cost and effect on streaming delay. Brotli, gzip, and Zstandard are choices with implementation and client constraints, not a permanent rank order. Verify that a chosen web-server module exists in the actual build. Nginx's documented gzip module is a concrete reference; a copied Brotli directive does not prove that an optional module is installed. [Nginx gzip behavior](https://nginx.org/en/docs/http/ngx_http_gzip_module.html).

Retain TLS identity and authorization while changing performance settings. Nginx's OpenSSL configuration interface documents `ssl_conf_command Ciphersuites` for the relevant TLS 1.3 setting; the original `ssl_ciphersuites` recipe should not be copied as an Nginx directive. Cipher selection depends on the deployed TLS library, clients, hardware, and security policy. [Network Security Fundamentals](network-security-fundamentals.md) separately demonstrates current hybrid key agreement and RSA certificate authentication. [Nginx SSL configuration](https://nginx.org/en/docs/http/ngx_http_ssl_module.html).

TLS session resumption is not the same as always sending early data. TLS 1.3 early data has replay concerns, and an HTTP method label alone does not establish that repeating the whole operation is safe. A nominal GET can still consume a resource or trigger incidental effects; idempotence does not erase every confidentiality, authorization, or resource consequence. Use the protocol's replay and retry guidance together with application semantics. [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html), [HTTP early data](https://www.rfc-editor.org/rfc/rfc8470.html), [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md).

## 8. Reduce path/setup work with the correct protocol model

DNS caches, connection pools, proxies, and protocol discovery can change which setup steps occur. DNS is not necessarily a fresh authoritative lookup for every request, and many hostnames on a page do not imply that many sequential delays. TTL governs cache lifetimes under the DNS model; it is not a complete failover-time guarantee. Select TTLs with update propagation and operating needs rather than universal record-type constants or an unsupported claim that resolvers ignore all values below five minutes. [DNS resource-record TTL](https://www.rfc-editor.org/rfc/rfc1035.html), [Network Dns Tls](../02-protocols/network-dns-tls.md).

Browser `dns-prefetch` and `preconnect` are hints for likely future use. They can move work earlier, but unused connections cost resources and may reveal intended destinations. Preserve the correct origin and credentials mode, select genuinely likely destinations, and measure the resulting user path. Do not preconnect to every third party as a generic optimization. [HTML connection hints](https://html.spec.whatwg.org/multipage/links.html#link-type-preconnect).

HTTP/2 multiplexing, HTTP/3, and QUIC affect concurrency and setup mechanics, but they do not remove application dependencies. QUIC streams avoid TCP's cross-stream byte-delivery blocking, while still sharing congestion-related resources and potentially other protocol dependencies. Connection migration requires protocol and deployment support; a connection ID is not a guarantee that every device handoff succeeds. [Network Http Evolution](../02-protocols/network-http-evolution.md) gives bounded native protocol evidence and the distinctions among these versions. [QUIC transport](https://www.rfc-editor.org/rfc/rfc9000.html), [QUIC loss/congestion behavior](https://www.rfc-editor.org/rfc/rfc9002.html), [HTTP/3](https://www.rfc-editor.org/rfc/rfc9114.html).

A protocol comparison should retain client/server versions, CPU, path properties, object mix, discovery, resumption state, and competing traffic. A published result for one transfer does not support an unqualified “HTTP/3 is 33% faster” claim. The right outcome may differ for a short cold request, a resumed request, concurrent objects, and a large sustained transfer. Remove fixed rankings when the experiment and population are missing.

## 9. Design a comparison that can reveal overload

A closed-loop generator waits for a response before sending more work. When the service slows, that generator can reduce offered load automatically. An independently scheduled workload can continue presenting requests while a queue grows. Neither is universally wrong: they model different client behavior. Problems arise when success-latency distributions from one are presented as evidence about the other.

```python
service_s = 0.040
scheduled = [i * 0.010 for i in range(5)]
finish = 0.0
scheduled_latencies = []
for arrival in scheduled:
    finish = max(finish, arrival) + service_s
    scheduled_latencies.append(finish - arrival)
closed_loop_latencies = [service_s] * 5
assert round(sum(scheduled_latencies) / 5, 3) == 0.100
assert round(sum(closed_loop_latencies) / 5, 3) == 0.040
print([round(x, 3) for x in scheduled_latencies])  # [0.04, 0.07, 0.10, 0.13, 0.16]
```

This deterministic single-server model has no measured network. The scheduled arrivals demand work faster than the supplied service rate; the sequential client supplies new work only after completion. Measuring only the final service duration loses the earlier queue wait. An actual test should record scheduled/send/completion times as appropriate, generator lag, concurrency, and dropped or unsent scheduled work. Do not manufacture late requests silently and then describe them as the original schedule.

Warm-up and repetition need a reason. Connection setup, compilation, caches, autotuning, and background load can produce different phases. Keep cold and warm populations explicit, repeat enough to assess the uncertainty that matters, and retain runs that fail. A median of three values can describe those values; it does not automatically establish a stable tail or confidence interval. Quantiles require sufficient observations and a clearly defined estimator/population. [Network Observability](network-observability.md) shows why histogram buckets also limit what a quantile can reveal.

Preserve versions, configurations, direction, object mix, offered load, endpoint resources, and competing activity. Compare useful completions, failure types, latency distributions, and resource cost under equivalent conditions. If a change reduces bytes but saturates CPU, or increases throughput by taking an excessive share from neighbors, report that tradeoff. Roll back when the intended objective is not met rather than accumulating unrelated settings.

## 10. Run the exercise and build the next investigation

From this chapter's directory, select the absolute iperf3 executable explicitly:

```bash
: "${IPERF3_BIN:?Set the absolute iperf3 executable to use}"
python3 ../examples/network_performance_contract.py --iperf "$IPERF3_BIN"
```

The script requires Python 3.14's `compression.zstd` support and uses macOS's PID-scoped `lsof` for the recorded listener-ownership check. It creates only owned loopback endpoints and one-off child processes, consumes responses before reuse, and closes its resources. The [execution record](../../../900-system/_audits/network-performance-checks-2026-10-30.json) retains the actual build, arguments, observations, and **32 named checks**: 19 transport-tool outcomes and 13 HTTP representation/connection outcomes. Optional production snippets are replaced with documented mechanisms; no system-wide sysctl profile is installed.

For foundational reading, Van Jacobson's 1988 *Congestion Avoidance and Control* provides an important historical entry point; the [publication record](https://api.crossref.org/works/10.1145/52324.52356) verifies its attribution. Kevin R. Fall and W. Richard Stevens's [*TCP/IP Illustrated, Volume 1*, second edition](https://www.informit.com/store/tcp-ip-illustrated-volume-1-the-protocols-9780321336316) develops packet-level protocol reasoning. Read it alongside current RFCs rather than treating a 2011 implementation snapshot as current kernel policy.

Ilya Grigorik's [*High Performance Browser Networking*](https://hpbn.co/) connects browser operations to the network path, with historical protocol/version context. Brendan Gregg's [*Systems Performance*, second edition](https://www.brendangregg.com/systems-performance-2nd-edition-book.html) develops resource-oriented investigation. [ESnet's Linux guidance](https://fasterdata.es.net/host-tuning/linux/) supplies a high-throughput research-network perspective; its environment is a reason to understand the settings, not to apply them universally.

Explain why a larger socket limit cannot fix an application-limited sender, why two parallel streams are not a single-stream improvement, and why one client object may still open several connections over time. Then design a comparison that includes queue waiting, failures, and competing traffic. Continue through [Network Latency Optimization](network-latency-optimization.md), using the same operation and measurement boundaries to decide which delays can actually be removed.
