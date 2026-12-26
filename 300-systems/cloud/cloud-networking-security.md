---
title: "Cloud Networking & Zero-Trust Security Architecture"
created: 2025-12-22
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/cloud
  - topic/security
  - topic/networking
  - type/guide
  - level/intermediate
prerequisites:
  - "cloud-platforms-essentials.md"
  - "../networking/03-infrastructure/network-cloud-modern.md"
related:
  - "../security/security-secrets-management.md"
  - "../security/security-api-protection.md"
  - "cloud-aws-core-services.md"
  - "cloud-gcp-core-services.md"
primary_sources:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    url: "https://csrc.nist.gov/pubs/sp/800/207/final"
    accessed: "2026-12-26"
  - title: "Google BeyondCorp — Zero Trust Enterprise Security"
    url: "https://cloud.google.com/beyondcorp"
    accessed: "2026-12-26"
  - title: "SPIFFE / SPIRE — Workload Identity Standard"
    url: "https://spiffe.io/docs/latest/spiffe-about/overview/"
    accessed: "2026-12-26"
---

# Cloud Networking & Zero-Trust Security Architecture

Legacy "castle-and-moat" networking assumed everything inside a corporate VPC or private subnet could be trusted. In modern cloud systems—where containers spin up across regions, third-party dependencies run inside your runtime, and APIs talk over shared networks—a single SSRF bug or compromised pod bypasses perimeter firewalls completely. **[Zero-Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final) (NIST SP 800-207)** replaces implicit network trust with **explicit identity, least-privilege authorization, and encrypted transport on every hop**.

---

## 1. Layered VPC & Edge Defense Topology

```mermaid
flowchart LR
    Internet["Untrusted Internet"] --> Edge["Edge DDoS + WAF + TLS 1.3"]
    Edge --> Pub["Public Subnet<br/>ALB / NLB Only"]
    Pub -->|mTLS + Verified JWT| Priv["Private App Subnet<br/>Zero Public IPs"]
    Priv -->|Private Link / Authorized Role| Data["Isolated Data Subnet<br/>No Internet Egress"]
    Priv -.->|Restricted Egress Proxy| Ext["Allowlisted External APIs"]
```

| Layer | Security Control | What Attack It Stops |
|---|---|---|
| **Edge** | Anycast DDoS absorption + Layer-7 WAF + Rate Limiting | Volumetric floods, credential stuffing, automated exploit scanners |
| **Ingress** | TLS 1.3 termination, strict host/SNI routing, stripping untrusted `X-Forwarded-*` / internal headers | Header spoofing, downgrade attacks, unencrypted transit |
| **Private App Tier** | Zero public IPs, default-deny egress allowlists, IMDSv2 enforcement (`HttpTokens=required`) | SSRF cloud-metadata theft (`169.254.169.254`), unauthorized C2 reverse shells |
| **East-West Traffic** | **[mTLS](../system-design/systems-glossary.md#mtls-mutual-tls)** (SPIFFE/SVID via Envoy/Istio/Cilium) + service-level authorization policies | Lateral movement from one compromised microservice to payment or auth services |
| **Isolated Data Tier** | No route to internet/NAT; accessible only via private endpoints (`PrivateLink` / `Private Service Connect`) from explicit app security groups | Direct database scanning and bulk exfiltration |

---

## 2. Egress Control: The Most Ignored Cloud Gap

Most teams configure tight *inbound* firewall rules while leaving outbound internet access wide open (`0.0.0.0/0`). Open egress turns minor vulnerabilities into catastrophic breaches:

- An attacker exploiting an SSRF or supply-chain package can silently exfiltrate database dumps or environment secrets to an external host.
- **Production guardrail:** Route outbound traffic from sensitive workloads through an **egress proxy / Cloud Firewall** with domain allowlists (e.g., `api.stripe.com`, `oauth2.googleapis.com`), disable public internet egress completely on database subnets, and enable **VPC Flow Logs** + **DNS query logging** for anomaly detection.

---

## 3. Private Connectivity & Multi-VPC Topology

- **VPC Peering:** Simple point-to-point private routing between two VPCs with non-overlapping CIDRs (non-transitive; unwieldy beyond ~5 VPCs).
- **Hub-and-Spoke (AWS Transit Gateway / GCP Network Connectivity Center):** Connects dozens of VPCs and on-prem Direct Connect / Cloud Interconnect links through a central inspected hub.
- **Private Endpoints (AWS PrivateLink / GCP Private Service Connect):** Expose a single service port privately into another VPC or account—even when CIDR ranges overlap—without opening bidirectional network reachability.

---

## 4. Zero-Trust Identity Over IP Addresses

IP addresses are ephemeral in Kubernetes and serverless fleets. Bind authorization to **cryptographic workload identity**:

1. Every service runs under its own dedicated IAM role / Kubernetes ServiceAccount (never share one broad `"app-role"` across 20 services).
2. Enforce **IMDSv2** on AWS EC2 (requiring a session `PUT` header so simple GET-based SSRF cannot steal instance credentials).
3. Terminate human production SSH completely—use short-lived audited sessions via **AWS SSM Session Manager**, **GCP IAP (Identity-Aware Proxy)**, or ephemeral Bastionless OIDC certificates.

---

## Sources & Further Reading

- **[NIST SP 800-207 — Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)** — Authoritative zero-trust tenets and deployment architectures.
- **[SPIFFE / SPIRE Overview](https://spiffe.io/docs/latest/spiffe-about/overview/)** — Cryptographic workload identities (`spiffe://trust-domain/workload`) for mTLS across clouds and Kubernetes.
- **[Secrets Management & Workload Identity](../security/security-secrets-management.md)** — How zero-trust identities fetch temporary credentials and rotate keys automatically.
