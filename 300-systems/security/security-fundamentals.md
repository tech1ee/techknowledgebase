---
title: "Security Fundamentals: A Practical Mental Model"
created: 2025-12-22
modified: 2026-11-07
type: concept
status: published
area: security
lang: en
tags:
  - topic/security
  - type/concept
  - level/beginner
related:
  - "security-overview.md"
  - "security-cryptography-fundamentals.md"
  - "threat-modeling.md"
  - "../networking/04-operations/network-security-fundamentals.md"
  - "auth-authorization-models.md"
reading_time: 16
difficulty: 4
---

# Security Fundamentals: A Practical Mental Model

Security becomes easier to reason about when we stop treating it as a collection of scary attack names. Start with a system, the things people need from it, and the ways those things might fail. Then connect a threat to a weakness, decide which consequences matter, select controls, and test whether those controls work at the actual boundary.

This chapter builds that mental model. It is a foundation, not a complete threat-modeling method or a compliance guide. Use [Security Overview](security-overview.md) for the map of the whole security section, and [Threat Modeling](threat-modeling.md) when you are ready to apply STRIDE to a specific design.

## Start with a concrete question

Imagine an invoice service. Alice signs in and asks to read invoice `481`. The request can be authenticated successfully and still be unsafe: invoice `481` might belong to another customer. To assess the feature, ask:

1. Which asset or outcome matters? Here, it is the confidentiality and integrity of customer invoices.
2. Who can act on it? A customer, support operator, billing worker, or compromised service may reach the operation through different routes.
3. What must be true before the operation succeeds? The caller must have a valid identity and permission for this invoice in this tenant and context.
4. What if an assumption fails? The service should deny the read, emit a useful security event without logging secrets, and leave the requester's own data unaffected.

This line of thought is more useful than starting from “we need a WAF” or “we need encryption.” Those controls may help, but neither decides whether Alice can read someone else's invoice.

## The vocabulary: connect the parts of a risk

| Term | Meaning | Invoice example |
|---|---|---|
| **Asset** | Something whose loss or misuse matters. | Invoice contents, customer identity, or service availability. |
| **Threat source** | A person, process, event, or circumstance that could cause harm. | A malicious customer, stolen account, software defect, operator error, or outage. |
| **Threat event** | A specific way harm could occur. | A signed-in customer changes an invoice ID and receives another tenant's data. |
| **Vulnerability** | A weakness or condition that makes the event possible or more damaging. | The handler checks that the user is signed in but never checks invoice ownership. |
| **Impact** | The consequence if the event occurs. | Privacy breach, financial harm, contractual obligations, or loss of trust. |
| **Control** | A measure intended to prevent, detect, limit, or recover from harm. | A server-side object authorization check, restricted data access, and an alert for suspicious reads. |
| **Risk** | A context-dependent judgment about the possibility and consequences of harm. | How likely this path is to be abused and how serious a successful disclosure would be. |

A threat is not the same thing as a vulnerability, and neither alone tells you the risk. A risk statement needs a plausible event and its consequences. A control is a design or operational response; its existence does not prove that it is correctly configured or effective.

The risk-management process in NIST SP 800-30 is a useful reference for analyzing threats and impacts. In real organizations, risk decisions also depend on business context, uncertainty, obligations, and who has authority to accept residual risk.

## Security properties: CIA is a lens, not the whole system

The **confidentiality, integrity, and availability (CIA)** model asks three helpful questions about information and services:

| Property | Question | Example failure |
|---|---|---|
| **Confidentiality** | Can information be seen only by parties with appropriate authority? | Alice receives another tenant's invoice. |
| **Integrity** | Can information be changed only in authorized, understandable ways? | A request silently changes the invoice's destination account. |
| **Availability** | Can an authorized user obtain a service when it is needed? | A faulty queue or denial-of-service event prevents payment processing. |

The model is a compact vocabulary, not a complete definition of security and not proof that a system is protected. Authenticity, accountability, privacy, safety, resilience, and recovery may also matter. The right properties and priorities depend on the system. A public brochure and a prescription record do not have the same confidentiality needs; an emergency service may have availability requirements that outweigh a small performance gain.

