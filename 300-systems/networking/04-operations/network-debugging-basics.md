---
title: "Network Debugging: From a Failed Operation to Discriminating Evidence"
created: 2025-12-26
modified: 2026-10-30
technical_review: 2026-10-30
type: tutorial
status: published
lang: en
tags:
  - topic/networking
  - debugging
  - troubleshooting
  - devtools
  - cli
  - type/tutorial
  - level/beginner
related:
  - "network-tools-reference.md"
  - "network-tcpdump-wireshark.md"
  - "network-troubleshooting-advanced.md"
  - "../../../200-platforms/ios/09-system/ios-debugging.md"
prerequisites:
  - "../01-fundamentals/network-fundamentals-for-developers.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../02-protocols/network-dns-tls.md"
difficulty: 3
---

# Network Debugging: From a Failed Operation to Discriminating Evidence

A developer says “the API is down.” The browser shows a timeout, a terminal command returns 200, and the server owner reports healthy Pods. All three observations can be true: they may involve different proxies, addresses, credentials, request bodies, cached responses or connection lifetimes. Diagnosis starts by making the failed operation specific, then choosing an observation that distinguishes competing explanations.

This tutorial uses controlled examples to build that habit. You do not need to memorize every socket state or begin every incident with a packet capture. You do need to know what a result establishes, which component produced it, and what remains uncertain. [Network Tools Reference](network-tools-reference.md) provides command patterns; [Network Transport Layer](../01-fundamentals/network-transport-layer.md) and [Network Dns Tls](../02-protocols/network-dns-tls.md) explain the mechanisms behind them.

## Describe the operation before changing the system

Record the caller and execution context: browser, host process, container, Pod, VM or mobile device; relevant network namespace; intended URL and protocol; and the deadline. Identify whether the failure is resolution, connection, TLS verification, HTTP response, body completion or application outcome. Include the time and a request/operation identifier when one exists. A concise observation such as “this Pod's HTTPS GET received 403 from the gateway” is more useful than “networking is broken.”

The destination needs equal precision. A hostname can return several addresses and vary by resolver, region, account or time. A proxy can resolve it somewhere else. A URL's port and protocol matter, and `localhost` refers to the caller's own stack. [Os Networking](../03-infrastructure/os-networking.md), [Network Docker Deep Dive](../03-infrastructure/network-docker-deep-dive.md) and [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md) explain why a listener in one namespace is not automatically reachable through another namespace's loopback.

Keep the request comparable. A browser may send cookies, use a service worker, reuse an HTTP/2 connection, follow redirects and apply browser response-access policy. A fresh curl process may do none of those. Different results are a clue about context, not proof that the browser is a bad diagnostic tool or that the network is inconsistent. Begin with the failing client's actual request and then make deliberate, documented comparisons.

## Choose the most discriminating next observation

Layer models help organize responsibilities, but they do not mandate a ritual of ping, traceroute, port scan and finally HTTP for every incident. A trustworthy HTTP error response already tells you more about that exchange than a separate ping to a possibly different address. An interface that is administratively down calls for a different starting point. Use the most specific evidence available, then move toward the boundary still in doubt.

```mermaid
flowchart LR
    O[Specific failed operation] --> C[Caller destination protocol and deadline]
    C --> H[Competing explanations]
    H --> T[Controlled observation or comparison]
    T --> E[What this result establishes]
    E --> N[Next uncertain boundary]
    N --> H
```

Suppose a request received 502. The next question can be whether that response came from an explicit proxy, a CDN, a load balancer or the application itself. Checking a controlled direct path while preserving the intended hostname can distinguish them. It does not require temporarily opening every firewall rule. The [owned CLI fixture](../examples/diagnostic_cli_contract.py) demonstrates this exact contrast: its configured proxy returns 502 while a direct request to the same origin URL returns 200.

Change one relevant variable at a time. Comparing a different hostname, IP family, path, credential and protocol simultaneously makes a successful result hard to interpret. “IP works, name fails” is especially incomplete when changing the URL to an IP also changes TLS identity, SNI and HTTP authority. A useful experiment states both what it changes and what it preserves.

## Separate command completion from a usable response

A command's exit code, HTTP status, response body and application result are separate evidence. With ordinary [curl](https://curl.se/docs/manpage.html), HTTP 403 can still produce exit code zero: the transfer completed under curl's chosen failure policy. `--fail-with-body` makes the fixture's 403 return exit 22 while retaining its diagnostic body. Neither result says which human is at fault or whether an authenticated operation should have succeeded.

