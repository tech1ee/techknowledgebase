---
title: "OAuth and OpenID Connect: Delegation, Login, and Bound Requests"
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
  - "auth-authorization-models.md"
  - "auth-api-service-patterns.md"
  - "auth-enterprise-sso.md"
prerequisites:
  - "authentication-authorization.md"
  - "auth-sessions-jwt-tokens.md"
reading_time: 45
difficulty: 7
---

# OAuth and OpenID Connect: Delegation, Login, and Bound Requests

A photo-printing application wants to read selected photographs from a storage service. The user should authorize that limited access without handing the printer the storage account's password. OAuth supplies a framework for establishing the grant and issuing access credentials. The storage API still decides whether a particular photograph and operation fall within that authority.

A different application wants to sign a user in through an identity provider. OpenID Connect adds an identity layer over OAuth, including an ID token intended for the client and rules for validating that response. An access token, an ID token, an authorization code, and a proof-of-possession JWT serve different recipients and purposes; treating them as interchangeable strings creates substitution vulnerabilities.

Read [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) first for artifact validation, renewal, browser storage, and revocation. [Auth Authorization Models](auth-authorization-models.md) covers the object checks that remain after a token is accepted. Here the main question is how each message remains bound to the intended client, transaction, issuer, recipient, and request.

## Protocol roles and trust configuration

The **client** requests access. The **authorization server** establishes the grant and issues tokens. The **resource server** exposes the protected API. The **resource owner** can be the user who authorizes access, although not every grant involves an interactive end user. One organization can operate several roles; the protocol distinctions still matter.

A client ID identifies a registered client; it is generally not a secret. A public client cannot rely on a distributed static secret to prove its identity. A native application's bundled secret or a browser application's JavaScript constant is observable by its users. A confidential client has an appropriate means to keep and use its authentication credentials under its deployment model. Depending on the server, that can involve a secret, a client assertion, or mTLS rather than only `client_secret`.

