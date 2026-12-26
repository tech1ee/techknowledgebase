---
title: "Network Security Fundamentals"
created: 2025-01-15
modified: 2026-10-30
type: concept
status: published
tags:
  - topic/networking
  - topic/security
  - firewall
  - ddos
  - zero-trust
  - type/concept
  - level/intermediate
related:
  - "../02-protocols/network-dns-tls.md"
  - "../03-infrastructure/network-cloud-modern.md"
  - "../../security/authentication-authorization.md"
  - "../03-infrastructure/os-networking.md"
  - "network-observability.md"
  - "../../architecture/architecture-rate-limiting.md"
prerequisites:
  - "../01-fundamentals/network-fundamentals-for-developers.md"
  - "../../security/security-fundamentals.md"
reading_time: 45
difficulty: 5
lang: en
---

# Network Security Fundamentals

A service accepts connections only from its private network and requires a client certificate. Can every peer on that network use every operation? Does a successful TLS connection establish that the requested hostname, application route, and user permissions are correct? These questions concern different controls. Combining them into one “trusted connection” hides the boundary where an unauthorized request can still be accepted.

This chapter follows a request through reachability, cryptographic peer verification, HTTP authority, and resource authorization. Its runnable exercise creates a temporary CA and several peers, then demonstrates different outcomes under the same network and TLS settings. A second exercise shows how validating an initial URL can still permit an unwanted destination after a redirect. Both use only their own loopback listeners and temporary material.

Use [Security Fundamentals](../../security/security-fundamentals.md) for the broader security discipline, [Network Dns Tls](../02-protocols/network-dns-tls.md) for protocol and certificate mechanics, and [Authentication Authorization](../../security/authentication-authorization.md) for application identity and permissions. [Security Https Tls](../../security/security-https-tls.md) develops HTTPS configuration, while [Web Security Owasp](../../security/web-security-owasp.md) covers application attack classes. Here the goal is to connect the controls at those boundaries without treating a network location or a successful handshake as a complete access decision.

## 1. State the threat and the property being protected

A useful starting assumption is that an on-path adversary can observe, alter, replay, or drop messages. Cryptographic protocols then need explicit assumptions about keys, algorithms, and authenticated identities. This kind of channel model helps explain why encryption without peer verification is insufficient: it can protect a connection to the wrong peer just as effectively as a connection to the intended one.

The model also has boundaries. It does not make a compromised endpoint trustworthy, prevent an authorized peer from abusing its privileges, or create bandwidth during a denial-of-service attack. “The transport is encrypted” is a narrower statement than “this operation is safe.” Dolev and Yao's 1983 *On the Security of Public Key Protocols* is a foundational formal-protocol reference; the [publication record](https://api.crossref.org/works/10.1109/TIT.1983.1056650) identifies that work. Treat the assumptions of any formal analysis separately from evidence about an implementation or deployment.

| Threat or failure | Relevant controls | What those controls still need |
|---|---|---|
| An observer or on-path impersonator | Authenticated encryption, appropriate trust roots and name verification | Correct endpoint/key handling and deployment identity |
| An unapproved caller that can reach a listener | Peer or user authentication and resource authorization | Explicit permissions for the requested operation |
| A compromised permitted workload | Narrow privileges, segmentation, egress policy and monitoring | An appropriate compromise/revocation response |
| Resource exhaustion | Admission limits, bounded work, capacity and upstream mitigation | Coverage at the resource being exhausted |

Attack-surface reduction remains useful. A management interface that is unreachable from an unneeded network removes that path for those callers. It does not remove every attack against the host, its dependencies, or the services that remain reachable. Hiding a port or route can reduce noise, but it does not replace authentication and authorization once the endpoint is found.

## 2. Follow the independent access decisions

Reachability asks whether packets and connections can reach a service. TLS verification asks whether the cryptographic peer meets the configured identity and trust policy. HTTP authority selects the intended application endpoint. Authorization asks whether the identified principal may perform an operation on a resource. A reverse proxy can terminate one connection and create another, so the peer identity on each hop also needs to be understood.

