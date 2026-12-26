---
title: "Home"
created: 2025-11-24
modified: 2026-12-26
type: index
aliases:
  - Home
  - Dashboard
tags:
  - type/index
  - navigation
lang: en
---

# Knowledge Vault

A learning reference for software, systems, AI, and engineering practice. Use a question or prerequisite to choose an entry point, then follow the connections into greater depth.

The vault is moving to English. As of 2026-11-07, the curated inventory marks **281 of 851** files as editorially reviewed; **545** unreviewed files contain Cyrillic; **25** additional files without Cyrillic also await editorial review. Language coverage does not certify technical correctness. The Android quality route connects [[android-app-startup-performance]], [[android-performance-profiling]], [[android-permissions-security]], [[android-notifications]], [[android-on-device-ai]], [[android-background-work]], [[android-async-evolution]], [[android-async-testing]], [[android-coroutines-mistakes]], [[android-coroutines-guide]], and [[android-flow-guide]]: measure before optimizing, diagnose from traces, request only the access a feature needs, distinguish notification presentation from guaranteed delivery, select on-device ML with explicit capability checks and fallbacks, match persistent deferred work to user-visible ongoing tasks, test coroutine timing with virtual schedulers, review coroutine ownership, cancellation, and failure contracts, and match Android scope and library choices to lifecycle, delivery, and durability requirements. [[english-migration-2026-10-27]] records file-level status, and [[knowledge-base-audit-2026-10-21]] records the broader technical audit.

For personal study, [[study-dashboard]] displays learning progress, [[learning-system-guide]] explains study workflows, and [[recommended-plugins]] describes optional Obsidian plugins. These older guides are also subject to review.

## Choose an entry point

| Approach | Where to begin |
|---|---|
| My role | [[role-mobile-developer]] · [[role-tech-lead]] · [[role-backend-engineer]] · [[role-interview-candidate]] · [System Design & Staff Architect](../300-systems/system-design/system-design-moc.md) · [AI Engineer](../400-ai-ml/ai-engineering-moc.md) |
| One concept across platforms | [[concept-concurrency-everywhere]] · [[concept-memory-management]] · [[concept-architecture-patterns]] · [[concept-dependency-injection]] · [[concept-testing-strategies]] · [[concept-build-systems]] |
| A problem to diagnose | [[problem-app-performance]] · [[problem-interview-preparation]] · [[problem-team-not-shipping]] · [[problem-choosing-architecture]] · [[problem-scaling-codebase]] |
| A decision to compare | [[decide-di-framework]] · [[decide-architecture-pattern]] · [[decide-database-approach]] · [[decide-cross-platform-strategy]] · [[decide-api-style]] |
| A project to build | [[build-production-android-app]] · [[build-production-ios-app]] · [[build-kmp-shared-library]] · [[build-ai-powered-feature]] |
| An interview format | [[interview-android-senior]] · [[interview-system-design]] · [[interview-behavioral-leadership]] |
| Assess preparation | [[maturity-ladder]] |
| Find a reference | [[quick-reference]] |
| Find a term | [[glossary-index]] |
| Browse recorded updates | [[whats-new]] |

## Quick navigation

| Question | Route |
|---|---|
| Preparing for algorithms interviews? | [[cs-fundamentals-overview]] → [[cs-fundamentals-moc]] |
| Learning Android? | [[android-overview]] → [[android-moc]] |
| Understanding Android async work? | [[android-threading]] → [[android-async-evolution]] → [[android-asynctask-deprecated]] → [[android-executors]] → [[android-coroutines-guide]] → [[android-flow-guide]] → [[android-async-testing]] → [[android-coroutines-mistakes]] |
| Learning iOS? | [[ios-overview]] → [[ios-moc]] |
| Learning Swift? | [[swift-overview]] → [[swift-moc]] |
| Moving from Android to iOS? | [[cross-languages]] → [[swift-value-semantics]] |
| Learning Kotlin Multiplatform? | [[kmp-overview]] → [[kmp-moc]] |
| Comparing iOS and Android? | [[cross-platform-overview]] → [[cross-platform-moc]] |
| Understanding the JVM? | [[jvm-overview]] → [[jvm-moc]] |
| Designing architecture & systems? | [System Design MOC](../300-systems/system-design/system-design-moc.md) → [How Modern Internet Systems Work](../300-systems/system-design/how-modern-internet-systems-work.md) → [Systems Glossary](../300-systems/system-design/systems-glossary.md) |
| Working with databases? | [[databases-overview]] → [[databases-moc]] |
| Building CI/CD? | [[devops-overview]] → [[devops-moc]] |
| Securing an application? | [[security-overview]] → [[security-moc]] |
| Building an AI system? | [AI Engineering MOC](../400-ai-ml/ai-engineering-moc.md) → [How Modern AI Tools Work](../400-ai-ml/00-start-here/how-modern-ai-tools-work.md) → [AI Glossary](../400-ai-ml/ai-glossary.md) |
| Looking for work? | [[career-moc]] |
| Developing leadership skills? | [[leadership-overview]] → [[leadership-moc]] |
| Improving communication? | [[communication-overview]] → [[communication-moc]] |

