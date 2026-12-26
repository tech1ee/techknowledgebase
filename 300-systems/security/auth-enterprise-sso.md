---
title: "Enterprise SSO and Federation: Assertions, Tickets, and Account Lifecycle"
created: 2026-02-11
modified: 2026-10-28
technical_review: 2026-10-28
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
  - "auth-oauth2-oidc.md"
  - "auth-passwordless-mfa.md"
  - "auth-api-service-patterns.md"
prerequisites:
  - "auth-oauth2-oidc.md"
  - "authentication-authorization.md"
reading_time: 28
difficulty: 7
---

# Enterprise SSO and Federation: Assertions, Tickets, and Account Lifecycle

An employee signs in through an identity provider, opens a customer database, and later leaves the company. These events belong to different systems. The identity provider authenticates the person; the application validates a federated result and establishes its own session; provisioning changes the employee's local account. A successful login protocol does not by itself guarantee that departure removes every existing session and API credential.

Single sign-on reduces repeated authentication across services. **Federation** distributes identity assertions across an established trust relationship, which can exist within one organization or across several. Neither term implies that every service receives the same cookie or that one login grants every permission. Local sessions, application membership, and resource authorization remain separate decisions.

Start with [Authentication Authorization](authentication-authorization.md) and [Auth Oauth2 Oidc](auth-oauth2-oidc.md) for proof, token purpose, issuer binding, and OAuth/OIDC transactions. [Auth Passwordless Mfa](auth-passwordless-mfa.md) explains how the identity provider might authenticate the employee. This chapter then develops SAML, Kerberos, LDAP, and SCIM according to the different jobs they perform. Follow [Auth Authorization Models](auth-authorization-models.md) for the permission decision after identity is established.

## Separate the systems before choosing a protocol

A product can use OIDC for a browser application, SAML for a customer's integration, Kerberos for an internal service, and LDAP behind its directory. That is not necessarily redundant architecture. Each protocol's trust and lifecycle boundary is different.

| Mechanism | Primary job | What it does not automatically provide |
|---|---|---|
| SAML browser SSO | Carry an authentication assertion from an IdP to an SP | Local account lifecycle, application authorization, or universal API access |
| OpenID Connect | Provide an identity layer over OAuth with a defined ID-token validation contract | Trust in an arbitrary discovered issuer or automatic application membership |
| Kerberos | Issue and validate tickets for named services within configured realms and trust paths | A general user directory or the elimination of weak-password attacks |
| LDAP | Access directory entries and support authentication mechanisms including Bind/SASL | Browser federation or implicit TLS for every connection |
| SCIM | Exchange user/group resources and lifecycle changes | Instant revocation in every downstream cache and token consumer |

SAML names the application a **service provider** (SP); OIDC commonly calls it a **relying party** (RP), and the issuing OIDC role is an **OpenID Provider** (OP). Kerberos uses a **key distribution center** (KDC), with authentication-service and ticket-granting-service roles. These roles need not map one-to-one to physical machines.

Centralizing authentication can reduce duplicated passwords and improve policy enforcement, but it concentrates availability and signing authority. An IdP outage can block new logins while existing application sessions continue. An IdP compromise can produce trusted-looking proofs, subject to each application's enrollment and authorization rules. Design both the blast radius and the permitted degraded behavior; SSO is not inherently safer or less safe merely because there is one central component.

## SAML starts with configured trust