Security choices can trade properties against one another. Replicas may improve service continuity while adding data copies and access paths to protect. A new approval step may reduce unauthorized changes while making a legitimate recovery slower. Identify the consequence and test the whole operational process; do not claim a universal “best” balance.

## STRIDE: prompts for exploring threats

**STRIDE** is a threat-classification mnemonic associated with Microsoft's threat-modeling practice. It helps a team ask a consistent set of questions. The categories are not a complete risk rating and their mappings to security properties are prompts, not a one-to-one proof:

| Category | Ask | Invoice-service example |
|---|---|---|
| **Spoofing** | Could an actor pretend to be another user, service, or component? | A stolen session is used as Alice. |
| **Tampering** | Could data, code, or a request be changed without authorization? | The client changes invoice `481` to `482`. |
| **Repudiation** | Could a material action occur without adequate evidence to investigate it? | A refund is issued, but the system cannot establish which authorized workflow initiated it. |
| **Information disclosure** | Could information reach a party that should not see it? | The API returns another tenant's invoice. |
| **Denial of service** | Could a resource be exhausted or a service be made unusable? | Expensive invoice exports can be triggered without bounded access or work. |
| **Elevation of privilege** | Could a principal gain authority beyond its intended scope? | A support role can change billing settings because a broad admin permission is reused. |

A STRIDE session becomes useful when the team draws a real data-flow diagram, marks trust boundaries, and records concrete threat scenarios. Listing six categories without examining the system is a vocabulary exercise, not a completed threat model. See [Threat Modeling](threat-modeling.md) for a repeatable process and worked examples.

### Attack surface and trust boundaries

The **attack surface** is the set of interfaces, inputs, identities, dependencies, and operational paths through which a system can be affected. It includes more than open network ports: import files, webhooks, administrative consoles, build runners, support tools, package updates, scheduled jobs, and recovery procedures may all matter.

A **trust boundary** is where assumptions change—for example, when bytes from a browser become a server request, when a service calls a database, or when a build system receives a release credential. Marking the boundary tells reviewers where identity, input, authority, and error handling must be reconsidered. “Internal network” is not itself proof of trust.

The idea of reducing unnecessary surface is sound, but “minimize attack surface” does not mean remove every feature or hide all details. Remove unused exposure, limit the authority available at each interface, and ensure the remaining paths are understood and monitored.

## Design principles that lead to testable decisions

Jerome Saltzer and Michael Schroeder's 1975 paper describes security-design principles that remain useful as review questions. They are not a checklist that can certify a product:

- **Least privilege:** what is the smallest authority needed for this task, identity, data set, and time window?
- **Complete mediation:** is every sensitive operation checked, including alternate APIs, background workers, exports, and retries?
- **Fail-safe defaults:** when identity or policy cannot be established, does the protected action default to denial? A separately designed recovery path may be needed for availability.
- **Economy of mechanism:** can the security-critical path be kept small enough to inspect and test?
- **Open design:** does protection depend on controlled secrets and sound implementation rather than a hidden algorithm?
- **Separation of privilege:** should a high-impact action require more than one independently controlled authority?
- **Least common mechanism:** can shared state or shared mechanisms create cross-user leakage or accidental authority?
- **Psychological acceptability:** is the secure workflow understandable enough that people can follow it without unsafe workarounds?

The related open-design intuition is especially important in cryptography: a system should not rely on keeping its algorithm secret in place of protecting keys and validating the implementation. This does not require publishing credentials or revealing every operational detail. Learn the concrete cryptographic mechanisms in [Security Cryptography Fundamentals](security-cryptography-fundamentals.md).

## Defense in depth: independent opportunities to prevent and limit harm

**Defense in depth** combines controls at different points so that one missed defect does not automatically become a major incident. For Alice's invoice request, layers might include strong account recovery, server-side object authorization, database access scoped to the service, output minimization, rate limits for expensive operations, and an alert for unusual cross-tenant access.

