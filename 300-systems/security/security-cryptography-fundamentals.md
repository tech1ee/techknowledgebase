---
title: "Cryptography Fundamentals: Encryption, Hashing, and Signatures"
created: 2025-12-22
modified: 2026-11-07
type: concept
status: published
confidence: high
tags:
  - topic/security
  - cryptography
  - encryption
  - hashing
  - type/concept
  - level/beginner
related:
  - "security-overview.md"
  - "security-fundamentals.md"
  - "security-https-tls.md"
  - "authentication-authorization.md"
  - "auth-sessions-jwt-tokens.md"
  - "auth-passwordless-mfa.md"
  - "security-secrets-management.md"
reading_time: 14
difficulty: 5
lang: en
---

# Cryptography Fundamentals: Encryption, Hashing, and Signatures

Cryptography helps software protect information across boundaries it cannot fully trust: a public network, a stolen database, an untrusted client, or a message that may be altered in transit. The mathematics matters, but most application failures come from choosing the wrong primitive, composing primitives incorrectly, mishandling keys, or trusting a value before authenticating it.

The practical rule is simple: **do not design a new cryptographic scheme**. Use a maintained library and a protocol with a reviewed specification. This chapter builds the vocabulary needed to choose those tools, understand their guarantees, and recognize when a claim goes beyond what the mathematics actually proves.

## Prerequisites and learning goals

You should be comfortable with bytes, messages, and the idea that an attacker may read, modify, replay, or inject data. You do not need number theory to use the examples. After this chapter, you should be able to distinguish encryption, hashing, message authentication, signatures, key agreement, and password hashing; explain why a key and a nonce have different roles; and trace how TLS combines several mechanisms.

## Start with the security question

Before choosing an algorithm, state what an attacker should and should not be able to do. “Make it secure” is not a requirement. For example:

- **Confidentiality:** an observer who obtains a stored file cannot read its contents.
- **Integrity:** an attacker cannot change a message without detection.
- **Authentication:** the receiver can establish which key or account produced a message, under a defined trust model.
- **Freshness:** an old valid message cannot be replayed as if it were new.
- **Availability:** the service continues to operate. Cryptography alone cannot guarantee this; expensive verification, password hashing, or key outages can themselves become denial-of-service paths.

These properties are related but not interchangeable. Encryption may hide a message without detecting tampering. A hash may detect accidental corruption while doing nothing against an attacker who can replace both the data and its hash. A signature may prove that a particular private key produced a valid signature over bytes, but it does not by itself prove the key belongs to a named person or organization.

## A map of the main primitives

| Need | Primitive | What it gives | What it does not give by itself |
|---|---|---|---|
| Hide data and detect modification | Authenticated encryption (AEAD), such as AES-GCM or ChaCha20-Poly1305 | Confidentiality and integrity/authenticity under a shared key | Identity of a human; replay prevention; safe key storage |
| Fixed-size fingerprint of bytes | Cryptographic hash, such as SHA-256 or SHA-3 | Collision-, preimage-, and second-preimage-resistance goals, subject to the algorithm | Secrecy, sender identity, or adversarial integrity without a trusted reference |
| Authenticate data between parties sharing a secret | HMAC | Message integrity and shared-key authentication | Publicly verifiable proof; a verifier can also create valid MACs |
| Publicly verify a statement over bytes | Digital signature, such as Ed25519, ECDSA, or RSA-PSS | Verification using a public key corresponding to the signing private key | Trusted identity binding, confidentiality, or legal “non-repudiation” on its own |
| Agree on a shared secret over an open network | Key-agreement scheme, such as X25519 | A shared secret when the protocol is correctly authenticated and composed | Encryption directly; authentication without a separate trust mechanism |
| Store a password verifier | Adaptive password KDF, such as Argon2id, scrypt, or a suitably configured PBKDF2 | Raises the cost of offline guessing | Recovery of a forgotten password; defense against online login abuse by itself |

The names are not just labels. They describe different operations and contracts. In particular, modern public-key cryptography is not one generic “asymmetric encryption” tool: key agreement, encryption, and signatures are separate capabilities.

## Symmetric encryption: protect data with a shared key

In symmetric encryption, the sender and receiver use the same secret key. It is efficient for files, database fields, and network records, but both sides must obtain the key safely. Modern application code should generally use an **authenticated encryption with associated data (AEAD)** interface. AEAD encrypts the plaintext and authenticates both the ciphertext and optional unencrypted context.

