---
title: "Cloud Computing: Learning Map"
aliases:
  - Cloud Learning Map
created: 2025-12-22
modified: 2026-11-07
type: moc
status: published
area: cloud
confidence: high
tags:
  - topic/cloud
  - topic/aws
  - topic/gcp
  - topic/azure
  - type/moc
  - level/beginner
related:
  - "cloud-platforms-essentials.md"
  - "cloud-aws-core-services.md"
  - "cloud-gcp-core-services.md"
  - "cloud-serverless-patterns.md"
  - "cloud-networking-security.md"
  - "cloud-disaster-recovery.md"
prerequisites:
  - "../networking/01-fundamentals/networking-overview.md"
  - "../databases/databases-overview.md"
reading_time: 9
difficulty: 3
lang: en
---

# Cloud Computing: Learning Map

Cloud computing is a way to provision a shared pool of configurable computing resources—such as networks, storage, applications, and servers—over a network. Resources can be provisioned and released with relatively little provider interaction. The familiar shorthand “someone else’s computers” is memorable, but it leaves out the service contracts, control boundaries, billing, failure domains, and operational work that determine whether a cloud design is safe and useful.

This map gives you a route through the cloud chapter set. Start with the model and responsibility boundaries, then learn provider services, and only then compare architectures. The vocabulary is common across platforms; service behavior, regional availability, quotas, prices, and security controls are provider- and product-specific. Always verify those details in the documentation for the exact service and region you plan to use.[^1]

## A working definition

NIST describes cloud computing through five characteristics, three service models, and four deployment models. The definition is a useful taxonomy, not a claim that every product bearing a “cloud” label implements all characteristics equally.[^1]

| Characteristic | Practical meaning | What it does not promise |
|---|---|---|
| **On-demand self-service** | An authorized consumer can provision a resource through a portal, API, or automation. | That the request is approved, quota is available, or capacity appears instantly. |
| **Broad network access** | Services are reachable through standard network mechanisms from supported clients. | That a service is public, secure by default, or reachable from every network. |
| **Resource pooling** | A provider serves multiple consumers from a shared resource pool, with logical isolation controls. | That workloads share one undifferentiated machine or that the customer can ignore isolation. |
| **Rapid elasticity** | Capacity can expand or contract as conditions change, sometimes automatically. | That every component scales at the same rate or that scaling is unlimited and instantaneous. |
| **Measured service** | Usage is metered and can inform monitoring and billing. | That the bill is simple, predictable, or limited to the resource most visible in a dashboard. |

The last distinction matters in practice: a small compute bill can sit beside substantial database, storage-request, logging, network-egress, support, or data-transfer charges. Before deployment, identify the measurable units that drive the whole workload cost.[^1]

## Service models are responsibility boundaries

IaaS, PaaS, and SaaS describe broad divisions of control. They are not a universal ranking from “more difficult” to “better,” and real products can combine service models. The customer remains responsible for appropriate configuration, identity, data handling, and application behavior even when a provider operates much of the underlying stack. Provider shared-responsibility documentation should be checked product by product.[^2][^3][^4]

| Model | Provider typically operates | Customer typically operates or decides | Example shape |
|---|---|---|---|
| **IaaS** | Facilities, physical hosts, and virtualization; exact boundary varies by service. | Guest operating system, installed software, network policy, identity, application, data, and many security controls. | A virtual machine and its attached network/storage. |
| **PaaS / managed platform** | More of the operating system, runtime, or service operations. | Application code, configuration, permissions, data, and service-specific reliability/security settings. | A managed application runtime or database service. |
| **SaaS** | The hosted application and most of its service infrastructure. | Users, access policy, tenant configuration, connected data, and use of the product. | A hosted collaboration or business application. |

A useful question is not “Which model means no operations?” but “Which party configures, monitors, patches, recovers, and verifies each part of this workload?” A managed database can remove host patching while leaving schema changes, access controls, backup policy, query performance, and recovery testing to the application team.[^2][^3][^4]

NIST also distinguishes **public**, **private**, **community**, and **hybrid** deployment models. These describe how cloud infrastructure is provisioned and used; they should not be confused with whether one particular endpoint is internet-accessible. A private cloud can expose a public endpoint, and a public-cloud workload can be isolated behind private networking.[^1]