```mermaid
flowchart LR
    A[Identify asset and context] --> B[Describe threat event]
    B --> C[Find assumptions and weaknesses]
    C --> D[Choose preventive controls]
    D --> E[Test allowed and denied paths]
    E --> F[Detect and limit failures]
    F --> G[Recover and revise the design]
    G --> A
```

Layers are not automatically independent. If the application and the monitoring system trust the same compromised credential, two controls may fail together. A web firewall can help filter some traffic but cannot replace correct authorization in application code. Backups help only if access is controlled and restoration has been tested. Monitoring helps only if signals are useful, reviewed, and connected to a response owner.

### Classify controls by the job they do

Controls can be grouped by function and by type. These groupings help explain a design; the names do not guarantee effectiveness.

| Function | Purpose | Examples |
|---|---|---|
| **Preventive** | Reduce the chance that an unwanted event succeeds. | Object-level authorization, patching, restrictive network rules. |
| **Detective** | Reveal an event or an important change. | Audit events, alerts, integrity monitoring. |
| **Corrective / recovery** | Limit consequences and restore a known-good state. | Credential revocation, incident containment, verified backups. |
| **Deterrent** | Discourage a behavior or make consequences clear. | Visible policy, access notification, enforcement process. |
| **Compensating** | Reduce risk when the preferred control is unavailable. | Isolating a legacy service and narrowing its callers while a replacement is planned. |

A single mechanism may have more than one role. A firewall rule may prevent some paths and provide a log signal; a log alone does not block the request. Organizational controls include ownership, training, and change processes; technical controls include code, identity policy, and configuration; physical controls protect facilities and devices. Good designs make the owner, scope, failure behavior, and evidence of each important control explicit.

## Least privilege: scope authority, do not just name a role

Least privilege is often implemented too coarsely. Giving a user the role `customer` does not answer which tenant, record, action, or time period the user's authority covers. Similarly, a build pipeline that can deploy to every environment has more power than one that can publish only its own service to a reviewed target.

A useful pattern is to check both a capability and the relationship between principal and resource. The following **teaching model** deliberately uses a small policy; a real system may also support delegated access, support workflows, ownership transfer, or emergency access. Those rules must be stated and tested rather than added as invisible exceptions.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Principal:
    subject_id: str
    tenant_id: str
    capabilities: frozenset[str]

@dataclass(frozen=True)
class Invoice:
    invoice_id: str
    owner_id: str
    tenant_id: str

def may_read_invoice(caller: Principal, invoice: Invoice) -> bool:
    return (
        "invoice:read" in caller.capabilities
        and caller.tenant_id == invoice.tenant_id
        and caller.subject_id == invoice.owner_id
    )

alice = Principal("alice", "north", frozenset({"invoice:read"}))
alice_invoice = Invoice("481", "alice", "north")
other_tenant_invoice = Invoice("482", "bob", "south")

def capability_only(caller: Principal, invoice: Invoice) -> bool:
    # Counterexample: this ignores which tenant and owner the record belongs to.
    return "invoice:read" in caller.capabilities

