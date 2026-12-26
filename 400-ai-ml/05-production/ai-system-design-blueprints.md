---
title: "AI System Design Blueprints: Four End-to-End Production Architectures"
created: 2026-12-26
modified: 2026-12-26
sources_checked: 2026-12-26
type: guide
status: published
difficulty: 8
lang: en
tags:
  - topic/ai-ml
  - topic/architecture
  - type/guide
  - level/advanced
prerequisites:
  - "../00-start-here/how-modern-ai-tools-work.md"
  - "../02-core-skills/rag-advanced-techniques.md"
  - "../03-advanced/ai-agents-advanced.md"
  - "../05-production/ai-security-safety.md"
  - "../05-production/llm-inference-optimization.md"
related:
  - "../04-agents/coding-agent-harnesses.md"
  - "../05-production/ai-devops-deployment.md"
  - "../05-production/ai-observability-monitoring.md"
  - "../05-production/ai-cost-optimization.md"
  - "../05-production/ai-service-boundaries.md"
primary_sources:
  - title: "Anthropic — Building Effective Agents & Effective Harnesses"
    url: https://www.anthropic.com/research/building-effective-agents
    accessed: 2026-12-26
  - title: "Anthropic — Contextual Retrieval"
    url: https://www.anthropic.com/research/contextual-retrieval
    accessed: 2026-12-26
  - title: "OWASP — Top 10 for LLM & Agentic Applications (2026)"
    url: https://genai.owasp.org/
    accessed: 2026-12-26
  - title: "OpenTelemetry — GenAI Semantic Conventions"
    url: https://github.com/open-telemetry/semantic-conventions-genai
    accessed: 2026-12-26
  - title: "Kubernetes — Dynamic Resource Allocation (DRA)"
    url: https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/
    accessed: 2026-12-26
---

# AI System Design Blueprints: Four End-to-End Production Architectures

Real AI engineering interviews and production reviews rarely ask you to recite a single algorithm in isolation—they ask you to **compose every layer of the 7-layer AI stack** under real latency, security, cost, and reliability constraints. This capstone reference walks through **four canonical production architectures**, showing the exact data flow, trust boundaries, failure modes, sizing math, and verification metrics for each.

![Defense-in-Depth Production AI Architecture: Security, Kubernetes DRA & OTel GenAI](../figures/production-ai-defense-and-otel.svg)

---

## Blueprint 1: Enterprise Multi-Tenant Hybrid RAG Assistant with Verifiable Citations

**Workload:** 50,000 internal employees across 400 isolated customer workspaces searching PDFs, Confluence pages, and SQL-backed policies with strict document ACLs, p95 TTFT < 1.5s, and zero cross-tenant leakage.

```mermaid
flowchart LR
    U["Authenticated User"] --> GW["API Gateway (AuthN + ACL Scope)"]
    GW --> RW["Query Prep & Cache Check"]
    RW --> BM["Pre-Filtered BM25"]
    RW --> VE["Pre-Filtered HNSW Vector"]
    BM --> RRF["RRF + Cross-Encoder Rerank"]
    VE --> RRF
    RRF --> PK["Context Packer (Parent Chunks + Versions)"]
    PK --> LLM["Model API (Static Prefix Cached)"]
    LLM --> VAL["Citation & Entailment Gate"]
    VAL --> U
```

**How to read this diagram:** Server-derived identity (`GW`) constrains *both* lexical and dense retrievers before candidate selection so unauthorized text never enters reranking or generation.

