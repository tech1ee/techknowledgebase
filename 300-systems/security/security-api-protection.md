---
title: "API Security Protection: OWASP API Top 10, BOLA, DPoP & Gateway Controls"
created: 2025-12-22
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/security
  - topic/api
  - owasp
  - type/guide
  - level/intermediate
prerequisites:
  - "security-fundamentals.md"
  - "../architecture/api-design.md"
related:
  - "web-security-owasp.md"
  - "auth-oauth2-oidc.md"
  - "../architecture/architecture-rate-limiting.md"
primary_sources:
  - title: "OWASP API Security Top 10 (2023)"
    url: "https://owasp.org/API-Security/editions/2023/en/0x11-t10/"
    accessed: "2026-12-26"
  - title: "IETF RFC 9449 — OAuth 2.0 Demonstrating Proof of Possession (DPoP)"
    url: "https://www.rfc-editor.org/rfc/rfc9449"
    accessed: "2026-12-26"
  - title: "IETF RFC 8725 — JSON Web Token Best Current Practices"
    url: "https://www.rfc-editor.org/rfc/rfc8725"
    accessed: "2026-12-26"
---

# API Security Protection: OWASP API Top 10, BOLA, DPoP & Gateway Controls

Modern web, mobile, and AI clients expose dozens of granular JSON and gRPC endpoints directly to the internet. Traditional WAFs cannot catch the #1 API breach vector—**Broken Object Level Authorization (BOLA)**—because the HTTP syntax looks 100% valid while an attacker simply changes `/orders/1042` to `/orders/1043`. Protecting APIs requires combining **gateway edge hygiene** with **strict domain-layer authorization**.

---

## 1. OWASP API Security Top 10 (2023 — Current Official Edition)

| ID | Vulnerability | Concrete Attack Example | Non-Negotiable Control |
|---|---|---|---|
| **API1** | **Broken Object Level Authorization (BOLA)** | Authenticated User A requests `GET /v1/invoices/9981` belonging to User B | Enforce `WHERE id = $1 AND tenant_id = $auth_tenant` in the domain/repository layer + DB RLS; never rely solely on unguessable UUIDs |
| **API2** | **Broken Authentication** | Accepting `alg: none` JWTs, missing `aud`/`iss` validation, unlimited OTP guessing | Validate `iss`, `aud`, `exp`, and pinned algorithms (RFC 8725); enforce short-lived access tokens + refresh token rotation; consider **DPoP** (RFC 9449) or mTLS sender-constrained tokens for high-value APIs |
| **API3** | **Broken Object Property Level Authorization** | Mass assignment (`PATCH /me` with `{"role": "admin"}`) or returning raw ORM models leaking internal `password_hash` / PII fields | Use strict explicit allowlist DTOs for both **input deserialization** and **output serialization** |
| **API4** | **Unrestricted Resource Consumption** | Requesting `?limit=1000000`, deeply nested GraphQL queries, or huge file uploads | Enforce hard max page sizes (`<= 100`), payload byte limits, GraphQL depth/complexity budgets, and cost-weighted [Rate Limiting](../architecture/architecture-rate-limiting.md) |
| **API5** | **Broken Function Level Authorization** | Regular user calling `DELETE /v1/admin/users/5` because admin routes only hid UI buttons | Enforce declarative RBAC/ABAC policy middleware on every controller/handler; default deny |
| **API6** | **Unrestricted Access to Sensitive Business Flows** | Automated bots scalping limited inventory, spamming promo codes, or draining SMS OTP credits | Combine per-account quotas, behavioral risk scoring, device attestation (Play Integrity / App Attest), and step-up challenges |
| **API7** | **Server-Side Request Forgery (SSRF)** | Webhook registration pointing to `http://169.254.169.254/latest/meta-data/` | Resolve DNS first, reject private/loopback/link-local IPs at socket dial time (preventing DNS rebinding), route outbound webhooks through an isolated egress proxy |
| **API8** | **Security Misconfiguration** | Overly permissive CORS, unencrypted endpoints, verbose internal error payloads | Enforce TLS 1.3, explicit CORS origin allowlists, strict `Content-Type` checking, sanitized errors |
| **API9** | **Improper Inventory Management** | Forgotten `/v1-beta/debug` or shadow APIs bypassing new auth middleware | Generate routes from versioned OpenAPI/Protobuf specs; sunset & retire old versions at the API Gateway |
| **API10** | **Unsafe Consumption of APIs** | Trusting third-party webhook/API JSON without schema validation, TLS checks, or timeouts | Validate all upstream third-party responses with strict schemas, short deadlines, and bounded redirects |

---

## 2. Responsibility Split: API Gateway vs Domain Service

```mermaid
flowchart LR
    Client["Client"] --> GW["API Gateway (Coarse Policy)<br/>TLS · WAF · Rate Limit · JWT Signature · Schema Size"]
    GW -->|Verified Principal + Trace ID| Svc["Domain Service (Fine Policy)<br/>Object Authz (BOLA) · Property Allowlist · Business Rules"]
    Svc --> DB[("Authoritative DB + RLS")]
```

- **Gateway handles:** TLS termination, DDoS/WAF, token signature/expiry check, stripping forged internal headers (`X-User-Id`), coarse rate limits, and routing.
- **Domain Service handles:** Object ownership (`tenant_id` / `owner_id`), role & attribute permissions (ABAC/ReBAC), explicit input/output DTO filtering, and idempotency.

---

## Sources & Further Reading

- **[OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)** — Official threat catalog and real-world breach examples.
- **[RFC 9449 — OAuth 2.0 DPoP](https://www.rfc-editor.org/rfc/rfc9449)** — Sender-constraining access tokens to client private keys so stolen bearer tokens cannot be replayed.
- **[RFC 8725 — JWT Best Current Practices](https://www.rfc-editor.org/rfc/rfc8725)** — Mandatory validation checks preventing signature confusion and token replay.