assert may_read_invoice(alice, alice_invoice)
assert not may_read_invoice(alice, other_tenant_invoice)
assert capability_only(alice, other_tenant_invoice)  # unsafe policy
print("Own invoice allowed; cross-tenant invoice denied; capability-only check is unsafe.")
```

Expected output:

```text
Own invoice allowed; cross-tenant invoice denied; capability-only check is unsafe.
```

This example shows why the decision belongs close to the protected operation and why a positive test alone is insufficient. Add negative tests: wrong tenant, wrong owner, missing capability, expired identity, and alternate access path. In a production service, derive principal attributes from trusted identity context, use the organization's actual policy model, and avoid relying on client-supplied tenant or owner fields.

For infrastructure and administrators, consider distinct service identities, short-lived credentials, explicit approval for exceptional privilege, and rapid revocation. Do not implement privileged access as an in-memory dictionary in an application process: it cannot enforce independent approval, durable expiry, consistent revocation, or audit under concurrency and process failure. Explore policy models in [Auth Authorization Models](auth-authorization-models.md) and workload credentials in [Auth Api Service Patterns](auth-api-service-patterns.md).

## AAA and authentication factors

**AAA** is a common model for access services: **Authentication** establishes an identity, **Authorization** decides what that identity may do, and **Accounting** records relevant activity. The model is useful in network access and service operations, but the word “accounting” does not mean logging every user action or collecting as much personal data as possible.

| Step | Question | Example |
|---|---|---|
| Authentication | Which principal is this, and what evidence supports that claim? | Validate a session or workload credential. |
| Authorization | Is this action allowed on this resource now? | Check Alice's access to invoice `481`. |
| Accounting / audit | What evidence is needed to understand a significant action? | Record actor, action, resource reference, decision, time source, and outcome under a retention policy. |

For multi-factor authentication, keep the established factor classes distinct: **something the claimant knows**, **has**, or **is**. Two passwords are still one factor class. Location, network reputation, device posture, and behavior can be useful risk or context signals; they are not automatically additional independent authentication factors. Recovery matters too: a strong sign-in method with a weak recovery route may leave the account exposed. See the current [NIST SP 800-63B-4 digital identity guidance](https://csrc.nist.gov/pubs/sp/800/63/b/4/final), [Auth Passwordless Mfa](auth-passwordless-mfa.md), and [Auth Sessions Jwt Tokens](auth-sessions-jwt-tokens.md).

Audit records are not magical non-repudiation. Attribution depends on identity lifecycle, shared-account controls, trusted time, integrity protections, access review, and an investigation process. Collect only what the purpose requires, protect the records, and define who can read them.

## Risk assessment: make uncertainty and ownership visible

A common shortcut is `risk = likelihood × impact`, followed by a 1–25 score. That can help structure a conversation, but the numbers are usually ordinal judgments—not precise probabilities. Multiplying them can create false precision, and a matrix cannot show every dependency, uncertainty, or control interaction.

A practical assessment records the scenario and decision in plain language:

| Scenario | Existing condition | Consequence | Response to evaluate |
|---|---|---|---|
| A customer can enumerate invoice IDs. | The endpoint checks sign-in but not object authorization. | Another customer's financial details may be exposed. | Enforce per-object policy, test denial cases, and alert on suspicious access. |
| A release credential is stolen. | One long-lived credential can change production. | An attacker could publish malicious code. | Narrow scope, use short-lived identity, require reviewed release evidence, and practice revocation. |
| A key is lost during recovery. | Backups exist but the key lifecycle is undocumented. | Data may be permanently unreadable. | Test key backup/recovery separately from data restore and define custodians. |

For each scenario, estimate likelihood and impact using evidence available to the team, record uncertainty, identify the control owner, and decide whether to reduce, avoid, share/transfer part of, or accept the risk. Sharing a financial loss does not transfer every operational or legal responsibility. Acceptance should be explicit, authorized, time-bounded where appropriate, and revisited when conditions change.

Do not rank an SQL injection as “20” and assume the decision is complete. A parameterized query, constrained database identity, and meaningful test evidence are specific controls; a numeric label is not. NIST SP 800-30 provides a fuller risk-assessment process. [Threat Modeling](threat-modeling.md) applies these questions to system components and data flows.

## Threat actors and attack models

Labels such as “criminal,” “insider,” “activist,” or “state-sponsored” may help describe motivation or resources, but they do not predict exactly what someone can do. A useful model states the actor's relevant access, capabilities, incentives, and constraints for this system. A curious user with a valid account can expose a cross-tenant bug even without being a sophisticated attacker; a well-funded adversary may target a supplier or build pipeline rather than the production login.

The **Cyber Kill Chain** is one historically influential model of an intrusion campaign. Its stages can help a team look for opportunities to detect or interrupt an operation, but real activity can skip, repeat, or combine stages. **MITRE ATT&CK** catalogs observed adversary tactics and techniques for threat-informed defense. It is not a universal chronological script, a guarantee that every technique applies, or a substitute for testing the controls in your environment.

Use these models to ask better questions: what evidence could reveal the behavior, what authority would the actor gain, and what action would contain it? Do not paste a generic matrix into a risk report and call the result an assessment.

## Standards and compliance: related, but not interchangeable

Different references answer different questions:

- **NIST Cybersecurity Framework 2.0** organizes cybersecurity risk outcomes into Govern, Identify, Protect, Detect, Respond, and Recover. It does not prescribe a single way to achieve them and is not itself a product certification.
- **NIST SP 800-53** is a catalog of security and privacy controls that organizations can select and tailor to context. A control catalog is not a claim that every control applies identically to every system.
- **SOC 2** is an independent attestation/reporting engagement against selected Trust Services Criteria, not a product security certification. Scope, period, exceptions, and the report matter; consult the AICPA material and the actual report rather than treating the label as a security guarantee.
- **Privacy laws and sector or payment requirements** such as GDPR, HIPAA, or PCI DSS have distinct scopes and obligations. Applicability depends on actual roles, data, activities, jurisdiction, and current rules; this chapter is not legal advice.

A compliance artifact can provide useful evidence and accountability, but “compliant” is not equivalent to “secure in every respect.” Likewise, a security control is not automatically a legal requirement just because it appears in a framework. For software lifecycle practices, see the NIST SSDF material linked from [Security Overview](security-overview.md).

## A short history of ideas, not a timeline of “firsts”

Security practice predates networked computers. A few reference points explain why today's methods emphasize design and ongoing risk:

- **1975 — Saltzer and Schroeder:** published a set of principles for protecting information in computer systems, including least privilege and complete mediation.
- **2014 onward — NIST CSF:** provides an outcome-oriented approach for cybersecurity risk; version 2.0, published in 2024, added an explicit Govern function and broadened its audience.
- **Threat modeling and operational frameworks:** methods such as STRIDE and ATT&CK give teams structured prompts and shared vocabulary, while remaining models rather than complete representations of every adversary or system.

Historical stories about a single “first virus,” a universal security turning point, or one incident proving a sweeping rule are easy to oversimplify. Learn technical history through the original source and its context. For modern implementation details, follow the standards and maintained project documentation linked above.

## Common misconceptions and better questions

**“The CIA triad is the whole definition of security.”**  
It is a useful lens for confidentiality, integrity, and availability. Ask whether authenticity, privacy, safety, accountability, recovery, or other outcomes matter too.

**“Our company is too small to be targeted.”**  
Automated scanning and credential abuse do not need to know a company's size. Ask which exposed systems, reused credentials, suppliers, or data are relevant to this service; do not rely on attacker stereotypes.

**“A strong password solves account security.”**  
Password reuse, recovery flows, phishing, stolen sessions, and authorization defects remain. Use suitable authenticators, protect recovery, and check permissions at the resource boundary.

**“More security tools always mean more security.”**  
Tools that are unowned, misconfigured, or ignored add cost and can obscure signals. Define the question, response owner, and way to verify a finding before adding another scanner or dashboard.

**“A clean scan means the application is secure.”**  
It means the scanner did not report a matching issue for its rules, input, identity, and observation window. It cannot establish business authorization, all runtime behavior, or absence of unknown defects.

**“Compliance proves security.”**  
An assessment provides evidence against a defined scope and criteria. It cannot promise that every implementation or future change is safe. Keep the distinction between the system's actual risk and the evidence required by a framework.

## A review routine developers can use

For every security-sensitive feature, record a short path from requirement to evidence:

1. Identify the data or operation and explain what harm an unauthorized disclosure, change, or outage could cause.
2. Draw callers, services, storage, third parties, and trust boundaries. Include background work and operational access.
3. Specify the authorization rule in terms of principal, action, resource, and context. State what happens when identity or policy is unavailable.
4. Use established cryptographic and authentication libraries; keep key and secret lifecycle separate from application code.
5. Test both an allowed and a denied case, including another tenant's resource, an expired credential, and an alternate route.
6. Confirm that logs support a response while avoiding passwords, session tokens, and unnecessary personal information.
7. Plan how to revoke authority, contain a bad release, restore data, and verify recovery. Revisit the model after changes to identity, dependencies, permissions, or deployment.

This routine is deliberately smaller than a penetration test or formal risk assessment. Increase rigor when the data, impact, exposure, or obligations call for it, and involve the people who own those decisions.

## Connections

- [Security Overview](security-overview.md) — the complete learning map and source-backed route through this vault.
- [Threat Modeling](threat-modeling.md) — turn assets, boundaries, and STRIDE prompts into a recorded model.
- [Security Cryptography Fundamentals](security-cryptography-fundamentals.md) and [Security Https Tls](security-https-tls.md) — understand cryptographic mechanisms and transport identity.
- [Auth Authorization Models](auth-authorization-models.md) and [Authentication Authorization](authentication-authorization.md) — implement identity and resource-specific permission decisions.
- [Network Security Fundamentals](../networking/04-operations/network-security-fundamentals.md) — examine segmentation, network policy, and network-level threat boundaries.
- [Security Api Protection](security-api-protection.md) and [Security Secrets Management](security-secrets-management.md) — apply the principles to API requests and credentials.
- [Web Security Owasp](web-security-owasp.md) and [Mobile Security Masvs](mobile-security-masvs.md) — study platform and application verification routes.
- [Security Incident Response](security-incident-response.md) — connect detection, containment, recovery, and lessons to operational ownership.

## Self-check

**A request has a valid session cookie but reads an invoice owned by another tenant. Which concept failed?**  
Authentication may have succeeded; authorization at the invoice resource did not. The resource boundary must check the principal's allowed relationship to that object.

**Does defense in depth mean stacking many products?**  
No. It means using appropriate controls at different failure points, with clear owners and evidence. Several controls that share the same credential or assumption may fail together.

**Can you calculate an objective risk score by multiplying two five-point ratings?**  
Not usually. The result is a prioritization aid based on ordinal judgments, not a measured probability. Record the scenario, assumptions, impact, uncertainty, owner, and decision.

**Why is a client-generated owner ID not sufficient evidence for access?**  
The client is outside the server's trust boundary. Derive identity from validated security context and enforce policy using authoritative resource data.

**What is the difference between a framework and a control?**  
A framework organizes desired outcomes or risk decisions. A control is a particular safeguard or practice selected to achieve an outcome in context. Neither proves implementation quality by itself.

## Sources

- [NIST SP 800-12 Rev. 1, *An Introduction to Information Security*](https://csrc.nist.gov/pubs/sp/800/12/r1/final) — security objectives and foundational vocabulary. The response and source cache are retained in the [Security Overview](security-overview.md) review bundle.
- [NIST Cybersecurity Framework 2.0](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) — functions and risk-management outcomes; the source copy and text extraction are retained in the [Security Overview](security-overview.md) review bundle.
- [NIST SP 800-30 Rev. 1, *Guide for Conducting Risk Assessments*](https://csrc.nist.gov/pubs/sp/800/30/r1/final) — risk assessment context and process.
- [NIST SP 800-63B-4, *Digital Identity Guidelines: Authentication and Authenticator Management*](https://csrc.nist.gov/pubs/sp/800/63/b/4/final) — current authentication and authenticator guidance.
- [NIST SP 800-53 Rev. 5 Update 1](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) and [the full control catalog](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf) — security and privacy controls, including access-control guidance.
- [AICPA, System and Organization Controls (SOC) services](https://www.aicpa-cima.com/resources/landing/system-and-organization-controls-soc-suite-of-services) — official orientation to the SOC reporting suite and its scoped attestations.
- [Saltzer and Schroeder, *The Protection of Information in Computer Systems*](https://web.mit.edu/Saltzer/www/publications/protection/) — original design principles; this page's response is cached in the [Security Overview](security-overview.md) review bundle.
- [Microsoft, STRIDE threat categories](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) — Microsoft's documentation of the category prompts.
- [MITRE ATT&CK resources](https://attack.mitre.org/resources/) — official background and reference resources.
- [Lockheed Martin, Cyber Kill Chain](https://www.lockheedmartin.com/en-us/capabilities/cyber/cyber-kill-chain.html) — the model's own overview; use it as one analytical lens, not a universal event sequence.