Associated data (AAD) is useful for values that must remain visible but must not be silently changed. For an encrypted database field, AAD could bind a ciphertext to a record identifier and field name. The receiver supplies the same AAD during decryption; changing it causes verification to fail. AAD is not secret and is not encrypted.

```mermaid
flowchart LR
    P[Plaintext] --> E[AEAD encrypt]
    K[Secret key] --> E
    N[Unique nonce for this key] --> E
    A[Optional authenticated context]
    A --> E
    E --> C[Ciphertext plus authentication tag]
    C --> D[AEAD decrypt and verify]
    K --> D
    N --> D
    A --> D
    D -->|valid tag| P2[Plaintext]
    D -->|invalid tag| X[Reject; do not use output]
```

### A runnable AES-GCM example

The following Python example uses the `cryptography` package. It creates a key for demonstration, encrypts one record, then shows that changing the record identity makes decryption fail. The `InvalidTag` error is the expected result of failed authentication. In a service, the key must come from managed secret storage and persist according to an explicit rotation and recovery plan; generating a fresh key on every process start would make previously stored data unreadable.

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

key = AESGCM.generate_key(bit_length=256)  # demonstration only
cipher = AESGCM(key)
nonce = os.urandom(12)  # 96-bit nonce for this one encryption under this key
record_id = b"invoice:8472"
plaintext = b"amount=125.00;currency=USD"
ciphertext = cipher.encrypt(nonce, plaintext, record_id)

assert cipher.decrypt(nonce, ciphertext, record_id) == plaintext
try:
    cipher.decrypt(nonce, ciphertext, b"invoice:8473")
except InvalidTag:
    print("Rejected: ciphertext or authenticated context was changed")
```

A nonce is generally public, but it is not optional metadata: decryption needs the same nonce. For AES-GCM, nonce reuse with the same key can catastrophically undermine confidentiality and authentication. The example's random 96-bit nonce is suitable as a compact demonstration, **not** a complete high-volume nonce-management design. A production writer must assess collision probability, message volume and key lifetime, and coordinate multiple processes so that uniqueness is maintained; alternatively, use a vetted construction and library designed for the deployment's constraints. Never copy the sample into a multi-writer system without a per-key nonce strategy. The key must remain secret; the nonce need not.

Also note the operational boundary: if an authentication check fails, reject the complete record. Do not parse partial plaintext, return different errors that reveal which bytes were valid, or fall back to unauthenticated decryption. Encryption does not prevent replay; if replay matters, authenticate a sequence number or version and check it against trusted state.

## Hashes, MACs, and the integrity trap

A cryptographic hash maps arbitrary input to a fixed-length digest. SHA-256, for example, produces 256 bits. A digest is useful for content addressing, detecting accidental changes, and building higher-level constructions. It is not encryption: there is no secret key and no decryption operation.

Suppose a client downloads `release.tar` and `release.tar.sha256` from the same compromised server. An attacker can replace both. Comparing the computed digest with the supplied digest detects a transmission error, but it does not establish who published the file. To authenticate a digest, compare it with a value obtained through a trusted channel, verify a digital signature, or use a MAC when the parties share a secret.

An HMAC is a keyed message authentication code built from a cryptographic hash. A recipient who knows the shared key can verify that a message was produced by someone with that key. But every verifier also holds the ability to produce a valid HMAC; a MAC is not a public signature. Include freshness data—such as a sequence number or a protocol nonce—and enforce it if replay would be harmful.

MD5 and SHA-1 should not be used where collision resistance is required for security. This does not mean every legacy appearance is automatically exploitable: a non-security checksum or compatibility field may still use an older digest under a clearly limited threat model. Never infer security suitability from a familiar algorithm name; identify the exact property required and consult current standards.

## Passwords need a deliberately expensive verifier

Passwords are low-entropy human choices. An attacker who steals a password database can guess candidates offline, without login rate limits. A fast general-purpose hash such as SHA-256 is designed to run quickly, so it is the wrong tool for password storage—even when a random salt is added.

Use a dedicated, adaptive password hashing/KDF function supported by your framework and deployment policy. Argon2id is a common modern choice; scrypt or PBKDF2 may be needed for compatibility or validated cryptographic-module requirements. Each password gets a unique random salt. The salt is not secret: it prevents precomputed tables and makes identical passwords produce different stored verifiers. Store the algorithm, version, parameters, salt, and derived value so that successful logins can be checked and old records migrated as policy evolves.

The parameters are a capacity-planning decision, not a universal magic number. Benchmark on production-class hardware, account for concurrent logins and memory limits, and set rate limits so an attacker cannot force excessive work. Revisit costs as hardware and guidance change. The short example below demonstrates the API only; its settings are not a deployment recommendation.

```python
import os
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