- **Ingestion plane:** Async workers parse docs (layout-aware PDF tables + headings), attach `(tenant_id, acl_group, doc_id, source_version)`, generate optional [Contextual Retrieval](../ai-glossary.md#contextual-retrieval) prefixes, index into BM25 + dense HNSW (`SQ8` quantized + FP16 rescore), and swap version aliases atomically via transactional outbox ([Hybrid RAG Architecture](../02-core-skills/rag-advanced-techniques.md)).
- **Trust & failure boundaries:** Never cache answers across tenants or stale corpus versions; distinguish `empty_retrieval` (honest abstention) from `search_outage` (retryable error); treat retrieved text as untrusted data (`LLM01`).
- **Key SLOs & evals:** Retrieval `Recall@20` + facet coverage, claim faithfulness (calibrated against human labels), zero cross-tenant ACL leaks, p95 TTFT, and cost per accepted answer.

---

## Blueprint 2: Autonomous Cloud Coding Agent Platform (Sandboxed & Auditable)

**Workload:** Asynchronous developer platform that picks up GitHub issues, inspects repositories, edits code, runs test suites, and opens reviewable pull requests without exposing production secrets.

- **Control plane & durable state:** Durable session log (like [Claude Managed Agents / OpenAI Agents API](../03-advanced/ai-agents-advanced.md) or Temporal + Postgres) storing immutable task briefs, tool-call ledgers, remaining monetary/turn budgets, and approval states.
- **Execution isolation ([Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md)):**
  - Every task runs inside an ephemeral **Firecracker microVM** or **gVisor** container with an isolated `git worktree` checkout and egress-filtered proxy.
  - **Zero raw secrets inside the sandbox:** Git tokens and LLM API keys stay in the trusted outer host proxy; MCP calls route through allowlisted servers with RFC 8707 scoped OAuth tokens.
  - **Deterministic hooks:** `PreToolUse` (exit `2` blocks writes to `.env*`, CI workflows, or protected paths) and `Stop` (requires passing unit/type checks after the latest file modification before opening a PR).
- **Context hygiene:** Static `AGENTS.md` + tool schemas form a cache-eligible prefix; lazy `SKILL.md` loading and read-only Explore subagents prevent context rot across 30+ tool turns.
- **Key SLOs & evals:** Verified PR merge rate, `pass^k` consistency on held-out coding benchmarks, zero sandbox escapes or secret exfiltrations (`ASI01–ASI05`), and median dollars per merged PR.

---

## Blueprint 3: Real-Time Low-Latency Voice & Vision Support Assistant

**Workload:** Interactive customer voice + live camera troubleshooting requiring barge-in interruption handling, < 500ms voice-to-voice turn latency, and safe backend account mutations.

```mermaid
flowchart LR
    DEV["Mobile / Web Client (WebRTC)"] --> EDGE["Short-Lived Session Token Service"]
    DEV <-->|"Live audio + video frames"| RT["Realtime Speech-to-Speech / Omni Model"]
    RT -->|"Proposed tool call"| CTRL["Trusted Backend Controller"]
    CTRL -->|"AuthZ + Approval + Idempotency"| ERP["Order / Billing / Ticket Services"]
    ERP --> CTRL
    CTRL -->|"Structured observation"| RT
```

**How to read this diagram:** Media streams over low-latency WebRTC directly to the realtime endpoint using short-lived backend-minted credentials, while every account lookup or write routes strictly through the trusted backend controller (`CTRL`).

- **Voice & vision invariants ([Multimodal AI Guide](../03-advanced/multimodal-ai-guide.md)):**
  - Never ship long-lived API keys in mobile/web clients—mint ephemeral session tokens from your authenticated backend.
  - Handle **barge-in cleanly**: when the user speaks mid-reply, halt local audio playback immediately, cancel server generation, and truncate conversation state to the audio actually heard by the user.
  - Never let spoken tool proposals commit money or account changes without server-side AuthZ, exact parameter confirmation, and durable idempotency keys (`ASI09`).
- **Key SLOs & evals:** Time to First Playable Audio (p50/p95), barge-in cancellation latency, critical-entity accuracy (numbers, IDs, negations—not just average WER), and session cost cap enforcement.

---

## Blueprint 4: High-Throughput Self-Hosted Open-Weight Inference Cluster

**Workload:** Self-hosting a 70B-class (or MoE) open-weight model serving 200+ concurrent requests with mixed 32K RAG prompts and interactive 1K chats under strict p95 TTFT and ITL SLOs.

![LLM Inference Roofline & Modern Disaggregated Serving Architecture](../figures/inference-roofline-and-serving.svg)

- **Cluster & scheduling ([Delivering AI Services](ai-devops-deployment.md)):**
  - Kubernetes cluster using **Dynamic Resource Allocation (DRA, GA)** `ResourceClaim`s to bind multi-GPU Tensor-Parallel pods strictly inside single NVLink/NVSwitch domains.
  - **Disaggregated Prefill & Decode pools:** Compute-optimized Prefill workers handle long prompts via chunked prefill + FlashAttention, streaming computed KV pages over **NIXL / RDMA** to high-batch Decode workers running **FP8 / NVFP4** weights + **EAGLE-3 / MTP** speculative decoding ([LLM Inference Optimization](llm-inference-optimization.md)).
  - **KV-aware smart routing** (SGLang RadixAttention / Dynamo Router) directs follow-up turns to workers holding warm prefix blocks, isolated by tenant cache salts.
- **Release & observability:** Pinned model + tokenizer + engine container digest; `startupProbe` for weight load; HPA/KEDA autoscaling on **queue age + KV cache occupancy** (never CPU%); full OpenTelemetry `gen_ai.*` spans exported asynchronously.
- **Key SLOs & evals:** Goodput (req/s meeting *both* p95 TTFT and p95 ITL), KV-cache hit rate, zero silent preemption storms, quantized vs FP16 quality delta on held-out evals, and exact GPU cost per 1M useful tokens.

---

## System Design Review Checklist (Use on Any Architecture)

Before approving any AI design document, verify six non-negotiable questions:
1. **Can a deterministic workflow replace an open-ended agent here?**
2. **Where does untrusted data enter, and what deterministic guard blocks unauthorized tool execution?**
3. **What exact versioned bundle is tested before release, and how do we roll back safely?**
4. **How are retries, timeouts, and unknown external side effects reconciled?**
5. **Where does the bottleneck sit (TTFT prefill, ITL memory bandwidth, retrieval recall, or tool latency)?**
6. **What held-out metrics prove quality AND unit economics (cost per accepted outcome)?**

---

## Check Your Understanding

<details>
<summary>1. In Blueprint 2 (Cloud Coding Agent), why must GitHub tokens and LLM API keys stay outside the microVM sandbox?</summary>

Inside the sandbox, the agent runs arbitrary repository code, tests, and third-party packages—any of which can read local environment variables or files. Keeping credentials in the trusted outer host proxy ensures compromised code inside the VM can never exfiltrate raw secrets.

</details>

<details>
<summary>2. In Blueprint 4 (Self-Hosted Inference), why scale pods on queue age and KV-cache occupancy instead of CPU utilization?</summary>

GPU inference workers often sit at low host CPU utilization while HBM bandwidth or KV-cache page tables are 100% saturated and request queues are climbing. Scaling on CPU reacts far too late (or never triggers).

</details>

---

## Sources and Further Reading

- **[Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) & [Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval):** Composable architectures and high-signal retrieval design.
- **[OWASP LLM & Agentic Top 10 (2026)](https://genai.owasp.org/), [OpenTelemetry GenAI](https://github.com/open-telemetry/semantic-conventions-genai), & [Kubernetes DRA](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/):** Security, observability, and GPU infrastructure pillars.
- **Next in this curriculum:** Put these blueprints into hands-on practice in the three tutorials: [Document Q&A](../07-tutorials/tutorial-document-qa.md), [Conversational RAG Chatbot](../07-tutorials/tutorial-rag-chatbot.md), and [Tool-Using AI Agent](../07-tutorials/tutorial-ai-agent.md).
