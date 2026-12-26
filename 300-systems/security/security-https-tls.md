---
title: "HTTPS in Practice: TLS, Certificates, HSTS, and Client Trust"
created: 2025-12-22
modified: 2026-11-07
type: guide
status: published
confidence: high
tags:
  - topic/security
  - tls
  - https
  - certificates
  - type/guide
  - level/intermediate
related:
  - "security-overview.md"
  - "security-cryptography-fundamentals.md"
  - "../networking/02-protocols/network-dns-tls.md"
  - "../cloud/cloud-networking-security.md"
prerequisites:
  - "../networking/02-protocols/network-dns-tls.md"
  - "security-cryptography-fundamentals.md"
reading_time: 13
difficulty: 5
lang: en
---

# HTTPS in Practice: TLS, Certificates, HSTS, and Client Trust

HTTPS is HTTP carried inside a TLS-protected connection. TLS can provide confidentiality, integrity, and authentication of the server endpoint when the client validates the certificate and hostname correctly. It does **not** decide whether a logged-in user may read a record, protect data after it reaches the application, or make a vulnerable server safe. Transport security is one boundary in a larger system.

This chapter connects protocol concepts from [Network Dns Tls](../networking/02-protocols/network-dns-tls.md) to operational choices: certificate issuance and renewal, HTTPS redirects, HSTS rollout, security response headers, and the exceptional decision to pin a key in a managed application. The aim is not a universal “A+ config”; software versions, users, domains, and operational capabilities change what a safe deployment looks like.

## Prerequisites and mental model

You should know the difference between a hostname and an IP address, what a public/private key pair is, and why certificate validation matters. For a deeper handshake, DNSSEC, certificate chain, and early-data explanation, use [Network Dns Tls](../networking/02-protocols/network-dns-tls.md). For what encryption, signatures, key agreement, and MACs actually prove, use [Security Cryptography Fundamentals](security-cryptography-fundamentals.md).

A browser visiting `https://shop.example/` needs to establish several separate facts:

1. It reached a server speaking a supported TLS version.
2. The server proved possession of a private key corresponding to a certificate.
3. The certificate chain terminates at a trust anchor accepted by the client, and the requested hostname matches the certificate.
4. The negotiated connection protects records against eavesdropping and undetected modification.
5. The application then authenticates a user and authorizes each requested operation.

A valid certificate is not an application permission. A network observer may still learn metadata such as IP addresses, traffic timing, and—in some TLS modes or configurations—the hostname. TLS protects the channel contents and authenticates an endpoint under the trust model; it does not erase every observable fact.

```mermaid
flowchart LR
    DNS[Resolve service name] --> Transport[Connect using TCP or QUIC]
    Transport --> TLS[TLS handshake; integrated with QUIC for HTTP/3]
    TLS --> Cert[Validate chain, validity, and hostname]
    Cert --> AEAD[Derive traffic keys; protect records]
    AEAD --> HTTP[Send HTTP request]
    HTTP --> Auth[Authenticate caller]
    Auth -->z[Authorize requested resource]
```

The diagram deliberately places authorization after transport. TLS protects the bytes crossing the connection; the application still has to decide whether those bytes request an allowed action. A certificate for `api.example` does not mean the caller may access every account served by that API.

## TLS and certificates: the operator's contract

TLS 1.3 is the preferred version where supported; TLS 1.2 remains a common compatibility baseline when configured with modern algorithms. Disable obsolete SSL and TLS versions according to current platform policy. Avoid manually inventing cipher strings. The TLS 1.3 suite selection and TLS 1.2 cipher configuration are not the same knob in every server build; use guidance that names the exact server and cryptographic-library versions.

A server certificate is part of a chain. A typical public web deployment sends its leaf certificate followed by the needed intermediate certificates, while clients already hold or obtain the trust anchor. The hostname in the request must match a valid subject alternative name in the certificate. A certificate can be within its validity period yet still fail because the hostname is wrong, an intermediate is missing, the chain is untrusted, or the clock is incorrect.