password = b"example passphrase"
salt = os.urandom(16)
kdf = Argon2id(salt=salt, length=32, iterations=3, lanes=4,
               memory_cost=64 * 1024)
verifier = kdf.derive(password)

# At login, reconstruct the KDF from the stored version and parameters.
check = Argon2id(salt=salt, length=32, iterations=3, lanes=4,
                 memory_cost=64 * 1024)
check.verify(password, verifier)  # returns normally only when it matches
```

Do not store a password in recoverable encrypted form unless a specific integration truly requires the original secret; ordinary login only requires verification. Never log passwords, derived verifiers, reset tokens, or authentication headers. For online guessing, add rate limits, abuse monitoring, and appropriate MFA or passkey options; password hashing addresses offline cracking, not every authentication threat. See [Authentication Authorization](authentication-authorization.md) and [Auth Passwordless Mfa](auth-passwordless-mfa.md).

## Public-key operations are distinct

Public-key systems use a mathematically related public/private key pair, but the algorithm determines what the pair can do. Do not describe a signature as “encrypting with the private key.” Signature schemes are defined as signing and verification algorithms, not as a reversed encryption API.

| Operation | Example | Typical purpose |
|---|---|---|
| Public-key encryption | RSA-OAEP | Encrypt a small value, often a randomly generated symmetric key, for the private-key holder |
| Key agreement | X25519 / ECDH | Let two parties derive shared secret material; feed it through a KDF and authenticate the exchange |
| Digital signature | Ed25519, ECDSA, RSA-PSS | Sign bytes with a private key and verify them with a public key |

Public-key encryption is comparatively expensive and has strict message-size limits. It is not how applications encrypt large files: generate a fresh symmetric data key, encrypt the data with AEAD, and protect that small key through a properly designed envelope-encryption or key-management scheme. Key agreement also does not authenticate the peer by itself. Without authenticated public keys or a signed handshake, an active attacker can establish separate secrets with each endpoint.

Digital signature verification answers a narrow question: does this signature verify for these exact bytes under this public key? An application still needs to establish who controls that public key, what they were authorized to sign, and whether the signed content is fresh. Identity binding may come from a certificate chain, a trusted key directory, a pinned key, or a protocol-specific mechanism. Legal attribution and “non-repudiation” involve additional operational and legal assumptions.

## How TLS 1.3 combines the pieces

TLS is a protocol, not an encryption algorithm. During a TLS 1.3 handshake, the peers negotiate parameters, derive traffic secrets using a key schedule, and (in the usual certificate-authenticated mode) authenticate the server's certificate and proof of private-key possession. Ephemeral Diffie–Hellman key agreement is commonly used; resumption can use pre-shared keys. The handshake transcript is cryptographically bound into the derivation and authentication steps. After keys are established, application records use an AEAD cipher suite such as AES-GCM or ChaCha20-Poly1305.

TLS 1.3 removed RSA key transport: a server certificate's RSA key, if used, signs authentication data; the client does not encrypt a premaster secret with RSA as in older TLS versions. The specific negotiated algorithms vary. Therefore, neither “TLS uses asymmetric encryption for every handshake” nor “all TLS traffic uses AES-256-GCM” is a sound generalization. TLS protects a channel under defined assumptions; applications still need correct certificate validation, endpoint identity, authorization, and safe handling of data after decryption. Continue with [Security Https Tls](security-https-tls.md).

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: ClientHello: supported versions, key share, options
    S->>C: ServerHello: selected parameters and key share
    Note over C,S: Derive handshake secrets and traffic keys
    S->>C: Certificate and handshake signature (certificate-authenticated mode)
    C->>S: Verify certificate chain, hostname, and handshake proof
    Note over C,S: Application records use negotiated AEAD traffic keys
```

## Keys are a lifecycle, not a file

