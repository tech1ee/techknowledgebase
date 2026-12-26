---
title: "Security: Learning Map"
created: 2025-12-22
modified: 2026-11-07
type: moc
status: published
area: security
confidence: high
lang: en
tags:
  - topic/security
  - owasp
  - cryptography
  - type/moc
  - level/beginner
related:
  - "authentication-authorization.md"
  - "web-security-owasp.md"
  - "security-cryptography-fundamentals.md"
  - "security-https-tls.md"
  - "security-secrets-management.md"
  - "security-api-protection.md"
  - "security-incident-response.md"
reading_time: 8
difficulty: 3
---

# Security: Learning Map

Security is the work of keeping a system's important properties within an acceptable risk boundary as the system, its users, and its environment change. It is not a single product, a final review, or a promise that no incident will occur. A useful engineering question is not merely “How could someone break this?” but also: **what matters, who or what can affect it, which assumptions can fail, and how will we limit and detect the resulting harm?**

This page is a route through the security notes in this vault. Start with the core distinctions, then follow the path that matches the system you are building. The linked chapters contain the detailed protocols, platform rules, and implementation examples; this map gives you a way to connect them.

## A small vocabulary that prevents large mistakes

| Term | Question it answers | Example |
|---|---|---|
| **Asset** | What has value or must keep working? | A customer record, signing key, release pipeline, or service availability. |
| **Threat** | What event or actor could cause harm? | A stolen session, compromised dependency, operator mistake, or regional outage. |
| **Vulnerability** | What weakness makes the threat more likely or damaging? | An object endpoint that checks login but not ownership. |
| **Control** | What reduces likelihood, impact, or time to recovery? | Per-object authorization, key isolation, tested backups, or an alert with an owner. |
| **Risk** | What could happen, how likely is it, and what would it cost? | A decision informed by the service's actual context, not just a scanner score. |

These words describe different parts of the reasoning chain. A vulnerability is not itself a complete risk assessment, and adding a control does not prove the risk is gone. A threat model is a structured way to make assumptions and choices visible; it is not a substitute for validating the implementation.

## Foundations: properties, principles, and lifecycle

The familiar **confidentiality, integrity, and availability (CIA)** model is a compact way to ask whether information is disclosed, changed, or made unavailable in an unacceptable way. It is useful, but it is not a complete security program: privacy, authenticity, accountability, safety, resilience, and business consequences may also matter. NIST's *Introduction to Information Security* discusses a broader set of security objectives, while **NIST Cybersecurity Framework 2.0** organizes risk-management outcomes into six functions: Govern, Identify, Protect, Detect, Respond, and Recover. Neither framework prescribes one universal implementation.

The practical consequence is that security spans a lifecycle. Governance sets responsibility and risk tolerance; inventory and design identify assets and trust boundaries; implementation reduces weaknesses; monitoring looks for expected and unexpected behavior; incident response contains harm; recovery restores an understood service state and feeds lessons back into design.

### Design principles as review questions

Saltzer and Schroeder's classic 1975 paper, *The Protection of Information in Computer Systems*, describes principles that still make useful design questions. Treat them as prompts, not as a certification checklist:

- **Least privilege:** does each person, process, and credential have only the authority required for its task?
- **Complete mediation:** is every security-sensitive operation checked, including access through alternate routes and background jobs?
- **Fail-safe defaults:** when policy or identity cannot be established, does the system refuse the protected operation?
- **Economy of mechanism:** can the security-critical path be kept small enough to understand and test?
- **Open design:** does security depend on protected keys and sound policy rather than a secret algorithm or hidden URL?
- **Separation of privilege:** where justified, does one compromised account lack enough authority to complete a high-impact action alone?
- **Least common mechanism:** are shared mechanisms and shared state limited where they can create unintended cross-user effects?
- **Psychological acceptability:** can people use the secure path correctly without workarounds that defeat it?

For example, hiding an “admin” button is not authorization. A robust design checks the caller's identity and permission at the server-side operation that reads or changes the protected object. The UI check can improve the experience; it cannot replace the enforcement point.

## Authentication, authorization, and data protection

Three terms are often collapsed into “auth,” although they answer different questions:

- **Authentication (AuthN):** which principal is making this request, and how was that identity established?
- **Authorization (AuthZ):** may that principal perform this action on this resource in this context?
- **Data protection:** how are data and credentials protected while stored, transmitted, processed, backed up, and deleted?

A valid login does not imply permission to read every record. A valid TLS connection does not prove that an authenticated user may perform a payment. Encryption, hashing, and digital signatures also solve different problems: encryption is intended to hide content from parties without the key; a password hash is a one-way verifier designed to resist guessing; a signature can let a verifier check that a holder of a private key signed particular bytes. See [Authentication Authorization](authentication-authorization.md), [Security Cryptography Fundamentals](security-cryptography-fundamentals.md), and [Security Https Tls](security-https-tls.md).

### A worked boundary example