## Learning paths

[System Design & Distributed Systems](../300-systems/system-design/system-design-moc.md) and [AI Engineering](../400-ai-ml/ai-engineering-moc.md) are the revised top-down sequences with canonical visual diagrams, glossaries, end-to-end production blueprints, and tested local labs. The other routes below remain useful navigation, but their schedules, completeness, and technical details have not all received the same editorial pass. Reading a route does not by itself establish professional mastery.

| Subject | Focused path |
|---|---|
| Android | [[android-learning-path]] |
| CS fundamentals | [[cs-fundamentals-learning-path]] |
| iOS | [[ios-learning-path]] |
| JVM | [[jvm-learning-path]] |
| Kotlin Multiplatform | [[kmp-learning-path]] |
| CS foundations | [[cs-foundations-learning-path]] |

Routes that alternate related topics connect a practical goal to several foundations:

| Goal | Route | Connected subjects |
|---|---|---|
| Backend engineering | [[interleaved-backend-engineer]] | Architecture, databases, security, DevOps, cloud, networking |
| Mobile development | [[interleaved-mobile-expert]] | Android, iOS, cross-platform comparisons, KMP |
| Interview preparation | [[interleaved-interview-prep]] | Algorithms, career preparation, architecture |
| Technical leadership | [[interleaved-tech-lead]] | Leadership, communication, architecture, career |
| Full-stack foundations | [[interleaved-full-stack-foundation]] | Programming, databases, networking, security, operating systems, cloud |

## 100 — Foundations

Foundations explain the mechanisms on which languages, platforms, and services depend. The directory contains 129 Markdown files in the October 27, 2026 inventory; a file count does not measure review coverage.

### Algorithms and data structures

Start with [[cs-fundamentals-overview]], then use [[patterns-overview]] to connect problem constraints with techniques. [[two-pointers-pattern]] develops coordinated traversal, [[dp-patterns]] develops reuse of subproblems, and [[binary-search-pattern]] develops ordered and monotone search. The wider map is [[cs-fundamentals-moc]].

### Computer science foundations

[[cs-foundations-overview]] connects memory, compilation, concurrency, type systems, and platform interoperability. [[cs-foundations-moc]] maps the deeper explanations. These files live under `100-foundations/cs-foundations`.

### Operating systems

[[os-overview]] introduces the subject. Follow [[os-processes-threads]] for execution units, [[os-memory-management]] for memory, [[os-synchronization]] for coordination, and [[os-scheduling]] for allocating execution time. [[os-file-systems]], [[os-io-devices]], and [[os-virtualization]] explain persistent storage, device interaction, and virtualized environments. Use [[os-moc]] to navigate the whole area.

### Programming practice

[[programming-overview]] leads into [[solid-principles]] and [[design-patterns-overview]]. Connect those design techniques with [[testing-fundamentals]], [[tdd-practice]], [[functional-programming]], [[concurrency-fundamentals]], [[error-handling]], [[refactoring-catalog]], [[module-systems]] for visibility and API boundaries, [[build-systems-theory]] for dependency graphs and invalidation, and [[dependency-resolution]] for version selection and lock files; [[type-systems-theory]] explains the guarantees and limits of type rules. [[programming-overview]] → [[programming-moc]] organizes the broader material.

## 200 — Platforms

These chapters explain where code runs and how platform constraints shape it. The October 27 inventory contains 324 Markdown files across Android, iOS, Swift, JVM, KMP, and cross-platform comparisons.

### Android

For task selection and on-device model architecture, continue to [[android-on-device-ai]]. Then use [[android-background-work]] to distinguish deferred persistent tasks, user-started transfers, foreground services, and exact alarms by their user-facing contract; [[android-async-testing]] explains deterministic tests for coroutine scheduling, Flow, and cancellation.

Begin with [[android-overview]]. [[android-architecture-patterns]] compares architectural approaches, [[android-compose]] covers UI construction, [[android-coroutines-mistakes]] examines concurrency failures, and [[android-dependency-injection]] covers dependency management. [[android-graphics-3d-moc]] provides a separate graphics route from mathematical foundations toward practical projects. For platform internals, begin with [[android-architecture]], then follow [[android-boot-process]], [[android-kernel-extensions]] and [[android-binder-ipc]] into startup, kernel, IPC, memory pressure, security, storage and power boundaries. [[android-moc]] is the main map.