A sound primitive cannot compensate for a key copied into source control or exposed in logs. Treat key management as part of the system design:

1. **Generate** keys with a cryptographically secure random source or managed key service.
2. **Scope** each key to a purpose; avoid one key for encryption, HMAC, and signing.
3. **Store and access** keys through a KMS, HSM, operating-system keystore, or carefully controlled secret manager. Restrict who and which workload can use them.
4. **Rotate and recover** with versioning, backup, and a migration strategy. Rotation must account for data encrypted with older versions.
5. **Revoke or destroy** keys when exposure or retirement requires it, and understand whether backups or replicas retain copies.
6. **Audit** access and test the recovery path. A key that cannot be recovered may be as operationally damaging as one that is compromised.

For field-level encryption, record a non-secret key version alongside ciphertext so that decryption can select the right key. Keep algorithm parameters and formats explicit, and plan migrations before changing them. See [Security Secrets Management](security-secrets-management.md).

## Post-quantum cryptography: plan migration without overclaiming

NIST finalized three post-quantum standards in 2024: ML-KEM for key encapsulation, ML-DSA for digital signatures, and SLH-DSA for digital signatures. These are standards, not proof that every language runtime, cloud service, protocol, or device already supports them. Their roles are also distinct: ML-KEM is not a signature algorithm, and the signature standards do not replace symmetric encryption.

For long-lived systems, start with a cryptographic inventory: where keys, algorithms, certificates, protocols, and persisted ciphertext are used; how long protected data must remain confidential; and who controls upgrades. Design crypto-agility so that a protocol can negotiate or migrate algorithms safely. Do not invent a hybrid scheme or silently concatenate outputs; use standardized protocols and expert-reviewed implementations. For current deployment status, consult your platform's official release and interoperability documentation rather than extrapolating from the standard's publication.

## Common misconceptions, tested

- **“A hash proves who sent the file.”** No. A plain hash is unkeyed. If an attacker can replace both file and digest, the pair proves nothing about the publisher.
- **“A digital signature is encryption with the private key.”** No. Signature algorithms have distinct signing and verification operations and security definitions.
- **“The nonce is public, so I can reuse it.”** No. Public visibility does not make reuse safe. For AES-GCM, uniqueness per key is essential.
- **“ECDSA or X25519 encrypts my data.”** ECDSA signs; X25519 establishes shared secret material. Use AEAD for data encryption.
- **“TLS uses one fixed cipher suite.”** No. Peers negotiate a supported suite and handshake mode; TLS 1.3 AEAD choices include AES-GCM and ChaCha20-Poly1305.
- **“A strong password hash stops login attacks.”** It raises the cost of offline guesses after a database leak. Online abuse requires separate controls.

## A decision procedure

When implementing a feature, write down the protected asset, attacker capability, trust boundary, and required property. Then choose the smallest standard mechanism that supplies that property:

1. Need to hide and authenticate application data under a shared key? Use a library's AEAD API and define key/nonce lifecycle.
2. Need to compare content against a trusted digest? Use a modern hash. If the reference crosses an adversarial boundary, authenticate it with a signature or MAC.
3. Need verification shared only among trusted services? Consider HMAC and define key distribution, rotation, and replay defenses.
4. Need public verification? Use a standard signature scheme and separately establish public-key identity and authorization.
5. Need two parties to establish keys? Use an authenticated protocol such as TLS rather than composing key agreement by hand.
6. Need to store a human password? Use the framework's password-hashing facility with a unique salt and parameters benchmarked for the deployment.

If a requirement cannot be stated precisely, pause before selecting an algorithm. “Encrypt everything” can create key-management complexity without solving the actual threat; the goal is to protect specific assets against specific capabilities while preserving recovery, observability, and availability.

## Connections

- [Security Overview](security-overview.md) — map of the security learning path.
- [Security Fundamentals](security-fundamentals.md) — threat modeling, trust boundaries, and defense in depth.
- [Security Https Tls](security-https-tls.md) — how transport security composes key agreement, authentication, and AEAD.
- [Authentication Authorization](authentication-authorization.md) — what identity and permission decisions cryptography does not make.
- [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) — MACs and signatures in tokens, including audience and replay concerns.
- [Auth Passwordless Mfa](auth-passwordless-mfa.md) — public-key authentication with passkeys/WebAuthn.
- [Security Secrets Management](security-secrets-management.md) — protecting, rotating, and recovering keys.