SAML 2.0 is a family of XML assertions, protocols, bindings, and profiles. Its Web Browser SSO profile is the focus here. Read the [OASIS technical overview](https://docs.oasis-open.org/security/saml/Post2.0/sstc-saml-tech-overview-2.0.html) for how those pieces fit, then the relevant core/profile/binding specifications for the integration contract. Describing every SAML use as browser redirects would exclude other profiles and uses.

Before accepting a customer's login, the SP needs trusted configuration: the IdP entity ID, expected endpoints, accepted signing keys/metadata, the SP entity ID, and allowed assertion-consumer-service (ACS) endpoints. An XML document with a certificate inside it does not establish trust in that certificate. Metadata can be distributed manually or through a governed federation; XML versus JSON does not determine whether trust is automatic.

In a multi-tenant SaaS application, bind that configuration to the intended customer tenant. Do not select an arbitrary IdP URL from a browser field and then treat its claims as company authority. A domain hint can help routing, but an email suffix is not proof of tenant membership. Changes to IdP configuration are high-authority administration operations and need stronger controls than editing an ordinary profile field.

A SAML assertion can carry authentication, attribute, or authorization-decision statements. A browser SSO integration often consumes an authentication statement and selected attributes, then applies its own policy. The assertion says that an issuer vouches for a subject under specified conditions; it does not prove the person is generally trustworthy or grant an `admin` role merely because an arbitrary attribute is named `role`.

## Follow the SP-initiated browser transaction

Suppose a person opens the SP without an application session. The SP creates an `AuthnRequest`, remembers its request ID and browser/tenant context, and sends the browser to the configured IdP. With the HTTP-Redirect binding, the XML request is DEFLATE-compressed, Base64-encoded, and URL-encoded into the request parameters according to the binding. A binding signature has its own construction; it is not interchangeable with an enveloped XML signature.

The IdP authenticates the person or reuses an acceptable IdP session. Its policy may require recent authentication or a stronger method. The IdP then returns a response through the configured browser binding, often an auto-submitted HTTP-POST form to the ACS. This is a profile/binding choice, not a universal law that SAML responses are always too large for all URLs. The SP validates the response and assertion before establishing a separate local session.

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Service provider
    participant I as Trusted identity provider
    B->>S: Open protected application
    S->>S: Store request, browser, tenant, and expiry
    S-->>B: Redirect with AuthnRequest
    B->>I: Deliver configured SSO request
    I->>I: Authenticate or reuse allowed IdP session
    I-->>B: Form carrying SAMLResponse
    B->>S: POST to registered ACS
    S->>S: Verify signed object and all profile bindings
    S->>S: Consume request and replay state, then check account
    S-->>B: Establish local application session
```

The important verification conditions are connected rather than interchangeable:

- **Trust and signed-object selection:** accept an allowed algorithm and configured issuer key, and read claims from the object actually verified.
- **Request and browser context:** match the expected request and consume it under a bounded transaction; validate RelayState according to its own binding and redirect policy.
- **Recipient and audience:** verify the relevant response destination, bearer recipient, and audience restrictions against the intended ACS/SP.
- **Time and subject confirmation:** enforce assertion/confirmation validity, accepted clock skew, and the required bearer or other confirmation method.
- **Replay and account policy:** atomically reject repeated proofs under the defined authority, then enforce the current tenant/account and local authorization rules.

`InResponseTo` alone is not a replay database. Two requests can present the same matching assertion unless the request/assertion state is consumed correctly. Short validity reduces the reuse period but does not make two uses within that period impossible. If multiple workers accept assertions, their replay authority must preserve the intended one-use rule across workers and restarts.

IdP-initiated SSO can deliver an unsolicited response without an SP-created request. That loses the normal correlation boundary and needs explicit support and compensating policy; it should not be accidentally accepted as if a matching request existed. Federation changes the source of an identity result, not the need to bind it to a safe application journey.

## A valid XML signature is necessary evidence, not the whole decision

An XML signature covers referenced data after defined transforms and canonicalization. It does not necessarily cover every node in the HTTP message or envelope. **Signature wrapping** exploits a mismatch between the element verified and the element the application later reads. A valid signed assertion can coexist with a malicious unsigned assertion if the parser accepts an unexpected structure and claim extraction selects the wrong one.

Use a maintained SAML implementation with an explicit accepted profile, restricted XML parsing, structural validation, unique IDs, algorithm rules, and safe signed-object selection. Disabling external entities is necessary for a different class of XML problems; it does not by itself solve signature wrapping. Likewise, a signature library alone is not a complete SAML service provider. [OWASP's SAML guidance](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html) connects the profile validation and XML attack surfaces.

The [signed-assertion contract](examples/saml_assertion_contract.py) uses SignXML 5.2.0 with an ephemeral signing key and a configured certificate. It reads the subject only from the verifier's returned `signed_xml`, never a second arbitrary search across the original message. Its **14 checks** include correct verification, wrong issuer/audience/recipient/request, expiry and future validity, an untrusted signing certificate, changed subject, multiple-assertion wrapping shape, duplicate IDs, envelope destination, and local replay behavior.

The first positive test exposed canonicalization context: signing an assertion and later adding an envelope namespace affected inclusive canonicalization. The fixture now explicitly uses exclusive canonicalization and retains real signature validation. This demonstrates a reason to keep XML transforms and parsing inside a well-defined implementation; ignoring a failed signature is not a repair.

The fixture is deliberately a restricted signed-assertion profile. It does not implement full SAML response/status/schema validation, metadata, binding signatures, browser correlation, encrypted assertions, or durable distributed replay. It even demonstrates that independent in-memory replay sets accept the same proof. Use it to study refusal boundaries, then implement an actual application through a maintained SAML stack configured against the chosen profile.

A signing certificate and a TLS certificate also have different trust roles. Many SAML integrations trust an explicitly configured signing key rather than performing ordinary web-PKI validation of every assertion certificate. Expiry behavior therefore depends on the implementation and metadata policy; the earlier “every SP stops exactly at certificate expiry” rule was too broad. Plan signing-key rollover: distribute a new trusted key before use, confirm consumers have it, switch issuance, and retire the old key according to the accepted-proof lifetime and compromise policy. Keep issuer-key overlap controlled rather than accepting any embedded certificate.

## Kerberos proves possession through tickets and session keys

Kerberos addresses network authentication with configured realm trust. Its modern base specification, [RFC 4120](https://www.rfc-editor.org/rfc/rfc4120.html), was published in **July 2005**, not 2003. The 1988 work by Steiner, Neuman, and Schiller explains the earlier design roots; subsequent specifications extend encryption, preauthentication, transport, and deployment behavior. An old book cannot establish today's accepted encryption configuration.

The client first obtains initial credentials through the authentication service. In the password-based case, the client uses a long-term key derived from the password; other preauthentication methods, including public-key approaches, also exist. The KDC returns a ticket-granting ticket (TGT) protected for the ticket-granting service and a reply that lets the client obtain the associated session key under the selected mechanism. The client cannot simply alter the TGT's contents because it is protected under the service's key.

To reach a particular service, the client presents the TGT and an authenticator to the ticket-granting service. It receives a service ticket and a client/service session key. It then presents the service ticket plus a fresh authenticator to the named service. Where mutual authentication is requested, the service returns the appropriate authenticated reply, demonstrating possession of the session key. The service still decides what the authenticated principal may do.

| Exchange | What becomes available | Important boundary |
|---|---|---|
| AS exchange | Initial credentials, often including a TGT | The chosen preauthentication and reply-key protection determine what was proven |
| TGS exchange | Ticket and session key for the requested service principal | A TGT is not itself a ticket accepted by every application service |
| Application exchange | Authentication to the intended service, optionally mutual | Ticket lifetime, authenticator freshness, replay handling, and server identity matter |

“The password is not sent as a plaintext protocol field” does not mean weak passwords cannot be guessed offline. RFC 4120 explicitly says password-guessing attacks are not solved by Kerberos. Encrypted timestamp preauthentication avoids some unauthenticated credential acquisition, but captured password-derived material can still support guessing under the relevant method and encryption type. Avoid the former claim that preauthentication eliminates offline brute force.

Service principal names identify the intended service, and keytabs or equivalent service-key storage let that service process its tickets. In Active Directory, domain controllers provide KDC roles alongside other directory services. LDAP, DNS, group policy, and Kerberos are different parts of that product, not synonyms. Multiple KDCs/DCs improve availability, but existing tickets can also remain usable while new issuance is unavailable; an outage does not instantly invalidate every application session.

Clock synchronization matters because tickets and authenticators have time conditions. Exact skew is configuration-dependent, so a commonly configured five-minute allowance is not a universal protocol constant. Service naming, key versions, encryption policy, DNS assumptions, and clock state all belong in diagnosis. SPNEGO negotiates authentication mechanisms; it is not a tunnel that magically supplies KDC reachability. Kerberos is not forbidden on the Internet, but deploying it across networks requires deliberate reachability, trust, naming, and endpoint policy.

Delegation allows a service to act in a user's context under configured constraints. Unconstrained delegation increases the consequences of service compromise; constrained and resource-based designs also need precise trust and configuration review. Theft of privileged KDC/service key material can enable forged tickets. A golden-ticket incident is a key-compromise and directory-recovery problem, not a reason to prescribe an unqualified “rotate twice now” command. Coordinate supported recovery, replication, credential containment, and service impact through the current platform procedure.

## LDAP provides directory operations and authentication mechanisms

LDAP's directory information tree contains entries identified by distinguished names (DNs), with schemas defining their attributes. For example, `uid=alice,ou=People,dc=example,dc=test` is a DN; `mail=alice@example.test` is an attribute value that can be searched. DN syntax and search-filter syntax have different escaping rules. Concatenating an untrusted username into a filter can change the query rather than search for that exact person.

LDAP supports Bind operations, including simple and SASL mechanisms, so “LDAP is not an authentication protocol” obscures part of the standard. A directory product can also participate in a larger authentication architecture. [RFC 4513](https://www.rfc-editor.org/rfc/rfc4513.html) defines LDAP authentication methods and security mechanisms; [RFC 4515](https://www.rfc-editor.org/rfc/rfc4515.html) defines filter syntax and escaping.

A common password-checking adapter uses an authenticated, least-privileged service connection to search a fixed base for exactly one permitted entry, then uses a separate connection to attempt the user's bind. It must fail on zero or multiple results, reject an empty supplied password, check operation results, and avoid reusing a user's bind identity on a shared service connection. A successful empty-password **unauthenticated bind** is not proof of the user's password; RFC 4513 explicitly warns about this trap.

Before a simple name/password bind, establish a protected channel with verified server identity. Direct TLS and successful StartTLS are possible approaches; if StartTLS fails, do not silently continue without the required protection. Port 389 does not inherently mean plaintext for the rest of a negotiated connection, and merely setting an “SSL” option does not establish a correct trust/name policy.

The following complete text-filter helper illustrates the distinction between a literal value and LDAP query syntax:

```python
from federation_lifecycle_lab import escape_filter

supplied = "alice*)(uid=*)"
query = "(mail=" + escape_filter(supplied) + ")"
assert query == r"(mail=alice\2a\29\28uid=\2a\29)"
```

The helper implements escaping for text assertion values and is tested against metacharacters, NUL, and ordinary Unicode. It is not a directory client, a DN encoder, or a TLS test. A deployed adapter should use its maintained LDAP library's supported filter handling, explicit TLS verification, timeouts, size limits, least-privileged search scope, and tested failure behavior. Group attributes returned by a directory still need an application mapping and freshness contract; `memberOf` alone does not establish a universal effective-permission algorithm.

## Federation distributes trust, not merely metadata URLs

Ordinary OIDC discovery describes the endpoints and keys of an issuer already selected under a trust policy. Dynamic client registration supplies another protocol operation. Neither means “trust any issuer that returns plausible JSON.” [Auth Oauth2 Oidc](auth-oauth2-oidc.md) explains issuer mix-up and transaction binding at the client boundary.

[OpenID Federation 1.0](https://openid.net/specs/openid-federation-1_0.html) reached **Final on February 17, 2026**. It defines signed entity statements, trust chains to configured trust anchors, metadata policies, and related federation operations. It is not simply OIDC discovery renamed, nor a promise of trust without administration. A relying party needs to know its accepted anchors, validate the chain and policy, and deal with expiry, rollover, and availability under the actual deployment.

SAML federations can similarly distribute governed metadata through aggregations or bilateral relationships. A hub/aggregate reduces pairwise metadata management but concentrates operational trust; a bilateral mesh has different administration and scaling costs. Federation can cross organizational boundaries, but its definition does not require a border crossing. Eduroam is a useful cross-organization identity example, yet its access federation is based on the relevant EAP/RADIUS architecture, not evidence that it uses browser SAML SSO.

The assurance of the resulting assertion depends on the issuer's authentication and the federation's policy. [NIST SP 800-63C-4](https://pages.nist.gov/800-63-4/sp800-63c.html) addresses federation and assertions; its federation assurance concepts are separate from the authenticator assurance levels in 800-63B-4. A claim about an authentication method must be interpreted under a configured context contract. An unfamiliar `acr` value or SAML authentication-context string does not automatically satisfy a requested assurance policy.

## SCIM connects employment changes to application state

SCIM 2.0 separates its [core schema, RFC 7643](https://www.rfc-editor.org/rfc/rfc7643.html), from the [protocol, RFC 7644](https://www.rfc-editor.org/rfc/rfc7644.html). It exchanges users, groups, and supported extensions through defined HTTP operations. A provisioning client may be part of an IdP product, but SCIM does not require HR changes to propagate instantly or guarantee that every service implements every resource operation.

The service provider assigns its resource `id`. The client may supply `externalId`, which is scoped to the provisioning domain. Keep an authenticated source and tenant around that value; employee `42` from one customer's connector is not employee `42` from every other connector. An email address is mutable and can be reassigned, so matching two records by email is not sufficient proof that their accounts should be merged.

The `active` attribute represents administrative status, with its definitive meaning specified by the service provider. A typical `false` means suspension. Define whether suspension blocks new login, existing sessions, API tokens, background jobs, group memberships, and eventual reactivation. Do not infer deletion of data or instant credential revocation from the JSON boolean alone. Also distinguish `false` from a missing value or the string `"false"`.

```mermaid
flowchart LR
    H[Authoritative employment change] --> Q[Provisioning delivery and retry]
    Q --> V[Authenticated tenant/source mapping]
    V --> D[Versioned local account update]
    D --> N[Refuse new login]
    D --> S[Contain local sessions]
    D --> T[Handle tokens, jobs, and policy caches]
    S --> R[Verify revocation objective]
    T --> R
```

SCIM supports conditional resource operations where the provider supports versioning/ETags, plus structured PATCH operations. Discover supported features and enforce their actual semantics. Conditional updates can prevent a stale writer from undoing a newer suspension; they do not establish HR event ordering by themselves. A connector must reconcile retries, lost acknowledgements, conflicting updates, and the authority allowed to reactivate an account.

The [local lifecycle model](examples/federation_lifecycle_lab.py) keys people by `(tenant, source, source_id)`, keeps an optimistic version, and atomically suspends an account while removing its local sessions. Login assumes a protocol adapter has already verified the proof, then consults current account state. It never treats a new login as permission to recreate or reactivate a disabled account. Its [16 tests](examples/test_federation_lifecycle_lab.py) cover source/tenant isolation, email changes, stale versus current updates, one concurrent version winner, restart persistence, and LDAP text-filter escaping.

This is not a SCIM HTTP server or a claim that real products expose the same version field. It demonstrates the underlying invariant. An application that caches `active=true`, validates old offline tokens, or delegates long-running work can retain authority after this local transaction. Measure that end-to-end interval and give it a revocation objective. [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md), [Auth Authorization Models](auth-authorization-models.md), and [Distributed Systems Cap Consistency](../architecture/distributed-systems-cap-consistency.md) explain why a local write and globally fresh authorization are different guarantees.

## Deployment choices follow integration and operating requirements

Use the protocols the relying applications and customer policies actually support. OIDC authorization code with PKCE and an external user agent often fits new native clients; a broker can federate upstream to SAML without embedding an IdP password page in a WebView. SAML remains an appropriate supported customer integration when its profile and implementation meet requirements. JWT compactness alone is not the main reason to select a native flow.

For existing Windows/domain services, inventory Kerberos, directory, service-key, device-management, and DNS dependencies before changing the IdP. Replacing a SaaS login page does not replace a KDC or migrate local service principals. A staged coexistence design can keep internal dependencies while moving web federation. Neither a universal “keep AD forever” rule nor an arbitrary company-size cutoff is a useful architecture decision.

Compare managed IdPs and self-hosted systems through actual requirements: accepted protocols, provisioning and group mapping, phishing-resistant policy, key rollover, tenant isolation, audit export, recovery controls, residency, operational staffing, and cost under the intended contract. [Keycloak's application-security overview](https://www.keycloak.org/securing-apps/overview) is one primary implementation reference; Microsoft Entra ID, Okta/Auth0, Google, and Ping have their own product and edition boundaries. Do not replace that analysis with unsupported `$$$` rankings or a stale connector count. Self-hosted software still has upgrade, backup, availability, and incident-response costs.

SSO also does not force a single global logout primitive. Local application logout, IdP logout, and federated session notifications have different reach. Browser restrictions, unreachable consumers, cached authority, and already admitted operations affect completion. Define what the button promises and how failed notifications are recovered. Short sessions can bound some exposure but do not make a missed revocation event disappear.

## Diagnose the boundary that failed

Capture a correlation ID and sanitized reasons across the transaction, while excluding raw assertions, session cookies, and private keys. For SAML, separate trust-key/algorithm failure from request, recipient, audience, time, and account-state rejection. For OIDC, distinguish discovery/issuer selection, code exchange, ID-token verification, and local membership. For Kerberos, inspect service names, key versions, encryption policy, clock state, and credential cache lifetime. For LDAP, distinguish TLS establishment, service bind, search cardinality, and user bind.

Operational tests should include signing-key overlap and retirement, stale metadata, missing claims, duplicate delivery, replay across workers, account suspension during login, and recovery while the IdP is unavailable. Some tests need a real IdP or directory environment; the local fixtures here establish only their named boundaries. Avoid “all green” dashboards that merely confirm an HTTP endpoint responds while authentication is failing.

1. A signed assertion has the right issuer and subject but the wrong audience. Explain why accepting it would confuse authority intended for another service.
2. An SP verifies one XML element and reads a different element's subject. Explain why the valid signature cannot rescue that processing path.
3. An employee is suspended by SCIM and an old login assertion arrives. Trace which authoritative state should prevent reactivation, then identify where existing sessions can still survive.
4. Kerberos preauthentication is enabled. Explain why “the password never travels in plaintext” and “offline guessing is impossible” are different claims.
5. An application discovers endpoints from an unknown issuer. Explain what discovery established, what trust is still missing, and how a configured federation trust anchor changes the problem.

The primary reading route is OASIS's overview followed by the selected SAML profile and binding, RFC 4120's architecture and security considerations, RFC 4513/4515 for directory authentication and filter semantics, and RFC 7643/7644 for lifecycle resources and operations. [Tim Howes, Mark Smith, and Gordon Good's LDAP book](https://www.informit.com/store/understanding-and-deploying-ldap-directory-services-9780672323164) supplies historical directory design context; it cannot establish current TLS or product defaults. Pair the architectural roots with current implementation documentation and execution evidence. Continue through [Auth Api Service Patterns](auth-api-service-patterns.md) for workload identity and [Database Design Optimization](../databases/database-design-optimization.md) for the persistent constraints that make identity lifecycle rules survive concurrent requests.
