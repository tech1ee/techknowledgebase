---
title: "Network Tools Reference: Questions, Commands, and Interpretation"
created: 2025-12-26
modified: 2026-10-30
technical_review: 2026-10-30
type: reference
status: published
lang: en
tags:
  - topic/networking
  - tools
  - cli
  - debugging
  - reference
  - type/reference
  - level/intermediate
related:
  - "network-debugging-basics.md"
  - "network-troubleshooting-advanced.md"
  - "network-tcpdump-wireshark.md"
  - "../../devops/devops-incident-management.md"
prerequisites:
  - "network-debugging-basics.md"
  - "../01-fundamentals/network-fundamentals-for-developers.md"
difficulty: 4
---

# Network Tools Reference: Questions, Commands, and Interpretation

Choose a tool by the uncertainty it can reduce. A socket listing answers where a process listens; a DNS query asks a specified resolver a specified question; a TLS probe can test trust and identity; an HTTP exchange includes application framing and status. None replaces the others, and none becomes a complete service-health test by appearing in a familiar checklist.

[Network Debugging Basics](network-debugging-basics.md) develops the investigation method. This reference supplies compact patterns and their interpretation boundaries. The command variables below stand for known, permitted targets and owned output paths; the [complete local runner](../examples/diagnostic_cli_contract.py) creates its own disposable endpoints and executes the recorded variants automatically. Pattern syntax is checked, while captures, scans and benchmarks are source-reviewed rather than claimed as native experiments here.

## Preserve the command's evidence and environment

Record the actual executable/version, options, target, execution context, stdout, stderr, exit code and relevant response metadata. Information on stderr is not automatically failure: the installed dig writes its version there, and s_client emits useful verification information there. Conversely, empty stderr does not make an HTTP error response or missing DNS record successful application work. Keep the separate fields rather than flattening everything into a green terminal message.

Check capabilities from the executable actually used. The native fixture runs curl **8.7.1** with its reported macOS TLS backend, OpenSSL CLI/library **4.0.3**, and dig **9.10.6**. An OpenSSL upgrade does not establish that curl now uses that library. The tested curl advertises HTTP/2, not HTTP/3. A browser, another curl installation or a container client can have different features and trust roots even on the same machine.

Default configuration also changes observations. curl can read a configuration file and proxy environment; tools can invoke name resolution simply to prettify output. For controlled comparisons, explicitly select the relevant target/proxy/trust behavior. The fixture disables curl's default configuration, strips inherited proxy/CA variables only in child processes, and supplies its private test CA explicitly. It does not change the user's global configuration to make a test pass.

| Question | Useful tool family | What to retain |
|---|---|---|
| Which interface/address/route is selected here? | iproute2, platform network inspection | Namespace, family, source, destination and route policy |
| Is this process listening at this endpoint? | ss, lsof, platform socket tools | Bind address, port, state, PID/resource lifetime |
| Can this probe connect? | netcat, explicit transport client | Protocol, target, timeout and exact outcome |
| What did this DNS server return? | dig, resolver-specific tools | Server, question, response code, sections and transport |
| Did TLS verify the intended service? | curl, strict s_client | Trust source, SNI, verification name, failure policy |
| What did this HTTP operation do? | curl, browser Network panel | Request identity, status, headers, body completeness and producer |
| Where were packets visible? | tcpdump, Wireshark/TShark | Capture point, filter, drops, timestamps and offload context |
| What capacity did a controlled workload achieve? | iperf3 and workload-specific tools | Offered load, direction, duration, CPU and sender/receiver population |

## Interface, route and socket inspection