A 2xx response is also narrower than successful application work. A body may be incomplete, a JSON document may violate the expected schema, or a response may describe an application-level rejection. The native fixture sends HTTP 200 with an incomplete declared body and observes curl exit 18. Another response sends 200 plus a short prefix, then exceeds the total budget; curl returns 28. The header arrived, but the transfer did not complete.

```mermaid
flowchart LR
    H[HTTP status received] --> B{Body completed under budget?}
    B -->|no| F[Record status plus transfer failure]
    B -->|yes| P[Parse expected representation]
    P --> V[Validate authorized application outcome]
    V --> R[Useful success or explicit application failure]
```

[HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110.html) define status families and specific codes, not personal blame. A 401, 403 or 404 can come from a gateway, authorization layer or origin with different policies. A 5xx identifies a server-side failure condition in that response's semantics, yet a malformed integration, upstream dependency or proxy may be involved. Preserve response headers/body and identify the producer before assigning ownership of the fix.

Browser APIs have their own completion contracts. For example, [fetch](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch) does not generally reject its promise just because the response status is an HTTP error; inspect the response status/`ok` and consume the expected body appropriately. CORS can refuse response access after a request had an effect. The earlier [Network Fundamentals For Developers](../01-fundamentals/network-fundamentals-for-developers.md) exercise already demonstrates that boundary; those checks are not counted again here.

## Interpret refusal, timeout and unreachable reports carefully