## References and further reading

### Standards and protocol specifications

- Claude E. Shannon, [“Communication Theory of Secrecy Systems”](https://doi.org/10.1002/j.1538-7305.1949.tb00928.x), *Bell System Technical Journal*, 1949. A historical foundation, not a modern implementation recipe.
- NIST, [FIPS 197: Advanced Encryption Standard (AES)](https://csrc.nist.gov/pubs/fips/197/final).
- NIST, [FIPS 180-4: Secure Hash Standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final).
- NIST, [SP 800-38D: Galois/Counter Mode (GCM)](https://csrc.nist.gov/pubs/sp/800/38/d/final).
- IETF, [RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446).
- NIST, [SP 800-56A Rev. 3: Pair-Wise Key-Establishment Schemes](https://csrc.nist.gov/pubs/sp/800/56/a/r3/final).
- NIST, [FIPS 186-5: Digital Signature Standard](https://csrc.nist.gov/pubs/fips/186-5/final).
- NIST, [FIPS 203: ML-KEM](https://csrc.nist.gov/pubs/fips/203/final), [FIPS 204: ML-DSA](https://csrc.nist.gov/pubs/fips/204/final), and [FIPS 205: SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final).
- IETF, [RFC 9106: Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications](https://www.rfc-editor.org/rfc/rfc9106).

### Operational guidance and implementation documentation

- OWASP, [Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) and [Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html).
- [The Python `cryptography` project](https://cryptography.io/en/latest/), especially its [AEAD](https://cryptography.io/en/latest/hazmat/primitives/aead/), [RSA](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/rsa/), [Ed25519](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/), and [Argon2id](https://cryptography.io/en/latest/hazmat/primitives/key-derivation-functions/#argon2-family) documentation. The library explicitly marks low-level cryptographic interfaces as hazardous when callers must make correct protocol decisions.
- Schneier, Kelsey, Whiting, Wagner, Hall, and Ferguson, [*Cryptography Engineering*](https://www.schneier.com/books/cryptography-engineering/), Wiley, 2010. Useful engineering context; standards and implementation guidance evolve, so pair books with current specifications.

## Check your understanding

1. A software updater downloads a binary and an unsigned SHA-256 digest from the same CDN. What attack remains possible, and what could authenticate the publisher?
2. A database field is encrypted with AES-GCM. Which values must be protected as secret, which are needed for decryption, and what could be bound as AAD?
3. Why is an X25519 shared secret not itself a finished encryption key? What extra protocol properties are needed?
4. Your service stores only Argon2id outputs. Which attacks does this make harder, and which online attacks still need separate controls?
5. TLS 1.3 negotiates an ephemeral key share and authenticates a certificate. Which actions establish keys, which establish the server's identity, and what protects application records?

## Key ideas

- Encryption, hashing, authentication codes, signatures, key agreement, and password KDFs solve different problems.
- Prefer AEAD over unauthenticated encryption; reject data when tag verification fails.
- AES-GCM nonces are public but must be unique per key; production systems need a deliberate multi-writer strategy.
- A plain hash is not an adversarial integrity check unless its reference is trusted.
- Signatures prove a relation between bytes and a key, not real-world identity or authorization by themselves.
- TLS 1.3 composes key derivation, authenticated handshakes, and negotiated AEAD; it does not use one universal algorithm.
- Password verifiers require unique salts and adaptive, benchmarked work factors; login abuse needs other defenses.
- Cryptography is only as trustworthy as its key lifecycle, implementation, protocol, and operating context.

## Where to go next

| If you want to… | Continue with | Why |
|---|---|---|
| See channel security in a real protocol | [Security Https Tls](security-https-tls.md) | Follow the TLS handshake and record protection |
| Model identity and permissions | [Authentication Authorization](authentication-authorization.md) | Separate cryptographic evidence from access decisions |
| Understand tokens and replay risks | [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) | Apply signatures and MACs to authentication sessions |
| Learn passkeys and multifactor methods | [Auth Passwordless Mfa](auth-passwordless-mfa.md) | Explore public-key authentication at the application boundary |
| Protect and rotate key material | [Security Secrets Management](security-secrets-management.md) | Turn cryptographic keys into managed operational assets |
| Orient yourself in the domain | [Security Overview](security-overview.md) | Choose the next security chapter by concept |
