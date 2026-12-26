---
title: "API and Service Identity: Credentials, Signed Requests, and mTLS"
created: 2026-02-11
modified: 2026-10-28
type: deep-dive
status: published
confidence: high
lang: en
tags:
  - topic/security
  - type/deep-dive
  - level/intermediate
related:
  - "authentication-authorization.md"
  - "auth-sessions-jwt-tokens.md"
  - "auth-oauth2-oidc.md"
  - "auth-authorization-models.md"
  - "security-https-tls.md"
  - "security-api-protection.md"
  - "../architecture/event-driven-architecture.md"
prerequisites:
  - "authentication-authorization.md"
  - "auth-sessions-jwt-tokens.md"
  - "security-https-tls.md"
reading_time: 40
difficulty: 7
---

# API and Service Identity: Credentials, Signed Requests, and mTLS

A report worker presents a valid client certificate and asks the billing service to delete an account. The TLS handshake can succeed while the operation must still be refused. Transport authentication establishes one identity boundary; business authorization decides which actions that workload may perform, on whose behalf, and against which resources.

An API is not inherently machine-only or incompatible with cookies. Browser applications call APIs, native applications call APIs, and workloads call APIs. Choose credentials and transport for the actual caller and trust boundary. A signed-in human, an application installation, a project credential, and a workload principal are different subjects that may participate in the same request chain.

Read [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) for artifact validation and storage, [Auth Oauth2 Oidc](auth-oauth2-oidc.md) for delegated grants, and [Auth Authorization Models](auth-authorization-models.md) for object/action scope. This chapter follows possession credentials, request proofs, certificates, gateway context, and platform signals through their actual verification and lifecycle boundaries.

## State what identity and authority each mechanism supplies

| Mechanism | Evidence it can supply under its protocol | Decision still required |
|---|---|---|
| Managed API credential | Possession of a credential associated with a configured principal | Current status, expiry, audience/resource scope, action, quota, and audit attribution |
| OAuth access token | Grant assertions or authority resolution for an intended resource | Token validity, scope and object authorization, freshness, and sender binding if required |
| Request MAC/signature | Possession of a signing key and integrity of covered components | Key authority, replay policy, uncovered data, and application effect handling |
| Mutual TLS | Peer key possession and accepted certificate identity at the transport boundary | Workload identity mapping and operation/resource permission |
| DPoP or certificate-bound token | A token's use constrained to an accepted key/proof protocol | Complete token validation, request/replay checks, and resource policy |
| Attestation signal | Platform-defined evidence about an app/device/request | Correct verification/binding, user and workload authority, policy, and failure handling |

There is no universal low-to-high security ranking across these rows. A well-scoped, expiring managed key can be appropriate for a workload, while an mTLS connection with an overly broad application allowlist can expose the whole service. Compare trust, theft/forgery exposure, operational lifecycle, and enforcement rather than the perceived modernity of a mechanism's name.

## API keys can have lifecycle and scope

An API key is a provider-defined credential or identifier. Some keys are intentionally publishable project identifiers; others are secret bearer credentials that authorize sensitive operations. A secret key can identify an application, a workload, or an account under its server-side record. The term does not intrinsically prohibit expiration, scopes, user association, or revocation.

