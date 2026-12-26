---
title: "Sessions, JWTs, and Tokens: Continuity, Validation, and Revocation"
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
  - "auth-oauth2-oidc.md"
  - "auth-api-service-patterns.md"
  - "security-cryptography-fundamentals.md"
  - "security-https-tls.md"
  - "auth-authorization-models.md"
prerequisites:
  - "authentication-authorization.md"
  - "security-cryptography-fundamentals.md"
reading_time: 40
difficulty: 6
---

# Sessions, JWTs, and Tokens: Continuity, Validation, and Revocation

A user signs in once and then makes hundreds of requests. Each protected operation still needs evidence that the request belongs to an acceptable session or delegated grant. HTTP's stateless semantics do not prevent the application from maintaining state; the application chooses how later requests carry a reference or an assertion that it can validate.

A session, an opaque token, and a JWT are not three mutually exclusive architectures. A session identifier is often an opaque bearer token. A JWT is a representation of claims that can participate in a session or OAuth protocol. Either representation can travel in a cookie or an Authorization header. Keeping those axes separate prevents misleading claims such as “JWTs prevent CSRF” or “cookies make XSS harmless.”

Read [Authentication Authorization](authentication-authorization.md) for the larger identity/access distinction and [Security Cryptography Fundamentals](security-cryptography-fundamentals.md) for MACs, signatures, and encryption. This chapter follows one credential through issuance, presentation, verification, renewal, and revocation. The examples exercise those contracts locally; they do not implement an identity provider or prove a real user's password or passkey.

## A reference token points to authority held elsewhere

After an authenticated login, a server can generate an unpredictable session identifier, store the corresponding principal and lifecycle state, and return the identifier to the client. On a later request, the server resolves the reference and checks the session and current account conditions. The browser need not contain the account's roles or private profile fields.

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Application
    participant S as Session authority
    B->>A: Complete authenticated login
    A->>S: Create fresh session and lifecycle state
    A-->>B: Set protected session cookie
    B->>A: Request with attached cookie
    A->>S: Resolve and check current session
    S-->>A: Principal or refusal
    A->>A: Authorize this resource operation
    A-->>B: Permitted result or explicit denial
```

A bearer credential grants its holder the ability to present that credential; unpredictability and protected transport are essential. Use a cryptographically secure generator with sufficient entropy, not a sequential account number or a timestamp. Keep raw credentials out of URLs, logs, analytics, and error messages. A high-entropy reference can be stored as a cryptographic digest in the server database so an ordinary read of that table does not directly reveal usable bearer strings. That is different from password hashing: human-chosen passwords need defenses against low-entropy guessing.

The [SQLite state exercise](examples/auth_state_lab.py) creates identifiers from thirty-two random bytes and stores their SHA-256 digests. Its `login` method receives an already authenticated fixture principal; it does not check a password. Session records include the issuer/subject/tenant identity, account epoch, creation and last-seen times, absolute expiration, idle interval, and a separate CSRF-token digest. The tests verify that stored hashes are not the issued bearer values.

The following fixture runs with `300-systems/security/examples` on `PYTHONPATH`. Notice that possession of the session identifier does not supply the separate CSRF value for an unsafe operation:

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from auth_state_lab import Principal, Store

with TemporaryDirectory() as directory:
    store = Store(Path(directory) / "sessions.sqlite")
    store.init()
    alice = Principal("issuer-A", "alice", "acme")
    store.add_user(alice)  # trusted fixture provisioning, not identity proof
    session, csrf = store.login(alice, now=0)
    assert store.authenticate(session, now=1) == alice
    assert store.authenticate(session, now=2, unsafe=True) is None
    assert store.authenticate(session, now=2, unsafe=True, csrf=csrf) == alice
    store.logout(session)
    assert store.authenticate(session, now=3) is None
```

### Fresh identifiers, idle time, and absolute time