## Choose from constraints, not provider stereotypes

AWS, Google Cloud, and Microsoft Azure each provide compute, storage, networking, identity, databases, observability, and managed application services. A category-level mapping can help you find the right documentation, but similar product names do not imply identical APIs, failure behavior, security controls, pricing, or service-level agreements.

| Need to investigate | Questions to answer before selecting a product |
|---|---|
| **Compute** | Is the workload a long-running service, batch job, container, VM, function, or managed runtime? What startup, runtime, and resource limits apply? |
| **Storage** | Is the data an object, block volume, file share, queue, or database record? What consistency, durability, lifecycle, and recovery behavior is required? |
| **Networking** | Which components need public ingress, private service-to-service access, outbound internet, or private connectivity? What are the routing and egress costs? |
| **Identity** | Which human, workload, or service identity needs each action? Can permissions be scoped to one resource and environment? |
| **Operations** | Who monitors health, handles incidents, patches customer-managed components, and tests recovery? Which tools does the team already operate well? |
| **Availability and residency** | Is the exact service available in the target geography? What contractual, legal, latency, or data-residency requirements apply? |
| **Cost** | Which units are billed, what is the expected load range, and what happens to cost during a traffic spike or recovery event? |

Treat provider choice as a decision about constraints and team capability, not a universal winner. A sound comparison checks the required services in the target region, identity and networking integration, existing organizational agreements, portability needs, operational skills, and the full workload cost model. “Best for AI,” “best for enterprise,” and market-share percentages are too broad to select an architecture without workload evidence.

The provider chapters contain service-level detail:

- [Cloud Aws Core Services](cloud-aws-core-services.md) — AWS compute, storage, database, identity, and application-building blocks.
- [Cloud Gcp Core Services](cloud-gcp-core-services.md) — Google Cloud compute, storage, database, analytics, and identity building blocks.
- Use each provider's current documentation to confirm supported regions, service quotas, product names, API behavior, and pricing before treating a mapping as a design decision.[^5][^6][^7]

## Regions and failure domains

A **region** is a provider-defined geographic area containing cloud resources. A provider may divide a region into **zones** or equivalent failure domains, but the names, physical arrangements, and guarantees differ. For example, Google Cloud describes its regions as consisting of multiple zones in physical data centers; AWS and Azure publish their own infrastructure and geography descriptions. These pages change as providers add locations, so this map intentionally avoids presenting a permanent global count.[^5][^6][^7]

A region name alone does not answer the design questions. Verify that the exact service is offered there, understand which resources are regional or zonal, and identify how data replication and failover work. A multi-zone design can reduce exposure to some localized failures, but it does not prevent application bugs, credential compromise, accidental deletion, bad deployments, or a region-wide outage. Multi-region design adds replication, routing, recovery, and often cost complexity; use it when a stated availability, latency, or residency requirement justifies that complexity.

Before choosing a location, compare:

1. service availability and quotas in the candidate geography;
2. latency from users and dependent systems;
3. legal and contractual residency or processing constraints;
4. regional and cross-region data-transfer charges;
5. the failure domains covered by the service's architecture; and
6. the recovery time and data-loss objectives the application must meet.

For a deeper recovery route, see [Cloud Disaster Recovery](cloud-disaster-recovery.md).

## Follow this learning path

~~~mermaid
flowchart TD
    A[Cloud model and shared responsibility] --> B[Provider services and identity]
    B --> C[Network boundaries and security]
    B --> D[Compute, storage, and managed data]
    C --> E[Deploy and observe one workload]
    D --> E
    E --> F[Estimate cost and set budgets]
    E --> G[Practice backup and recovery]
    F --> H[Review architecture against requirements]
    G --> H
~~~

| Stage | Study | Goal |
|---|---|---|
| **1. Foundations** | [Cloud Platforms Essentials](cloud-platforms-essentials.md) | Compare service/deployment models, responsibility boundaries, regions, and cost drivers. |
| **2. Provider vocabulary** | [Cloud Aws Core Services](cloud-aws-core-services.md) and [Cloud Gcp Core Services](cloud-gcp-core-services.md) | Recognize common service categories without assuming product equivalence. |
| **3. Network and access** | [Cloud Networking Security](cloud-networking-security.md) | Trace ingress, egress, private routing, identity, and least-privilege access. |
| **4. Application architecture** | [Cloud Serverless Patterns](cloud-serverless-patterns.md) | Decide when event-driven or function-style execution fits the workload contract. |
| **5. Resilience** | [Cloud Disaster Recovery](cloud-disaster-recovery.md) | Set recovery objectives and design, exercise, and revise a recovery plan. |

