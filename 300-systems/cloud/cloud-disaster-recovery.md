---
title: "Cloud Disaster Recovery, RPO/RTO & Multi-Region Failover"
created: 2025-12-22
modified: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/cloud
  - topic/reliability
  - topic/system-design
  - type/guide
  - level/advanced
prerequisites:
  - "cloud-platforms-essentials.md"
  - "../databases/databases-backup-recovery.md"
related:
  - "../system-design/system-design-blueprints-part2.md"
  - "../architecture/distributed-systems-consensus.md"
  - "../devops/devops-incident-management.md"
primary_sources:
  - title: "AWS Whitepaper — Disaster Recovery of Workloads on AWS"
    url: "https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-workloads-on-aws.html"
    accessed: "2026-12-26"
  - title: "AWS Well-Architected — Reducing the Scope of Impact with Cell-Based Architecture"
    url: "https://docs.aws.amazon.com/wellarchitected/latest/reducing-scope-of-impact-with-cell-based-architecture/reducing-scope-of-impact-with-cell-based-architecture.html"
    accessed: "2026-12-26"
  - title: "Google Cloud — Disaster Recovery Planning Guide"
    url: "https://cloud.google.com/architecture/dr-scenarios-planning-guide"
    accessed: "2026-12-26"
---

# Cloud Disaster Recovery, RPO/RTO & Multi-Region Failover

Disaster Recovery (DR) is the engineering plan that keeps your business alive when an entire Availability Zone, cloud region, or primary database disappears—or when a ransomware attack or bad migration wipes production data. Every DR architecture begins with two explicit business numbers: **how much data can you afford to lose ([RPO](../system-design/systems-glossary.md#rpo--rto))** and **how long can you afford to stay down (RTO)**.

![Cell-based architecture isolating blast radius inside each region with global traffic routing, active-active vs active-passive data tiers, and RPO/RTO boundaries](../figures/multi-region-cell-failover.png)

---

## 1. The Four Canonical DR Tiers (Cost vs Speed)

| DR Strategy | Typical RPO (Data Loss) | Typical RTO (Downtime) | Relative Standby Cost | How It Works |
|---|---|---|---|---|
| **Backup & Restore** | Hours (`1–24 h`) | Hours (`2–24 h`) | Lowest (`~1.05x`) | Cross-region encrypted snapshots + immutable backups; provision infra via Terraform/IaC on disaster |
| **Pilot Light** | Minutes (`1–15 min`) | Tens of minutes (`15–60 min`) | Low (`~1.2x`) | Core data replicated continuously to Region B; stateless compute sits scaled to zero until failover |
| **Warm Standby** | Seconds (`1–60 s`) | Minutes (`2–15 min`) | Medium (`~1.4–1.6x`) | Scaled-down live stack running continuously in Region B; scale up capacity and shift edge traffic on failover |
| **Multi-Region Active-Active** | Near-zero / **`0`** | **Seconds (`< 60 s`)** | High (`~2.0x+`) | Both regions serve live traffic simultaneously via global Anycast/GeoDNS; data uses home-region cells or global consensus SQL |

**Important reality check:** Multi-region Active-Active does **not** protect you against a corrupt SQL `DELETE` without a `WHERE` clause or ransomware—synchronous replication faithfully replicates the deletion to every region in milliseconds! Always pair HA/DR replication with **immutable, air-gapped, cross-account backups** (S3 Object Lock / GCS Bucket Lock) and Point-in-Time Recovery (PITR).

---

## 2. Five Hidden Traps That Break Failover on Disaster Day

1. **Control-Plane Dependency During Failover:** If your failover runbook requires calling AWS/GCP regional control-plane APIs (e.g., spinning up 200 new VMs or modifying Terraform) inside the *impaired* region, failover can stall completely. **Pre-provision** failover data-plane routing (e.g., Route 53 Application Recovery Controller / GCP Global LB health-checked drain) so shifting traffic uses only static, ultra-resilient data-plane switches.
2. **Split-Brain During Unclean Regional Blackout:** Promoting Region B's database while Region A is merely network-partitioned (still receiving some traffic) creates two divergent primaries. **Fence Region A first** (revoke ingress/writer leases) before promoting Region B.
3. **Cold Caches & Quota Exhaustion:** Even when Region B compute boots cleanly, its Redis cluster starts cold (0% hit rate), hammering Region B's database with 20x normal read load—and cloud API vCPU/GPU quotas in Region B may silently reject autoscaling! Verify Region B service quotas and load-test cold-cache failover in advance.
4. **Hard-Coded Single-Region Dependencies:** Hidden dependencies on a single-region secrets store, container registry, auth provider, or artifact bucket quietly break Region B the moment Region A goes dark. Mirror container images and static configs to every active region.
5. **Untested Backups:** An untested backup is a wish, not a recovery plan. Automate weekly/monthly **restore drills** into an isolated ephemeral environment verifying both data integrity and actual wall-clock RTO.

---

## 3. Game Days & Quarterly Evacuation Checklist

- [ ] **Immutable backups verified:** Restore latest snapshot + WAL replay into a scratch account and validate row counts/checksums.
- [ ] **Quota headroom verified:** Region B vCPU, IP address, Load Balancer, and DB instance quotas exceed 100% of peak global traffic.
- [ ] **Control/data plane separation verified:** Traffic shift works via health-check drain without deploying new code.
- [ ] **Live traffic evacuation:** Shift 10% → 50% → 100% of production traffic out of Region A for 30 minutes, measure latency/errors, and fail back cleanly.

---

## Sources & Further Reading

- **[AWS Disaster Recovery Whitepaper](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-workloads-on-aws.html)** — Detailed reference architectures for Backup/Restore, Pilot Light, Warm Standby, and Active-Active.
- **[Google Cloud DR Planning Guide](https://cloud.google.com/architecture/dr-scenarios-planning-guide)** — Practical playbooks for RPO/RTO modeling and automated failover testing.
- **[System Design Blueprints — Blueprint 10: Multi-Region Active-Active](../system-design/system-design-blueprints-part2.md#blueprint-10-multi-region-active-active-and-disaster-recovery)** — End-to-end multi-region design with cell sizing and consistency tiers.