### iOS

Begin with [[ios-overview]]. [[ios-architecture-patterns]] covers architectural choices, [[ios-swiftui]] develops UI construction, [[ios-concurrency-mistakes]] examines async/await and actor pitfalls, and [[ios-process-memory]] explains ARC and retain cycles. Use [[ios-moc]] for the full route.

### Swift

[[swift-overview]] introduces the language. [[swift-value-semantics]] develops structures, classes, copy-on-write, and ownership; [[swift-type-system]] compares features such as `some`, `any`, and generics. [[swift-protocols]] examines protocol-oriented design and its limits. [[swift-runtime-dispatch]] connects a call in source code to runtime dispatch and its cost. The map is [[swift-moc]].

### JVM and Kotlin

The JVM materials live under `200-platforms/jvm`. Start with [[jvm-overview]], then follow [[jvm-basics-history]], [[jvm-memory-model]], [[jvm-concurrency-overview]], and [[jvm-production-debugging]] for architecture, memory, concurrency, and diagnosis. Kotlin’s route begins with [[kotlin-overview]] and continues into [[kotlin-coroutines]] and [[kotlin-flow]]. Use [[jvm-moc]] and [[kotlin-moc]] for navigation.

### Kotlin Multiplatform

[[kmp-overview]] introduces shared code. [[kmp-architecture-patterns]] examines how to structure it, and [[compose-mp-overview]] covers shared UI. [[kmp-moc]] connects the broader platform material.

### Cross-platform comparisons

[[cross-platform-overview]] frames comparisons by mechanism. [[cross-memory-management]] compares ARC and garbage collection, [[cross-lifecycle]] examines lifecycle differences, and [[cross-architecture]] compares architectural patterns. [[cross-platform-moc]] maps the area.

## 300 — Systems

This zone contains **100** English Markdown chapters connecting system design with production operations: distributed architecture, databases, networking, security, DevOps, and cloud infrastructure—all using standard relative Markdown links, `<details>` blocks, 11 verified visuals, and runnable Python labs for native GitHub and Obsidian compatibility.

### System Design (Start Here)

Start with [System Design & Distributed Systems: Zero to Staff Engineer](../300-systems/system-design/system-design-moc.md), trace one real tap end-to-end in [How Modern Internet Systems Work](../300-systems/system-design/how-modern-internet-systems-work.md), master capacity math & tail latency in [System Design Framework & Estimation](../300-systems/system-design/system-design-framework-and-estimation.md), study all 10 production designs in [Blueprints Part 1](../300-systems/system-design/system-design-blueprints-part1.md) & [Part 2](../300-systems/system-design/system-design-blueprints-part2.md), and keep [Systems Engineering Glossary](../300-systems/system-design/systems-glossary.md) open alongside.

### Architecture

[Architecture Overview](../300-systems/architecture/architecture-overview.md) and [Architecture MOC](_MOCs/architecture-moc.md) organize the deep building blocks: [Microservices vs Monolith](../300-systems/architecture/microservices-vs-monolith.md), [API Design](../300-systems/architecture/api-design.md), [Caching Strategies](../300-systems/architecture/caching-strategies.md), [Rate Limiting](../300-systems/architecture/architecture-rate-limiting.md), [Event-Driven Architecture](../300-systems/architecture/event-driven-architecture.md), [Consensus](../300-systems/architecture/distributed-systems-consensus.md), [Distributed Transactions](../300-systems/architecture/distributed-transactions-2pc-saga.md), [Resilience Patterns](../300-systems/architecture/architecture-resilience-patterns.md), and [Performance Optimization](../300-systems/architecture/performance-optimization.md).

### Databases

Start with [[databases-overview]] and [[databases-sql-fundamentals]]. [[databases-transactions-acid]] explains transaction guarantees; [[databases-nosql-comparison]] compares alternative data models. [[database-design-optimization]] addresses indexes and query patterns, while [[databases-replication-sharding]] covers replication and partitioning. [[databases-backup-recovery]] and [[databases-monitoring-security]] connect storage to recovery and operation. The map is [[databases-moc]].

### Networking

[[networking-overview]] connects [[network-physical-layer]], [[network-ip-routing]], and [[network-transport-layer]] from physical transmission through IP routing to TCP and UDP. [[network-dns-tls]] covers naming and secure connections; [[network-http-evolution]] follows HTTP through HTTP/3. [[network-cloud-modern]] and [[os-networking]] connect those mechanisms to cloud infrastructure and the operating-system stack. Use [[networking-moc]] for navigation.

