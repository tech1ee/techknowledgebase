---
title: "Secrets Management, Envelope Encryption & Workload Identity"
created: 2025-12-22
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/security
  - topic/cloud
  - secrets
  - type/guide
  - level/intermediate
prerequisites:
  - "security-cryptography-fundamentals.md"
related:
  - "../cloud/cloud-networking-security.md"
  - "security-incident-response.md"
  - "../devops/ci-cd-pipelines.md"
primary_sources:
  - title: "NIST SP 800-57 Part 1 Rev. 5 — Key Management Recommendations"
    url: "https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final"
    accessed: "2026-12-26"
  - title: "AWS KMS Cryptographic Details — Envelope Encryption"
    url: "https://docs.aws.amazon.com/kms/latest/developerguide/kms-cryptography.html#enveloping"
    accessed: "2026-12-26"
  - title: "HashiCorp Vault — Dynamic Secrets Architecture"
    url: "https://developer.hashicorp.com/vault/docs/secrets"
    accessed: "2026-12-26"
---

# Secrets Management, Envelope Encryption & Workload Identity

The single best secret is **no static secret at all**. Long-lived API keys, database passwords, and cloud `.json` credential files leak continuously through Git commits, CI logs, container images, and developer laptops. Modern systems eliminate static credentials wherever possible using **short-lived OIDC workload identities** and protect unavoidable external keys with **centralized secrets managers, envelope encryption, and automated rotation**.

---

## 1. The Secret-Elimination Hierarchy (Best → Last Resort)

| Priority | Mechanism | Lifespan | Example |
|---|---|---|---|
| **1. Best** | **Workload Identity Federation (OIDC / SPIFFE)** | `15 – 60 min` (auto-rotated) | GitHub Actions → AWS IAM Role / GCP Service Account; EKS Pod Identity; GKE Workload Identity |
| **2. Strong** | **Dynamic Short-Lived Credentials** | Minutes to hours | HashiCorp Vault / AWS RDS IAM Auth minting per-pod PostgreSQL credentials with automatic TTL revocation |
| **3. Acceptable** | **Managed Secrets Store + Automated Rotation** | Days to weeks | Third-party vendor API keys (Stripe, Twilio) stored in AWS Secrets Manager / GCP Secret Manager / Vault, injected into RAM at runtime |
| **4. Forbidden** | **Static Secrets in Git, Dockerfiles, or Plain Env Config** | Infinite (until leaked!) | Hardcoded keys in `.env` committed to git, `ENV API_KEY=...` baked into container layers |

---

## 2. Envelope Encryption (How Cloud KMS Scales Safely)

Hardware Security Modules (HSMs) and Cloud KMS APIs cannot encrypt gigabytes of database records directly over the network. Instead, production systems use **[Envelope Encryption](../system-design/systems-glossary.md#envelope-encryption)**:

```mermaid
flowchart LR
    KMS["Cloud KMS / HSM<br/>Root KEK (Never Leaves HSM)"] -->|GenerateDataKey| DEK["Plaintext DEK (In RAM Only)"]
    DEK -->|AES-256-GCM Encrypt| CT["Encrypted Payload + Auth Tag"]
    KMS -->|Encrypts DEK| EDEK["Encrypted DEK"]
    CT --> Store[("Storage: Encrypted Payload + Encrypted DEK")]
    EDEK --> Store
```

1. Ask KMS for a fresh **Data Encryption Key (DEK)** — KMS returns both a plaintext DEK and an **encrypted DEK** wrapped by the hardware-resident **Key Encryption Key (KEK)**.
2. Encrypt the payload locally in RAM using an authenticated cipher (**AES-256-GCM** or **ChaCha20-Poly1305**) with a unique nonce and Associated Data (AAD, such as `tenant_id + record_id` to prevent ciphertext swapping across tenants!).
3. Zero the plaintext DEK from memory and store `(ciphertext, encrypted_DEK)` together.
4. Rotating the master KEK in KMS takes seconds without re-encrypting petabytes of data, and revoking KMS permissions immediately cuts off decryption access.

---

## 3. Operational Guardrails Against Secret Leaks

- **Shift-left scanning:** Run pre-commit hooks (`gitleaks` / `trufflehog`) AND GitHub Push Protection so accidental key commits are blocked *before* entering Git history.
- **Assume leaked secrets are compromised in seconds:** Automated bots scrape public GitHub pushes in under 30 seconds. Deleting a commit is *never* enough—**revoke and rotate immediately**, then audit access logs for unauthorized usage.
- **Avoid process-wide `env` leakage where practical:** Environment variables frequently spill into crash dumps, error trackers, and child subprocesses. Mount secrets as memory-backed tmpfs files or fetch them over authenticated KMS/Vault APIs directly into scoped in-memory objects, and scrub all secret patterns in logging middleware.
- **Dual-key zero-downtime rotation:** Support two simultaneously valid keys (`ACTIVE` + `PREVIOUS`) during rotation windows so services reload seamlessly without a single `401` spike.

---

## Sources & Further Reading

- **[NIST SP 800-57 Part 1 Rev. 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)** — Lifecycle rules for cryptographic key generation, cryptoperiods, rotation, and destruction.
- **[AWS KMS Envelope Encryption](https://docs.aws.amazon.com/kms/latest/developerguide/kms-cryptography.html#enveloping)** — Practical walkthrough of DEK/KEK wrapping and encryption context (AAD).
- **[HashiCorp Vault Secrets Engines](https://developer.hashicorp.com/vault/docs/secrets)** — Dynamic database and cloud credential leasing.
