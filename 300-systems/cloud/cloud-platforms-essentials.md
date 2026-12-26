---
title: "Cloud Platforms Essentials: Shared Responsibility, Failure Domains & FinOps"
created: 2025-12-22
modified: 2026-12-26
type: concept
status: published
lang: en
tags:
  - topic/cloud
  - topic/architecture
  - topic/finops
  - type/concept
  - level/beginner
prerequisites:
  - "cloud-overview.md"
  - "../networking/01-fundamentals/networking-overview.md"
related:
  - "cloud-aws-core-services.md"
  - "cloud-gcp-core-services.md"
  - "cloud-networking-security.md"
  - "cloud-disaster-recovery.md"
  - "../system-design/system-design-moc.md"
primary_sources:
  - title: "NIST SP 800-145 — The NIST Definition of Cloud Computing"
    url: "https://csrc.nist.gov/pubs/sp/800/145/final"
    accessed: "2026-12-26"
  - title: "AWS Shared Responsibility Model"
    url: "https://aws.amazon.com/compliance/shared-responsibility-model/"
    accessed: "2026-12-26"
  - title: "Google Cloud Architecture Framework"
    url: "https://cloud.google.com/architecture/framework"
    accessed: "2026-12-26"
  - title: "FinOps Foundation — Cloud Financial Management Framework"
    url: "https://www.finops.org/framework/"
    accessed: "2026-12-26"
---

# Cloud Platforms Essentials: Shared Responsibility, Failure Domains & FinOps

