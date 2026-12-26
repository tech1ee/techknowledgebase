---
title: "Build Guide: Shipping a Production AI Feature (End-to-End)"
created: 2026-02-14
modified: 2026-12-26
sources_checked: 2026-12-26
type: view
lang: en
tags:
  - type/view
  - topic/ai-ml
  - navigation
---

# Build Guide: Shipping a Production AI Feature

A practical, stage-by-stage checklist for taking an AI feature from first prototype to a secure, evaluated, observable production system—linking directly into the [AI Engineering Curriculum](../../../400-ai-ml/ai-engineering-moc.md) and [AI Engineering Glossary](../../../400-ai-ml/ai-glossary.md).

---

## Phase 1: Frame the Task & Pick the Simplest Control Architecture

Start by reading [How Modern AI Tools Work](../../../400-ai-ml/00-start-here/how-modern-ai-tools-work.md), [AI Engineering Intro](../../../400-ai-ml/01-foundations/ai-engineering-intro.md), and [Choosing a Model](../../../400-ai-ml/01-foundations/models-landscape.md).

- [ ] Define the exact observable success criterion (supported cited answer, validated structured record, or confirmed database mutation—never vague "helpfulness").
- [ ] Decide **Workflow vs Agent**: prefer deterministic code chaining ([AI Agents](../../../400-ai-ml/03-advanced/ai-agents-advanced.md)) unless intermediate observations genuinely determine the next tool.
- [ ] Choose hosted API vs self-hosted open-weight serving based on privacy, latency SLOs, volume, and engineering budget ([Local LLMs & Self-Hosting](../../../400-ai-ml/05-production/local-llms-self-hosting.md)).
- [ ] Write your initial held-out evaluation set **before** tuning prompts (happy paths, missing facts, edge cases, adversarial injections; see [AI Evaluation Foundations](../../../400-ai-ml/01-foundations/ai-evaluation-foundations.md)).

---

## Phase 2: Context Engineering, Model APIs & Structured Contracts

Read [AI API Integration](../../../400-ai-ml/02-core-skills/ai-api-integration.md), [Prompt & Context Engineering](../../../400-ai-ml/02-core-skills/prompt-engineering-masterclass.md), and [Structured Outputs and Tools](../../../400-ai-ml/03-advanced/structured-outputs-tools.md).

- [ ] Order request blocks **most static → append-only history → volatile suffix** so leading prefixes stay cache-eligible across turns (OpenAI leading `developer` message, Anthropic `Tools → System → Messages`, Gemini 4 implicit caching).
- [ ] Enforce explicit terminal-status checks (`completed` / `end_turn` / `stop`), handling refusals, `incomplete` / `max_tokens` truncations, and streamed tool-JSON buffering.
- [ ] Separate schema validation (`strict: true` / constrained decoding) from domain validation and server-side authorization.
- [ ] Bound retries with exponential backoff + jitter in **one** layer only, and assign durable business idempotency keys to every write operation ([AI Service Boundaries](../../../400-ai-ml/05-production/ai-service-boundaries.md)).

---

## Phase 3: Retrieval & Grounded Knowledge (When Private/Fresh Data Is Needed)

Read [Retrieval and RAG Foundations](../../../400-ai-ml/02-core-skills/retrieval-and-rag-foundations.md), [Embeddings Complete Guide](../../../400-ai-ml/02-core-skills/embeddings-complete-guide.md), [Vector Databases Guide](../../../400-ai-ml/02-core-skills/vector-databases-guide.md), and [RAG Advanced Techniques](../../../400-ai-ml/02-core-skills/rag-advanced-techniques.md).

- [ ] Enforce server-derived `tenant_id` and document ACL filters **before** ranking, reranking, caching, or context packing.
- [ ] Combine lexical search (BM25 for exact IDs/symbols) + dense embeddings via RRF and cross-encoder reranking; add Contextual Retrieval or parent-child expansion where ingestion loses context.
- [ ] Pin `(encoder_id, dimensions, preprocessing, corpus_version)` atomically and verify deletions remove vectors, caches, and derived summaries.
- [ ] Measure retrieval recall, facet coverage, claim faithfulness, and abstention accuracy separately.

---

## Phase 4: Tools, MCP, Harnesses & Agents

Read [Model Context Protocol (MCP)](../../../400-ai-ml/03-advanced/mcp-model-context-protocol.md), [Coding Agent Harnesses](../../../400-ai-ml/04-agents/coding-agent-harnesses.md), [Agentic RAG](../../../400-ai-ml/04-agents/agentic-rag.md), and [Agent Frameworks Comparison](../../../400-ai-ml/04-agents/agent-frameworks-comparison.md).

- [ ] Keep tools narrow and typed; derive user identity strictly from server auth (never model arguments).
- [ ] For remote MCP (`2026-07-28` stateless Streamable HTTP), enforce OAuth 2.1 with RFC 8707 Resource Indicators (no token passthrough) and treat tool descriptions/results as untrusted data.
- [ ] Enforce four separate budgets: max turns, max tool calls, wall-clock deadline, and atomic monetary/token reservations ([Agent Cost Optimization](../../../400-ai-ml/04-agents/agent-cost-optimization.md)).
- [ ] Use durable execution state and explicit `uncertain` reconciliation for long-running or write-capable agents ([Deploying Agents](../../../400-ai-ml/04-agents/agent-production-deployment.md)).

---

## Phase 5: Security, Observability, Inference & Eval-Gated Rollout

Read [Securing AI Applications](../../../400-ai-ml/05-production/ai-security-safety.md), [AI Observability & Monitoring](../../../400-ai-ml/05-production/ai-observability-monitoring.md), [Delivering AI Services](../../../400-ai-ml/05-production/ai-devops-deployment.md), [LLM Inference Optimization](../../../400-ai-ml/05-production/llm-inference-optimization.md), and [AI System Design Blueprints](../../../400-ai-ml/05-production/ai-system-design-blueprints.md).

- [ ] Review every trust boundary against **OWASP LLM Top 10 (2026)** and **OWASP Agentic Top 10 (2026, `ASI01–ASI10`)**; run untrusted code only in hardened OS / gVisor / Firecracker sandboxes.
- [ ] Emit standardized OpenTelemetry GenAI (`gen_ai.*`) spans with PII redaction at collection boundaries; track population SLO counters separately from tail-sampled debug traces.
- [ ] Ship an immutable **release bundle** pinning container digest, prompt revision, tool schemas, model version, corpus generation, and eval report fingerprint.
- [ ] Roll out via canary with delayed quality monitoring, fast config rollback, and external side-effect reconciliation.

---

## Hands-On Tutorials (Offline `--provider mock` + Live Cloud/Local Models)

- [Tutorial: Document Q&A](../../../400-ai-ml/07-tutorials/tutorial-document-qa.md)
- [Tutorial: Conversational RAG Chatbot](../../../400-ai-ml/07-tutorials/tutorial-rag-chatbot.md)
- [Tutorial: Bounded AI Agent](../../../400-ai-ml/07-tutorials/tutorial-ai-agent.md)
