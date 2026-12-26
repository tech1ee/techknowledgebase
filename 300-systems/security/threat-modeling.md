---
title: "Threat Modeling: Trust Boundaries, STRIDE & Attack Trees"
created: 2026-07-25
modified: 2026-12-26
type: concept
status: published
lang: en
tags:
  - topic/security
  - topic/architecture
  - threat-modeling
  - type/concept
  - level/intermediate
prerequisites:
  - "security-fundamentals.md"
related:
  - "web-security-owasp.md"
  - "security-api-protection.md"
  - "../../400-ai-ml/05-production/ai-security-safety.md"
primary_sources:
  - title: "Adam Shostack — Threat Modeling: Designing for Security"
    url: "https://shostack.org/books/threat-modeling-book"
    accessed: "2026-12-26"
  - title: "OWASP Threat Modeling Process"
    url: "https://owasp.org/www-community/Threat_Modeling_Process"
    accessed: "2026-12-26"
  - title: "Threat Modeling Manifesto"
    url: "https://www.threatmodelingmanifesto.org/"
    accessed: "2026-12-26"
---

# Threat Modeling: Trust Boundaries, STRIDE & Attack Trees

**Threat modeling** is the structured engineering habit of asking *"how could a motivated attacker break this design?"* **before** writing code—when fixing a flawed authorization boundary takes a 10-minute whiteboard edit instead of a 6-month emergency rewrite after a breach.

Adam Shostack distills the entire discipline into **four practical questions** that fit cleanly inside any design RFC:

1. **What are we working on?** (Draw a Data Flow Diagram showing assets, data stores, and **trust boundaries**.)
2. **What can go wrong?** (Walk every trust-boundary crossing systematically using **STRIDE** or **Attack Trees**.)
3. **What are we going to do about it?** (Mitigate, eliminate, transfer, or explicitly accept each risk with owner sign-off.)
4. **Did we do a good enough job?** (Verify mitigations with automated negative security tests and revisit when architecture changes.)

---

## 1. Start with Trust Boundaries (Data Flow Diagram)

A **trust boundary** marks any transition where privilege level or data trustworthiness changes—such as an unauthenticated browser hitting your API Gateway, a web service reading user-uploaded files, or an LLM agent processing untrusted web pages before calling tools.

```mermaid
flowchart LR
    subgraph Untrusted["Untrusted Zone"]
        U["External User / Attacker"]
    end
    subgraph Edge["DMZ / Edge Boundary"]
        GW["API Gateway + Auth"]
    end
    subgraph Core["Privileged Internal Zone"]
        Svc["Payment Service"]
        DB[("Ledger DB")]
    end
    U -->|Trust Boundary 1| GW
    GW -->|Trust Boundary 2| Svc
    Svc --> DB
```

Every arrow crossing a boundary is an **attack surface** requiring authentication, validation, authorization, encryption, and audit logging.

---

## 2. STRIDE Threat Checklist (Applied Per Boundary Crossing)

| Letter | Threat | Core Question | Typical Architectural Mitigation |
|---|---|---|---|
| **S** | **Spoofing** | Can an attacker impersonate another user, service, or webhook sender? | Strong auth (OIDC/Passkeys), mTLS/SPIFFE, HMAC webhook verification |
| **T** | **Tampering** | Can data be altered in transit, in client storage, or in a cache/DB? | TLS 1.3, AEAD encryption with AAD, server-side pricing/validation, signed tokens |
| **R** | **Repudiation** | Can someone perform a high-risk action and deny doing it later? | Immutable append-only audit logs with actor, timestamp, resource ID, and `trace_id` |
| **I** | **Information Disclosure** | Can unauthorized callers read PII, secrets, or cross-tenant records? | Object-level authz (BOLA checks), DB RLS, envelope encryption, secret redaction in logs |
| **D** | **Denial of Service** | Can an attacker exhaust CPU, RAM, DB connections, or third-party billing quotas? | Edge WAF, cost-weighted [Rate Limiting](../architecture/architecture-rate-limiting.md), strict payload/timeout limits, bulkheads |
| **E** | **Elevation of Privilege** | Can a low-privilege user or compromised pod execute admin actions? | Least-privilege IAM/RBAC, default-deny policies, sandboxed execution (gVisor/Firecracker) |

---

## 3. Attack Trees for High-Stakes Flows

When protecting crown jewels (payment settlement, signing keys, customer PII), complement STRIDE with an **Attack Tree** whose root is the attacker's goal (`Steal customer funds`) decomposed into `OR` / `AND` sub-goals (`Compromise CI pipeline` OR `Exploit BOLA on payout API` OR `Phish admin without hardware MFA`). Attack trees expose the **cheapest attack path** immediately—preventing teams from over-investing in exotic cryptography while leaving a wide-open admin endpoint unprotected.

---

## Sources & Further Reading

- **[Threat Modeling Manifesto](https://www.threatmodelingmanifesto.org/)** — Core values, principles, and anti-patterns distilled by leading security architects.
- **[Adam Shostack — Threat Modeling: Designing for Security](https://shostack.org/books/threat-modeling-book)** — Comprehensive engineering guide to the Four Questions and STRIDE.
- **[AI Security & Agent Threat Modeling](../../400-ai-ml/05-production/ai-security-safety.md)** — Extending trust-boundary modeling to indirect prompt injection and autonomous tool execution.