Certificate issuance is a lifecycle, not a one-time setup. Automated ACME clients such as Certbot can request and renew certificates, but the installation procedure and renewal mechanism depend on the operating system, web server, packaging method, and ACME challenge. Follow the current [Certbot instructions](https://certbot.eff.org/instructions) and [Let's Encrypt documentation](https://letsencrypt.org/docs/) for the exact environment. Test renewal using the supported staging or dry-run workflow, then monitor real renewal and reload outcomes. A certificate that renewed on disk but was not loaded by the server is still an outage waiting to happen.

Protect the private key with narrow filesystem or secret-store access. Do not commit it to source control, bake it into a public image, or copy it into client code. The certificate may be public; its private key must remain controlled by the service or a managed key boundary. Plan rotation, backup, and incident response. See [Security Secrets Management](security-secrets-management.md).

## A deliberately small NGINX example

This is a teaching shape, not a complete hardened server profile. Replace the reserved sample hostname and file paths with values from your deployment, check your NGINX/OpenSSL version, and merge it with the rest of your application configuration. The short `max-age` is a rollout stage, not a final policy.

```nginx
server {
    listen 443 ssl;
    server_name app.example.test;

    # The certificate file normally includes the leaf followed by intermediates.
    ssl_certificate     /etc/letsencrypt/live/app.example.test/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.example.test/privkey.pem;

    # Set only versions supported by this server and required by the client base.
    ssl_protocols TLSv1.2 TLSv1.3;

    # Begin with a short rollout value; do not enable subdomains/preload yet.
    add_header Strict-Transport-Security "max-age=300" always;
}

server {
    listen 80;
    server_name app.example.test;
    # Redirect to a fixed canonical host; do not reflect an arbitrary Host header.
    return 301 https://app.example.test$request_uri;
}
```

This minimal shape covers conventional HTTPS over TCP; serving HTTP/3 requires separate, version-specific QUIC configuration that is intentionally omitted. NGINX's `ssl_certificate` file should contain the leaf certificate followed by any intermediate certificates, and `ssl_certificate_key` identifies its private key. Validate syntax with the deployed NGINX binary and inspect the live endpoint after reload. The source configuration is not a substitute for checking behavior at the proxy, load balancer, CDN, and origin boundaries: TLS may terminate at more than one layer, and each hop has its own trust and authorization requirements. [Cloud Networking Security](../cloud/cloud-networking-security.md) covers TLS termination and mutual TLS in cloud topologies.

For protocol and cipher policy, use the [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/) with the actual software versions, then review the generated result. Generated configurations are version-specific; upgrading NGINX or OpenSSL may change supported directives and defaults. Do not paste a cipher-list string from an old blog post and assume it configures TLS 1.3.

## Redirects and HSTS solve different stages

An HTTP-to-HTTPS redirect tells a client that has already made an HTTP request to try HTTPS. During that first cleartext request and response, an on-path attacker can observe or alter traffic, including the redirect. A redirect alone therefore does not protect the first hop.

HTTP Strict Transport Security (HSTS) is a policy learned by the browser from a valid HTTPS response. After learning it, the user agent upgrades subsequent `http://` requests for that host to HTTPS before sending them. `includeSubDomains` extends the policy to subordinate hostnames. A host that has never received the policy is not protected by ordinary HSTS on its first visit.

The HSTS preload list can close that first-visit gap for browsers that ship the domain in their built-in preload data. Submission is an operational commitment, not a header-side switch: the domain and covered subdomains must be HTTPS-ready, and list changes take time to reach browser releases. A `preload` token in the response header does not itself enroll the site. Check the [preload service requirements](https://hstspreload.org/) and evaluate every current and future subdomain before applying `includeSubDomains` or requesting preload.

```mermaid
sequenceDiagram
    participant U as User agent
    participant N as Network observer
    participant W as Website
    Note over U,W: First visit without cached policy or preload
    U->>W: HTTP request may be sent in cleartext
    N-->>U: Can observe or alter that HTTP exchange
    W-->>U: Redirect to HTTPS
    U->>W: TLS connection after redirect
    Note over U,W: With active HSTS/preload, the user agent upgrades before HTTP
    U->>W: HTTPS connection directly
    Note over U,W: HSTS only changes browser behavior for covered hostnames
```

### Roll out HSTS as a domain change

Do not begin with a year-long policy over every subdomain unless you have verified that every covered service supports HTTPS and will continue to do so. Include internal and rarely used subdomains: browsers apply the policy whether or not the service is publicly reachable. A broken hostname can become inaccessible to users until the policy expires or the service is repaired.

A safer rollout is staged: test a short `max-age` on the intended host; inventory and test subdomains; monitor errors; increase the duration gradually; add `includeSubDomains` only when its scope is intentional; and consider preload only after the full domain commitment is understood. The Chromium-maintained guidance recommends staged age increases and checking the entire subdomain tree. There is no universal timeline for removal from every browser's preload data, so do not promise an instant rollback.

Use HSTS on HTTPS responses only. A response over insecure HTTP cannot safely teach the browser a policy, because an attacker could alter it. Set the header at the layer that consistently serves the public HTTPS response. Confirm the exact response for redirects, errors, and cached paths; reverse proxies may replace or omit headers.

## Security headers: narrow defenses, not a checklist cure

Headers make browser behavior more restrictive when they match the application's design. They do not fix unsafe templates, injection, broken access control, or a compromised server. Roll out policy in report-only or test mode where possible and observe the actual pages before enforcement.

| Header or policy | Purpose | Common boundary |
|---|---|---|
| `Strict-Transport-Security` | Remember that this host (and optionally subdomains) requires HTTPS | Only accepted from valid HTTPS; understand expiry and scope before broadening it |
| `Content-Security-Policy` | Restrict resource loading and reduce impact of some injection errors | A policy must match scripts, styles, workers, frames, and reporting needs; `'self'` is not automatically sufficient |
| `frame-ancestors` | Control which origins may embed a page | Prefer the CSP directive; `X-Frame-Options` remains a compatibility mechanism for older clients |
| `X-Content-Type-Options: nosniff` | Ask browsers not to reinterpret the declared media type | Send correct `Content-Type` values as well |
| `Referrer-Policy` | Limit URL information sent in a referrer | Choose based on analytics and privacy requirements |
| `Permissions-Policy` | Restrict selected browser features for the document and embedded content | Feature names and support vary; it is not a user permission system |

The obsolete `X-XSS-Protection` filter should not be treated as an XSS defense. Some historical filter behavior could introduce security problems, and current guidance favors a carefully designed Content Security Policy and safe output handling. Do not claim CSP eliminates XSS: it is one layer, and unsafe data handling must still be corrected. For a new CSP, start with a tested policy using nonces or hashes where appropriate, avoid broad exceptions such as `unsafe-inline` when possible, and verify that required application resources continue to work. See the OWASP [HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html).

## Certificate pinning: exceptional and costly

Certificate or public-key pinning narrows the keys a client accepts for a host. It can help in a constrained threat model—for example, a managed native application whose operator controls both the application and service and can reliably update clients. It also creates an outage mechanism: a legitimate key rotation, emergency migration, forgotten backup key, or stale client can make the service unreachable.

Pinning should not be the default response to every certificate-authority concern. OWASP's current guidance says the answer to “should I pin?” is probably never for most applications and identifies operational lockout risk. If you do consider it, first state the attacker capability that ordinary platform trust validation does not address, then document who can update the pin set, how an emergency change reaches installed clients, and what happens when a pin expires. A second pin is useful only if its key is independent, protected, and actually available during recovery. A backup string that uses the same compromised key or deployment process is not meaningful redundancy.

| Client you control | Usually start with | Pin only if… |
|---|---|---|
| Public website in general browsers | Correct certificate validation, automated renewal, TLS configuration, HSTS after staged rollout, Certificate Transparency monitoring where applicable | Browsers and operators generally cannot be updated together to rescue a bad pin; do not use legacy HPKP headers |
| Native application with broad public distribution | Platform TLS defaults, minimum secure transport requirements, safe credential storage, API authorization | You can evaluate recovery and update latency across all supported app versions and the benefit outweighs lockout risk |
| Managed app and managed service | Platform trust plus enterprise policy and telemetry | The threat model specifically requires a narrower trust set and the organization can push and test emergency configuration changes |

Android Network Security Configuration supports domain-specific trust anchors, cleartext restrictions, certificate transparency settings, and pin sets. Android documentation also describes backup keys and pin-set expiration: after expiration, pinning is no longer enforced, so expiration can protect availability while weakening the pinning guarantee. Treat it as a monitored migration deadline, not as a security control that can be forgotten. Follow the [Android Network Security Configuration guide](https://developer.android.com/privacy-and-security/security-config) and library-specific guidance. On Apple platforms, App Transport Security enforces secure transport defaults and can configure additional rules, including domain pinning through `NSPinnedDomains`; ATS by itself is not a pin set. Avoid exceptions that weaken defaults without a specific requirement and review the current [Apple ATS documentation](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity). Do not copy a pinning snippet without reviewing the current platform and networking-library documentation.

Public Key Pinning Extension for HTTP (HPKP) is obsolete and is not a recommended modern browser policy. Avoid historical `Public-Key-Pins` response headers. For web services, strengthen certificate lifecycle, domain control, and detection rather than attempting to impose an application-level pin in browsers.

## Validation: test the served system, not only the file

A configuration file can parse while the public service still presents an expired certificate, wrong hostname, missing intermediate, stale TLS policy, or inconsistent behavior across load balancers. Check from outside the deployment boundary and from the client platforms that matter.

```bash
# Replace with a hostname you own or are authorized to assess.
HOST=app.example.test

# Inspect the public certificate chain and negotiated TLS details.
openssl s_client -connect "$HOST:443" -servername "$HOST" \
  -verify 5 -verify_hostname "$HOST" -verify_return_error -showcerts </dev/null

# Ask for response headers; inspect redirect behavior and HSTS on HTTPS.
curl -sSI "https://$HOST/"
curl -sSI "http://$HOST/"

# From a checkout of testssl.sh; review the scanner's scope and timing.
./testssl.sh "$HOST"
```

The commands contact the hostname you supply. They are not run by this chapter audit against a public service. Use an owned staging environment and an appropriate change window for active scans. NGINX's own `-t` option checks configuration syntax but does not validate an externally served chain or browser behavior. Services such as [Qualys SSL Labs Server Test](https://www.ssllabs.com/ssltest/) provide a remote configuration snapshot; a grade is not proof of application security, compliance, or correct authorization.

A reproducible operational check should record the hostname, time, network vantage point, client version, presented chain, negotiated protocol, redirect and response headers, scan tool/version, and findings. Compare the result across the CDN, load balancer, origin, and mobile/web clients where those boundaries differ. After renewal or configuration change, verify that the new state reached every serving endpoint.

## Common mistakes and what they actually mean

- **“The redirect makes the first request safe.”** No. The HTTP request and redirect happen before TLS. HSTS already known to the client or an applicable preload entry changes this first navigation behavior.
- **“A certificate proves this API is authorized for my account.”** No. It authenticates a TLS endpoint under a client trust model. Application identity and object-level permission checks remain necessary.
- **“Add `includeSubDomains; preload` and HSTS is done.”** No. Every covered hostname must be ready; preload enrollment and removal are browser-list lifecycle decisions.
- **“Pinning is always stronger than public CA trust.”** Pinning can narrow trust but also create lockout and recovery risk. Decide against a threat model, not a slogan.
- **“CSP solves XSS.”** No. It can reduce exploitability, but unsafe rendering, injection, dependencies, and policy gaps still matter.
- **“A passing scanner grade certifies the service.”** No. A scanner sees a particular endpoint at a particular time and checks a defined subset of properties.
- **“The NGINX example is production-ready everywhere.”** No. It is a small teaching shape. Server version, proxy topology, application behavior, certificates, and business requirements change the configuration.

## Connections

- [Network Dns Tls](../networking/02-protocols/network-dns-tls.md) — DNS records, TLS handshake and certificate validation, DNSSEC, OCSP, Certificate Transparency, and early data.
- [Security Cryptography Fundamentals](security-cryptography-fundamentals.md) — what encryption, signatures, hashes, and key agreement guarantee.
- [Security Fundamentals](security-fundamentals.md) — trust boundaries, threats, and defense in depth.
- [Security Overview](security-overview.md) — the learning map for application security.
- [Cloud Networking Security](../cloud/cloud-networking-security.md) — TLS termination, load balancers, and mutual TLS across cloud boundaries.
- [Web Security Owasp](web-security-owasp.md) — application-layer vulnerabilities that HTTPS cannot prevent.
- [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) — HTTP/2 and HTTP/3 transport behavior.

## References

- IETF, [RFC 8446: TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446) and [RFC 6797: HTTP Strict Transport Security](https://www.rfc-editor.org/rfc/rfc6797).
- OWASP, [Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html), [HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html), and [Pinning Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Pinning_Cheat_Sheet.html).
- [NGINX SSL module documentation](https://nginx.org/en/docs/http/ngx_http_ssl_module.html) and [headers module documentation](https://nginx.org/en/docs/http/ngx_http_headers_module.html).
- [Certbot installation instructions](https://certbot.eff.org/instructions), the [Certbot User Guide](https://eff-certbot.readthedocs.io/en/stable/using.html), [Let's Encrypt documentation](https://letsencrypt.org/docs/), and [Mozilla SSL Configuration Generator](https://ssl-config.mozilla.org/). Generated profiles depend on selected server and cryptographic-library versions.
- Chromium's [HSTS preload submission guidance](https://hstspreload.org/).
- Android, [Network Security Configuration](https://developer.android.com/privacy-and-security/security-config); Apple, [App Transport Security](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity).
- Qualys, [SSL Labs Server Test](https://www.ssllabs.com/ssltest/); [testssl.sh](https://github.com/testssl/testssl.sh). These tools report observations within their scan scope, not a security certification.

## Check your understanding

1. A new visitor opens an `http://` link. What must already be true for the browser to upgrade to HTTPS before sending that initial HTTP request?
2. Why should a team audit all subdomains before adding `includeSubDomains` to HSTS?
3. What separate problem does the TLS certificate solve, and which problem must the application authorization layer solve afterward?
4. A mobile app pins one public key. Which rotation, emergency recovery, client-update, and expiry cases need to be tested before release?
5. Why does an SSL scanner score not establish that an API enforces object-level access control?

## Key ideas

- HTTPS is HTTP over TLS; it protects a channel under certificate-validation and cryptographic assumptions, not the entire application.
- Automate issuance and renewal, protect private keys, and verify the chain and headers on the live endpoint after changes.
- Redirects happen after an HTTP request; HSTS protects later requests, and preload addresses first visits only for enrolled domains in supporting browsers.
- Stage HSTS duration and subdomain scope. Preload enrollment is a domain-wide operational commitment.
- Configure protocols for supported versions; use current version-specific guidance instead of hand-built cipher lists.
- CSP and other response headers are targeted defenses, not substitutes for safe application code.
- Pinning has real outage and recovery costs. Use it only when a specific threat model and client-update mechanism justify it.
- A scan is dated evidence from one vantage point; inspect each TLS-termination boundary and retain the conditions under which it was measured.