```mermaid
flowchart TD
    C[Client can reach listener] --> T{TLS trust, name and peer proof valid?}
    T -->|No| E[Reject before an application request]
    T -->|Yes| H{HTTP authority accepted?}
    H -->|No| R[Reject request routing]
    H -->|Yes| P{Principal allowed for this operation?}
    P -->|No| F[TLS is established; access is forbidden]
    P -->|Yes| A[Perform permitted operation]
```

The [controlled trust exercise](../examples/network_trust_contract.py) uses a server certificate for `lesson.test`, client certificates with explicit purposes, and an application grant for one peer. Its private CA is loaded only into the relevant contexts. The client connects to the actual allocated loopback address while preserving the intended TLS server name and HTTP authority; there is no external DNS lookup or system trust-store change.

| Controlled request | Observed result | Boundary demonstrated |
|---|---|---|
| Trusted, granted peer A | TLS 1.3 and HTTP 200 | All declared checks pass for this operation |
| Peer B, signed by the same trusted CA | TLS 1.3 and HTTP 403 | CA membership does not grant resource permission |
| Peer A with the wrong HTTP authority | HTTP 421 after TLS | Server-name verification does not force the request's Host value |
| Peer A with duplicate Host fields | HTTP 400 | HTTP/1.1 authority syntax is separately enforced |
| Missing client certificate | No application request accepted | The service requires cryptographic client proof |
| Different client issuer or wrong client-certificate purpose | No application request accepted | Issuer trust and certificate purpose matter |
| Wrong server trust root or expected hostname | No application request accepted | Client-side server verification matters too |

The 421 outcome is the fixture's declared routing policy. The duplicate-Host rejection also reflects HTTP/1.1's requirement to reject invalid Host multiplicity. These outcomes do not prescribe every framework's error mapping; they expose distinct checks. The fixture does not infer that a client API must always raise at exactly the same line: TLS 1.3 alerts can be observed during later I/O even when a client-side wrapping call returned. [HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110.html), [HTTP/1.1 message syntax](https://www.rfc-editor.org/rfc/rfc9112.html), [Python SSL behavior](https://docs.python.org/3/library/ssl.html).

A copied public certificate is also different from possession of its matching private key. The fixture rejects a mismatched certificate/key pair locally before connecting. The TLS protocol's authentication then requires the appropriate cryptographic proof; a subject name written in a certificate is not an application permission database. [TLS 1.3 specification](https://www.rfc-editor.org/rfc/rfc8446.html), [OpenSSL certificate reference](https://docs.openssl.org/4.0/man1/openssl-x509/).

### Permission can change while a channel remains established

The exercise opens one authenticated peer-A connection, performs an allowed request, removes its application grant, and performs another request on that same connection. The outcomes change from 200 to 403 without another TLS handshake. Restoring the explicit grant restores access on a subsequent request.

This is application authorization reevaluation, not a CRL, OCSP, or PKI-revocation implementation. It demonstrates why an established channel cannot represent an irrevocable permission. Real systems need a clear contract for credential expiration, cached decisions, connection lifetime, streaming operations, and revoked grants. A service mesh can help manage identities and certificates, while resource-specific authorization and lifecycle policy remain explicit responsibilities.

The fixture identifies its peers with a short-lived certificate-fingerprint allowlist to keep this decision visible. Production workload identity needs an issuance and rotation model appropriate to its trust domain. SPIFFE, for example, defines workload identities and their trust context; presenting a recognized identity still does not decide every application action. [SPIFFE concepts](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/).

## 3. Choose TLS policy with the right axes in view

Use current TLS recommendations and verify the peer through the intended identity. TLS 1.0 and 1.1 are deprecated. Modern deployments generally prioritize TLS 1.3 and configure any necessary TLS 1.2 compatibility with appropriate algorithms and policy. Do not copy a broad legacy protocol/cipher list to make a failing client connect. First identify the client's actual capabilities and the reason the handshake failed. [Current TLS recommendations, RFC 9325](https://www.rfc-editor.org/rfc/rfc9325.html), [TLS 1.0/1.1 deprecation](https://www.rfc-editor.org/rfc/rfc8996.html).

