---
title: "Authentication and Authorization: A Learning Map"
created: 2025-11-24
modified: 2026-10-28
type: overview
status: published
confidence: high
lang: en
tags:
  - topic/security
  - type/overview
  - level/intermediate
related:
  - "auth-sessions-jwt-tokens.md"
  - "auth-oauth2-oidc.md"
  - "auth-authorization-models.md"
  - "auth-passwordless-mfa.md"
  - "auth-enterprise-sso.md"
  - "auth-api-service-patterns.md"
  - "web-security-owasp.md"
  - "security-fundamentals.md"
  - "../architecture/api-design.md"
prerequisites:
  - "security-fundamentals.md"
reading_time: 12
difficulty: 4
---

# Authentication and Authorization: A Learning Map

Alice signs in to a document service and changes the document ID in a request. The service verifies her session correctly, then returns Bob's private document. Authentication succeeded; object authorization failed. Adding a stronger login method would not repair that resource check.

Authentication establishes evidence about a claimed identity, such as control of an authenticator associated with an account. It does not necessarily establish a person's legal name or prove that the current device is uncompromised. Authorization decides whether a principal may perform an action on a resource under the applicable policy and context. Public anonymous reads can also be authorized; a policy need not require every reader to sign in.

Read [Security Fundamentals](security-fundamentals.md) for trust boundaries and least privilege, and [Api Design](../architecture/api-design.md) for how a request reaches a service. Then use this map to connect identity proof, session continuity, delegation, and object access. They interact, but each has a different job and a different failure case.

## Follow one request through its trust boundaries

A login method might verify a password, a passkey assertion, or a trusted identity-provider response. The application maps that result to its own account. Later requests present a session credential or access token. The receiving service validates the artifact for its intended use, constructs a principal, loads the relevant resource and current policy data, then enforces a decision at the operation that reads or changes protected state.

```mermaid
flowchart LR
    A[Authenticator or trusted identity-provider response] --> V[Validate proof and account binding]
    V --> S[Establish session or delegated access]
    S --> T[Validate subsequent request credential]
    T --> P[Principal and trusted context]
    P --> Z[Authorize action on this resource]
    Z -->|Permit| D[Read or mutate protected state]
    Z -->|Deny| R[Refuse without protected effect]
```

The principal's identifier must retain its namespace. In a federation, the same `sub` string from two issuers can identify different accounts; use the validated issuer/subject pair or a safely provisioned internal identity. Tenant membership, account suspension, and role assignment come from an authoritative source. A JSON field saying `"role":"admin"` does not become trusted because it arrived beside a valid session cookie.

The resource has a namespace too. Checking “may edit documents” does not establish “may edit this document in this tenant.” A gateway check can provide one boundary, while the service that owns the document still enforces object and action scope. See [Auth Authorization Models](auth-authorization-models.md) for tested examples of cross-tenant denial and a database mutation that includes the current permission condition.

## Keep four design axes separate

Many comparisons put sessions, JWT, OAuth, and passkeys in one table as if they were substitutes. They answer different questions.

| Axis | Examples | What the choice determines |
|---|---|---|
| Identity proof | Password, WebAuthn/passkey, trusted OIDC sign-in | How an account claim is authenticated |
| Continuity or delegation protocol | Application session, OAuth authorization grant | How later access is established and renewed |
| Credential representation | Opaque reference, signed JWT, encrypted JWT | What a recipient must validate or look up |
| Transport and storage | Cookie, Authorization header, platform-protected storage | How the artifact travels and which exposure paths apply |

A session identifier is often an opaque token carried in a cookie. An opaque access token can travel in an Authorization header. A JWT can also travel in a cookie. Cookie attachment and browser JavaScript access therefore determine CSRF and theft behavior more directly than the token's text format. [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) develops these combinations with actual browser and token-library exercises.

OAuth defines delegated access, while OpenID Connect defines an identity layer over OAuth. An OIDC ID token is intended for the client under its validation rules; it is not automatically an API access token. OAuth access tokens need not use JWT. A passkey can authenticate a user before the application creates an ordinary session. None of these mechanisms independently grants access to every resource in the application.

## A route from first principles to system design