For example, Stripe documents [restricted API keys](https://docs.stripe.com/keys) with permissions; provider-specific API-key semantics must be read as their actual contract. A managed key record can include a nonsecret selector, a high-entropy secret digest, principal, permitted services/actions, expiration, status, and creation/last-use information. The selector helps locate the record without logging the bearer secret. When possession alone authenticates, protect the secret in transit and storage and apply the record's current policy; calling it “only a project ID” does not remove the authority it actually grants.

The [credential exercise](examples/service_credentials_lab.py) generates an unpredictable secret, stores its digest, and enforces expiration, service/action scope, and active status before returning a workload principal. Its in-memory records make the policy visible; they do not implement a production key-management service, persistent store, or commercial quota ledger.

```python
from service_credentials_lab import Keys

keys = Keys()
kid, secret = keys.issue("report-worker", {"reports"}, {"read"}, expires=10)
assert keys.use(kid, secret, 1, "reports", "read") == "report-worker"
assert keys.use(kid, secret, 1, "payments", "delete") is None
keys.revoke(kid)
assert keys.use(kid, secret, 2, "reports", "read") is None
```

Run with `300-systems/security/examples` on `PYTHONPATH`. The refusal cases demonstrate why identity and scope are both needed. A real API also needs resource/tenant checks; a `reports:read` action does not mean every report in every account is readable.

Use the provider's defined credential header or authorization scheme and avoid ordinary bearer secrets in URLs, where routing infrastructure, logs, history, and analytics can expose them. A signed pre-authorized URL is a distinct scoped protocol, not evidence that putting an arbitrary API secret into a query is safe. Redact credentials from traces and errors and bound body/header sizes before expensive processing.

### Rotation needs an overlap policy and evidence

A controlled overlap can issue a new credential, deploy consumers, confirm use through nonsecret key identifiers, then retire the old credential. That supports continuity when consumers update successfully. It does not mathematically guarantee zero downtime or justify keeping a compromised old key active indefinitely.

Define the maximum overlap, emergency revocation, fallback, and stale-consumer handling. Track which consumer is still using the retiring key without recording the secret. In a leak, containment may take priority over uninterrupted access. Cached key records and authorization decisions also need a freshness contract so retiring the authority record has the intended effect at recipients.

The model tests both credentials during an overlap and then proves the retired credential is refused while the new one remains valid. A future production integration must additionally test distribution, cache invalidation, persistence, and partial deployment; those are not properties supplied by a dictionary or a token's name.

## Bearer access and delegated service authority

A bearer credential can be used by a holder under the receiving service's rules. It need not be short-lived, JWT-encoded, or human-associated merely because it is sent with `Authorization: Bearer`. OAuth adds a defined grant and token protocol, while the resource server validates recipient, scope, lifetime, and any current authority requirements.

Local JWT verification can avoid a per-token authority lookup, but it must validate the configured algorithm/key, issuer, audience, time/profile claims, and token purpose. Reading a decoded audience string alone is not signature validation. [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) provides actual JOSE negative cases; the old example that accepted a `DecodedJWT` and compared two fields did not establish that trust boundary.

An opaque credential can be resolved directly or through introspection under the authority's contract. JWTs can also be introspected or checked against current session/grant state. Caching changes freshness in either case, so “opaque means immediate revocation” and “JWT means impossible revocation” are not complete deployment descriptions.

For a workload's own authority, client credentials can use a supported confidential-client authentication method. A workload acting for a user may instead need a delegated token or [RFC 8693 token exchange](https://www.rfc-editor.org/rfc/rfc8693.html) with an explicitly narrowed audience/scope policy. Preserve both actor and subject meaning for audit. Token exchange is not an automatic permission to impersonate any user or call any downstream service.

Audience restriction helps prevent a credential intended for one resource from being accepted at another. It is one part of the trust boundary, alongside issuer/key/profile validation and operation authorization. The service must not obtain its expected audience from the untrusted token itself.

## Signed requests protect selected components

A MAC or signature can prove key possession without sending the signing secret in each request. The receiver still needs to know which key and principal it trusts, exactly which bytes/components were covered, how freshness/replay works, and what operation the signer may request. A signature is not encryption and does not automatically cover every HTTP field.

For webhooks, follow the sender's actual protocol. The receiver may have provisioned a bearer credential, a shared MAC key, or an asymmetric verification key; bearer authentication is not inherently impossible merely because the sender initiates delivery. Different providers sign different material. Do not give Stripe, GitHub, and a custom scheme one invented universal signature format.

[Stripe's signature guide](https://docs.stripe.com/webhooks/signature) requires its defined header and raw request payload behavior. Decoding and reserializing JSON can change bytes while preserving the parsed meaning, invalidating a correct signature. The receiver should bound the raw body, verify under the appropriate endpoint secret/key set, and only then interpret and authorize the event as required.

### Freshness is not complete replay prevention

A signed timestamp can reject messages outside an allowed past/future window. If only old timestamps are rejected, far-future timestamps may remain acceptable. Parsing failures, units, overflow/nonfinite values, and clock assumptions also need defined handling. Use a constant-time comparison primitive for secret-dependent tag comparison instead of ordinary early-exit comparison.

An attacker can replay the same captured message inside an allowed time window unless another mechanism prevents duplicate consumption. A unique nonce or stable delivery identifier can support replay checks, but its scope, retention, concurrency, and retry meaning must be defined. A process-local set does not prevent another replica from accepting the same proof.

```mermaid
flowchart LR
    R[Bounded raw request] --> S[Verify covered bytes and trusted key]
    S --> F[Check time and replay or delivery identity]
    F --> A[Authorize event and operation]
    A --> T[Persist receipt and effect under a defined transaction]
    T --> O[Acknowledge durable outcome]
```

A valid signature does not persist an effect or a durable receipt. Recording “seen” before a handler that then fails can suppress useful retries; recording after an effect without atomicity can duplicate it after acknowledgement loss. The durable webhook inbox and receipt/effect cases in [Event Driven Architecture](../architecture/event-driven-architecture.md) are the next layer. Authentication and delivery idempotency solve different problems.

### A custom fixture makes the covered data explicit

The [signed-request exercise](examples/service_credentials_lab.py) defines an educational canonical message covering a version, method, raw target including query, normalized host, timestamp, nonce, and SHA-256 body digest. It rejects invalid component syntax and compares the HMAC tag under the chosen sender key. It is not wire-compatible with Stripe, AWS SigV4, or HTTP Message Signatures.

```python
from dataclasses import replace
from service_credentials_lab import Request, Verify, sign

secret = b"fixture-key-not-for-deployment"
request = Request("POST", "/events?mode=1", "api.example", 100,
                  "nonce-1234", b'{"event":"created"}')
receiver = Verify({"sender-A": secret})
tag = sign(request, secret)
assert not receiver.accept("sender-A", replace(request, body=b'{}'), tag, 100)
assert receiver.accept("sender-A", request, tag, 100)
assert not receiver.accept("sender-A", request, tag, 101)
```

The [eighteen credential/signature tests](examples/test_service_credentials_lab.py) cover valid scope, expiry, unknown/incorrect secrets, revocation, digest storage, overlap rotation, invalid time, raw binary payloads, changed signed components, both clock directions, malformed tags/components, duplicate nonces, independent-worker replay gaps, and a new nonce carrying the same business-event bytes. The last case is accepted under this transport policy, showing why nonce protection does not automatically deduplicate the business event.

For a real signed-request design, prefer the established protocol and SDK of the communicating parties. [HTTP Message Signatures, RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html), defines structured component coverage and verification rules. Its signature-input and component-selection semantics differ from this teaching format. Canonicalization choices around paths, percent encoding, query parameters, headers, proxies, and payload handling are protocol decisions that need interoperability tests.

### AWS SigV4 is a specific canonicalization and key protocol

For the HMAC-based [AWS SigV4 signing process](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_sigv-create-signed-request.html), the signer derives a scoped signing key and signs a string incorporating the canonical request and credential scope. Method, target, selected headers, payload treatment, timestamp, and temporary-credential information must follow the service's rules. Unsigned or streaming payload modes and the distinct SigV4a design require their actual documented behavior.

A seven-day limit associated with some presigned URL cases is not a generic lifetime for every SigV4 signing key or signature. Use the service's documented validity, temporary-credential lifetime, and SDK behavior. The fixture here deliberately does not claim AWS compatibility, make an AWS call, or prove that its own newline format implements SigV4.

## Mutual TLS authenticates a transport peer

With mTLS, the parties establish key possession and certificate validity under their configured trust and endpoint rules. The server requests and validates a client certificate, while the client validates the server. Merely checking that “a certificate is signed by our CA” is not the entire configuration: validity, constraints/usages, endpoint names where applicable, and workload identity mapping matter.

A certificate can carry a workload identifier such as an accepted URI SAN. The application or its trusted proxy maps that identity to permitted actions. Any certificate under a broad trusted CA should not automatically become a billing administrator. Caller-supplied headers must not override the identity derived from the verified transport.

```mermaid
flowchart LR
    C[Client validates server trust and endpoint name] --> T[Mutually authenticated TLS channel]
    S[Server validates client certificate and key proof] --> T
    T --> I[Map verified certificate identity]
    I --> P[Authorize action and resource]
    P -->|Permit| O[Perform protected operation]
    P -->|Deny| D[Refuse even though TLS succeeded]
```

The [mTLS contract](examples/mtls_workload_contract.py) generates disposable CAs and server/client certificates with OpenSSL, starts owned loopback HTTPS servers, and keeps trust and endpoint-name verification enabled. One accepted URI principal can read a route; another valid certificate under the same CA cannot. A spoofed workload header does not change that decision.

```bash
python3 300-systems/security/examples/mtls_workload_contract.py
```

Nine actual checks cover permitted workload access, forbidden operation, valid-but-unauthorized workload, spoofed identity header, missing and untrusted client certificates, untrusted server chain, wrong server endpoint name, and a new key/certificate carrying the same mapped workload identity. Python **3.14.4** uses OpenSSL **3.6.4** in the recorded run. The initial fixture lacked a leaf Authority Key Identifier and failed strict verification; the certificates were corrected with the appropriate SKI/AKI and usage/constraint extensions, rather than disabling verification.

The URI format illustrates workload mapping; this is not a SPIFFE/SPIRE conformance test. It also does not exercise certificate expiry injection, online revocation, hot reload, a service mesh, or production PKI. Every server is stopped and temporary private files are removed after the run.

### Certificate lifecycle remains an operational contract

Define issuance identity proof, key generation and custody, certificate distribution, trust-bundle updates, overlap, and retirement. A private key generated on a workload can stay there during CSR signing, but other provisioning systems have different custody paths. Do not assume every CA workflow has the same key-export boundary.

Short-lived certificates bound one exposure window under their verification rules; they do not eliminate active compromise or every need for revocation. Existing connections, session resumption, authorization caches, and missed rotations affect the practical boundary. A certificate expiring in a day is not a promise that an attacker loses every previously admitted capability at that instant.

Automate rotation and verify recovery, including trust-bundle changes and stale consumers. The fixture proves that another valid certificate for the same identity can be accepted; it does not demonstrate a running process hot-reloading credentials. Service identity should normally be mapped to the intended workload identifier, not accidentally tied forever to one key serial number.

Public-facing clients can technically use certificates; mTLS is not categorically unavailable to browsers, native apps, or CLIs. Provisioning and user experience can make it unsuitable for a particular product. [OAuth mTLS, RFC 8705](https://www.rfc-editor.org/rfc/rfc8705.html), also distinguishes client authentication at the authorization server from certificate-bound access tokens at the resource server. Deploying ordinary mTLS on one hop does not automatically implement both.

## Workload identity and service meshes

[SPIFFE concepts](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/) distinguish workload identities, trust domains, and identity documents. SPIRE can support attestation and issuance under its configuration. An identity document still needs trusted issuance, audience/recipient rules where applicable, rotation, and operation authorization. Naming an identity `spiffe://...` does not itself establish that provenance.

A [Kubernetes ServiceAccount](https://kubernetes.io/docs/concepts/security/service-accounts/) identifies a workload under cluster rules. Projected service-account tokens can have intended audiences and bounded lifetime; legacy credentials and external federation configurations have different behavior. A cloud role binding requires a deliberate trust relationship and least-privilege policy, not merely the existence of a ServiceAccount object.

A service mesh can automate transport protection and enforce infrastructure policies, but not every mesh uses the same sidecar-only architecture or covers every bypass path automatically. [Istio's security documentation](https://istio.io/latest/docs/concepts/security/) describes its identity, authentication, and authorization mechanisms. Verify the actual data plane, policy mode, ingress/egress paths, and enforcement points. Missing or permissive policy can leave an authenticated connection with excessive authority.

A mesh can apply L7 policies when the relevant component sees the request. It is therefore too broad to say it can never restrict methods or paths. It still does not automatically understand every business rule, such as a tenant member's ownership of a particular invoice. Network policies, mesh authorization, and application/database checks protect different parts of the path and can be combined.

## Gateway context and downstream credentials

A gateway can validate an external token and pass trusted identity context inward only if the backend has a reliable way to authenticate that context and the hop that supplied it. Strip conflicting caller-supplied fields, restrict direct backend access as appropriate, and bind any signed internal assertion to its intended recipient, lifetime, and meaning. An internal `X-User-Role` header is not trustworthy merely because it has an internal-looking name.

Alternatively, a backend can validate an appropriately addressed credential itself. Both designs need the final object/action check. A hybrid that only compares a decoded audience but does not establish the signature, issuer, time, and purpose has not recreated the original validation boundary.

Keep actor and delegated user authority distinct. A gateway's workload identity is not automatically proof that every request it forwards is authorized for a user. A service's own client-credentials token can prove its service grant without granting the user's personal permissions. The downstream contract should state which identities and policies contribute to the decision.

The actual mTLS fixture's spoofed-header case is a small concrete example of preserving identity provenance. The full gateway/token-exchange/mesh deployment is not exercised by that one test; it requires controlled end-to-end tests of direct routes, forwarded context, user/object scope, and failure behavior.

## Zero trust is an architecture, not a mandatory stack

[NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) develops a resource-focused architecture that avoids granting implicit trust solely from network location or ownership. It considers identities, policy, communication protection, context, and posture. It does not mandate one universal bundle of mTLS, JWT, a named mesh, device agent, and a new handshake for every HTTP request.

Choose explicit trust and least authority even in a small service. The useful design question is whether the operation has an adequate identity, policy, freshness, and enforcement boundary. A small team may use simpler implementations without declaring all private-network traffic trusted. Conversely, buying a “zero trust” product does not prove that a forgotten application route is protected.

Device posture and segmentation are inputs and controls with limited scope. A network segment can restrict reachability while a permitted route remains overprivileged. A posture signal may be stale, unavailable, incomplete, or reflect only a platform-defined property. Log the policy decision and its evidence version so a later incident can distinguish current authority from cached assumptions.

## Attestation adds a platform signal, not user intent

App/device attestation can provide evidence about a platform-specific key, application, device, or request. It does not establish every user's intent, prove all future runtime behavior, or replace token and resource authorization. A valid user credential from an unrecognized client and a valid attestation without a user grant are different situations that the product must handle intentionally.

Apple's [App Attest validation guide](https://developer.apple.com/documentation/devicecheck/validating-apps-that-connect-to-your-server) describes a server challenge, attestation validation, stored key association, and later assertion checks. The verified key is used for later assertions; the protocol is not simply “call Apple's servers to authenticate every request.” Check the relevant certificate/nonce/application binding and assertion counter rules under the actual API. The current guide's machine-readable documentation was inspected because its HTML shell alone did not contain the guidance.

For Android, [standard Play Integrity requests](https://developer.android.com/google/play/integrity/standard) use a `requestHash` binding and documented replay protections; classic requests use different nonce behavior. The [verdict documentation](https://developer.android.com/google/play/integrity/verdicts) defines app, licensing/account, device, and other configured signals. A licensing verdict is not a blanket claim that a Google account is in “good standing,” and one device label is not a general proof of every security property.

Bind platform evidence to the intended request/account transaction and verify it on the trusted backend under its supported flow. Do not trust client-decoded verdict JSON. Also define recovery and degraded behavior for unsupported devices, platform outages, quotas, and privacy/product constraints. An automatic maximum-security checklist can lock out legitimate users without proving the operation safer.

No App Attest, Play Integrity, hardware keystore, or live device was exercised in the local contracts here. Their semantics are sourced separately from the executed credential, proof, and transport tests. Platform verification should be tested with actual supported devices and the intended backend before making device-level claims.

## Observe identity without exposing credentials

Record bounded principal/key selectors, issuer/trust domain, intended recipient, action/resource scope, decision, policy version, and relevant error class. Keep raw API secrets, access/refresh tokens, private keys, and reusable request proofs out of ordinary logs. A trace should help distinguish failed identity, valid-but-forbidden access, replay, an expired credential, and an unavailable authority.

Monitor rotation progress, stale consumers, unexpected operations, and aggregate workload cost. A per-key rate limit can constrain a leak's traffic without revoking the leaked authority. Follow the revocation and incident policy rather than merely slowing an attacker. [Architecture Rate Limiting](../architecture/architecture-rate-limiting.md) explains why a per-credential limit also needs an account/fleet scope when credentials can be created or rotated.

Test the boundary at the real adapter. Unit tests of a signature function do not prove HTTP raw-body handling; a certificate handshake does not prove object authorization; and an accepted attestation does not prove user intent. Include invalid credentials, wrong recipients, changed signed bytes, clock/replay cases, identity-header spoofing, key retirement, and authority failures under a controlled environment.

## Exercises and reading path

1. Give a credential read access to reports and attempt a payment deletion. Separate possession validation from service/action and object checks in the result.
2. Rotate a key while one consumer remains stale. Define observation, overlap deadline, retirement, and emergency compromise behavior instead of promising automatic zero downtime.
3. Change JSON whitespace, a query value, a timestamp, and the host in a signed request. Predict which covered components make each signature fail under the fixture, then compare with the real provider's protocol.
4. Deliver the same business event under two valid nonces. Explain why a signature/replay policy can accept both and where the durable event receipt belongs.
5. Present a valid client certificate for the wrong workload, then add a forged identity header. Explain why TLS success and an HTTP header do not grant the requested operation.
6. Terminate external authentication at a gateway and expose a direct backend route. Identify the bypass and specify how the backend authenticates both context provenance and resource authority.
7. Compare standard and classic integrity requests and App Attest assertions. Identify each request-binding value and distinguish sourced platform behavior from your actual device-test evidence.

The [credential/signature tests](examples/test_service_credentials_lab.py), [mTLS runner](examples/mtls_workload_contract.py), and [DPoP contract](examples/dpop_contract.mjs) are runnable companions. Their scopes are explicit: in-memory policy/replay models, a local proof profile, and owned loopback PKI/transport checks. For production interoperability use the sender's protocol and supported SDK, [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html), [RFC 8705](https://www.rfc-editor.org/rfc/rfc8705.html), and the actual platform/workload documentation at the relevant boundary.

Neil Madden's [*API Security in Action*](https://www.manning.com/books/api-security-in-action) supplies a longer treatment of credentials and API boundaries; pair its design reasoning with the current protocol and platform references above.

Continue with [Event Driven Architecture](../architecture/event-driven-architecture.md) for durable webhook effects, [Auth Authorization Models](auth-authorization-models.md) for current object policy, [Security Https Tls](security-https-tls.md) for certificate/transport foundations, and [Auth Oauth2 Oidc](auth-oauth2-oidc.md) for grants and delegation. Technical sources and runtime behavior were reviewed on **October 28, 2026**.