Establish the issuer and client configuration from trusted application policy. Discovery under [RFC 8414](https://www.rfc-editor.org/rfc/rfc8414.html) or OIDC discovery can supply endpoint metadata, but the discovered issuer must match the expected issuer under the protocol rules. Do not decode an untrusted token and follow any issuer or key URL it supplies. Bound network fetching, redirects, key refresh, and metadata caching.

| Artifact | Intended use | A common incorrect use |
|---|---|---|
| Authorization code | Short-lived, one-use exchange under its bindings | Treat it as a reusable API credential |
| Access token | Access at its intended resource server under the grant | Treat any accepted token as a login assertion for any client |
| ID token | Authentication result for the intended OIDC client | Send it as a substitute access token to an unrelated API |
| Refresh token | Renewal at the authorization server under client/grant rules | Send it to every resource server |
| DPoP proof | Evidence of a bound key for a specific protocol request | Treat it as complete application authorization or a body signature |

OAuth does not mandate JWT access tokens. An opaque token can be resolved by its authority; a signed JWT can be locally validated under a profile. The representation does not by itself define the grant, recipient, scope, or freshness. Those contracts are established by the protocol and deployment.

## Authorization Code with PKCE

For an interactive application, Authorization Code with PKCE is the usual starting point. The client first creates a private transaction containing a fresh code verifier, the expected issuer, registered redirect URI, client ID, and its chosen response-binding values. It sends the browser or external user agent to the authorization endpoint. The server authenticates and authorizes according to its own policy, then returns a code through the registered redirect.

```mermaid
sequenceDiagram
    participant U as User agent
    participant C as Client
    participant A as Authorization server
    participant R as Resource API
    C->>C: Store transaction, verifier, state, and nonce
    C->>U: Authorization URL with S256 challenge
    U->>A: Authenticate and authorize requested access
    A-->>U: Redirect with code and response bindings
    U->>C: Deliver callback to registered redirect
    C->>C: Validate expected transaction and issuer
    C->>A: Exchange code with verifier and client binding
    A-->>C: Access token and applicable OIDC response
    C->>C: Validate token response and identity result
    C->>R: Present access credential for this API
```

The two-step design limits what the front-channel response carries and lets the token endpoint enforce code bindings. It is not safe merely because a diagram labels one arrow “back-channel.” A server-side client can keep the exchange on its backend; a public native or browser client can perform its own direct token request under the supported protocol. It is therefore incorrect to say that codes are always exchanged between two backend servers or that a code is always unusable without a client secret.

The authorization server binds the code to the client and the relevant redirect and PKCE information, enforces its lifetime and one-use rules, and validates client authentication where required. The token request uses the defined form-encoded parameters. An error such as `invalid_grant` is an explicit protocol response, not necessarily a 403. Do not retry a failed exchange blindly: the code may have been consumed before its response was lost.

### Redirect registration is exact, with defined exceptions

Register the intended redirect URI and compare it under the applicable specification. Prefix matching can accept `https://app.example.attacker.invalid/callback`; a broad wildcard or an open redirect can expose the response. A registered URI may legitimately contain fixed query components, so “no query parameters ever” is not the rule either.

[Native-app BCP, RFC 8252](https://www.rfc-editor.org/rfc/rfc8252.html), defines patterns including claimed HTTPS redirects, private-use schemes, and loopback redirects, with a specific loopback-port exception. A blanket ban on localhost would break a legitimate native-client pattern. Conversely, accepting an arbitrary user-supplied server-side URL for discovery or another fetch creates a separate SSRF concern. A browser redirect and a server-side network fetch must not be diagnosed as the same operation.

For native applications, use the external user-agent pattern and a suitable redirect binding rather than a generic embedded login view that can observe the provider's credentials. Platform association and callback routing still need validation. PKCE helps with code interception; it does not fix a compromised client process or establish that a user intended an unrelated action.

### PKCE binds authorization to the later exchange

The client generates a fresh verifier using the permitted high-entropy syntax and derives an S256 challenge:

$$
\mathrm{challenge}=\mathrm{BASE64URL}_{\mathrm{no\ padding}}(\mathrm{SHA256}(\mathrm{ASCII}(verifier))).
$$

The authorization request contains the challenge and method. The token request contains the verifier. The server recomputes and compares the challenge under the code's stored transaction. A code copied without the verifier cannot be exchanged under that binding. The challenge does not authenticate a static client identity or grant authority by itself.

[RFC 7636](https://www.rfc-editor.org/rfc/rfc7636.html) defines verifier syntax and the S256 method. Thirty-two random bytes encoded as unpadded base64url provide a typical 43-character verifier. A padded Base64 value containing `=` is not automatically a valid verifier. Keep the verifier private for the transaction's lifetime; securely retaining bounded transaction state through a native process restart is different from declaring it must only ever exist in RAM.

```python
from delegation_state_lab import challenge

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
assert challenge(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
```

This runs with `300-systems/security/examples` on `PYTHONPATH` and matches the specification's known example. The [model](examples/delegation_state_lab.py) also rejects invalid alphabet and length. Use the client library's supported generator in an application instead of adapting a platform Base64 example without checking its exact output.

## State, nonce, and issuer have different jobs

A response-binding value must refer to the correct pending transaction and browser/session context. A random `state` stored globally without that binding can still be applied to the wrong session. Do not use a single mutable pending record for every tab, and do not put an unchecked post-login redirect or sensitive account data into state.

An OIDC `nonce`, when sent, must be checked against the expected transaction in the ID token. It is not equivalent to the OAuth state parameter: it binds the identity response, while state is returned in the authorization response. The exact requirement depends on the flow/profile; code-flow alternatives and PKCE-based CSRF protection have defined preconditions. The exercise deliberately uses and checks state, nonce, and PKCE together so none is silently assumed to replace another.

In a multi-issuer client, bind the issuer before exchanging the code. Under [RFC 9207](https://www.rfc-editor.org/rfc/rfc9207.html), the response identifies its issuer so the client can refuse a mix-up before sending the code to a token endpoint. Sending a code or verifier to an endpoint selected from an attacker-controlled callback can cross the trust boundary before later token validation has a chance to refuse it. The local client exercise proves that wrong response issuer and wrong state fail before its token endpoint is called.

```mermaid
flowchart LR
    T[One stored login transaction] --> S[State and browser-session binding]
    T --> P[Private PKCE verifier and S256 challenge]
    T --> N[Expected ID-token nonce]
    T --> I[Expected issuer, client, and redirect]
    S --> C[Validate callback before exchange]
    I --> C
    P --> E[Validate code exchange]
    N --> V[Validate identity result]
    E --> V
```

Consume transaction state under a one-use policy and expire abandoned records. In the [SQLite state exercise](examples/delegation_state_lab.py), the state hash identifies a transaction whose browser binding, issuer, redirect, expiry, and used flag are checked in one transaction. Two concurrent callbacks have one winner. The verifier and nonce are private fixture state; a deployed store needs the appropriate access control, retention, and protection rather than treating the example database as a production login service.

## Validate the OIDC identity result for its client

[OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html) defines the ID token and its validation. Check the expected issuer and client audience, applicable authorized-party rules, time requirements, nonce when used, and the algorithm/key requirements of the flow and profile. Do not treat a successful base64 decode as a verified login. Keep a stable issuer/subject binding or a safely provisioned internal account ID.

The `openid` scope requests OIDC behavior. Standard scopes such as `profile`, `email`, `address`, and `phone` request defined claim sets under the grant and provider rules; they do not guarantee that every field appears in every response. `offline_access` requests offline access under its protocol conditions rather than promising a permanent refresh credential. Keep missing claims, an absent verification indicator, and an explicitly false `email_verified` value distinct.

A valid ID token authenticates under the issuer/client protocol; it does not make every claim an application permission. A `roles` field needs a trusted interpretation and freshness policy. An email address can change or be reassigned, and even a verified address from a second provider is not sufficient evidence to merge two application accounts automatically.

UserInfo is an optional additional identity-data source under the protocol. The returned `sub` must match the subject established by the ID token when that comparison is required. Otherwise a token or response substitution can attach a different profile to the logged-in session. Missing profile fields should be handled according to the application's schema rather than filled with an invented identity.

Signature behavior must be understood for the exact client and channel. In the tested `openid-client` **6.8.8** API, `enableNonRepudiationChecks` enables JWS signature checks on processed JWT responses; its documentation explains the direct TLS-endpoint validation context for its default behavior. The exercise explicitly enables the setting and proves that a wrong ID-token signing key is rejected. That configured evidence is more precise than assuming every library call exercises the same validation path.

After successful sign-in, create or rotate the application's own session under its lifecycle rules. The provider's session, the application's session, a refresh grant, and a resource access token are separate state. Clearing one cookie or revoking one token is not automatically a complete federated logout; [Auth Enterprise Sso](auth-enterprise-sso.md) develops the broader lifecycle.

## Run a real OAuth/OIDC client against an owned issuer

The [client contract](examples/oauth_client_contract.mjs) uses real discovery, authorization URL construction, token exchange, JWKS processing, ID-token validation, and UserInfo processing with `openid-client` **6.8.8**, `jose` **6.2.13**, and Node **25.4.0**. Its owned loopback issuer automatically seeds a fixture identity; it does not show a browser login ceremony or obtain credentials from a real provider.

```bash
node 300-systems/security/examples/oauth_client_contract.mjs /absolute/path/to/runtime/node_modules
```

The pinned manifest and lock in [oauth-runtime](examples/oauth-runtime/package.json) reproduce the dependency graph in a disposable installation. The script enables plain HTTP only on its owned loopback configurations and closes its server at the end. This is a protocol-processing test, not a production TLS recommendation or provider-conformance certification.

Fifteen checks cover trusted issuer discovery, successful code/identity processing, matching UserInfo subject, wrong state and response issuer before exchange, wrong PKCE, reused/expired code, wrong nonce/ID-token issuer/audience/signature, substituted UserInfo subject, and client-credentials success versus unauthorized scope. The issuer marks a code used before its asynchronous signature work, avoiding a concurrent double-exchange gap in this single-process fixture.

The accompanying [twenty model tests](examples/test_delegation_state_lab.py) cover the PKCE vector/syntax, unique transaction values, browser/issuer/redirect binding, expiration, independent tabs, concurrent callback consumption, reopened state, and device polling. They deliberately separate client transaction ownership from the protocol library's token-response validation.

### Connect each failure to the boundary that stops it

| Failure scenario | Intended control | What that control does not establish |
|---|---|---|
| A code is copied from the redirect channel | Its client/redirect/PKCE bindings and one-use lifetime | That the client process or verifier storage is uncompromised |
| An unrelated callback reaches a logged-in browser | The pending transaction's response and browser-session binding | That a random value stored globally belongs to this browser |
| A multi-provider callback points at another issuer | Expected issuer binding before exchanging the code | That an issuer check performed only after sending secrets can undo the disclosure |
| A redirect prefix accepts an attacker host | Registered URI matching and safe callback/return-target handling | That every native loopback port must be a fixed registered port |
| Another client's ID token or profile is substituted | Client audience/purpose validation and UserInfo subject matching | That a valid signature alone chooses the intended application account |
| A valid token is used for another tenant's object | Resource-server audience/scope and object authorization | That successful login or consent grants every object permission |

These controls compose. An implementation that applies one correctly can still fail at another boundary, so test the whole callback-to-session path as well as each parser or verifier.

## Client credentials and service delegation

The client-credentials grant establishes access for a confidential client acting under the server's policy, without an interactive end-user authorization step. The authentication method need not be a form-body secret: [JWT client assertions, RFC 7523](https://www.rfc-editor.org/rfc/rfc7523.html), and [mTLS OAuth authentication, RFC 8705](https://www.rfc-editor.org/rfc/rfc8705.html), define other mechanisms under their requirements.

A static secret shipped in an APK or SPA does not make it a confidential client. An individually provisioned workload key or other supported credential has a different lifecycle and trust model. The grant also does not imply a human user is present: the local client-credentials test receives an access token without an ID token and cannot request an unauthorized scope.

A service may need to act using both its workload identity and a user's delegated authority. Passing the same user token through every service only works when each recipient is actually an intended audience and the policy permits it. [Resource indicators, RFC 8707](https://www.rfc-editor.org/rfc/rfc8707.html), and [token exchange, RFC 8693](https://www.rfc-editor.org/rfc/rfc8693.html), provide tools for defining recipients and delegated credentials. Exchange is an authorization decision by its server, not an automatic right to convert any token into any audience or greater scope.

Cache service tokens according to their real validity, clock margin, scope, audience, and credential binding. Coalesce refresh work where appropriate so every concurrent request does not obtain another token. Handle credential rotation and an unavailable authorization server under a bounded policy; a long-lived cache of authority is not free availability.

## Device authorization and bounded polling

[RFC 8628](https://www.rfc-editor.org/rfc/rfc8628.html) lets a device obtain a device code and a human-facing verification code/URI. The user completes authorization on another user agent, while the device polls the token endpoint. Keep the device code distinct from the short user code and protect it as a credential for that pending operation.

Honor the server's polling interval, using the specified default when absent. `authorization_pending` means continue at the permitted rate; `slow_down` increases the interval by five seconds for that and subsequent requests. Connection-timeout handling should reduce request frequency, and terminal denial/expiration ends polling. Do not implement a tight loop that retries every unsuccessful response immediately.

The `DevicePoll` model in the exercise preserves the increased interval, backs off after a modeled transport timeout, and refuses another poll after expiry or terminal status. It models one sequential poll owner's timing, not network execution or multi-worker scheduling. A complete implementation must also validate the responses and provide a useful cancellation/expiry UI.

Device authorization can be abused through phishing or by persuading a user to enter a code for an attacker's device. A short code and a recognizable provider page do not prove which device or application the user intended to authorize. Explain the transaction and apply the provider's verification and abuse controls. This flow solves input constraints, not every user-intent problem.

## DPoP binds use to a key and request profile

[DPoP, RFC 9449](https://www.rfc-editor.org/rfc/rfc9449.html), constrains token use through a client-held key and signed proofs. A resource request carries the DPoP access credential under the protocol's authorization scheme and a proof whose key matches the token's trusted binding. The resource server still validates the access token's issuer, audience, validity, and authority.

A resource proof includes the HTTP method and target URI, issued time, unique proof identifier, and access-token hash. Server nonce requirements apply when used by the protocol. The target URI binding excludes query and fragment; DPoP does not sign an arbitrary request body. A copied proof is not necessarily harmless until the receiver enforces its freshness, nonce, request, key/token binding, and replay policy.

The [DPoP contract](examples/dpop_contract.mjs) uses actual ES256 signatures and `jose` to evaluate a local proof profile. It receives an already trusted access-token thumbprint, requires its configured nonce, and uses a process-local replay set. Seventeen checks exercise valid binding, duplicate consumption, method/target, forbidden query/fragment in the proof URI, old/future time, missing/wrong fields, access-token substitution, an unbound key, wrong proof type, private-key material in the header, and the fact that a request query is outside `htu` binding.

Those tests do not implement access-token issuance/validation, distributed replay state, or the full server-nonce challenge exchange. A fleet must coordinate replay decisions appropriately and retain entries under its freshness policy; separate local sets can each accept a proof once. A compromised application able to use the private key also has a different capability from an attacker who only reads an access-token string.

## Older flows, current BCP, and draft status

The base OAuth 2.0 framework is [RFC 6749](https://www.rfc-editor.org/rfc/rfc6749.html). The current [Security BCP, RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html), was published in 2025, not 2020. It rejects use of the resource-owner password-credentials grant and gives updated guidance against access-token issuance through implicit-style responses, with PKCE and other binding requirements for modern flows. Apply its normative rules in the actual client/server context rather than collapsing every extension into “OAuth 2.0 is insecure.”

URL fragments are visible to browser-side code and can expose credentials through the front-channel environment, but are not ordinarily sent as the fragment component of an HTTP Referer header. Query parameters and fragments have different transport behavior. The safer design reasoning does not require an inaccurate explanation of how each leaks.

As checked on October 28, 2026, [OAuth 2.1](https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/) is active draft **-16**. It consolidates a more restrictive set of practices; a draft is not a published RFC or a provider feature flag. Following one BCP also does not prove conformance to every requirement of a different complete profile. Verify the server's discovery metadata, registration, extension support, and the library's configured behavior.

For high-assurance financial API designs, read the actual [FAPI 2.0 security profile](https://openid.net/specs/fapi-security-profile-2_0-final.html) and the relevant deployment requirements. Do not infer universal legal requirements for every banking integration from a short description of DPoP or mTLS. Profile conformance involves the complete set of authorization, token, binding, and response requirements.

## Introspection, revocation, and account linking

[Token introspection, RFC 7662](https://www.rfc-editor.org/rfc/rfc7662.html), lets an authorized recipient ask the authority about a token under its protocol. It is not limited to one token encoding. Validate the activity and applicable recipient/scope conditions, protect the authority endpoint, and define cache freshness and failure behavior. A fresh lookup can improve current-state awareness; a cached lookup has a different revocation window.

[Token revocation, RFC 7009](https://www.rfc-editor.org/rfc/rfc7009.html), does not make every independently cached or locally verified credential disappear immediately. Refresh-family and access-token consequences depend on the protocol and enforcement path. [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) includes concurrency and lost-acknowledgement cases; a “few seconds of grace” is a deliberate replay-policy tradeoff, not a universal fix for refresh races.

For social sign-in, bind the verified issuer/subject to the application account. [Google's OIDC guide](https://developers.google.com/identity/openid-connect/openid-connect) describes its subject identifier; it should not be described as automatically different for every application. Do not generalize one provider's subject scope to every OIDC provider or replace a stable subject with email.

Account linking should prove control of the existing application account and the new identity under a clear user-intent flow. A matching verified email from a different issuer does not alone establish that proof. Preserve the original bindings during migrations and handle email/name absence or provider-specific availability without inventing values.

Apple and GitHub have different integration contracts. GitHub's [OAuth application flow](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps) is not interchangeable with assuming every provider issues an OIDC ID token. Apple's [current login-services guideline](https://developer.apple.com/app-store/review/guidelines/#login-services) has specified conditions and exceptions; “any social login always requires Sign in with Apple” is an inaccurate substitute for reading that policy. Avoid using a historical provider comparison as a current capability guarantee.

## GNAP is a separate protocol, not a forecast

[GNAP, RFC 9635](https://www.rfc-editor.org/rfc/rfc9635.html), defines grant negotiation with its own request, continuation, interaction, and key-proof mechanisms. It is useful reading for different ways to express delegated access and client interaction. It is not a drop-in library upgrade called “OAuth 3,” and it does not make every pre-existing OAuth integration automatically compatible.

Compare the precise feature and trust contracts of an implementation and the intended server. OAuth already has extensions and multiple grant/interaction patterns, so describing it as only URL parameters and one redirect is misleading. Avoid unsupported predictions about adoption, declarations that no production implementation exists, or blanket bans on use. A protocol decision requires evidence for the actual ecosystem and requirements, separate from this chapter's executed OAuth client fixtures.

## Exercises and sources

1. Copy a code from one browser transaction into another. Identify the state, session, issuer, client, redirect, and PKCE checks that prevent the wrong completion.
2. Lose the successful code-exchange response. Explain why retrying a one-use code can fail without proving the first exchange failed, and define the application's recovery path.
3. Obtain an ID token for another client or a UserInfo response for another subject. Predict which client check rejects each substitution and run the corresponding negative case.
4. Add an operation that requires a downstream service audience. Explain why forwarding an unchanged token or requesting token exchange is not sufficient without the authorization server's policy.
5. Change the query or body while keeping a fresh DPoP proof's signed components. State which parts DPoP authenticates and which application checks remain.
6. Make the device server return `slow_down` repeatedly, then a terminal denial. Verify that interval growth persists and polling stops before the pending operation expires.

The [twenty state tests](examples/test_delegation_state_lab.py), [real client contract](examples/oauth_client_contract.mjs), and [DPoP proof contract](examples/dpop_contract.mjs) are the executable companions. The original specifications and BCPs linked at each boundary supply normative rules; the library's [official documentation](https://github.com/panva/openid-client) and pinned runtime establish the tested API behavior. Justin Richer and Antonio Sanso's [*OAuth 2 in Action*](https://www.manning.com/books/oauth-2-in-action) is useful for the roles and message reasoning, paired with the later security BCP.

Continue with [Auth Api Service Patterns](auth-api-service-patterns.md) for authenticated workloads and request/transport boundaries, [Auth Enterprise Sso](auth-enterprise-sso.md) for organization federation and logout, and [Auth Authorization Models](auth-authorization-models.md) for resource enforcement. The protocol and capability review is dated **October 28, 2026**.