| Stage | Read | What you should be able to explain afterward |
|---|---|---|
| Request continuity | [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) | Session state, cookie boundaries, signed/encrypted artifacts, validation, renewal, logout, and freshness |
| Resource access | [Auth Authorization Models](auth-authorization-models.md) | Tenant-scoped roles, attributes, sharing relationships, explicit policy combination, and enforcement |
| Account authenticators | [Auth Passwordless Mfa](auth-passwordless-mfa.md) | Password verification, MFA, passkeys, enrollment, and recovery risks |
| Delegation and sign-in federation | [Auth Oauth2 Oidc](auth-oauth2-oidc.md) | Authorization Code with PKCE, redirect/callback binding, client versus API tokens, and proof of possession |
| Organization federation | [Auth Enterprise Sso](auth-enterprise-sso.md) | Identity-provider integration, SAML/OIDC lifecycle, provisioning, and separate application sessions |
| Service identity | [Auth Api Service Patterns](auth-api-service-patterns.md) | API credentials, mTLS, workload identity, signatures, and constrained service authority |

This order is not a claim that stronger systems require successively newer models. A small server-rendered application can use a well-managed session and explicit resource checks. A collaborative application may benefit from relationship-based sharing early. A service integrating enterprise identity needs federation regardless of its user count. Select the route by the operation and threat model, rather than a number of services or a seniority label.

For a browser application with a backend, start with the backend's session and CSRF boundary before deciding whether browser JavaScript needs provider tokens at all. For a native client, study the authorization redirect and credential-storage lifecycle alongside the backend's validation. For machine access, distinguish authenticating the workload from the workload's permitted actions and any user authority it carries. For collaboration, model sharing and revocation before adding an organization-wide “admin” shortcut.

## Models describe policy, not a ladder of maturity

An access matrix relates subjects, objects, and permissions. An ACL commonly stores permissions with an object; capabilities carry protected authority to an object or operation. DAC and MAC concern who controls or constrains policy changes, while RBAC organizes permissions through roles. Attribute-based policies evaluate subject, resource, action, and environment facts; relationship-based policies express defined connections such as membership, ownership, and sharing.

These categories overlap, so a tenant-scoped editor role can combine with a document-sharing relationship and a suspension condition. ReBAC is not simply a subclass of ABAC that every product must adopt, and a capability is more than an ordinary editable list of permissions. [Auth Authorization Models](auth-authorization-models.md) explains the mechanisms and their counterexamples instead of ranking them by unsupported speed or scalability scores.

