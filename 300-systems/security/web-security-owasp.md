---
title: "OWASP Top 10 (2025): Critical Web Application Security Risks & Defenses"
created: 2025-12-22
modified: 2026-12-26
type: concept
status: published
lang: en
tags:
  - topic/security
  - topic/web-security
  - owasp
  - type/concept
  - level/intermediate
prerequisites:
  - "security-fundamentals.md"
related:
  - "security-api-protection.md"
  - "threat-modeling.md"
  - "../../400-ai-ml/05-production/ai-security-safety.md"
primary_sources:
  - title: "OWASP Top 10:2025 — Official Web Application Security Risks"
    url: "https://owasp.org/Top10/"
    accessed: "2026-12-26"
  - title: "OWASP Cheat Sheet Series"
    url: "https://cheatsheetseries.owasp.org/"
    accessed: "2026-12-26"
  - title: "MDN Web Docs — Content Security Policy (CSP)"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP"
    accessed: "2026-12-26"
---

# OWASP Top 10 (2025): Critical Web Application Security Risks & Defenses

The **OWASP Top 10 (2025)** is the global baseline consensus of the ten highest-impact web application vulnerability classes observed across real-world breaches and security assessments. Compared to 2021, the 2025 edition folds Server-Side Request Forgery (SSRF) directly into **A01 Broken Access Control**, elevates **A03 Software Supply Chain Failures** beyond simple library version checks, and introduces **A10 Mishandling of Exceptional Conditions** to address fail-open error paths.

---

## Complete OWASP Top 10 (2025) Engineering Reference

| Rank | Category | What Breaks in Practice | Primary Engineering Defense |
|---|---|---|---|
| **A01:2025** | **Broken Access Control** *(includes SSRF)* | Missing tenant/object ownership checks (IDOR/BOLA), privilege escalation, or fetching attacker-controlled internal URLs (`169.254.169.254`) | Deny by default; enforce server-side object/tenant authorization on *every* endpoint (plus DB RLS where applicable); block private/link-local CIDRs and require IMDSv2 on outbound fetches |
| **A02:2025** | **Security Misconfiguration** | Public cloud storage buckets, default credentials, stack traces leaked in HTTP 500s, permissive CORS (`*` with credentials), missing security headers | Harden IaC templates; automate CSPM checks; enforce `Strict-Transport-Security`, strict `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, and disable debug flags in prod |
| **A03:2025** | **Software Supply Chain Failures** | Compromised npm/PyPI packages, typosquatting, hijacked GitHub Actions, unverified container base images | Pin dependencies by lockfile + cryptographic digest; generate SBOMs; enforce SLSA provenance; run automated SCA/CVE gates and least-privilege CI OIDC tokens |
| **A04:2025** | **Cryptographic Failures** | Plaintext PII/tokens in transit or logs, weak hashes (MD5/SHA-1 for passwords), static hardcoded IVs/keys, broken TLS validation | Enforce TLS 1.3; hash passwords with Argon2id (or scrypt/bcrypt); use AEAD ciphers (AES-256-GCM / ChaCha20-Poly1305) with Cloud KMS envelope encryption |
| **A05:2025** | **Injection** *(SQLi, XSS, Command, Template)* | Concatenating untrusted user input into SQL queries, OS shell commands, HTML templates, or LDAP/NoSQL filters | Use parameterized prepared statements (`$1, $2`), never `shell=True`; context-aware auto-escaping + strict nonce-based CSP (`script-src 'nonce-...'`) |
| **A06:2025** | **Insecure Design** | Architectural flaws before a single line of code is written: no rate limits on password resets, client-trusted prices, missing multi-tenant boundaries | Perform [Threat Modeling](threat-modeling.md) before coding; keep authoritative state, pricing, and policy checks strictly server-side |
| **A07:2025** | **Authentication Failures** | Credential stuffing without rate limits, weak/reused passwords, session fixation, predictable reset tokens, missing MFA on privileged accounts | Prefer Passkeys (WebAuthn/FIDO2) and phishing-resistant MFA; `HttpOnly; Secure; SameSite=Lax` cookies; rotate session IDs on login; bind JWTs with short TTLs |
| **A08:2025** | **Software or Data Integrity Failures** | Insecure deserialization (`pickle`, Java `ObjectInputStream`), unverified webhook payloads, unsigned auto-updates | Never deserialize untrusted binary graphs; verify HMAC signatures with constant-time comparison (`hmac.compare_digest`); enforce signed CI artifacts |
| **A09:2025** | **Security Logging and Alerting Failures** | Unlogged failed logins, missing audit trails for admin/role mutations, or logs leaking bearer tokens & PII | Emit structured audit logs (actor, tenant, action, resource ID, outcome, `trace_id`), redact secrets/PII centrally, ship to tamper-evident storage with anomaly alerts |
| **A10:2025** | **Mishandling of Exceptional Conditions** | Catching an auth/quota exception and silently **failing open**, partial half-committed transactions leaving corrupt access state, leaking secrets in stack traces | Fail **closed** on security checks (`try/except` denies by default); roll back state atomically on errors; return sanitized error envelopes with opaque `correlation_id` |

---

## High-Value Quick Checks Before Every Release

1. **Authorization Tests (A01):** Every mutating or private-read endpoint has an automated test proving *User B cannot read, edit, or delete User A's resource ID*.
2. **No String-Concatenated Queries or Shells (A05):** Static checks reject raw SQL f-strings, `eval`, `pickle.loads`, and `subprocess(..., shell=True)` on external input.
3. **Fail-Closed Exceptions (A10):** Test what happens when your auth service, policy engine, or database times out—verify the endpoint returns `503`/`403`, never accidentally skips the guard!
4. **AI Extensions:** If your web app embeds LLMs or autonomous tool-using agents, layer the [OWASP LLM & Agentic Top 10 (2026)](../../400-ai-ml/05-production/ai-security-safety.md) on top of these web fundamentals.

---

## Sources & Further Reading

- **[OWASP Top 10:2025](https://owasp.org/Top10/)** — Official category definitions, CWE mappings, and prevention guidance.
- **[OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)** — Actionable language-agnostic guides for Auth, CSP, SQLi, SSRF, and Cryptography.
- **[OWASP API Security Protection](security-api-protection.md)** — Specialized controls for REST, GraphQL, and gRPC APIs.