Suppose a signed-in user requests `GET /invoices/481`. The system should establish the session, parse and validate the identifier, load the invoice through an appropriately scoped data path, and decide whether this principal can read this particular invoice. It should return only the intended fields, avoid exposing secrets in errors or logs, and emit enough event context for investigation without recording session tokens or unnecessary personal data.

A counterexample is “the user is logged in, so the request is safe.” If invoice identifiers can be changed and the server checks only session validity, one customer may read another customer's invoice. Replacing sequential identifiers with random ones can reduce guessability but is not the authorization check. The security property belongs at the resource operation and must remain true across APIs, exports, administrative tools, and asynchronous workers.

## A learning route through this vault

```mermaid
flowchart TD
    A[Assets, threats, trust boundaries] --> B[Authentication and authorization]
    A --> C[Secure design and threat modeling]
    B --> D[Sessions, OAuth and federation]
    B --> E[Passwords, passkeys and service identity]
    C --> F[Web and mobile application risks]
    D --> G[API and workload protection]
    E --> G
    F --> G
    H[Cryptographic foundations] --> I[TLS and transport identity]
    H --> J[Secret storage and key lifecycle]
    G --> K[Logging, detection and incident response]
    I --> K
    J --> K
    K --> L[Recovery, review and improved design]
```

You do not need to read every branch in order. For a first web application, begin with the authentication/authorization hub, then web risks and API protection. For a protocol or credential change, read the cryptography and TLS foundations first. For a mobile client, add the mobile verification route. For a service incident, start with response and recovery while preserving the design and identity links for follow-up.

## Chapter index

### Identity and access

| Note | What it teaches | Continue with |
|---|---|---|
| [Authentication Authorization](authentication-authorization.md) | A navigation hub for identity, session, and authorization choices. | Choose the protocol or access model that fits the application. |
| [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md) | Server sessions, JWTs, opaque tokens, refresh, storage, and revocation tradeoffs. | Cryptography and TLS. |
| [Auth Oauth2 Oidc](auth-oauth2-oidc.md) | OAuth/OIDC actors and flows, PKCE, DPoP, and federation boundaries. | API protection and enterprise SSO. |
| [Auth Authorization Models](auth-authorization-models.md) | Roles, attributes, relationships, and policy engines. | Web risks and object-level enforcement. |
| [Auth Passwordless Mfa](auth-passwordless-mfa.md) | Passkeys/WebAuthn, MFA, recovery, and password-verifier choices. | Cryptography and account lifecycle. |
| [Auth Enterprise Sso](auth-enterprise-sso.md) | SAML, Kerberos, LDAP, federation, provisioning, and revocation. | OAuth/OIDC and service patterns. |
| [Auth Api Service Patterns](auth-api-service-patterns.md) | API keys, mutual TLS, signed requests, and workload identity boundaries. | TLS and API protection. |

### Application security and cryptography

| Note | What it teaches | Continue with |
|---|---|---|
| [Web Security Owasp](web-security-owasp.md) | Common web application weakness classes and the controls used to prevent them. | API and authorization design. |
| [Security Cryptography Fundamentals](security-cryptography-fundamentals.md) | Encryption, password hashing, message authentication, and signatures. | TLS and secret lifecycle. |
| [Security Https Tls](security-https-tls.md) | Certificates, endpoint identity, TLS configuration, and browser transport policy. | Workload identity and secrets. |
| [Security Api Protection](security-api-protection.md) | Request validation, authorization boundaries, abuse controls, and API key limitations. | Identity and observability. |
| [Security Secrets Management](security-secrets-management.md) | Secret creation, delivery, access, rotation, revocation, and audit. | Cloud identity and release pipelines. |
| [Security Fundamentals](security-fundamentals.md) | Security properties, layered controls, and foundational design practices. | Threat modeling and every specialized branch. |
| [Threat Modeling](threat-modeling.md) | A repeatable process using system boundaries, abuse cases, and risk decisions. | Secure design and architecture review. |

### Mobile security and operations

| Note | What it teaches | Continue with |
|---|---|---|
| [Mobile Security Owasp](mobile-security-owasp.md) | Mobile threat categories and platform-specific security concerns. | MASVS and application architecture. |
| [Mobile Security Masvs](mobile-security-masvs.md) | A verification standard for defining and checking mobile security requirements. | The mobile threat categories and test strategy. |
| [Mobile App Protection](mobile-app-protection.md) | What client-side obfuscation, tamper signals, and certificate pinning can and cannot protect. | Platform identity and threat modeling. |
| [Security Incident Response](security-incident-response.md) | Preparation, detection, containment, evidence handling, recovery, and learning. | Logging, service ownership, and tested recovery. |

## OWASP Top 10 is an awareness list, not a complete test plan

The **OWASP Top 10:2025** is a current awareness document for important web application risk categories. It is useful for vocabulary, prioritizing discussion, and finding further guidance. It does not rank every risk for your particular product, establish that the top three cause a fixed share of incidents, or certify an application as secure. Its 2025 categories are:

1. Broken Access Control
2. Security Misconfiguration
3. Software Supply Chain Failures
4. Cryptographic Failures
5. Injection
6. Insecure Design
7. Authentication Failures
8. Software or Data Integrity Failures
9. Security Logging and Alerting Failures
10. Mishandling of Exceptional Conditions

Choose verification depth from the system's assets, exposure, consequences, and applicable obligations. OWASP ASVS provides a more detailed, versioned set of application security requirements that can be selected and checked; it is a better starting point for turning a broad awareness category into explicit testable requirements. Neither a checklist nor an automated scan can determine whether all controls are appropriate or correctly enforced in a particular system.

## A practical review loop

When reviewing a feature or service, walk the data and authority end to end:

1. **State the protected outcome.** Name the asset and the unacceptable disclosure, change, interruption, or safety consequence.
2. **Draw the boundary.** Identify callers, processes, data stores, third parties, and the points where identity or input crosses a trust boundary.
3. **Write the decision.** Specify which principal can take which action on which resource, under what conditions, and where the decision is enforced.
4. **Exercise both paths.** Test an allowed operation and a denied one, including another user's object, expired or missing identity, malformed input, and alternate entry points.
5. **Limit secrets and effects.** Scope credentials, validate destinations and inputs, use established cryptographic libraries, and make high-impact actions observable and recoverable.
6. **Plan for failure.** Check dependency outages, partial writes, retries, stale policy, key rotation, backup restoration, and incident ownership.
7. **Revisit after change.** A new API, dependency, role, region, or data flow can change the assumptions even when the feature name stays the same.

This is a review aid, not a universal compliance checklist. Risk acceptance, evidence retention, regulatory requirements, and testing scope belong to the responsible organization and the system's context.

## Tools and evidence

Static analysis, dynamic testing, dependency and image scanning, secret scanning, penetration testing, logging, and policy review find different classes of problems. A clean result from one tool says only that the tool found no issue within its rules, configuration, inputs, and observation window. It does not prove absence of vulnerabilities.

Use tools as part of a defined question: what code or behavior is examined, which identity and environment are used, what result is expected, who triages findings, and how will a fix be verified? The [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/) provides implementation-oriented guidance for specific topics; use the relevant sheet and version rather than assuming a general checklist covers your system. Prefer maintained tools and their official documentation. Avoid choosing a product solely from a static vendor list in an old note.

## Connections to other areas

- [Cloud Overview](../cloud/cloud-overview.md) and [Cloud Networking Security](../cloud/cloud-networking-security.md) — provider responsibility, workload identity, network boundaries, and regional recovery.
- [Databases Monitoring Security](../databases/databases-monitoring-security.md) — database permissions, row-level controls, sensitive data, and audit evidence.
- [Devops Overview](../devops/devops-overview.md) — deployment authority, build provenance, operational telemetry, and incident ownership.
- [Architecture Overview](../architecture/architecture-overview.md) — boundaries, dependency direction, change impact, and secure design tradeoffs.
- [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) — protocol behavior and the transport/application boundary.

## Self-check

**Why is checking login alone insufficient for `GET /invoices/{id}`?**  
Login establishes a principal; it does not establish that the principal may read the selected invoice. The resource operation needs an authorization decision based on the user's relationship to that invoice.

**Does a WAF make a vulnerable application safe?**  
No. It may block some observed request patterns, but it can miss new encodings, alternate routes, authenticated workflows, or business-logic abuse. Keep server-side authorization and input handling correct, and test the application itself.

**Are environment variables a secrets-management system?**  
No. They are a delivery mechanism whose visibility and lifecycle depend on the runtime and operators. A secret-management design also needs access policy, rotation, revocation, audit, and a response to exposure. Do not assume that any one storage mechanism is safe in every environment.

**What can a passing static scan establish?**  
Only that the configured analyzer did not report a matching issue in the analyzed inputs under its current rules. It cannot establish runtime behavior, business authorization, deployment configuration, or absence of undiscovered weaknesses.

## Sources and standards

- [NIST SP 800-12 Rev. 1, *An Introduction to Information Security*](https://csrc.nist.gov/pubs/sp/800/12/r1/final) — information security concepts and objectives.
- [NIST Cybersecurity Framework 2.0](https://www.nist.gov/cyberframework) and its [official CSF 2.0 publication](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) — Govern, Identify, Protect, Detect, Respond, and Recover outcomes.
- [Saltzer and Schroeder, *The Protection of Information in Computer Systems*](https://web.mit.edu/Saltzer/www/publications/protection/) — foundational design principles and their original context.
- [OWASP Top 10:2025](https://owasp.org/Top10/2025/) — awareness categories; not a system-specific risk ranking.
- [OWASP Application Security Verification Standard](https://asvs.owasp.org/) — versioned, testable application security requirements.
- [NIST SP 800-218, Secure Software Development Framework](https://csrc.nist.gov/pubs/sp/800/218/final) — secure development practices across the software lifecycle.

---

*Originally created 2025-12-22; substantively reviewed and rewritten in English 2026-11-07.*