### Security

Begin with [[security-overview]] and [[web-security-owasp]]. [[authentication-authorization]] is the entry point for identity and permission concepts. [[security-cryptography-fundamentals]], [[security-https-tls]], and [[security-api-protection]] connect cryptographic mechanisms to transport and application interfaces. [[security-secrets-management]] addresses credentials; [[security-incident-response]] addresses failures and response. [[security-moc]] maps the subject.

### DevOps and platform engineering

[[devops-overview]] introduces the area. [[docker-for-developers]], [[ci-cd-pipelines]], and [[git-workflows]] connect environments, automated delivery, and collaboration. [[kubernetes-basics]] and [[kubernetes-advanced]] develop container orchestration when its complexity is justified. [[observability]] explains logs, metrics, and traces. [[infrastructure-as-code]], [[gitops-argocd-flux]], and [[devops-incident-management]] cover infrastructure changes, GitOps, and incidents. The map is [[devops-moc]].

### Cloud infrastructure

[[cloud-overview]] and [[cloud-platforms-essentials]] introduce cloud choices. [[cloud-aws-core-services]] and [[cloud-gcp-core-services]] organize provider-specific material. [[cloud-serverless-patterns]], [[cloud-networking-security]], and [[cloud-disaster-recovery]] connect execution, network boundaries, and recovery. Check version-sensitive claims against current provider documentation. The map is [[cloud-overview]].

## 400 — AI and machine learning

This zone contains the English AI Engineering sequence, organized top-down from everyday AI tools (**ChatGPT, OpenAI Codex, Claude Code, Grok Build / Cursor**) down through harnesses, context engineering, retrieval, model APIs, inference engines, Transformer math, post-training, and production systems.

Start with [AI Engineering: From Modern AI Tools to Production Systems](../400-ai-ml/ai-engineering-moc.md), jump straight into [How Modern AI Tools Work](../400-ai-ml/00-start-here/how-modern-ai-tools-work.md), and keep the [AI Engineering Glossary](../400-ai-ml/ai-glossary.md) open as a companion index. All 44 chapters, tutorials, system design blueprints, glossary, and MOC in `400-ai-ml/` use standard relative Markdown links, `<details>` blocks, and 14 verified figures for native Obsidian and GitHub compatibility.

## 500 — Engineering craft

This zone contains 149 Markdown files covering career development, leadership, communication, thinking, and design references.

### Career development

[[career-moc]] connects the materials. [[se-interview-foundation]] develops software-engineering interview preparation, [[android-senior-2026]] addresses Android interviews, and [[ai-interview-preparation]] explores AI-assisted preparation. [[salary-benchmarks]] is time-sensitive; verify its period, region, and evidence before using a figure.

### Leadership

Start with [[leadership-overview]], then use [[leadership-moc]] for technical leadership, engineering management, hiring, one-to-one conversations, organizational design, and technical strategy.

### Communication

[[communication-overview]] and [[communication-moc]] connect listening, feedback, difficult conversations, negotiation, presentations, writing, and cross-cultural communication.

### Thinking and learning

[[thinking-overview]] introduces the area. [[metacognition]] examines monitoring your own understanding; [[cognitive-biases]] examines recurring judgment errors. [[deep-work]] and [[flow-state]] address attention and focused work. [[mental-models]] and [[systems-thinking]] provide ways to analyze situations. [[learning-complex-things]], [[how-brain-learns]], and [[deliberate-practice]] concern learning and practice; their scientific claims remain subject to source review. Use [[thinking-moc]] to navigate.

## How the vault is organized

The five knowledge zones contain the chapters. `800-resources` holds supporting references. `900-system/_MOCs` holds maps; `_views` supplies alternative entry points; `_meta` defines editorial conventions; `_templates` contains writing templates. The repository README shows the full directory tree.

A useful navigation sequence is Home → subject overview → explanatory chapter → worked example → related mechanism. A MOC helps choose the next question; it does not replace the explanation itself.

| Editorial reference | Purpose |
|---|---|
| [[versions]] | Existing version inventory; verify entries and retain versions beside claims when reproducibility requires them |
| [[unwritten]] | Referenced topics that still need material |
| [[frontmatter-standard]] | Metadata fields and their meaning |
| [[depth-standard]] | Explanatory depth, examples, sources, and cross-topic connections |
| [[content-levels]] | Preparation and independence, separate from quality |
| [[english-language-standard]] | English prose and translation safeguards |
| [[study-dashboard]] | Personal study state; spaced-repetition fields are optional |

File counts above describe the directory inventory on October 27, 2026. They do not count translated or fact-checked chapters. Use the audit records for those distinctions.
