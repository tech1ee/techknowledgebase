---
title: "AWS Core Services: Compute, Storage, Databases & Networking Architecture"
created: 2025-12-22
modified: 2026-12-26
type: reference
status: published
lang: en
tags:
  - topic/cloud
  - topic/aws
  - topic/architecture
  - type/reference
  - level/intermediate
prerequisites:
  - "cloud-platforms-essentials.md"
related:
  - "cloud-gcp-core-services.md"
  - "cloud-serverless-patterns.md"
  - "cloud-networking-security.md"
  - "cloud-disaster-recovery.md"
primary_sources:
  - title: "AWS Well-Architected Framework"
    url: "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html"
    accessed: "2026-12-26"
  - title: "Amazon Aurora DSQL Documentation"
    url: "https://docs.aws.amazon.com/aurora-dsql/latest/userguide/what-is-aurora-dsql.html"
    accessed: "2026-12-26"
  - title: "Amazon S3 Consistency & Storage Classes Documentation"
    url: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html"
    accessed: "2026-12-26"
  - title: "AWS IAM Best Practices"
    url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html"
    accessed: "2026-12-26"
---

# AWS Core Services: Compute, Storage, Databases & Networking Architecture

Amazon Web Services (AWS) provides fine-grained, composable infrastructure primitives built around regional isolation and explicit **IAM** policies. Rather than picking services from a catalog by popularity, match each workload to its exact **state, latency, scaling, and operational boundary**.

---

## 1. Compute Selection Matrix

| Service | Abstraction Level | Best Workload Fit | Key Operational Trade-Off |
|---|---|---|---|
| **EC2 (Auto Scaling Groups)** | Virtual Machines (x86 / ARM Graviton) | Stateful databases, custom kernels, GPU inference, strict latency tuning | You own OS patching, AMI baking, and scaling hooks |
| **ECS with Fargate** | Serverless Containers | Most product microservices & web APIs without Kubernetes control-plane overhead | Simpler than EKS; narrower ecosystem than CNCF/Helm |
| **EKS (Managed Kubernetes)** | Full Kubernetes Cluster | Multi-team platforms, service meshes, custom operators, GPU DRA scheduling | Requires dedicated platform/K8s operational expertise |
| **AWS Lambda** | Event-Driven Functions (Firecracker microVMs) | Async queue consumers, webhooks, S3 triggers, spiky APIs | 15-minute execution ceiling; cold starts on heavy runtimes (mitigated via SnapStart / Provisioned Concurrency) |

**ARM Graviton rule of thumb:** For standard stateless Go, Rust, Python, Node.js, or Java containers, compiling multi-arch images for AWS Graviton processors typically delivers noticeably better price-performance than x86 with minimal migration effort.

---

## 2. Storage & Database Primitives

### Object & Block Storage
- **Amazon S3:** Virtually unlimited durable object storage with **strong read-after-write consistency** for `PUT` and `DELETE` operations across all storage classes (Standard, Intelligent-Tiering, Glacier Instant/Deep Archive). Use **S3 Versioning + Object Lock (WORM)** to protect critical backups against ransomware deletion.
- **Amazon EBS (`gp3` / `io2`):** Network-attached block volumes scoped to a **single Availability Zone** (`gp3` lets you scale IOPS and throughput independently from volume GB). Never assume an EBS volume survives an AZ outage without cross-AZ snapshots or database-level replication.

### Managed Databases

| Database Service | Consistency & Scaling Model | When to Choose It |
|---|---|---|
| **Amazon RDS (PostgreSQL / MySQL)** | Single primary + Multi-AZ synchronous standby + async read replicas | Classic relational OLTP up to tens of TB; predictable SQL operations |
| **Amazon Aurora** | Storage-compute disaggregation (6-way replicated distributed log storage across 3 AZs), up to 15 low-latency read replicas | High-throughput relational OLTP needing fast failover (`< 30s`) and instant storage clones |
| **Amazon Aurora DSQL** | Serverless, disaggregated, PostgreSQL-compatible **active-active multi-region distributed SQL** with automatic scaling | Global relational workloads requiring multi-region active-active strong consistency without manual sharding |
| **Amazon DynamoDB** | Serverless partitioned key-value / wide-column store; single-digit ms `p99` at virtually any scale; optional Global Tables | Predictable access patterns by partition/sort key (sessions, shopping carts, rate metadata, URL maps) |
| **Amazon ElastiCache (Valkey / Redis)** | Sub-millisecond in-memory cache & data structures | Read-through/cache-aside acceleration, Singleflight coordination, atomic Lua rate limiting |

---

## 3. Networking, Edge & Messaging Backbone

```mermaid
flowchart LR
    User["User"] --> CF["Route 53 + CloudFront + WAF"]
    CF --> ALB["ALB (L7) / NLB (L4) in Public Subnets"]
    ALB --> App["ECS Fargate / EKS in Private Subnets"]
    App --> Cache["ElastiCache (Valkey)"]
    App --> DB[("Aurora / RDS Multi-AZ")]
    App --> Bus["SQS / EventBridge / MSK"]
    App -.->|VPC Gateway Endpoint| S3[("Amazon S3")]
```

- **VPC Subnet Design:** Keep only Load Balancers and NAT Gateways in public subnets; place all application containers and databases strictly inside **private subnets** with zero public IPs.
- **Security Groups vs NACLs:** **Security Groups** are stateful instance/ENI-level allowlists (default deny all inbound); **NACLs** are stateless subnet-level filters useful mainly for coarse emergency IP blocks.
- **Messaging trio:**
  - **SQS (Standard & FIFO):** Decoupled point-to-point work queues with built-in visibility timeouts and Dead-Letter Queues (DLQs).
  - **SNS & EventBridge:** Fan-out pub/sub and schema-filtered event routing across AWS accounts and SaaS webhooks.
  - **MSK (Managed Kafka) / Kinesis:** Partitioned, replayable high-throughput event logs for CDC, clickstreams, and real-time analytics.

---

## 4. IAM & Multi-Account Isolation (Hard Production Rules)

1. **Multi-Account Separation (AWS Organizations):** Isolate `prod`, `staging`, `dev`, `security-audit`, and `shared-network` into **separate AWS accounts** governed by **Service Control Policies (SCPs)**—a compromised dev script can never touch production S3 buckets or KMS keys.
2. **Zero Static Access Keys:** Never create long-lived IAM User `AKIA...` keys for servers or CI pipelines. Use **IAM Roles** for compute (IRSA / EKS Pod Identity / ECS Task Roles) and **OIDC Federation** for GitHub Actions.
3. **Least Privilege + Explicit Resource ARNs:** Scope policies to exact ARNs and conditions (`aws:PrincipalOrgID`, `aws:SourceVpc`) rather than `"Resource": "*"`.

---

## Sources & Further Reading

- **[AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html)** — Six pillars covering operational excellence, security, reliability, performance, cost, and sustainability.
- **[Amazon Aurora DSQL User Guide](https://docs.aws.amazon.com/aurora-dsql/latest/userguide/what-is-aurora-dsql.html)** — Architecture of AWS's serverless active-active distributed PostgreSQL engine.
- **[AWS IAM Security Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)** — Temporary credentials, OIDC federation, and multi-account guardrails.