Regenerate the session credential after authentication or an important privilege transition so a pre-login identifier does not become the authenticated credential. An attacker who arranged for the victim to use a known identifier should not inherit the victim's later login. Define what happens to concurrent tabs and in-flight requests during regeneration; do not accept any caller-provided “new session ID” as proof of continuity.

An idle timeout expires a session after inactivity. An absolute timeout bounds its lifetime even when activity continues. They serve different purposes: continually updating last-seen time must not renew the absolute lifetime forever. Reauthentication after a risk event is another policy, not merely a cookie expiration setting. [OWASP's session guide](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) discusses renewal, idle and absolute timeout, and manual expiration.

The exercise checks expiration at the boundary, touches idle state only after a successful check, and refuses a backwards time input. It uses explicit fixture times to make behavior deterministic. A deployed durable store needs a consistent clock policy across hosts and restarts; a process-local monotonic timestamp cannot simply be compared with a persisted timestamp from another machine. Browser cookie expiration also cannot substitute for server-side expiration.

### Shared state has a failure and freshness contract

A process-local session table is simple but disappears on restart and is not visible to another worker. A shared database or key-value authority can let multiple application replicas resolve the same credential. Connection pools, cache layers, replication, persistence, partitioning, and failover then determine the availability and freshness of that check. There is no storage technology that makes scaling or revocation unlimited.

Session affinity can be useful for locality, but it does not replace an explicit recovery plan for node loss or session migration. A shared store also does not eliminate every single point of failure merely by being network-accessible. Compare the operational contract with [Databases Replication Sharding](../databases/databases-replication-sharding.md) and [Databases Backup Recovery](../databases/databases-backup-recovery.md) before making an availability claim.

For logout, revoke the server-side session and remove the corresponding browser cookie. Deleting only the local cookie leaves any copied credential usable while the server still accepts it. A user-wide session epoch can invalidate sessions under an account, but recipients must check the authoritative epoch with an appropriate freshness policy. Cached epochs, asynchronous replicas, and already admitted operations make “instant logout everywhere” a statement that requires a defined boundary.

## Cookies carry state under browser rules

A cookie is a browser-managed storage and attachment mechanism. It is not intrinsically a session and can contain an opaque reference, a signed artifact, or another application value. The server chooses a narrow scope and security attributes; the browser applies its attachment rules on later requests.

```http
Set-Cookie: __Host-session=<unpredictable-value>; Path=/; Secure; HttpOnly; SameSite=Lax
```

This is an illustrative session-cookie configuration. The `__Host-` prefix requires the supported browser's host-cookie conditions, including `Secure`, `Path=/`, and no `Domain`. `Secure` limits attachment to secure transport under the browser's rules. `HttpOnly` withholds the value from ordinary page JavaScript. Omitting `Domain` makes the cookie host-only. `Path` controls attachment scope, but is not a reliable isolation boundary between mutually hostile applications on the same origin.

Cookie rules have evolved since [RFC 6265](https://www.rfc-editor.org/rfc/rfc6265.html), which did not define today's SameSite attribute. Consult the [current cookie specification work](https://datatracker.ietf.org/doc/draft-ietf-httpbis-rfc6265bis/) and actual target-browser behavior for newer attributes and defaults. Do not describe a draft as a published RFC or assume all clients enforce an attribute identically.

### Same-site and same-origin answer different questions

An origin includes scheme, host, and port. A site is a different browser concept based on the scheme and registrable-domain context. A request between two different origins can still be same-site. SameSite cookies therefore cannot be explained as “sent only to the same origin.”

`SameSite=Lax` permits some navigation contexts while restricting others; `Strict` is more restrictive and can affect legitimate entry flows. `SameSite=None` allows cross-site attachment when its required security conditions hold, subject to other browser privacy policies. Choose the value alongside the actual sign-in and embedding flows, not as a universal default detached from the product.

In the [owned browser exercise](examples/browser_session_check.js), a Lax host cookie is attached to a POST from another HTTPS origin on the same host but a different port. A cross-site POST from `127.0.0.1` to `localhost` does not carry that cookie in the tested browser. The same-site foreign-origin action is still rejected by the application's exact Origin check. This makes the difference observable rather than relying on a slogan about SameSite.

### CSRF concerns ambient authority

When a browser automatically attaches a credential, a hostile site may be able to initiate a request using that ambient authority. That is the core CSRF problem. The token's internal representation does not change the attachment behavior: putting a JWT in an automatically attached cookie still requires a CSRF design.

Use appropriate request-method rules, origin validation, and a session-bound CSRF mechanism for state-changing operations, with SameSite as another layer. A synchronizer token can be stored server-side and presented by the page in a request field or header. It need not be single-use for every request; any replay/lifecycle rule is a separate design choice. The server checks that it belongs to the current session rather than accepting any well-formed token.

[OWASP's CSRF guide](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) explains these patterns and why XSS can defeat CSRF protections by acting within the trusted origin. CORS controls which cross-origin responses script may read and which non-simple requests may proceed; it is not a general proof that a state-changing request could not be sent. The fixture uses simple cross-origin requests to observe actual cookie attachment at the server.

### HttpOnly reduces one theft path, not same-origin authority

An HttpOnly cookie cannot normally be read through `document.cookie`. A malicious same-origin script can still call an API with the automatically attached cookie, read data available to that origin, obtain a page's CSRF token, and perform an allowed operation. Preventing direct credential extraction is useful; it is not a complete XSS defense.

JavaScript memory also does not make a credential immune to malicious code executing in the same application. An attacker can observe accessible values, intercept future calls, or invoke the application's authenticated capabilities. LocalStorage and sessionStorage expose their values to same-origin script, and persistent storage can extend the theft window. A closure can reduce accidental exposure without creating a security boundary against arbitrary same-origin execution.

For a browser application with a backend, a server-held provider token and a protected browser session may reduce the provider credential exposed to JavaScript. If the browser must hold an access token, document the resulting XSS, reload, refresh, and revocation behavior. There is no single hybrid arrangement that is universally safest or an industry mandate for every application.

## JWT is a claims format with a validation profile

[JSON Web Token, RFC 7519](https://www.rfc-editor.org/rfc/rfc7519.html), defines a claims representation that can be secured using JWS or JWE. A common compact signed JWS has three base64url-encoded parts: protected header, payload, and signature or MAC. A compact JWE has five parts and encrypts its content under its selected algorithms. Saying every JWT has three parts or is always readable is therefore incorrect.

For a signed compact token, the protected header and payload contribute to the signing input. Base64url is an encoding, not encryption. A signature or MAC protects integrity and the relevant cryptographic authenticity under its trust assumptions; it does not keep the payload secret or prevent a bearer holder from copying the original artifact. A decoded payload remains untrusted until the intended cryptographic and semantic checks succeed.

| Claim | Meaning to define and validate |
|---|---|
| `iss` | The expected issuer and its configured trust relationship |
| `sub` | Subject identifier within the issuer's namespace |
| `aud` | Intended recipient or recipients for this artifact |
| `exp` | Expiration; acceptance must end according to the profile's time rules |
| `nbf` | Earliest acceptable time when present and applicable |
| `iat` | Issuance time, with any age or future-time rule defined by the profile |
| `jti` | Token identifier, useful only with a protocol that gives it a purpose |

Registered claims are not all universally mandatory in base JWT. A particular token profile determines which must exist and how to interpret them. [RFC 9068](https://www.rfc-editor.org/rfc/rfc9068.html) defines a JWT access-token profile with additional requirements. OpenID Connect defines different ID-token requirements and an intended client audience. A valid signature does not make an ID token acceptable as an API credential.

A `jti` is not automatic replay protection. An ordinary access token is often reusable until it expires or is revoked. A one-use proof or transaction needs a replay record, binding, and retention rule. Similarly, a `role` claim may describe state at issuance; it does not prove that the user still holds that role or can access the requested object now.

### Keys separate signing authority from verification

HS256 uses HMAC-SHA256 with a shared secret. Any verifier possessing that secret can also create MACs accepted under it, so distributing the secret distributes issuing authority. RS256 and ES256 separate a signing private key from a verification public key. A service that receives only the public key cannot mint accepted signatures merely from that public information.

That separation is useful, but does not make every asymmetric design correct or every HMAC deployment wrong. A compromised verifier can still ignore its own authorization checks, leak data, or misuse credentials it holds. Algorithm selection also depends on ecosystem compatibility, key management, hardware support, and the governing profile. Avoid universal claims that one family is always fastest or mandatory for all new projects.

For an illustrative RSA-2048 RS256 signature, the raw signature is 256 bytes; ES256 uses a 64-byte JOSE signature representation. Encoded token size additionally depends on base64url expansion, claims, headers, and representation. Those numbers are not a generic security-strength ratio between key lengths. Measure actual artifact size and client/server limits rather than assuming every JWT is at least five hundred bytes.

### Do not let untrusted metadata select trust

[JWT BCP, RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html), calls for algorithm verification, issuer/audience checks, explicit typing where appropriate, and mutually exclusive validation rules for different JWT uses. Configure accepted algorithms and keys from trusted application policy. Do not accept `alg=none` as an authenticated session merely because the network uses TLS, and do not treat a public RSA key as an HMAC secret when the token asks for another algorithm.

A `kid` can select from a configured issuer key ring, but it is untrusted input. Bound its size and lookup behavior. Do not turn a received `jku`, `x5u`, issuer string, or key identifier into an arbitrary network fetch. A configured JWKS endpoint needs transport validation, bounded caching and refresh, rotation behavior, and handling for unknown keys. Parsing metadata to choose a candidate key does not itself verify the token.

Key rotation requires overlap and retirement rules. Keep a verification key available for the intended validity period of artifacts signed under it, unless compromise requires a deliberate invalidation. Unknown-key refresh needs rate limiting so arbitrary identifiers do not trigger a network storm. Removing a compromised key can invalidate many artifacts, but does not undo already performed operations or force an independent verifier to refresh immediately.

## Execute cryptographic and semantic negative cases

The [JOSE contract](examples/jose_contract.mjs) uses the real `jose` **6.2.13** library with Node **25.4.0**, ephemeral RSA keys, and a fixed test clock. Its local access-token policy fixes RS256, issuer, audience, type `at+jwt`, and required claims. A fixed local `kid` ring provides key selection without any network lookup. Additional shape checks constrain the fixture's subject, client, and scope strings. This is a tested local policy, not a certification of every RFC 9068 requirement or an external provider.

```bash
node 300-systems/security/examples/jose_contract.mjs /absolute/path/to/node_modules/jose/dist/webapi/index.js
```

A small complete signed-token example shows the two sides of the contract. Run it as an ES module with the pinned `jose` dependency installed. The verifier fixes its algorithm and recipient independently of the received header:

```javascript
import { generateKeyPair, SignJWT, jwtVerify } from 'jose';

const { privateKey, publicKey } = await generateKeyPair('RS256');
const now = Math.floor(Date.now() / 1000);
const token = await new SignJWT({ client_id: 'demo-client', scope: 'documents:read' })
  .setProtectedHeader({ alg: 'RS256', typ: 'at+jwt' })
  .setIssuer('https://issuer.example')
  .setSubject('alice')
  .setAudience('https://api.example')
  .setIssuedAt(now)
  .setExpirationTime(now + 60)
  .setJti('demo-token')
  .sign(privateKey);

const { payload } = await jwtVerify(token, publicKey, {
  algorithms: ['RS256'],
  issuer: 'https://issuer.example',
  audience: 'https://api.example',
  typ: 'at+jwt',
  requiredClaims: ['iss', 'sub', 'aud', 'exp', 'iat', 'jti', 'client_id'],
});
if (payload.sub !== 'alice') throw new Error('unexpected subject');
// The API must still authorize the requested document and action.
```

These ephemeral keys make the example self-contained; a real issuer/verifier pair uses its managed trust configuration and the complete token profile. The negative-case suite exercises the refusal behavior that a successful example alone cannot show.

The [package manifest](examples/package.json) and [dependency lock](examples/package-lock.json) pin the dependency. Copy them into a disposable directory, install with `npm ci --prefix /path/to/that/directory --ignore-scripts --no-audit --no-fund`, and pass its module path to the runner above. This keeps generated dependencies outside the vault.

Twenty-one checks include a valid artifact, readable signed claims, ordinary access-token reuse, wrong issuer/audience, expired and boundary-time tokens, future `nbf`, missing required expiration/client identifier, wrong token type, unknown key, wrong signing key, HMAC substitution, an unsigned artifact with otherwise matching metadata, changed payload, nonstring subject, excessive size, clock tolerance, current-state revocation, and encrypted content.

The same test verifies that a compact JWE has five parts, cannot be decoded as an ordinary signed payload, decrypts under the intended key, and fails under another key. Encryption alone does not always establish the sender's identity: if anyone can encrypt to a recipient's public key, the recipient still needs the required sender-authentication or nested-signature protocol. The fixture uses a shared encryption key and makes no claim about an arbitrary public-key JWE design.

Keep required claims separate from token issuance convenience methods. A library's decoder or verifier defaults may not require the expiration or purpose your application expects. Also avoid claiming a particular omitted option is necessarily exploitable in every modern library; defaults and key-type checks vary. The negative cases establish the configured behavior of this exact version.

## Opaque access tokens and introspection

An opaque access token is interpreted by its authority rather than by its recipient's claim decoder. The resource server can resolve it directly or use a protocol such as [OAuth token introspection, RFC 7662](https://www.rfc-editor.org/rfc/rfc7662.html). It must still validate the returned activity, recipient, scope, and other applicable conditions, authenticate to the authority as required, and enforce resource policy.

Opaque does not mean “must be in a header,” and JWT does not mean “must be locally accepted without state.” Both representations can be combined with online checks. Opaque references can reduce data exposed inside the credential, but a stolen valid bearer still grants its presentation authority. An introspection cache also introduces a revocation window; the authority's current record is not automatically consulted on every request.

Choose the resolution and availability contract deliberately. On an authority failure, accepting stale or unverified identity can grant unintended access; denying all requests can reduce availability. Bound caches and failure behavior according to the operation's assurance and freshness requirements. A token format cannot resolve that policy choice on its own.

## Renewal and refresh-token families

An access token can expire without forcing the user to repeat the full authentication ceremony if an authorized renewal mechanism exists. A refresh token is presented to the authorization server under its client and grant rules, not indiscriminately to every resource API. Its lifetime and storage depend on the risk and product; five-minute access tokens and thirty-day refresh tokens are examples of policies, not universal standards.

[OAuth Security BCP, RFC 9700 §4.14](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14), explains refresh-token protection and replay detection. For public clients, its guidance requires sender-constrained refresh tokens or rotation under the stated requirements. Rotation replaces the presented refresh credential with a new one and invalidates the previous credential while retaining the relationship needed to detect reuse.

```mermaid
flowchart LR
    A[Refresh token R1] -->|Atomic renewal| B[Mark R1 used and create R2]
    B --> C[Return new credentials]
    A -->|Later reuse| D[Recognize used token in the same family]
    D --> E[Apply replay policy and revoke family]
    E --> F[R2 cannot renew under that family]
```

The server must serialize concurrent renewal decisions. If both requests read “unused” before either marks it used, they can create two valid descendants. The [SQLite exercise](examples/auth_state_lab.py) checks and changes state in one `BEGIN IMMEDIATE` transaction. It retains token digests and family linkage, enforces a family expiration, and commits the family revocation before returning a replay result. Throwing an exception inside a transaction that rolls back would accidentally undo that revocation.

### Reuse is evidence of a conflict, not proof of an attacker

A stolen refresh credential and a legitimate client can race, but a client retry after losing the successful response can produce the same observation. Concurrent browser tabs can do so too. The exercise deliberately uses a conservative policy: the first request can succeed, a reuse revokes the family, and even the newly issued descendant can no longer renew. Its test proves that outcome for two concurrent requests and for a lost acknowledgement.

An implementation can define a different bounded retry/overlap policy, but must explain what it preserves and what replay opportunity it introduces. Single-flight refresh in one client can reduce accidental races without solving every multi-tab, multi-device, or network-retry case. Retaining used-token lineage until its detection window ends is part of the protocol; deleting it immediately changes reuse into an unrecognized token.

Revoking a refresh family prevents future renewal through that family. It does not automatically invalidate access tokens already issued from it. For a stronger objective, connect the resource server to current session/grant state or another revocation mechanism. [RFC 7009](https://www.rfc-editor.org/rfc/rfc7009.html) defines OAuth token revocation behavior, while the deployment determines propagation and access-token consequences under the protocol's rules.

## Revocation, caches, and operations already admitted

A deny-list can reject a known token identifier. An allow-list can require a known active record. A session/account epoch can invalidate a set of issued artifacts. Key retirement can reject artifacts under a key. These mechanisms differ in granularity and failure behavior; none has an inherent universal size or latency advantage. A deny-list may be large during an incident, while an epoch may be compact but require a lookup and careful scope.

If a recipient caches an old epoch, it can continue accepting artifacts that a current-state lookup would reject. The JOSE test holds a cached epoch, changes the authoritative value, and demonstrates that cryptographic verification still succeeds. The artifact is unchanged; the missing decision is freshness. Define a maximum allowed stale interval and what happens when invalidation is delayed or the authority is unavailable.

Long-lived connections need their own lifecycle. A WebSocket authenticated at connection establishment does not necessarily recheck a user's removal before every later action. Downloads, queued jobs, and already admitted transactions also cross time. Recheck at the protected effect or carry an explicitly bounded authorization/reservation contract. [Auth Authorization Models](auth-authorization-models.md) connects that to resource revisions, policy changes, and conditional database updates.

Proof-of-possession mechanisms such as [DPoP, RFC 9449](https://www.rfc-editor.org/rfc/rfc9449.html), bind use to a key and request-proof protocol. They reduce damage from a credential copied without the bound key. They do not replace audience validation, object authorization, replay handling, TLS, or a revocation objective, and a thief who can also use the key has a different capability than a thief who only reads a token string.

## Native storage protects a different boundary

A native application can use system credential storage and protected keys, but remains exposed to device compromise, instrumentation, backup mistakes, and application bugs. Some native products also embed web content, so “mobile has no JavaScript and no XSS” is not a valid general rule.

[Android Keystore](https://developer.android.com/privacy-and-security/keystore) stores and constrains cryptographic keys. Hardware-backed key material may be non-exportable while a compromised process can still request authorized operations with it. A bearer token encrypted by such a key becomes plaintext when the application uses it. StrongBox is an optional hardware-backed facility, not a guarantee that every Android 9-or-later device stores every key there.

Apple's [Keychain protection guide](https://support.apple.com/guide/security/keychain-data-protection-secb0694df1a/web) describes separate metadata and secret-value protection and accessibility classes. Choose foreground/background and backup/migration behavior intentionally. A `ThisDeviceOnly` class and a synchronizable credential have different lifecycle goals; a single most-secure option cannot be prescribed without the application's recovery and access requirements.

The Android [`EncryptedSharedPreferences` reference](https://developer.android.com/reference/androidx/security/crypto/EncryptedSharedPreferences) now marks that API deprecated. Avoid presenting an old library wrapper as the current universal recommendation, and avoid interpreting deprecation as permission to put bearer secrets in plaintext preferences. Follow the current platform design, minimize retained credentials, and test restore, reinstall, lock-state, and recovery behavior on the supported devices. Those platform journeys are outside this chapter's local fixture evidence.

## Compare complete architectures

| Design | Useful property | Additional obligations |
|---|---|---|
| Browser session with opaque cookie | Server controls current session state and browser can withhold the value from script | Store availability/freshness, CSRF, XSS, fixation prevention, lifecycle and object policy |
| Locally verified signed access token | Recipients can validate an assertion under configured keys without a per-token authority round trip | Purpose/issuer/audience validation, key lifecycle, stale claims, revocation objective, exposure control |
| Opaque API access token with resolution | Authority can supply current token/grant state and minimize embedded claims | Resolution authentication, latency, caching/failure policy, recipient/scope enforcement |
| Browser access token plus renewable credential | Can support a client that must call an API directly | Client exposure, bounded refresh concurrency, CSRF on ambient renewal, replayable request and logout rules |

The surrounding architecture determines complexity and cost. A session store can serve multiple replicas, but needs capacity and failure planning. A local verifier still depends on keys, configuration, clocks, and often current authorization data. A refresh family adds durable state even when the access token is self-contained. Do not call a whole system stateless merely because one verification step avoids a lookup.

## Reproduce the lifecycle evidence

Run the [state tests](examples/test_auth_state_lab.py) with Python from the vault root:

```bash
python3 -m unittest discover -s 300-systems/security/examples -p test_auth_state_lab.py -v
```

Twenty-three tests cover token-digest storage, distinct issuance, unknown credentials, server-side logout, later login, idle/absolute expiration, session-bound CSRF, rejected-request activity, account epochs, disabled accounts, issuer namespaces, store reopening, invalid time, single-use renewal, committed reuse revocation, concurrency, lost acknowledgement, fixed family expiration, unrelated-family isolation, and account disablement. SQLite models the state transaction; it is not a production session service or a complete OAuth server.

The [HTTPS browser fixture](examples/browser_session_fixture.mjs) and [browser check](examples/browser_session_check.js) passed **eleven actual browser checks** in isolated contexts. They verify cookie attributes, HttpOnly visibility, automatic attachment, missing/wrong CSRF rejection, same-origin script authority, same-site/cross-site behavior, Origin rejection, and rejection of a copied cookie after server logout. The fixture intentionally seeds an identity without a real login ceremony. A generated self-signed certificate was accepted only in those owned test contexts; this is not a certificate-trust or production TLS test.

The JOSE suite uses real cryptographic operations with ephemeral keys and a fixed clock. No provider tokens, external accounts, hardware keystores, production sessions, or paid model calls are involved. Source and dependency records identify the tested versions so later upgrades can rerun the same contracts.

## Exercises and further reading

1. Copy a valid access token, then remove the user's role. Explain why signature verification can still succeed and identify the current authorization decision that must change.
2. Lose the response after refresh rotation. Compare conservative family revocation with an explicitly bounded retry policy, including the replay and storage consequences.
3. Move a JWT from an Authorization header into an automatically attached cookie. Describe the CSRF boundary that changes and the signature behavior that does not.
4. Show a successful nullable result and a failed credential lookup in your application model. Ensure neither is confused with missing validation or an authority error that grants access.
5. Remove a signing key, a session record, and a refresh family separately. State which existing credentials and operations each action actually affects.
6. Design a browser/native storage lifecycle through reload, device lock, backup restore, and account recovery. State which properties require a real platform test rather than a local token exercise.

Use [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519.html) for base JWT claims, [RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html) for defensive validation, and [RFC 9068](https://www.rfc-editor.org/rfc/rfc9068.html) for its specific access-token profile. Pair the [OWASP session](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) guides with the actual browser tests. The [OAuth security BCP](https://www.rfc-editor.org/rfc/rfc9700.html) supplies refresh-token security requirements, while the [jose implementation](https://github.com/panva/jose) supplies the tested API behavior.

Continue with [Auth Oauth2 Oidc](auth-oauth2-oidc.md) for the protocol that issues and binds delegated artifacts, [Auth Authorization Models](auth-authorization-models.md) for current object access, and [Auth Api Service Patterns](auth-api-service-patterns.md) for workload identity. Technical behavior and sources were reviewed on **October 28, 2026**.
