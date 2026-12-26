---
title: "Passwords, MFA, and Passkeys: Proof, Enrollment, and Recovery"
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
  - "auth-sessions-jwt-tokens.md"
  - "auth-enterprise-sso.md"
  - "security-cryptography-fundamentals.md"
prerequisites:
  - "authentication-authorization.md"
  - "security-cryptography-fundamentals.md"
reading_time: 29
difficulty: 6
---

# Passwords, MFA, and Passkeys: Proof, Enrollment, and Recovery

An authentication system must answer more than whether a proof is mathematically valid. It must establish whose authenticator produced the proof, what operation the proof authorizes, and whether that authenticator is still allowed to act. Enrollment and recovery determine who can acquire that authority. Sessions determine how long the result remains useful after the ceremony ends.

Consider a customer who signs in with a passkey, loses a phone, and asks support to enroll a replacement. The passkey protocol can resist a phishing site while the support workflow gives an attacker the account. Conversely, a carefully designed recovery process cannot compensate for storing passwords with a fast unsalted hash. Security depends on the complete lifecycle, so this chapter moves from stored secrets through OTP and public-key proofs to enrollment, recovery, and operational policy.

Read [Authentication Authorization](authentication-authorization.md) first for identity versus permission and [Security Cryptography Fundamentals](security-cryptography-fundamentals.md) for hashes, HMAC, and signatures. After this chapter, follow [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) for session containment and [Auth Enterprise Sso](auth-enterprise-sso.md) for the organization that vouches for the user. A passkey authenticates a person through a registered credential; [Auth Api Service Patterns](auth-api-service-patterns.md) addresses workloads with different enrollment and runtime constraints.

## What a factor proves

Authentication factors are commonly grouped as knowledge, possession, and inherence. A password is knowledge. A cryptographic authenticator demonstrates possession of a key. A biometric measurement can activate an authenticator locally. Two knowledge questions do not become MFA merely because they occupy two screens, and an IP address or typing pattern is a risk signal rather than another NIST authentication factor.

The factor must appear in the verified protocol. A mobile application that displays a fingerprint prompt and then sends an editable `biometricPassed=true` field has not given the server a cryptographic biometric proof. An authenticator that requires a PIN or biometric before using its registered private key can combine possession with local activation. The server verifies the resulting protocol evidence and its user-verification flag under the chosen authenticator policy; it does not receive a fingerprint image from WebAuthn.

Independence also needs a threat model. A password manager can hold both a password and a TOTP seed, making device or vault compromise relevant to both. That does not erase the protocol's factor categories, but it changes which attacks remain independent. Number matching can reduce accidental push approval without making a push protocol equivalent to origin-bound public-key authentication. Compare mechanisms by the attack they resist and the recovery they permit, rather than counting prompts.

[NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html) defines authentication assurance levels within its scope. It is not a universal legal requirement for every bank, hospital, or SaaS product. A particular product, certification, contract, or jurisdiction can impose additional requirements.

| Level | Central boundary | Consequence for implementation |
|---|---|---|
| AAL1 | Control of an allowed authenticator | A password can qualify under the complete applicable requirements |
| AAL2 | Proof of two distinct factors | Verifiers must offer a phishing-resistant option; the document also specifies stronger requirements for federal staff access |
| AAL3 | Phishing-resistant public-key authentication with a non-exportable key and two factors | Hardware protection, approved cryptography and validation requirements apply; syncable authenticators are excluded |

A generic “passkey plus Face ID” label does not certify AAL3. A synced passkey requires exportability for synchronization, whereas AAL3 requires a non-exportable authentication key. A device-bound credential is not automatically AAL3 either: its complete authenticator, protocol, verifier, and operational requirements still matter.

## Password verification protects against offline guessing

A server should store a password verifier rather than the original password. On login it applies the configured password-hashing procedure and verifies the result. A database thief can still guess candidate passwords offline, so one-way hashing does not make weak passwords unrecoverable. The important question is how much work each guess costs and which additional secrets the thief obtained.

General-purpose hashes such as SHA-256 are fast by design. Password-hashing schemes add a work factor; memory-hard designs also require substantial working memory. A **salt** is a random per-record value that prevents equal passwords from producing the same stored representation and defeats reuse of a single precomputed table across all records. It is stored with the verifier, so it is not a second password. A **pepper** is an additional secret kept separately from the password database; its benefit depends on the separation surviving the actual compromise.