A cloud platform is a programmable set of **compute, storage, networking, and identity primitives** partitioned into independent geographic failure domains. Moving an application to AWS, Google Cloud, or Azure does not make it automatically resilient, secure, or cheap: those properties come from how you map your architecture onto **Availability Zones**, **[Shared Responsibility](cloud-overview.md#service-models-are-responsibility-boundaries)** boundaries, and metered billing units.

This chapter gives you the vendor-neutral mental model shared across every major hyperscaler before you dive into [AWS Core Services](cloud-aws-core-services.md) and [GCP Core Services](cloud-gcp-core-services.md).

---

## 1. Physical Failure Domains: Regions, Zones, and Edge PoPs

Every major cloud divides physical infrastructure into three nested scopes:

```mermaid
flowchart TD
    G["Global Edge PoPs (300+ cities)<br/>Anycast DNS, CDN, WAF, TLS Termination"] --> R1["Region A (e.g., us-east-1 / us-east4)"]
    G --> R2["Region B (e.g., eu-central-1 / europe-west3)"]
    R1 --> AZ1["AZ-a (Independent Power, Cooling, Fiber)"]
    R1 --> AZ2["AZ-b (1-2 ms RTT from AZ-a)"]
    R1 --> AZ3["AZ-c (Quorum Tie-Breaker)"]
```

| Scope | What It Isolates | Typical Latency Inside Scope | Design Rule |
|---|---|---:|---|
| **Availability Zone (AZ)** | Discrete data-center facility with separate power grid, backup generators, cooling, and network links | `< 0.5 ms` | Never run production databases or stateless fleets in only 1 AZ; deploy across at least 2–3 AZs |
| **Region** | Metropolitan geographic cluster of 3+ AZs (`10–100 km` apart) | `0.8 – 2.0 ms` cross-AZ | Pick regions close to users and compliant with data residency (e.g., EU GDPR) |
| **Edge Point of Presence (PoP)** | ISP-adjacent peering facility running CDN, WAF, and lightweight edge compute | `5 – 25 ms` from end users | Cache static/public assets and terminate TLS at the edge before crossing cloud backbones |

**Crucial distinction:** Cloud providers randomize logical zone names (`us-east-1a` in Account 1 may map to a different physical building than `us-east-1a` in Account 2). Always rely on **AZ IDs** when aligning cross-account private links or measuring physical separation.

---

## 2. The Shared Responsibility Boundary

When an incident happens in the cloud, security and reliability are split sharply between **"of the cloud"** (provider) and **"in the cloud"** (customer):

| Layer | Self-Managed VM (IaaS) | Managed Container / Serverless (PaaS) | Managed Database / Object Store |
|---|---|---|---|
| Physical datacenter, cabling, hypervisor | Provider | Provider | Provider |
| Host OS patching & kernel CVEs | **Customer** | Provider | Provider |
| Runtime / container base image CVEs | **Customer** | **Customer** (container) / Provider (runtime) | Provider |
| Network rules, VPC routing, TLS config | **Customer** | **Customer** | **Customer** |
| IAM least privilege, data encryption keys, backups & restore testing | **Customer** | **Customer** | **Customer** |

Most headline cloud breaches happen on the **customer side** of the line: overly permissive IAM roles, public object-storage buckets, leaked static credentials, or unpatched container dependencies.

---

## 3. Cross-Cloud Building-Block Translation Map

Avoid memorizing vendor marketing names in isolation; map every need to its architectural primitive first:

| Primitive | AWS | Google Cloud (GCP) | Azure |
|---|---|---|---|
| Virtual Machines | EC2 | Compute Engine | Virtual Machines |
| Managed Kubernetes | EKS | GKE (Standard & Autopilot) | AKS |
| Serverless Containers | ECS Express Mode / ECS Fargate | Cloud Run | Container Apps |
| Event-Driven Functions | Lambda | Cloud Run Functions | Azure Functions |
| Object Storage | Amazon S3 | Cloud Storage (GCS) | Blob Storage |
| Managed Relational SQL | RDS / Aurora / Aurora DSQL | Cloud SQL / AlloyDB / Cloud Spanner | Azure SQL / Azure Database for PostgreSQL (Elastic Clusters) |
| Distributed NoSQL KV | DynamoDB | Firestore / Bigtable | Cosmos DB |
| Managed Queues & Streams | SQS / SNS / Kinesis / MSK | Pub/Sub / Managed Kafka | Service Bus / Event Hubs |
| Secrets & KMS | Secrets Manager / KMS | Secret Manager / Cloud KMS | Key Vault |
| Edge CDN & WAF | CloudFront + AWS WAF | Cloud CDN + Cloud Armor | Azure Front Door |

---

## 4. Cloud Economics & Hidden Cost Traps (FinOps)

A well-designed architecture treats **unit cost** (dollars per 1M requests, per active tenant, or per TB served) as a first-class engineering metric alongside latency:

1. **Data Egress & Cross-AZ Transfer Shock:** Storing 10 TB in Object Storage costs roughly \$200–\$250/month, but serving 100 TB directly to the public internet from origin compute can cost **\$8,000+ in egress fees**. Similarly, chatty microservices sending huge payloads across Availability Zones pay per-GB cross-AZ transfer fees on AWS/GCP. *Fix:* Put a CDN with Origin Shield in front of public downloads, compress internal payloads (Protobuf/zstd), and use **topology-aware routing** so services prefer same-AZ replicas when healthy.
2. **NAT Gateway Tax:** Routing high-volume S3/GCS or container-registry pulls through a managed NAT Gateway charges both hourly and per-GB processing fees. *Fix:* Use **VPC Gateway Endpoints / Private Google Access** so storage traffic stays off the NAT Gateway at zero per-GB NAT cost.
3. **Idle Over-Provisioning vs Commitment Discounts:** Right-size instances from actual `p95` CPU/RAM profiles first; then apply **Savings Plans / Committed Use Discounts (CUDs)** for predictable baseline load and **Spot / Preemptible VMs** for fault-tolerant batch, CI, or transcoding workers.
4. **Observability Cardinality Blowups:** Tagging Prometheus/CloudWatch metrics with unbounded labels like `user_id` or `request_id` multiplies active time series by 1,000x and explodes monitoring bills overnight.

---

## Check Your Understanding

<details>
<summary>1. Your team moves a PostgreSQL database from a self-managed EC2 VM to a managed service (RDS / Cloud SQL). Which security and reliability tasks still remain 100% yours?</summary>

The provider takes over physical hardware, hypervisor security, and OS patching. Your team still owns IAM and database role least-privilege permissions, network exposure (keeping the DB in private subnets), schema migrations, query indexing, encryption key management policy, backup retention, and **regularly testing restores** to prove your RTO/RPO targets actually work.

</details>

<details>
<summary>2. A team deploys a 50-pod Kubernetes service reading 40 TB/month from S3 inside a private subnet and is shocked by a huge NAT Gateway bill. What is the clean architectural fix?</summary>

Attach a **VPC Gateway Endpoint for S3** (on AWS) or enable **Private Google Access** (on GCP) in the subnet route table. Storage traffic then routes directly over the cloud internal fabric without traversing the metered NAT Gateway—cutting both latency and NAT per-GB processing charges immediately.

</details>

---

## Sources & Further Reading

- **[NIST SP 800-145 — Definition of Cloud Computing](https://csrc.nist.gov/pubs/sp/800/145/final)** — Foundational taxonomy of service and deployment models.
- **[AWS Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/)** — Clear boundary matrix across IaaS, container, and abstract managed services.
- **[Google Cloud Architecture Framework](https://cloud.google.com/architecture/framework)** — Practical design guidance across reliability, security, cost optimization, and operational excellence.
- **[FinOps Foundation Framework](https://www.finops.org/framework/)** — Engineering-driven cloud cost governance and unit-economics metrics.