This order is a dependency route, not a requirement to use every architecture. For example, learning serverless patterns is useful even if your production service runs in containers; understanding failure domains and cost is useful for both.

## Price the workload, not just the server

A first cloud estimate should follow the data and request path. Include at least:

- compute time, memory, provisioned capacity, and idle minimums;
- database capacity, replicas, storage, I/O, backups, and retention;
- object/file storage volume, request count, retrieval tier, and lifecycle;
- network ingress, egress, inter-zone/inter-region transfer, gateways, and CDN;
- logs, metrics, traces, retention, query or ingestion volume;
- licenses, support plans, managed service add-ons, and security tools; and
- expected recovery capacity and the cost of operating a second environment.

Estimate low, typical, and peak workloads. Include the recovery scenario, then compare the estimate with actual usage after deployment. A discount for a long commitment can lower a unit price while still increasing total spend if demand changes or the commitment is larger than the workload. Spot/preemptible capacity can be cheaper but may be interrupted; it is appropriate only when the workload tolerates that contract. Use the provider's calculator and current pricing documentation for the region and service being considered.

## A safe first deployment checklist

Before a real workload serves users, make sure the team can answer these questions:

- Is the account/project/subscription organization clear, with separate production and non-production boundaries?
- Are human and workload identities separate, and are permissions limited to required actions and resources?
- Are budget alerts and cost ownership assigned before the first deployment?
- Is public ingress intentional, and can internal services use private paths where appropriate?
- Are secrets stored and rotated through a managed mechanism rather than committed to source code?
- Are encryption, retention, backups, and restoration owners explicit?
- Do logs and metrics answer whether the system is healthy, while respecting privacy and retention limits?
- Has a backup restore or failure-recovery exercise been performed against a stated objective?
- Is infrastructure reproducible through reviewed configuration or code, and can it be rolled back?

Cloud controls are not a substitute for application security or incident readiness. Connect this route to [Security Overview](../security/security-overview.md), [Devops Overview](../devops/devops-overview.md), [Databases Overview](../databases/databases-overview.md), [Networking Overview](../networking/01-fundamentals/networking-overview.md), and [Kubernetes Basics](../devops/kubernetes-basics.md).

## Counterexamples worth remembering

- **“The cloud scales automatically.”** A stateless web tier may scale while its database connections, partition, queue consumer, quota, or downstream API becomes the bottleneck.
- **“Managed means no operations.”** The provider may operate hosts while the team still owns configuration, data access, backups, query design, alerts, and recovery tests.
- **“Multi-zone means no outage.”** It covers only selected failure modes; shared dependencies and application-level failures can still affect all zones.
- **“Serverless means there are no servers.”** The provider manages server infrastructure, while the customer still chooses execution limits, concurrency, retry behavior, permissions, observability, and cost controls.
- **“A cheaper compute rate means a cheaper system.”** Data transfer, storage operations, logs, support, idle capacity, and recovery can dominate the total bill.

## Source roots

1. NIST, [The NIST Definition of Cloud Computing (SP 800-145)](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf), defining cloud characteristics, service models, and deployment models.
2. AWS, [Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/).
3. Google Cloud, [Shared Responsibilities and Shared Fate](https://cloud.google.com/architecture/framework/security/shared-responsibility-shared-fate).
4. Microsoft Learn, [Shared Responsibility in the Cloud](https://learn.microsoft.com/en-us/azure/security/fundamentals/shared-responsibility).
5. AWS, [Global Infrastructure](https://aws.amazon.com/about-aws/global-infrastructure/).
6. Google Cloud, [Global Locations, Regions, and Zones](https://cloud.google.com/about/locations).
7. Microsoft Azure, [Geographies and Regions](https://azure.microsoft.com/en-us/explore/global-infrastructure/geographies/).