A TCP refusal usually indicates an active rejection of the attempted connection, often a closed listener or a rejecting intermediary. It does not prove the application process is absent, because the chosen address/port/family, namespace, policy and endpoint may be wrong. The Linux [connect documentation](https://man7.org/linux/man-pages/man2/connect.2.html) describes errors in their operating-system context. Client libraries can expose or map them differently.

A timeout says that an operation's observation budget expired. It does not identify one universal drop location. Resolution, proxy connection, TCP/TLS progress, server response, body transfer or application handling can each consume time. Even the same curl exit 28 can occur before any HTTP response or after receiving status 200. Look at the recorded stage and destination rather than translating “timeout” into “firewall DROP.”

The fixture retains a locally bound but non-listening TCP endpoint to avoid probing an unrelated process's port. On the tested macOS environment, the attempt expires with curl 28 and no HTTP status; it is not assumed to behave like the earlier Linux refusal fixture. Platform observations belong to their recorded environment. A failed connection and an incomplete response can share a CLI category while establishing different progress.

Reports such as no route to host or network unreachable also need the actual syscall, endpoint and OS context. Local route selection, neighbor resolution, policy rejection and received ICMP errors can lead to related symptoms. A route-table entry is evidence about a selected path, not proof that the destination accepted a request. Preserve the exact error and inspect the relevant route/interface/namespace before editing anything.

## Resolve a name through the path the client uses

A successful [dig](https://bind9.readthedocs.io/en/latest/manpages.html) command can report NXDOMAIN, NODATA or SERVFAIL. In the fixture, all three parsed responses return command exit zero while meaning different things. A query whose reply never arrives returns a nonzero command result. The DNS response code and answer/authority sections carry information that the process exit alone cannot supply.

The controlled DNS fixture also shows why `+short` is a display choice rather than a diagnostic verdict. The NXDOMAIN and empty NOERROR results both become empty short output, hiding their distinction. Retain the complete header and relevant sections until you understand the result. A CNAME is a relationship to follow, not simply another spelling of an already validated address.

Ask which resolver and mechanism were tested. An explicit query to one DNS server need not match a browser's secure DNS, an OS resolver service, hosts-file entry, container resolver, split DNS or application cache. `dig +trace` follows an iterative resolution path and is not a simulation of every client's recursive/cache/private-resolution behavior. It can fail in an environment where the intended resolver works, or answer a different question from the application's path.

Different resolvers returning different addresses do not automatically mean a broken “48-hour propagation” process. TTL, negative caching, split views, geo/distribution policy, address-family behavior and recent changes all matter. SERVFAIL has several possible causes, including upstream or validation problems; NXDOMAIN describes the queried name in that response context. [Network Dns Tls](../02-protocols/network-dns-tls.md) develops those distinctions and contains the already verified DNSSEC/DoT exercise.

A DNS answer alone does not prove routing, listener availability or authenticated service identity. Conversely, pinging an address from the answer tests a separate ICMP exchange. It does not repair or isolate every DNS/HTTP issue, particularly when the application uses another family, proxy or destination. Keep the intended hostname and address selection visible throughout the comparison.

## Preserve service identity when testing TLS and HTTP routing

For HTTPS, the URL hostname normally participates in certificate verification and SNI; HTTP authority/Host supplies application routing information. Manually changing one header does not necessarily change the other mechanisms. The fixture connects to an owned loopback address using curl `--resolve` while retaining `https://lesson.test:<port>`. It verifies the private CA, and the origin observes the expected Host and SNI.

Changing that URL to `https://127.0.0.1:<port>` and only adding a Host header fails certificate identity verification because the fixture certificate names `lesson.test`, not the IP. Omitting the private CA also fails. Both are curl certificate-class failures, but they have different causes. [curl's name-override guide](https://everything.curl.dev/usingcurl/connections/name.html) and [certificate documentation](https://curl.se/docs/sslcerts.html) explain how to make a controlled address comparison without disabling the intended identity check.

[openssl s_client](https://docs.openssl.org/4.0/man1/openssl-s_client/) is a diagnostic TLS client, not an unconditional certificate-validation verdict. SNI selection through `-servername`, explicit identity checking through `-verify_hostname`, trusted roots through `-CAfile`, and failure behavior through `-verify_return_error` serve different purposes. In the native test, a hostname mismatch is printed while the diagnostic command exits zero unless strict return behavior is selected. A verified TLS-only exchange still executes no HTTP request.

Use the trust material intended for the test and preserve the failure category. Removing verification may help a separate experiment identify how far another path progresses, but it cannot establish authenticated service access. This tutorial's fixture does not disable TLS verification or alter the host trust store. It creates a private temporary CA and uses it only for owned endpoints.

## A listening port is not an application health result

The fixture uses [netcat](https://man.freebsd.org/cgi/man.cgi?query=nc&sektion=1&format=html) for one owned TCP connection test. It succeeds without incrementing the origin's HTTP request count. The connection handshake progressed, but no method, path, token or application body was checked. A TLS listener can similarly accept TCP before any TLS verification or useful protocol exchange.

A listening-socket inspection helps from another direction. [ss](https://man7.org/linux/man-pages/man8/ss.8.html) and [lsof](https://lsof.readthedocs.io/en/stable/manpage/) can show bindings and associated processes where permissions allow. The native lsof query filters to this fixture's PID, port and LISTEN state. A local socket inventory still needs the right namespace and address family; a wildcard bind and a loopback bind expose different paths. A process listening does not prove a remote client's policy and route allow access.

Cloud security groups, host firewall, container publication, Kubernetes Service/EndpointSlice state, NetworkPolicy and application authorization are different owners. Read the relevant state and counters before changing policy. [Os Networking](../03-infrastructure/os-networking.md), [Network Docker Deep Dive](../03-infrastructure/network-docker-deep-dive.md), [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md) and [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md) contain current examples of those boundaries. Temporarily opening a broad port or flushing rules changes the system and may hide the original cause while disrupting another owner.

## Ping, traceroute and captures answer narrower questions

A [ping](https://man7.org/linux/man-pages/man8/ping.8.html) reply reports an ICMP echo exchange under the probe's parameters. It is not an HTTP, TLS or database transaction. Lack of a reply can reflect policy or rate limiting while another protocol works. The destination and address family also need to match the question; one successful IPv4 echo does not certify the client's preferred IPv6 path.

[Traceroute](https://man7.org/linux/man-pages/man8/traceroute.8.html) and [MTR](https://github.com/traviscross/mtr/blob/master/man/mtr.8.in) infer observations from probes and responses, not a guaranteed GPS track of one application request. ECMP, changing paths, asymmetric routing, probe protocol and ICMP response policy affect the display. A nonresponding intermediate hop followed by successful later hops is not proof that the intermediate device dropped all forwarded application packets. An asterisk means the probe received no expected response within its conditions.

A packet capture can narrow the boundary further, but only at its capture point, filter and timestamp. Missing packets can be outside that point, excluded by the filter or lost in capture. Offload, encapsulation and encryption change what the capture represents. [Network Tcpdump Wireshark](network-tcpdump-wireshark.md) develops this route; the tool syntax and interpretation are summarized in [Network Tools Reference](network-tools-reference.md). No public traceroute, broad scan or packet capture was run to produce this chapter's native checks.

## Read timing as timestamps with context

curl [write-out fields](https://everything.curl.dev/usingcurl/verbose/writeout.html) such as `time_namelookup`, `time_connect`, `time_appconnect`, `time_starttransfer` and `time_total` are largely elapsed timestamps from the operation's start, not independently measured phase durations. In the fixture's fresh direct TLS connection, they increase in the expected order. Calling `time_appconnect` alone “TLS duration” would include earlier work.

Differences between timestamps can estimate intervals only under suitable assumptions. Connection reuse, proxies, redirects, parallel address attempts, multiplexing and protocol-specific work change interpretation. Time to first byte includes transport and upstream/server behavior; a large value does not uniquely diagnose backend CPU. Total time after a fast header can be dominated by body delivery or a slow consumer. The fixture's HTTP-200/body-timeout contrast makes this visible without claiming a production benchmark.

[Browser DevTools](https://developer.chrome.com/docs/devtools/network/reference/) supplies another useful context: initiators, redirects, cache/service-worker participation, remote endpoint, protocol and request timing. Waterfall colors and parallel bars are not universal proof of one protocol or bottleneck. Inspect the actual protocol and timing fields, and compare like requests. A HEAD request made by `curl -I` is not a GET with its body hidden; a server may implement it differently.

## Practice the investigation as a controlled contrast

For “curl works, browser fails,” first compare URL, method, authority, body, credentials, proxy/resolver path, cache/service worker and response-access policy. A copy-as-curl export is a useful starting representation, not a reproduction of every browser behavior. Preserve the part relevant to the hypothesis and avoid transferring real tokens or private response data into unrelated logs or reports.

For “the Service name resolves but requests fail,” compare direct address, Service address and DNS path from the actual client context. Check selected endpoints and readiness before assuming resolution is at fault. For “only some requests are slow,” preserve request identity and timing distributions, then compare destination/worker/connection reuse and dependency waits. One fast probe does not refute an intermittent failure outside its sample.

Once a cause has discriminating evidence, make the owned or reviewed change and rerun the original failed operation alongside a useful control. Record which variable changed, why that explains the observation, and what the successful retest still does not cover. A broad workaround that changes several layers may restore service without establishing the cause; preserve that distinction for follow-up.

The [complete local exercise](../examples/diagnostic_cli_contract.py) runs 27 installed-CLI checks against owned HTTP, TLS, proxy and synthetic DNS endpoints. It creates and removes its temporary CA/key/body files, closes its listeners and request/server threads, and changes proxy/config/trust variables only in child processes. It queries no public DNS server, scans no public target and changes no host firewall, route or resolver.

```bash
python3 300-systems/networking/examples/diagnostic_cli_contract.py
```

The [execution record](../../../900-system/_audits/network-diagnostic-checks-2026-10-30.json) preserves exact tool versions, exit/status observations and cleanup. Existing transport, browser CORS and DNSSEC exercises remain referenced with their independent evidence. Local CLI outcomes do not certify a different curl TLS backend, Linux error mapping, production resolver, cloud path or application's authorization.

<details>
<summary>curl exits zero and prints HTTP 403. Which observation is wrong?</summary>

Neither. Under ordinary curl policy the transfer can complete while the HTTP response reports refusal. Inspect exit policy, response producer, representation and intended application outcome separately.

</details>

<details>
<summary>The response starts with HTTP 200, then the client times out. Is the request successful?</summary>

The status was received, but body transfer or application completion remains unestablished. The fixture demonstrates curl 28 with HTTP 200 and a partial body. Preserve all of that evidence.

</details>

<details>
<summary>dig +short prints nothing. Does that prove DNS is unreachable?</summary>

No. NXDOMAIN and an empty NOERROR answer can both be hidden by short display. Retain the full response/status and distinguish it from no reply.

</details>

<details>
<summary>Why can an IP URL plus a Host header fail when a hostname URL with an address override succeeds?</summary>

Host alone does not change the URL's TLS identity verification and SNI behavior. Preserve the intended hostname and explicitly control only address selection when that is the hypothesis.

</details>

Continue to [Network Tools Reference](network-tools-reference.md) for question-oriented command patterns, then [Network Troubleshooting Advanced](network-troubleshooting-advanced.md), [Network Observability](network-observability.md) and [Network Performance Optimization](network-performance-optimization.md) for deeper paths and measurement. Their review status remains individually recorded in [Networking Overview](../01-fundamentals/networking-overview.md).