The historical foundations remain useful when read for their scope. Lampson's protection work provides the matrix vocabulary. Ferraiolo and Kuhn's RBAC work and the later RBAC family describe role assignment, activation, hierarchy, and constraints. [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final) gives an ABAC definition and considerations. The 2019 [Zanzibar paper](https://www.usenix.org/conference/atc19/presentation/pang) describes a particular global relationship-authorization system and consistency design; it did not invent all relationship-based access control.

Saltzer and Schroeder's [protection principles](https://web.mit.edu/Saltzer/www/publications/protection/Basic.html) connect these choices. Least privilege limits authority to the task. Fail-safe defaults require a positive reason to permit. Complete mediation requires protected accesses to be checked under the applicable authority; it does not mean every cache is forbidden. A cache needs a key, freshness, invalidation, and revocation contract that preserves the intended check.

## Revocation is an end-to-end freshness question

Deleting an authoritative session record prevents later lookups from accepting it, but a replica, cached decision, already admitted operation, or long-lived connection can retain older authority. A locally verified JWT can remain acceptable until expiration unless the recipient also checks current state. A deny-list, account epoch, introspection, or session binding can add such a check, at the cost of state and its availability/freshness rules.

The useful question is therefore: after a revocation is acknowledged, which protected operations can still succeed, for how long, and under what assumptions? State that separately for an application session, a refresh-token family, an access token, and a policy cache. Revoking refresh credentials does not automatically retract an already issued access token. A sender-constrained token limits use by a thief lacking the bound key; it does not revoke the credential merely by being sender-constrained.

Separate account recovery from routine renewal. A stolen session may require reauthentication and session invalidation. A lost passkey may require another enrolled authenticator or a recovery procedure. A compromised signing key affects every token accepted under it. These events need different containment and audit paths; one “logout” button cannot be assumed to solve them all.

## Browser and mobile claims need their own evidence

`HttpOnly` prevents ordinary page JavaScript from reading that cookie value. It does not stop same-origin script from making authenticated requests or reading page data. SameSite concerns **sites**, not identical origins; a different port or sibling host can matter differently to cookie attachment, origin checks, and CORS. The browser exercise in [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) demonstrates those distinctions.

On native platforms, Android Keystore protects cryptographic keys and can restrict their use; it is not a container for arbitrary bearer-token strings. Hardware backing and StrongBox availability depend on the device and key configuration. A protected key may still be usable by a compromised application under its permissions. Apple's Keychain protects credential items with defined accessibility and synchronization classes; describing every token as simply “inside the Secure Enclave” hides that architecture.

Choose storage to fit foreground/background access, backup and restore, device migration, user authentication, and recovery requirements. [Android's Keystore documentation](https://developer.android.com/privacy-and-security/keystore) and [Apple's Keychain protection guide](https://support.apple.com/guide/security/keychain-data-protection-secb0694df1a/web) establish those boundaries. The old unconditional recommendation for `EncryptedSharedPreferences` is also dated: its [current reference](https://developer.android.com/reference/androidx/security/crypto/EncryptedSharedPreferences) marks it deprecated in security-crypto 1.1.0. That deprecation does not make plaintext bearer storage appropriate.

Biometric unlocking on a device and remote account authentication are separate steps. A biometric gate can authorize use of a key, while a server verifies a fresh bound proof. App or device attestation is another signal, not a substitute for user authentication or resource authorization. Passkey phishing resistance comes from the protocol's relying-party and origin binding under correct validation; it does not make session theft or recovery abuse impossible.

## Use current standards at the boundary they define

[NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html) addresses authentication and authenticator management, including assurance and phishing resistance. Password-storage implementation guidance and a protocol's token-validation rules are separate sources. Do not attribute a particular password-hashing recommendation to NIST without checking that actual requirement.

[OAuth Security BCP, RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html), supplies current OAuth security guidance. The [OAuth 2.1 work](https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/) was still draft `draft-ietf-oauth-v2-1-16` when checked on October 28, 2026. Treat draft status and deployed provider capabilities as dated facts. [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html) supplies the identity-token rules, while [JWT BCP, RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html), addresses validation hazards across JWT uses.

For longer explanations, Justin Richer and Antonio Sanso's [*OAuth 2 in Action*](https://www.manning.com/books/oauth-2-in-action) develops protocol roles and flows; pair it with the later security BCP. Neil Madden's [*API Security in Action*](https://www.manning.com/books/api-security-in-action) connects credentials, authorization, and API design. Neither book establishes the latest SDK or draft version. Use primary specifications and the actual implementation's documentation for those details.

## Check your understanding

1. A valid token contains `scope=documents:read`. Which checks still stand between it and a private document? Include token purpose, tenant, object, current membership, and the resource's sharing rules.
2. A signed token is copied from a browser variable. Explain why its signature prevents alteration but does not prevent a bearer thief from using the original.
3. An employee's role is removed. Trace the remaining authority through a session cache, access token, policy cache, and an operation already in progress. State a revocation objective for each.
4. A product uses passkeys and then stores a session credential in an insecure location. Explain which threat the passkey addressed and which threat remains.
5. Compare account role, document ownership, and approval history. Explain why knowing the current role alone cannot prove that a person did not create the payment they are approving.

This map and all six linked identity deep dives—[Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md), [Auth Authorization Models](auth-authorization-models.md), [Auth Oauth2 Oidc](auth-oauth2-oidc.md), [Auth Api Service Patterns](auth-api-service-patterns.md), [Auth Passwordless Mfa](auth-passwordless-mfa.md), and [Auth Enterprise Sso](auth-enterprise-sso.md)—were substantively reviewed on October 28, 2026. Their examples distinguish model, library, browser, and protocol evidence; follow the individual verification boundaries and dated primary sources.