Argon2id combines data-independent and data-dependent memory access. It makes the attacker's time/memory tradeoffs more expensive; it does not make GPU guessing impossible. Multiplying GPU cores by an assumed per-hash memory allocation is not a reliable password-cracking benchmark. Real attack cost depends on the implementation, parameters, hardware, password distribution, and any compromised pepper.

Use [RFC 9106](https://www.rfc-editor.org/rfc/rfc9106.html) for Argon2's algorithm and profiles, and [OWASP's password-storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) for deployment choices. At this review, OWASP's headline Argon2id minimum is **19 MiB, two iterations, parallelism one**, with other equivalent tradeoff configurations also listed. The earlier blanket “OWASP requires 64 MB and three iterations” claim was incorrect. NIST 800-63B-4 requires suitable salted password hashing and describes approved-scheme guidance; it does not name Argon2id as its primary recommendation.

| Scheme | Useful distinction | Operational concern |
|---|---|---|
| Argon2id | Tunable memory, passes, and parallelism | Admit enough legitimate logins without allowing attackers to exhaust hashing memory |
| scrypt | Memory-hard design with `N`, `r`, and `p` parameters | Parameter combinations and implementation limits need explicit configuration |
| bcrypt | Adaptive work factor; commonly used in existing systems | The 72-byte input boundary requires deliberate handling, especially with Unicode |
| PBKDF2-HMAC | Iterated PRF; relevant to approved-module requirements | OWASP lists HMAC-SHA-256 with 600,000 or more iterations for its FIPS-oriented recommendation; module approval is a separate question |

Increasing bcrypt's cost by one approximately doubles its work, not an implementation-independent number of milliseconds. Do not silently truncate a UTF-8 password at 72 bytes. Blindly adding `SHA-256(password)` before bcrypt is also not a universal migration recipe: encoding, null bytes in some implementations, and password-shucking risks need consideration. Prefer a supported verifier format and a documented migration path.

Here is a complete local Argon2id exercise after installing the linked requirements:

```python
from argon2 import PasswordHasher, Type

policy = PasswordHasher(memory_cost=19456, time_cost=2,
                        parallelism=1, type=Type.ID)
password = "a long passphrase used only in this exercise"
encoded = policy.hash(password)  # Fresh salt; format includes version and cost.
assert policy.verify(encoded, password)
assert not policy.check_needs_rehash(encoded)
```

The [executable contract](examples/password_hash_contract.py) additionally checks distinct salts, rejection of a wrong password, long Unicode input, and verification followed by rehashing of an older record. Its eight checks use argon2-cffi 25.1.0. They establish library behavior, not production latency or approved-module certification. During a real migration, verify the old record first, then replace it with a new verifier under concurrency control. Never rehash the old hash and mistake that for rehashing the user's password.

Choose cost using measurements under expected concurrency and failure load. If one verification allocates 19 MiB, many simultaneous verifications can consume significant memory even when each is individually affordable. Apply bounded admission and rate controls before the expensive work, while avoiding an account-lockout policy that lets an attacker deny service to a victim. [Architecture Rate Limiting](../architecture/architecture-rate-limiting.md) explains the distinction between attempt rate and concurrent resource use.

## Password policy should support the verifier and the person

NIST 800-63B-4 requires a minimum of **15 characters for a password used alone**. It permits a minimum of eight when the password is used only as part of MFA, and recommends allowing a maximum of at least 64 characters. These are different cases, not a universal eight-character rule. If Unicode is accepted, length is counted in code points; a consistent normalization policy belongs before hashing, not an undocumented transformation during recovery.

The guidance prohibits additional composition rules and periodic changes without evidence of compromise. It requires checking a proposed password against a blocklist of common, expected, or compromised values, allowing password managers and autofill, and permitting paste. Knowledge-based questions and unauthenticated password hints are not acceptable substitutes. A blocklist lookup should not send the user's full password to an arbitrary service; a locally maintained list or a deliberately designed privacy-preserving lookup has a different disclosure boundary.

Length helps when it increases uncertainty. An obviously repeated phrase is not made strong by counting its characters, but a verifier cannot infer a password's exact entropy from its appearance. Claims such as “this eight-character example has exactly 52 bits” require a stated random-generation process. Encourage unique generated passwords or suitable passphrases and make the supported manager workflow easy to use.

A password reset also changes authority. Issue a random, purpose-bound, expiring token; keep a digest rather than a usable bearer in the database, and consume it atomically. Use an approved public base URL instead of an untrusted Host header when constructing links. Avoid account enumeration in responses and leakage through logs or referrers. A successful reset needs a defined session-containment policy; invalidating a database record does not instantly retract every copied access token or cached decision.

## OTP changes the proof, not the phishing boundary

HOTP uses a shared secret and a moving counter. Its core operation is HMAC followed by dynamic truncation and reduction to the selected number of decimal digits. TOTP uses a time-derived counter, usually a 30-second step in common deployments. [RFC 4226](https://www.rfc-editor.org/rfc/rfc4226.html) and [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238.html) define the algorithms and test vectors; RFC 6238 also specifies SHA-256 and SHA-512 variants.

The TOTP computation is:

`counter = floor((Unix time - T0) / period)`

`code = HOTP(secret, counter)`

The verifier must know the actual algorithm, period, digit count, and secret. It cannot authenticate a new code by comparing against a single irreversible hash of the original seed. Protect that seed with a key-management design because theft lets an attacker generate future codes. The enrollment QR is a secret-bearing provisioning artifact and belongs outside logs, analytics, and ordinary screenshots.

The [small algorithm and lifecycle model](examples/authenticator_lifecycle_lab.py) makes the counter encoding, truncation, and replay state explicit. From the examples directory:

```python
from authenticator_lifecycle_lab import hotp, step

secret = b"12345678901234567890"  # Public RFC test key, never a real enrollment.
assert hotp(secret, 0) == "755224"
assert hotp(secret, step(59), digits=8) == "94287082"
```

The [19 tests](examples/test_authenticator_lifecycle_lab.py) cover the HOTP vectors and all three RFC TOTP hash variants, then exercise expiry and persistent replay state. A configurable adjacent-step window tolerates clock skew at the cost of accepting more guesses. It is a policy choice, not a protocol requirement to always accept three steps. HOTP needs controlled look-ahead/resynchronization; TOTP still needs clock synchronization and a replay rule.

A time window alone does not make a successful OTP one-time. Two requests can present the same still-valid value. Claim the accepted credential/step under an atomic authority and reject reuse while valid. The model demonstrates one winner across concurrent SQLite connections and retains the claim after reopening. It also handles a code that happens to match multiple accepted steps together. This bounded model has no endpoint throttling, enrollment, distributed cache, or complete authenticator service.

A live phishing proxy can relay a password and TOTP before either expires. SMS and voice introduce additional telephone-network and number-reassignment risks. NIST treats PSTN out-of-band authentication as **restricted**, with required risk handling and alternatives; it does not categorically confine all SMS use to AAL1. TOTP and PSTN codes are not phishing-resistant. Avoid presenting a jurisdiction-specific legal prohibition without its actual current source.

## WebAuthn binds public-key proofs to the relying party

WebAuthn separates a **relying party** (RP), a **client** such as a browser, and an **authenticator**. The authenticator manages a credential private key; the RP stores a credential ID and public key associated with an account. The browser mediates the origin and RP-ID rules. FIDO2 also includes CTAP, the client-to-authenticator protocol; WebAuthn is not a raw arbitrary-message-signing API.

An origin includes scheme, host, and port. An RP ID is a domain identifier under WebAuthn's rules and does not include a scheme or port. Different allowed origins can use the same RP ID when properly configured. Therefore “a unique key for exactly one origin and one user” is too simple: accounts can enroll multiple credentials, and an RP can deliberately support a set of origins. Overbroad origin acceptance or untrusted enrollment defeats assumptions that a signature alone cannot restore.

```mermaid
sequenceDiagram
    participant U as Person
    participant C as Browser and authenticator
    participant R as Relying party
    U->>R: Start an allowed enrollment or login
    R->>R: Store challenge, ceremony, account/session, and expiry
    R->>C: Public-key options with expected RP ID
    C->>U: Request presence and required local verification
    U->>C: Approve using supported authenticator
    C->>R: Credential and ceremony response
    R->>R: Verify bindings, signed data, and credential policy
    R->>R: Atomically consume transaction and update state
    R-->>U: Establish scoped session or complete enrollment
```

During registration, the RP creates options with an unpredictable challenge, an opaque user handle, supported algorithms, and its authenticator policy. It must authorize **which account** receives the new credential before accepting it. An attacker who can enroll their own key into a victim's account needs no cryptographic break afterward. Registration verification checks the ceremony, challenge, origin, RP ID, presence/verification requirements, public-key encoding, and attestation policy before storing the credential.

Attestation can convey evidence about an authenticator and its provenance, subject to trusted metadata and privacy policy. It is not synonymous with a generic device-health verdict. `none` attestation does not establish a manufacturer or hardware model. Some services can accept that deliberately; a hardware-restricted service needs a stronger, supported policy rather than trusting a caller-supplied device label.

For authentication, the server resolves the credential to its registered account and validates any returned user handle against that relationship. It checks the expected challenge and ceremony type, configured origin, RP-ID hash, and required flags. The signed bytes are **`authenticatorData || SHA-256(clientDataJSON)`**. Verifying only `authenticatorData`, as the former chapter did, leaves out the client data required by the protocol and is not correct WebAuthn verification.

[WebAuthn Level 3](https://www.w3.org/TR/webauthn-3/) became a W3C Recommendation on August 25, 2026. Read its registration and authentication algorithms rather than inferring verification from a simplified diagram. Use a maintained implementation for CBOR/COSE, signature encoding, extensions, and algorithm policy. [SimpleWebAuthn's server documentation](https://simplewebauthn.dev/docs/packages/server) explains the caller's expected-value inputs and persisted credential record.

The [software-authenticator contract](examples/webauthn_contract.mjs) builds an ES256 credential and feeds actual messages to SimpleWebAuthn 14.0.3. Its **17 checks** cover registration, correct assertion validation, wrong origin/RP/challenge/type/key, presence and verification flags, modified client data, the incomplete signature construction, credential IDs, counters, and backup flags. These synthesized messages do not demonstrate browser enforcement, hardware protection, biometric matching, or authenticator certification. The fixture itself chooses flags, which is why those properties need a real authenticator trust policy where required.

## Passkeys change credential availability and the user journey

A passkey is a FIDO discoverable credential used for passwordless sign-in. Passkeys can be **synced** or **device-bound**. A platform authenticator is not necessarily nonexportable, and a roaming security key is not defined by cloud synchronization. Discoverability lets the authenticator offer credentials without the RP first sending a username-specific credential list; it does not dispense with account binding on the server.

With synced passkeys, the provider's protected synchronization and recovery system makes credentials available on additional authorized devices. Private keys are not sent to the RP, but claiming they “never leave the original device” is incorrect for synced credentials. Apple's [passkey security guide](https://support.apple.com/en-us/102195) describes its protected synchronization architecture. Cross-device use and credential-provider support depend on actual platforms and versions; do not substitute an adoption percentage for a tested client matrix.

WebAuthn's backup-eligibility and backup-state flags distinguish whether a credential can be backed up and whether it is currently backed up. They do not identify a cloud provider or prove that a particular backup can be recovered. Signature counters are also not a universal login count: zero counters are permitted, and a non-increasing nonzero counter is a risk signal with possible cloning, malfunction, or ordering explanations. Preserve the library's result and apply a documented policy; challenge freshness and consumption remain essential even with a counter.

Conditional mediation can offer passkeys through browser autofill. The username field commonly uses `autocomplete="username webauthn"`, and the credential request uses conditional mediation when supported. Detect capability, keep a deliberate alternative action, handle cancellation, and bind the returned response to the same server transaction. “Autofill first” is a user-interface choice, not an assurance level or an instruction to remove recovery.

Phishing resistance follows from the authenticator/client/RP bindings under their assumptions. It does not guarantee an uncompromised endpoint, prevent a stolen established session, or authorize a payment simply because login succeeded. A step-up ceremony must bind to the right account and operation, and the server must decide whether the authentication is sufficiently recent and strong for that operation.

## Enrollment and recovery are authority changes

Adding a TOTP seed, passkey, phone number, or recovery address can give a new party future access. Require appropriate recent authentication, bind the action to the intended account, notify through existing trusted channels, and retain an audit trail that excludes raw secrets. Do not let an ordinary stolen session enroll a permanent replacement authenticator without considering the increased authority.

Recovery codes are usually random one-use secrets with protected storage and an explicit purpose. Email magic links can simplify occasional sign-in, but access to the mailbox and its own recovery becomes part of the account's security. A link can leak through forwarding or telemetry, and automated scanners can visit it before the person does. Avoid completing a sensitive action on an unauthenticated GET alone; use a confirmation/transaction flow and a defined scanner/cross-device policy. NIST explicitly excludes email as an out-of-band authenticator in its specified authentication model; a consumer product's email workflow is not thereby certified to a NIST AAL.

```mermaid
flowchart LR
    A[Existing trusted authenticator] --> B[Authorize enrollment change]
    C[Approved recovery evidence] --> D[Recovery policy and containment]
    B --> E[Bind new credential to account]
    D --> E
    E --> F[Notify and record change]
    D --> G[Revoke or restrict old authority]
    G --> H[Check sessions, tokens, and decision caches]
```

The local lifecycle model binds a recovery bearer to an account, purpose, and expiry, stores only its digest, and atomically consumes it while incrementing an account epoch. Its tests show one concurrent winner and demonstrate that a cached old epoch remains old. This is a state-transition example, not proof that email delivery or support identity verification is secure. A recipient must consult current state for an epoch change to affect its decision.

Plan for a lost authenticator before rollout: multiple enrolled credentials, accessible alternatives, protected recovery codes, and a carefully governed support path can serve different populations. A forced password fallback can weaken an intended phishing-resistant policy, while a universal biometric requirement can exclude people or devices. Make the acceptable recovery assurance, delay, notification, and containment decisions explicit instead of calling recovery “solved” by a backup button.

## Platform biometrics and rollout need separate validation

On Apple platforms, LocalAuthentication can evaluate a local policy; Keychain access control can gate use of a protected item. An arbitrary successful `LAContext` call is not itself a fresh remote proof, and a `ThisDeviceOnly` accessibility class does not automatically mean the key was generated in Secure Enclave. For Android, [BiometricPrompt and Keystore integration](https://developer.android.com/identity/sign-in/biometric-auth) distinguishes authenticator strengths and cryptographic operations. `CryptoObject` support and allowed fallback depend on the platform and selected policy.

Claims that Face ID cannot be spoofed by any mask, that every Android face sensor has the same strength, or that every local biometric result is signed by StrongBox are too broad. Follow the relevant platform threat model and supported device behavior. [Ios Permissions Security](../../200-platforms/ios/09-system/ios-permissions-security.md) and [Android Permissions Security](../../200-platforms/android/10-quality/android-permissions-security.md) supply the platform route, but their individual review dates still matter.

Measure enrollment completion, login success, recovery outcomes, cancellation, and accessibility failures without logging secret material. Distinguish an unavailable authenticator from user refusal and from an invalid cryptographic response. Roll out with a tested combination of browsers, native credential providers, security keys, managed devices, and account-recovery paths. This is more useful than unsupported forecasts about how many years passwords will remain.

## Reproduce and extend the exercises

The [Python requirements](examples/authenticator_requirements.txt) pin the actual hash and XML-verification runtime. The [Node manifest](examples/webauthn-runtime/package.json) and [lock](examples/webauthn-runtime/package-lock.json) pin WebAuthn dependencies. Install into a private temporary environment, then run `password_hash_contract.py` and `webauthn_contract.mjs` with an absolute `node_modules` directory argument. The standard-library tests run through unittest discovery in `examples/`. These examples use public fixture keys or ephemeral keys and make no real-account requests.

1. Explain why a salt prevents shared precomputation but does not stop guessing one weak password. Identify what a separately stored pepper changes.
2. A TOTP is accepted twice within thirty seconds. Identify the missing state transition and the race that a read-then-write implementation permits.
3. A passkey assertion has a valid signature and the right RP-ID hash but a challenge from another login. Explain the remaining attack and the required transaction binding.
4. A synced passkey has user verification enabled. Explain why that does not make it an AAL3 authenticator under NIST 800-63B-4.
5. An employee recovers an account through email, while an old session still works. Trace the authority that must be contained and the cache assumptions needed to meet a revocation objective.

For the algorithmic roots, read M'Raihi and colleagues' HOTP/TOTP RFCs, Biryukov, Dinu, Khovratovich, and colleagues' Argon2 specification in RFC 9106, and Provos and Mazières' [bcrypt paper](https://www.usenix.org/legacy/events/usenix99/provos/provos_html/). The historical contribution is adaptive verification cost, not a timeless parameter value. Pair those roots with current NIST requirements, OWASP implementation guidance, and WebAuthn's full verification algorithms. Continue to [Auth Enterprise Sso](auth-enterprise-sso.md) to see how the same authenticator becomes one part of a federated trust and lifecycle system.