The fixture deliberately restricts its connections to TLS 1.3 so that its observations have one declared protocol context. This is an exercise configuration, not a universal compatibility policy. It keeps server-name checking and trust verification enabled. Disabling verification to accept a private CA removes the identity check instead of configuring that CA correctly.

Key agreement, certificate signatures, and symmetric protection have different roles. A TLS 1.3 cipher-suite name describes the symmetric protection/hash combination; it does not by itself identify the negotiated key-exchange group or the certificate's signature algorithm. Forward-secrecy and replay properties also depend on the handshake mode and use of resumption or early data. In particular, early-data replay requires application-level consideration; TLS does not turn a repeated payment or tool action into an idempotent operation. Continue with [Network Dns Tls](../02-protocols/network-dns-tls.md) and [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md).

### Current hybrid key agreement

The current standard for the tested post-quantum/traditional hybrid groups is **RFC 10024, published in August 2026**. It specifies `X25519MLKEM768`, `SecP256r1MLKEM768`, and `SecP384r1MLKEM1024` for TLS 1.3. ML-KEM itself is specified by NIST FIPS 203; the TLS integration and the algorithm specification are separate references. [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html), [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final).

The actual OpenSSL client in the exercise is constrained to `X25519MLKEM768`, completes verified mutual TLS, and receives the authorized HTTP response. Its output records:

| Negotiated or configured element | Observed value |
|---|---|
| Protocol | TLS 1.3 |
| Key agreement group | `X25519MLKEM768` |
| Cipher suite | `TLS_AES_256_GCM_SHA384` |
| Peer signature type | `rsa_pss_rsae_sha256` |
| Peer-name verification | `lesson.test`, successful |

```mermaid
flowchart LR
    T[TLS connection] --> K[Key agreement: hybrid ECDHE and ML-KEM]
    T --> S[Certificate proof: RSA in this fixture]
    T --> C[Record protection: negotiated cipher suite]
    T --> P[Application permission: separate policy decision]
```

The hybrid group does not transform the generated RSA certificate into a post-quantum signature, grant the peer a business permission, or establish that a cryptographic module is FIPS-validated. Read the actual selected group and signature, rather than treating “TLS 1.3” or “AES-256” as a complete description. The tested tools are OpenSSL CLI 4.0.3 and Python's OpenSSL 3.6.4 library. [OpenSSL group configuration](https://docs.openssl.org/4.0/man3/SSL_CTX_set1_curves/), [ML-KEM provider documentation](https://docs.openssl.org/4.0/man7/EVP_KEM-ML-KEM/), [s_client reference](https://docs.openssl.org/4.0/man1/openssl-s_client/).

## 4. Treat zero trust as an access architecture

NIST's zero-trust architecture removes implicit trust based solely on network location or asset ownership. It still requires explicit trust anchors, authenticated identities, policy, and enforcement. A private address, VPN connection, or certificate issued by a shared CA cannot supply every one of those decisions. [NIST SP 800-207](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf).

NIST describes logical components including a policy engine that makes access decisions, a policy administrator that carries them into the access path, and policy enforcement points that enforce the resulting decisions. A product can combine components, but the responsibilities still need to exist. The local fixture's changing grant is a small demonstration of a policy decision reaching an enforcement point; it is not a deployment of the whole architecture.

CISA's five pillars belong to its own Zero Trust Maturity Model. They organize work across **identity, devices, networks, applications/workloads, and data**. CISA's documented version 2.0 also includes cross-cutting capabilities. These are useful planning dimensions, rather than NIST SP 800-207's list of logical components. [CISA maturity model](https://www.cisa.gov/resources-tools/resources/zero-trust-maturity-model).

For cloud-native applications, connect workload identity to service and resource policy. Distinguish a human user's authentication from the identity of the service carrying that user's request. A backend receiving a proxy's mTLS connection sees that hop's peer; any forwarded user assertion needs its own trusted provenance. Do not authorize a user merely because an incoming header claims an identity. [NIST SP 800-207A](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207A.pdf), [Authentication Authorization](../../security/authentication-authorization.md).

