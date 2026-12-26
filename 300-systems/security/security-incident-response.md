---
title: "Security Incident Response: NIST SP 800-61 Rev. 3 & Operational Playbooks"
created: 2025-12-22
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/security
  - topic/incident-response
  - nist
  - type/guide
  - level/intermediate
prerequisites:
  - "security-fundamentals.md"
  - "../devops/devops-incident-management.md"
related:
  - "security-secrets-management.md"
  - "threat-modeling.md"
  - "../cloud/cloud-disaster-recovery.md"
primary_sources:
  - title: "NIST SP 800-61 Revision 3 (April 2025) — Incident Response Recommendations and Considerations for Cybersecurity Risk Management"
    url: "https://csrc.nist.gov/pubs/sp/800/61/r3/final"
    accessed: "2026-12-26"
  - title: "NIST Cybersecurity Framework (CSF) 2.0"
    url: "https://www.nist.gov/cyberframework"
    accessed: "2026-12-26"
  - title: "CISA Cybersecurity Incident & Vulnerability Response Playbooks"
    url: "https://www.cisa.gov/resources-tools/resources/federal-government-cybersecurity-incident-and-vulnerability-response-playbooks"
    accessed: "2026-12-26"
---

# Security Incident Response: NIST SP 800-61 Rev. 3 & Operational Playbooks

When an active security breach occurs—a leaked production key, ransomware encryption, or unauthorized data exfiltration—panicked ad-hoc actions routinely destroy forensic evidence or tip off an attacker before access is revoked. In April 2025, **NIST SP 800-61 Revision 3** officially superseded the 2012 Revision 2 lifecycle, embedding incident response continuously across the **six core functions of NIST CSF 2.0**: **Govern, Identify, Protect, Detect, Respond, and Recover**.

---

## 1. The NIST SP 800-61 Rev. 3 (CSF 2.0) Framework

```mermaid
flowchart LR
    G["GOVERN<br/>Roles, Legal, Escalation"] --> I["IDENTIFY<br/>Assets, Crown Jewels, Threat Intel"]
    I --> P["PROTECT<br/>Least Privilege, Immutable Backups"]
    P --> D["DETECT<br/>SIEM, CloudTrail, Anomaly Alerts"]
    D --> R["RESPOND<br/>Triage, Contain, Eradicate, Preserve Evidence"]
    R --> Rec["RECOVER<br/>Clean Rebuild, Validate, Continuous Lessons"]
    Rec -.-> G
```

| CSF 2.0 Function | Practical Engineering Deliverables |
|---|---|
| **Govern** | Pre-designated Incident Commander (IC), legal/privacy breach-notification SLA map (e.g., 72-hour GDPR window), out-of-band communication channel (in case Slack/email is compromised!) |
| **Identify** | Accurate inventory of cloud accounts, public endpoints, data classification ("crown jewels"), and third-party SaaS supply chain dependencies |
| **Protect** | Multi-account blast-radius isolation, immutable cross-account backups (Object Lock), hardware MFA, short-lived OIDC identities |
| **Detect** | Centralized, tamper-evident audit logs (CloudTrail / GCP Audit Logs / Kubernetes Audit / VPC Flow Logs) with high-signal alerts on IAM escalations, mass S3 reads, and impossible logins |
| **Respond** | Rapid triage, evidence preservation (disk/memory snapshots *before* terminating hosts!), containment without alerting persistent adversaries prematurely, root-cause eradication |
| **Recover** | Rebuild compromised hosts from clean immutable IaC/images (never "clean up" a rooted VM in place), rotate all potentially exposed credentials, verify integrity, feed lessons directly back into Protect & Detect |

---

## 2. Severity Triage & Containment Rules of Thumb

1. **Preserve Evidence First, Then Isolate:** Capture volatile RAM dumps (e.g., via live memory acquisition tools) *and* snapshot EBS/PD disk volumes, export container filesystem layers, and freeze audit logs into a dedicated forensic security account before stopping or terminating compromised instances—volume snapshots capture disk only, while termination permanently wipes volatile RAM and running processes.
2. **Quarantine Instead of Blind Deletion:** For a compromised cloud instance or pod, detach its network security group to a **deny-all egress/ingress quarantine group** (keeping only forensic inspection access) and revoke its IAM session tokens (`aws:TokenIssueTime` deny policy).
3. **Assume Persistence Until Proven Otherwise:** Attackers who gain cloud admin rights routinely plant backdoor IAM users, SSH keys, Lambda triggers, or OAuth apps. Audit *all* IAM entities, trust policies, KMS key policies, and CI/CD webhooks before declaring containment complete.
4. **Blameless Post-Incident Review:** Within 5 business days, produce a written timeline covering: *Time to Detect (MTTD)*, *Time to Contain (MTTC)*, *Root Cause*, *What Worked*, and *Concrete Guardrails* (automated tests, SCPs, or alerts) that make recurrence impossible.

---

## Sources & Further Reading

- **[NIST SP 800-61 Rev. 3 (April 2025)](https://csrc.nist.gov/pubs/sp/800/61/r3/final)** — Official modern incident response standard aligned with CSF 2.0.
- **[CISA Incident Response Playbooks](https://www.cisa.gov/resources-tools/resources/federal-government-cybersecurity-incident-and-vulnerability-response-playbooks)** — Step-by-step operational checklists for containment, eradication, and recovery.
- **[DevOps Incident Management](../devops/devops-incident-management.md)** — Incident Commander roles, status communications, and blameless postmortems for reliability & security outages.