On Linux, [ip link](https://man7.org/linux/man-pages/man8/ip-link.8.html) and [ip route](https://man7.org/linux/man-pages/man8/ip-route.8.html) inspect different responsibilities. Administrative UP state does not by itself prove physical carrier, useful radio connectivity, correct address configuration or a working remote application. A route lookup can show a selected source and next step without sending the application request. Policy routing and multiple tables can make a single default-route line an incomplete explanation.

```bash
# Linux read-only patterns in the caller's intended network namespace.
ip -br link
ip -br address
ip route get "$LESSON_DEST_IP"
ss -lntp
```

[ss](https://man7.org/linux/man-pages/man8/ss.8.html) distinguishes listening and connected sockets and can expose protocol information. Permissions affect process association; namespaces affect which sockets are visible. `0.0.0.0`, a specific interface address, `127.0.0.1` and an IPv6 binding have different scopes. A listening socket is not a count of completed requests. Send/receive queue values also depend on socket type/state and are not interchangeable with application work queues.

[lsof](https://lsof.readthedocs.io/en/stable/manpage/) can relate descriptors to processes across several resource types. Use explicit filters and conjunction when asking about one owned endpoint. The following form is exercised by the fixture with its own PID and port; it does not inspect an unrelated machine's full connection inventory.

```bash
lsof -nP -a -p "$LESSON_PID" -iTCP:"$LESSON_PORT" -sTCP:LISTEN
```

`-nP` avoids name/service conversion, which can remove incidental resolver work and keep numeric endpoints clear. `-a` combines selection predicates instead of broadening them unintentionally. macOS and Linux have different preferred network tools and output; a Linux `ss` example should not be presented as a command installed on every desktop. `netstat` remains useful on platforms where its supported fields answer the question, but its flags and implementation need platform-specific reading.

## Connectivity probes and path observations

[netcat](https://man.freebsd.org/cgi/man.cgi?query=nc&sektion=1&format=html) has several implementations. The tested BSD-style `-z`/`-w` TCP pattern attempts a connection without an application exchange. It succeeds against the fixture while the HTTP request counter remains unchanged.

```bash
nc -z -w 1 127.0.0.1 "$LESSON_PORT"
```

That result does not verify TLS, HTTP routing, credentials or an application dependency. UDP has no TCP-like connection handshake; a successful send or no error from one invocation does not prove a listening service replied. If the question concerns a UDP application, send an appropriate bounded request and validate its response under the intended protocol. Read the installed netcat's help/manpage before treating timeout or UDP flags as portable.

[ping](https://man7.org/linux/man-pages/man8/ping.8.html) observes ICMP echo behavior. [traceroute](https://man7.org/linux/man-pages/man8/traceroute.8.html) and [MTR](https://github.com/traviscross/mtr/blob/master/man/mtr.8.in) use repeated path probes under selected protocols and budgets. These Linux-style patterns are examples for a controlled path; they were not executed against public targets in this continuation.

```bash
ping -c 3 "$LESSON_DEST_IP"
traceroute -n -m 5 -w 1 "$LESSON_DEST_IP"
mtr --report --report-cycles 5 --no-dns "$LESSON_DEST_IP"
```

Asterisks or intermediate loss percentages do not locate the death of every application packet. Routers can forward transit packets while limiting responses to probes, and return paths can differ. Loss continuing to the destination under a representative probe deserves investigation, but the protocol, sample size, path and timing still matter. ECMP can select different paths for probes with different flow identifiers. Treat the display as observations, not an authoritative application route diagram.

Do not make ping a universal prerequisite for testing HTTP. A valid application response is more specific evidence for that exchange, while ICMP policy can differ. Likewise, a successful local echo says little about a remote service path. Link [Network Ip Routing](../01-fundamentals/network-ip-routing.md) and [Network Troubleshooting Advanced](network-troubleshooting-advanced.md) when you need the deeper route, ICMP and multipath model.

## DNS: retain the question and response code

The [BIND tool manual](https://bind9.readthedocs.io/en/latest/manpages.html) documents dig's query/display controls. Specify resolver, name, type and budget when they are part of the hypothesis. These patterns target only the synthetic owned fixture; its listener port exists during the full runner's execution.

```bash
dig @127.0.0.1 -p "$LESSON_DNS_PORT" good.lesson.test A \
  +norecurse +time=1 +tries=1
dig @127.0.0.1 -p "$LESSON_DNS_PORT" missing.lesson.test A \
  +norecurse +time=1 +tries=1
dig @127.0.0.1 -p "$LESSON_DNS_PORT" good.lesson.test A \
  +tcp +norecurse +time=1 +tries=1
```

The runner observes a positive A response, NXDOMAIN, NOERROR with no requested answer, SERVFAIL, TCP DNS and a deliberately missing reply. Parsed negative replies return command exit zero on the tested tool; no reply returns exit 9. Do not replace response interpretation with the process exit or `+short` output. NXDOMAIN and NODATA both become empty short text in the controlled comparison.

The answer section, authority information, flags, TTLs and query transport can distinguish hypotheses. An AD flag is not independent cryptographic proof, and a direct authoritative query is not the same as the application's recursive resolution path. The fixture does not implement a complete authoritative zone, recursive resolver or negative-cache semantics; [Network Dns Tls](../02-protocols/network-dns-tls.md) contains the deeper verified protocol/library exercise.

An explicit `@resolver` query need not use the same configuration as the OS/browser/application. Hosts files, split views, secure DNS, caches and container namespaces can change behavior. `+trace` is an iterative query procedure with its own reachability requirements. Resolver-specific inspection can be more discriminating than flushing every cache or disabling secure DNS. The [BIND operational guide](https://bind9.readthedocs.io/en/latest/chapter3.html) and the actual client configuration should guide the next test.

## curl: distinguish exit policy, HTTP and body completion

The [curl manual](https://curl.se/docs/manpage.html) is the reference for the installed-version feature set; [documented exit codes](https://everything.curl.dev/cmdline/exitcode.html) describe categories rather than one-to-one root causes. Ordinary curl considers many HTTP error responses completed transfers. `--fail-with-body` changes the exit policy while preserving a body useful for diagnosis.

```bash
# Controlled HTTP(S) pattern. URL and outputs belong to the intended test.
curl --disable --noproxy '*' --connect-timeout 1 --max-time 3 \
  --silent --show-error --fail-with-body \
  --dump-header "$LESSON_HEADERS" --output "$LESSON_BODY" \
  --write-out '%{json}' "$LESSON_URL"
```

`--disable` must be placed where curl recognizes it as disabling its default config file; the fixture puts it first. `--connect-timeout` limits the connection phase under curl's documented semantics; `--max-time` supplies a wider operation budget. A transfer can receive HTTP 200 and still fail because the declared body is incomplete or the remaining budget expires. The fixture observes exit 18 with a truncated body and exit 28 with a partial delayed body, both alongside 200.

| Fixture observation | Correct narrow interpretation |
|---|---|
| HTTP403, exit0 | Transfer completed under ordinary curl failure policy |
| HTTP403, exit22 with fail-with-body | Selected HTTP failure policy triggered; body retained |
| HTTP200, exit18 | Declared response body was incomplete |
| HTTP200, exit28 | Budget expired after status/body prefix arrived |
| No HTTP status, exit28 on this macOS reserved endpoint | Attempt failed before receiving an HTTP response |
| curl60 from private trust or name mismatch | Certificate-class verification failed; inspect the specific reason |

Redirects need explicit handling too. Without `--location`, the fixture reports the original302. With it, curl follows the owned relative redirect, returns200 and records one redirect. That success is an operation with multiple exchanges, so aggregate timings and the final endpoint should not be mistaken for a single direct request. A HEAD request through `-I` is a different HTTP method from a GET whose body is saved elsewhere.

`-v` and trace output expose client/protocol details and can include credentials, cookies and private response data. Collect the relevant scope and sanitize material before sharing it. A command copied from browser DevTools can faithfully capture some request inputs while still omitting browser cache, service-worker, connection and response-access behavior. [Chrome's Network reference](https://developer.chrome.com/docs/devtools/network/reference/) helps inspect those differences at their source.

### Preserve hostname identity while controlling address selection

[curl's name-override guide](https://everything.curl.dev/usingcurl/connections/name.html) distinguishes address selection from URL identity. This pattern preserves `lesson.test` for the URL while directing the owned connection to loopback and trusting only the fixture CA.

```bash
curl --disable --noproxy '*' --silent --show-error --max-time 3 \
  --resolve "lesson.test:$LESSON_TLS_PORT:127.0.0.1" \
  --cacert "$LESSON_CA_FILE" \
  "https://lesson.test:$LESSON_TLS_PORT/ok"
```

The native origin observes the expected Host and SNI. Using an IP URL with only a custom Host header fails identity verification against that DNS-only certificate. `--connect-to` has its own connection-target semantics; it should not be confused with changing application authority or authentication. [Certificate verification](https://curl.se/docs/sslcerts.html) remains part of the intended service test, not an obstacle to remove silently.

Proxy behavior is another controlled dimension. [curl's proxy environment rules](https://everything.curl.dev/usingcurl/proxies/env.html) distinguish supported variables, including the special treatment of HTTP proxy configuration. The fixture uses a child-only `http_proxy` pointing to its own502-producing listener, then compares explicit no-proxy behavior for the same origin URL. Direct 200 and proxied 502 do not prove that the origin became intermittently unhealthy.

### Interpret write-out timings as cumulative observations

[Write-out timing fields](https://everything.curl.dev/usingcurl/verbose/writeout.html) usually describe elapsed milestones. For a fresh direct TLS request, the following conceptual sequence helps; it is not a universal diagram for reused, redirected, proxied or multiplexed operations.

```mermaid
flowchart LR
    S[Operation start] --> D[time_namelookup milestone]
    D --> C[time_connect milestone]
    C --> T[time_appconnect milestone]
    T --> F[time_starttransfer milestone]
    F --> E[time_total milestone]
```

Subtracting suitable timestamps can estimate an interval when the assumptions hold. `time_appconnect` alone is not isolated TLS CPU time, and `time_starttransfer` alone is not backend execution time. Connection reuse can remove setup work, redirects can aggregate exchanges, and server/proxy queueing and network round trips affect the first response. The native fixture records its cumulative fields without presenting the measured loopback numbers as a performance baseline. Its address override also means the name-lookup milestone is not a measurement of an external DNS resolver.

## TLS inspection with explicit verification behavior

The [OpenSSL4 s_client manual](https://docs.openssl.org/4.0/man1/openssl-s_client/) and [verification options](https://docs.openssl.org/4.0/man1/openssl-verification-options/) distinguish connecting, SNI, trust, service-name checking and error policy. The strict variant below corresponds to the fixture's actual checks.

```bash
openssl s_client -connect "127.0.0.1:$LESSON_TLS_PORT" \
  -servername lesson.test -verify_hostname lesson.test \
  -CAfile "$LESSON_CA_FILE" -verify_return_error -brief </dev/null
```

`-servername` selects the TLS server name indication; it is not by itself the same as verifying a certificate against that name. `-verify_hostname` supplies the expected identity, and `-verify_return_error` makes verification failures terminate the diagnostic attempt appropriately. In the fixture, changing the expected name causes a nonzero strict outcome; omitting strict return behavior can leave exit zero while the mismatch is printed. Read the selected policy and output together.

`-showcerts` shows certificates provided by the server, not a guarantee that a complete trusted validation path was constructed. Roots can come from the client trust configuration rather than the wire. A successful TLS-only command also does not send an HTTP request; the fixture verifies the application's request count remains unchanged. Add an actual protocol request when the question concerns application routing or authorization.

## Packet capture and display answer different questions

[tcpdump](https://www.tcpdump.org/manpages/tcpdump.1.html) captures and decodes at a chosen interface with a [capture filter](https://www.tcpdump.org/manpages/pcap-filter.7.html). This pattern bounds packet count and focuses on an owned endpoint. The actual interface name is platform/context-specific; loopback is commonly `lo` on Linux and `lo0` on macOS.

```bash
tcpdump -i "$LESSON_INTERFACE" -nn -c 20 -w "$LESSON_CAPTURE" \
  "host $LESSON_DEST_IP and tcp port $LESSON_PORT"
```

Capture access requires suitable permissions/capabilities and observes a particular point, not every path. Interface counters, capture drop counters, snap length, offload and tunnels affect interpretation. A host-side large apparent packet can represent offload/aggregation rather than a giant frame on the physical medium. Encryption can hide application contents even when addresses, timing and some handshake metadata remain visible.

[Wireshark](https://www.wireshark.org/docs/wsug_html_chunked/) and TShark provide dissectors and display filters over captured records. A display expression such as `tcp.port == 8443` is not the same language as the capture filter `tcp port 8443`. Stream reconstruction and expert warnings depend on what was captured; a missing handshake or truncated segment can limit interpretation. A dissector's protocol label is not proof of successful application authorization or business completion.

Use the target namespace/interface, a discriminating filter and a controlled operation before escalating to a broad capture. [Network Tcpdump Wireshark](network-tcpdump-wireshark.md) covers deeper analysis and [Network Observability](network-observability.md) connects packet evidence to logs/metrics/traces. Their independent review status is recorded in the networking map; no new packet-capture claims are inferred from the CLI fixture.

## Benchmarks and scans are active workloads

[iperf3](https://software.es.net/iperf/invoking.html) measures a configured traffic workload between cooperating endpoints. A TCP stream result does not include DNS, TLS, HTTP processing, application authorization or user rendering. UDP has an offered-rate choice and loss/jitter observations under that load, not a universal “UDP speed” result. Parallel streams, direction, duration, CPU and receiver behavior change the measurement population.

```bash
# Example for an explicitly owned cooperating benchmark server.
iperf3 -c "$LESSON_BENCH_HOST" -t 5 --json
iperf3 -c "$LESSON_BENCH_HOST" -u -b 10M -t 5 --json
```

Report offered versus achieved rate and sender/receiver units, warm/cold state and competing work. A short loopback result does not establish WAN capacity; a high bulk throughput number does not establish tail latency under application load. [Network Performance Optimization](network-performance-optimization.md) and [Performance Optimization](../../architecture/performance-optimization.md) develop those workload and inference boundaries. These benchmark commands were not run as part of the 27 diagnostic checks.

[Nmap's port states](https://nmap.org/book/man-port-scanning-basics.html) are interpretations under a scan method, response and vantage point. `open`, `closed`, `filtered` and combinations are not permanent intrinsic labels independent of policy or source. The [UDP scan guide](https://nmap.org/book/scan-methods-udp-scan.html) explains why no response can mean open-or-filtered rather than verified service availability. A narrow TCP connect scan on an owned target answers a different question from a TLS/application client.

```bash
nmap -sT -Pn -p "$LESSON_PORT" "$LESSON_HOST"
```

`-Pn` skips the selected host-discovery step; it does not force a port open or certify the host's health. A scan can consume resources and trigger policy, so define target ownership and the specific question before running it. The native fixture uses only its own netcat connection probe; no Nmap/public scan is part of its evidence.

## Reproduce the checked contrasts

```bash
python3 300-systems/networking/examples/diagnostic_cli_contract.py
```

The runner executes 27 checks against owned HTTP/TLS/proxy and synthetic UDP/TCP DNS endpoints, with no public recursion, target scan, packet capture or firewall mutation. It verifies curl exit/status/body distinctions, hostname/trust behavior, a proxy/direct contrast, TCP-versus-HTTP progress, a filtered own-process listener lookup, strict versus diagnostic s_client, and parsed DNS replies versus missing replies. Temporary keys, bodies, listeners and threads are cleaned up.

The [execution record](../../../900-system/_audits/network-diagnostic-checks-2026-10-30.json) distinguishes those actual CLI observations from source-reviewed reference patterns and previously recorded protocol exercises. Source dates and tool versions are separate: a current manual can describe a newer feature than an installed command. No command reference should silently certify every flag on every OS, a production resolver, an Internet path or application correctness.

For examples of HTTP requests, authentication and conditional updates, continue to [Api Design](../../architecture/api-design.md) and [Api Rest Deep Dive](../../architecture/api-rest-deep-dive.md). A diagnostic request must preserve those application contracts.

Use [Network Debugging Basics](network-debugging-basics.md) when choosing the next contrast, [Network Troubleshooting Advanced](network-troubleshooting-advanced.md) for complex paths, and [Devops Incident Management](../../devops/devops-incident-management.md) when diagnosis must coordinate mitigation and evidence under an incident. Keep a brief record of the question, observation, interpretation and next uncertainty so another engineer can continue without reconstructing terminal history.