A mesh's authentication mode and authorization policy are likewise distinct. Istio documents peer authentication and workload identity alongside authorization controls. Enabling strict mTLS does not supply every workload's resource/action policy. Certificate issuance, rotation, compromise response, and existing connections must be understood in the selected deployment rather than assumed to be solved by a product name. [Istio security concepts](https://istio.io/latest/docs/concepts/security/), [HTTP authorization example](https://istio.io/latest/docs/tasks/security/authorization/authz-http/).

## 5. Control where a service can send requests

Server-side request forgery exploits a server's ability to make requests with reachability or privileges unavailable to the caller. A URL is therefore a request to use a capability, not merely a string to parse. Decide which destinations, protocols, ports, methods, and credentials the feature is supposed to use. Parsing a URL successfully does not make that use appropriate. [OWASP SSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html).

The redirect exercise allocates two local HTTP origins. Here an origin means scheme, hostname, and port; it is not a caller-supplied identity header. The policy permits only the first origin. An initial-only validator approves a URL there, but the ordinary redirect-following client then reaches the second origin. That second destination is another fixture server, not a private service being probed.

The guarded client validates the initial destination and each redirect destination before the next request. It blocks the cross-origin redirect without increasing the second server's hit count, permits an allowed same-origin redirect, and bounds a same-origin redirect loop. It also rejects an unlisted port, user-info URL, non-HTTP scheme, and hostname alias before client I/O. [URI structure](https://www.rfc-editor.org/rfc/rfc3986.html), [urllib redirect handlers](https://docs.python.org/3/library/urllib.request.html).

```mermaid
flowchart TD
    U[Requested URL] --> V[Validate initial destination and request policy]
    V --> A[Request allowed origin]
    A --> D{Redirect returned?}
    D -->|No| R[Return fixture response]
    D -->|Yes| N[Check hop limit and validate next destination]
    N -->|Allowed| A
    N -->|Denied| B[Stop before contacting the forbidden origin]
```

The fixture uses an exact numeric loopback origin and GET requests to isolate that control flow. A production fetch feature also needs to address DNS resolution and rebinding, IPv4/IPv6 representations, connection/proxy behavior, redirect method changes, credential forwarding, response-size limits, and an overall work budget. Validating one resolved address and then letting a different component resolve the name again can lose the intended destination constraint. Preserve the intended HTTPS identity while controlling the destination actually used.

Egress policy adds a separate boundary. Restrict a workload to the destinations and services it needs, and keep its credentials narrow enough that a redirected or compromised workload has less authority. Cloud metadata APIs deserve service-specific controls as well: AWS documents IMDSv2's session-oriented protection and configuration. Metadata hardening complements fixing the fetcher's control flow; blocking one address string is not a complete SSRF defense. [EC2 metadata controls](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html), [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md).

## 6. Use segmentation and stateful filtering deliberately

A firewall can reduce reachability at external and internal boundaries. Properly placed policy can limit lateral movement; saying that firewalls cannot protect an internal network ignores segmentation's purpose. The remaining application path still needs identity and authorization. A permitted TCP connection is compatible with the fixture's HTTP 403, and an unreachable service may still depend on a compromised upstream component.

Understand the actual policy path. Host input, forwarding, container/Pod networking, and a cloud security policy can have different enforcement points. A rule attached to one hook does not describe every path through the system. Connection tracking adds state, but an `established` classification is not a fresh business authorization. [Os Networking](../03-infrastructure/os-networking.md), [Network Docker Deep Dive](../03-infrastructure/network-docker-deep-dive.md), and [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md) develop those packet and lifecycle boundaries.

For Linux, distinguish a command frontend from its backend. An `iptables` command can use an nftables compatibility backend; a table comparing all iptables behavior against nftables as if they were entirely separate implementations can mislead. Nftables provides native sets, maps, and transactional updates, but performance depends on the actual rules and traffic. Avoid a universal faster/slower claim. [Nftables manual](https://netfilter.org/projects/nftables/manpage.html).

A valid transaction can still install the wrong policy. Syntax validation, atomic application, service reachability, and a tested rollback are different checks. The existing owned Linux exercise linked from [Os Networking](../03-infrastructure/os-networking.md) demonstrates check-only versus applied policy, atomic failure, namespace scope, and the fact that an early accept can still encounter a later drop. This chapter reuses that evidence rather than applying a new host ruleset. [Chain and hook behavior](https://wiki.nftables.org/wiki-nftables/index.php/Configuring_chains), [connection-tracking matches](https://wiki.nftables.org/wiki-nftables/index.php/Matching_connection_tracking_stateful_metainformation).

Design default-deny policy around the flows and control traffic the system actually needs. Preserve the management recovery path, test both existing and fresh connections, and account for loopback, DNS, routing, neighbor discovery, and required ICMP behavior. Dropping all ICMP can break functions such as path-MTU discovery. A generic `flush ruleset` example can remove policy owned by a host, container runtime, or another operator; use a separately owned namespace or a reviewed change to the responsible policy system when learning or deploying.

## 7. Protect the resource an attack can exhaust

Denial of service targets available resources. The important question is where the work or traffic becomes expensive and which component can reject it before the bottleneck. Authentication and encryption can protect message properties while the link, handshake processing, or application queue is already saturated. [Internet denial-of-service considerations](https://www.rfc-editor.org/rfc/rfc4732.html).

| Resource or mechanism | Example failure | Controls aligned with that boundary |
|---|---|---|
| Upstream bandwidth or packet processing | Traffic exhausts capacity before useful application work | Upstream filtering/scrubbing, appropriate edge capacity and routing controls |
| Connection or handshake state | Many incomplete or expensive connection attempts | Stack/backlog protections, connection admission, bounded handshake work |
| Request parsing and slow input | Connections occupy resources while headers or bodies arrive slowly | Appropriate read/work deadlines, connection limits, bounded buffering |
| Application or dependency work | Accepted requests exhaust workers, pools, or database capacity | Admission, per-principal budgets, bounded queues and degraded service policy |

A packet filter on the origin cannot restore a transit link that is saturated before traffic reaches it. Managed edge and DDoS services can move filtering upstream, but their coverage depends on the deployed path and whether callers can bypass that path to reach the origin. Application-layer work still needs its own limits. [Cloudflare DDoS documentation](https://developers.cloudflare.com/ddos-protection/), [AWS DDoS overview](https://docs.aws.amazon.com/waf/latest/developerguide/ddos-overview.html).

### Reflection and amplification

UDP reflection can direct responses toward a victim when the request's source address is spoofed. Amplification compares response bytes with query bytes; it is not a rule that one request generates fifty separate replies. DNS responses vary with the question, data, protocol limits, and server policy. An ANY query is also different from an authorized zone transfer, and modern minimal-ANY behavior changes assumptions in old examples. [Reducing DNS reflection](https://www.rfc-editor.org/rfc/rfc5358.html), [minimal ANY responses](https://www.rfc-editor.org/rfc/rfc8482.html).

Prevent unnecessary open recursion and apply appropriate authoritative/recursive server policy. Source-address validation at the relevant network boundary reduces spoofing opportunities, while resolver restrictions and response policy reduce a reflector's usefulness. These controls belong at different participants in the path. [BCP 38](https://www.rfc-editor.org/rfc/rfc2827.html), [Network Dns Tls](../02-protocols/network-dns-tls.md). No amplification traffic is generated by the exercise.

### Slow work, rate limits, and overload

A request counter can stay low while a small number of slow connections occupy resources. Rate limits applied after complete headers do not necessarily bound header-read work. A timeout between reads also differs from an overall operation deadline. Choose limits for the relevant stage and legitimate client population, then assess the effect on completed useful work.

Nginx documents request-rate and connection-limit modules separately. Their keys and request-counting semantics matter. An IP-based limit can group many legitimate callers behind NAT, while a distributed attacker can use many IPs. A forwarded client address also needs a trusted proxy path; an arbitrary incoming header is not a reliable principal. [Request limits](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html), [connection limits](https://nginx.org/en/docs/http/ngx_http_limit_conn_module.html), [Architecture Rate Limiting](../../architecture/architecture-rate-limiting.md).

SYN cookies address a specific handshake-state pressure mechanism. They do not add bandwidth or fix expensive authenticated requests, and kernel documentation warns against treating them as a substitute for handling legitimate connection load. Read the installed kernel's settings and workload rather than applying a global sysctl mutation as a first response. Autoscaling and retries likewise need budgets; accepting unlimited work can increase cost and prolong dependency exhaustion. [Linux TCP settings](https://docs.kernel.org/networking/ip-sysctl.html), [SRE overload guidance](https://sre.google/sre-book/handling-overload/), [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md).

## 8. Interpret scans and detection as observations

A scanner's port state depends on the probe method, location, timing, and responses. Open, closed, filtered, and open-or-filtered have different meanings. A TCP-range scan does not discover every UDP service, and silence can reflect filtering or missing responses rather than a uniquely identified state. Finding an open transport endpoint also does not establish application authorization. [Nmap port-state definitions](https://nmap.org/book/man-port-scanning-basics.html).

An IDS observes traffic and produces detections under its rules and visibility. An inline IPS can enforce decisions on the path it handles. Neither label establishes complete coverage or absence of false positives. Encryption, fragmentation/reassembly behavior, unsupported protocols, missing capture points, and event loss affect what the sensor can analyze. Test the selected deployment's observation and enforcement path using controlled traffic instead of treating a successful evasion demonstration or a quiet dashboard as a security verdict. [Suricata IPS documentation](https://docs.suricata.io/en/latest/ips/).

Logging and detection also consume resources. Record bounded, useful context about the decision point, principal or source evidence, action, and result. Avoid private keys, tokens, or uncontrolled payloads in security telemetry. An unbounded log per dropped packet can become another overload path. [Network Observability](network-observability.md) connects collection health, missing data, cardinality, and actual target state.

## 9. Reproduce the gates and explain their differences

The [single-file exercise](../examples/network_trust_contract.py) requires Python's SSL support and an explicit OpenSSL CLI. The recorded environment is Python 3.14.4, its OpenSSL 3.6.4 library, and OpenSSL CLI 4.0.3. It creates both test CAs, all leaf material, the TLS service, and two redirect origins itself. TLS contexts use explicit trust and verification settings; private key/certificate/serial files remain temporary, and no ambient key-log destination is used.

From this chapter's directory:

```bash
: "${OPENSSL_BIN:?Set the absolute installed OpenSSL executable}"
python3 ../examples/network_trust_contract.py --openssl "$OPENSSL_BIN"
```

The [execution record](../../../900-system/_audits/network-trust-checks-2026-10-30.json) records **26 checks** across TLS/trust/purpose, HTTP authority, changing authorization, hybrid negotiation, and redirect/input-policy cases. They are not 26 external scans or a production security certification. The hybrid portion runs only when the installed CLI advertises the group; unsupported capability is recorded without being counted as a successful check. Firewall, service mesh, metadata, IDS, and DDoS guidance is primary-source reviewed and linked to earlier scoped exercises where applicable.

For a deeper reading route, use the NIST access-architecture publications alongside Ross Anderson's [*Security Engineering* author archive](https://www.cl.cam.ac.uk/archive/rja14/book.html). The archive identifies the third edition and links edition material; its availability statements should not be stretched into a claim that every edition or chapter was read here. Formal protocol analysis, a systems-security textbook, and implementation documentation contribute different kinds of evidence.

Explain why peer B can complete TLS but receive 403, why removing peer A's grant affects a request on an existing connection, and why a negotiated hybrid group does not change its RSA certificate signature. Then explain why an initial URL allowlist can fail at a redirect and why a local firewall cannot recover an already saturated upstream link. Continue through [Network Performance Optimization](network-performance-optimization.md) and [Network Latency Optimization](network-latency-optimization.md) with those resource and identity boundaries in place; linked chapters retain their own review status.
