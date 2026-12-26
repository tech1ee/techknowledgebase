---
title: "Google Cloud (GCP) Core Services: Compute, Data, Networking & IAM"
created: 2025-12-22
modified: 2026-12-26
type: reference
status: published
lang: en
tags:
  - topic/cloud
  - topic/gcp
  - topic/architecture
  - type/reference
  - level/intermediate
prerequisites:
  - "cloud-platforms-essentials.md"
related:
  - "cloud-aws-core-services.md"
  - "cloud-serverless-patterns.md"
  - "cloud-networking-security.md"
  - "cloud-disaster-recovery.md"
primary_sources:
  - title: "Google Cloud Run Documentation"
    url: "https://cloud.google.com/run/docs/overview/what-is-cloud-run"
    accessed: "2026-12-26"
  - title: "Google Cloud Spanner Architecture Overview"
    url: "https://cloud.google.com/spanner/docs/overview"
    accessed: "2026-12-26"
  - title: "Google AlloyDB for PostgreSQL Architecture"
    url: "https://cloud.google.com/alloydb/docs/overview"
    accessed: "2026-12-26"
  - title: "Google Cloud VPC Network Overview"
    url: "https://cloud.google.com/vpc/docs/vpc"
    accessed: "2026-12-26"
---

# Google Cloud (GCP) Core Services: Compute, Data, Networking & IAM

Google Cloud Platform (GCP) is distinguished by **global-first networking** (global VPCs and single-IP Global Anycast Load Balancing), strong managed container ergonomics (**Cloud Run** and **GKE Autopilot**), and globally distributed data engines (**Cloud Spanner**, **AlloyDB**, and **BigQuery**).

---

## 1. Compute Selection Matrix

| Service | Abstraction Level | Best Workload Fit | Key Operational Advantage |
|---|---|---|---|
| **Cloud Run** | Serverless OCI Containers | Stateless web APIs, webhooks, background workers, AI agent gateways | Scales seamlessly from 0 to thousands of instances; any language/binary; built-in traffic splitting |
| **GKE Autopilot** | Managed Kubernetes (Node-less Ops) | Multi-service clusters, stateful operators, GPU workloads | Google manages node provisioning, security hardening, and upgrades; billed per-pod resources |
| **GKE Standard** | Customizable Kubernetes | Custom kernel parameters, specialized DaemonSets, strict node affinity | Full control over node pools and Spot VMs |
| **Compute Engine** | Virtual Machines | Custom storage clusters, self-managed appliances, specialized GPU VMs | Live migration during host maintenance minimizes unplanned reboots |

**Cloud Run database connectivity note:** Because Cloud Run scales container instances rapidly up and down, always connect to Cloud SQL or AlloyDB over **Direct VPC Egress** paired with **managed connection pooling or PgBouncer** so sudden scale-outs never exhaust PostgreSQL `max_connections` (use the AlloyDB Auth Proxy strictly for IAM authentication and mTLS—each proxied connection still opens one underlying database connection).

---

## 2. Data & Analytics Primitives

| Service | Underlying Architecture | Best Fit |
|---|---|---|
| **Cloud SQL** | Managed PostgreSQL / MySQL / SQL Server (regional HA via sync standby) | Standard OLTP apps needing familiar managed SQL |
| **AlloyDB for PostgreSQL** | Disaggregated compute + intelligent log-processing storage tier backed by Google **Colossus**; single high-throughput writer + elastic read pools + columnar engine | Demanding PostgreSQL OLTP + real-time HTAP analytics and `pgvector` workloads |
| **Cloud Spanner** | Globally distributed Paxos groups + hardware-synchronized **TrueTime** clocks providing **external consistency** (global ACID); GoogleSQL & PostgreSQL interfaces | Global financial ledgers, multi-region inventory, zero-sharding horizontal write scaling |
| **Cloud Bigtable** | Managed wide-column LSM store (HBase-compatible) | Ultra-high-throughput time-series, IoT, ad-tech, feature stores (`> 100K` ops/sec) |
| **BigQuery** | Serverless petabyte-scale columnar OLAP warehouse (Dremel execution + Capacitor storage) | Analytics, product funnels, ML feature pipelines, federated SQL over GCS |
| **Cloud Storage (GCS)** | Strongly consistent global/regional object storage | Media pipelines, data lakes, Terraform state, immutable backup archives |
| **Pub/Sub** | Global, serverless at-least-once event ingestion & fan-out | Decoupling microservices, Cloud Run push triggers, streaming ingestion into Dataflow/BigQuery |

---

## 3. Global Networking & Resource Hierarchy

```mermaid
flowchart LR
    User["Global Users"] --> GLB["Single Anycast IP<br/>Cloud Load Balancing + Cloud Armor + Cloud CDN"]
    GLB --> R1["Region: us-central1<br/>Cloud Run / GKE"]
    GLB --> R2["Region: europe-west3<br/>Cloud Run / GKE"]
    R1 --> DB[("Cloud Spanner (Global)")]
    R2 --> DB
```

- **Global VPCs by default:** Unlike AWS VPCs (which are strictly regional and require Transit Gateway / Peering to connect across regions), a single **GCP VPC spans all regions globally** while subnets remain regional.
- **Global External Application Load Balancer:** Exposes **one single Anycast IPv4/IPv6 address** worldwide, terminating TLS at Google's nearest edge PoP and automatically failing over to the next closest healthy region if one region degrades—with zero DNS TTL propagation lag.
- **Resource Hierarchy (`Organization -> Folders -> Projects -> Resources`):** Every GCP resource lives inside a **Project** (the billing, quota, and blast-radius boundary). Use separate Projects per environment (`prod`, `staging`, `dev`) and enforce organization policies (e.g., disabling service-account JSON key creation!) at the Organization or Folder level.
- **Workload Identity Federation:** Never download static Service Account `.json` key files. Bind Kubernetes pods, Cloud Run services, and GitHub Actions directly to GCP IAM Service Accounts via short-lived OIDC tokens.

---

## Sources & Further Reading

- **[Google Cloud Run Documentation](https://cloud.google.com/run/docs/overview/what-is-cloud-run)** — Container contracts, concurrency tuning, Direct VPC Egress, and min-instances configuration.
- **[Google Cloud Spanner Overview](https://cloud.google.com/spanner/docs/overview)** — How TrueTime and Paxos deliver external consistency across continents.
- **[Google AlloyDB Architecture](https://cloud.google.com/alloydb/docs/overview)** — Disaggregated WAL storage on Colossus and integrated columnar acceleration.
- **[Google Cloud VPC Overview](https://cloud.google.com/vpc/docs/vpc)** — Global routing, Private Google Access, and Shared VPC architecture.
