---
title: "AI Engineering: From Modern AI Tools to Production Systems"
created: 2026-01-09
modified: 2026-12-26
type: moc
status: published
lang: en
sources_checked: 2026-12-26
tags:
  - topic/ai-ml
  - type/moc
related:
  - "00-start-here/how-modern-ai-tools-work.md"
  - "ai-glossary.md"
  - "04-agents/coding-agent-harnesses.md"
  - "01-foundations/llm-fundamentals.md"
  - "05-production/ai-service-boundaries.md"
---

# AI Engineering: From Modern AI Tools to Production Systems

This curriculum takes you from **zero to professional AI Engineer** by peeling back the real AI systems you already use—**ChatGPT**, **OpenAI Codex**, **Claude Code**, and **Grok Build (formerly Cursor)**—layer by layer, all the way down to Transformer math, GPU memory, and production reliability.

Keep the **[AI Engineering Glossary](ai-glossary.md)** open alongside any chapter: every technical term across the track links directly to a plain-English definition and its deeper mechanism.

![The 7-Layer Modern AI Stack: From Product Surface to Silicon](figures/modern-ai-stack-architecture.svg)

---

## Choose Your Entry Point

- **Starting from zero (no ML or backend background yet):** Start at **Stage 0** ([How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md)), then follow the sequence table top to bottom.
- **Software / backend engineer new to AI:** Skim Stage 0, jump straight into [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md), [How an LLM Works](01-foundations/llm-fundamentals.md), [AI Evaluation Foundations](01-foundations/ai-evaluation-foundations.md), and [Retrieval & RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md).
- **Looking up a term quickly:** Open [AI Engineering Glossary](ai-glossary.md).

---

## Eight-Stage Learning Path & Observable Outcomes

*(The 7-Layer Stack above describes software architecture; the **8 Learning Stages** below describe the recommended study order.)*

| Stage | Read in This Order | Demonstrate Before Moving On |
|---|---|---|
| **Stage 0. Popular AI Products** | [How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md) → [AI Engineering Intro](01-foundations/ai-engineering-intro.md) → [AI & ML Overview](01-foundations/ai-ml-overview-v2.md) | Trace one prompt across all 7 layers of ChatGPT and a coding agent; separate rules, data, model predictions, and external actions |
| **Stage 1. Python, Math & Model Internals** | [Python for AI Engineering](01-foundations/python-for-ai-engineering.md) → [Math & Neural Intuition](01-foundations/math-and-neural-intuition.md) → [How an LLM Works](01-foundations/llm-fundamentals.md) | Run a gradient step and [Micro-Transformer Lab](examples/micro_transformer_lab.py); prove KV-cache decode equivalence; distinguish tokens, parameters, attention, RoPE, MoE, and RLVR/GRPO |
| **Stage 2. Harnesses, Tools & MCP** | [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md) → [Structured Outputs & Tools](03-advanced/structured-outputs-tools.md) → [Model Context Protocol (MCP)](03-advanced/mcp-model-context-protocol.md) | Explain `CLAUDE.md`/`AGENTS.md`, lazy skills, `PreToolUse` exit-2 hooks, approval policies vs OS sandboxes; run the [Mini Harness Lab](examples/harness_lab/mini_harness.py) |
| **Stage 3. Evaluation & Selection** | [AI Evaluation Foundations](01-foundations/ai-evaluation-foundations.md) → [Choosing a Model](01-foundations/models-landscape.md) → [Prompt & Context Engineering](02-core-skills/prompt-engineering-masterclass.md) | Build normal, edge, and missing-data test cases; compute cost per accepted task; explain KV-cache prefix stability |
| **Stage 4. Retrieval & Knowledge (RAG)** | [Retrieval & RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md) → [Embeddings Complete Guide](02-core-skills/embeddings-complete-guide.md) → [Vector Databases Guide](02-core-skills/vector-databases-guide.md) → [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md) → [Agentic RAG](04-agents/agentic-rag.md) → [AI Data Preparation](06-specialized/ai-data-preparation.md) | Reproduce a lexical miss, a cosine-vs-dot ranking reversal, tenant isolation, and hybrid RRF + reranking |
| **Stage 5. APIs, Agents & Backend State** | [Databases & SQL](../300-systems/databases/databases-sql-fundamentals.md) → [ACID Transactions](../300-systems/databases/databases-transactions-acid.md) → [AI API Integration](02-core-skills/ai-api-integration.md) → [AI Agents](03-advanced/ai-agents-advanced.md) → [AI Service Boundaries](05-production/ai-service-boundaries.md) | Handle completed, incomplete, refused, and timed-out responses; bound an agent loop; explain retries, idempotency, and durable state |
| **Stage 6. Training, Reasoning, Multimodal & Inference** | [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md) → [Reasoning Models Guide](03-advanced/reasoning-models-guide.md) → [Multimodal AI Guide](03-advanced/multimodal-ai-guide.md) → [Local LLMs & Self-Hosting](05-production/local-llms-self-hosting.md) → [LLM Inference Optimization](05-production/llm-inference-optimization.md) → [Mobile AI & ML Guide](06-specialized/mobile-ai-ml-guide.md) | Verify LoRA adapter math, explain RLVR/GRPO and test-time compute, calculate KV-cache GiB, and run a local inference smoke check |
| **Stage 7. Production Operations, Security, Blueprints & Tutorials** | [AI Security & Safety](05-production/ai-security-safety.md) → [Agent Evaluation & Testing](04-agents/agent-evaluation-testing.md) → [Agent Debugging](04-agents/agent-debugging-troubleshooting.md) → [AI Observability](05-production/ai-observability-monitoring.md) → [AI Cost Optimization](05-production/ai-cost-optimization.md) → [Agent Cost Optimization](04-agents/agent-cost-optimization.md) → [Agent Production Deployment](04-agents/agent-production-deployment.md) → [AI DevOps & Deployment](05-production/ai-devops-deployment.md) → [AI System Design Blueprints](05-production/ai-system-design-blueprints.md) | Enforce trust boundaries (OWASP 2026), emit `gen_ai.*` traces, design 4 end-to-end AI systems, and ship eval-gated rollouts |

```mermaid
flowchart TD
    S0["Stage 0: Modern AI Products<br/>ChatGPT · Codex · Claude Code · Grok Build"] --> S1["Stage 1: Python, Math & LLM Internals"]
    S0 --> S2["Stage 2: Harnesses, Tools & MCP"]
    S1 --> S2
    S1 --> S3["Stage 3: Evals, Models & Context"]
    S2 --> S3
    S3 --> S4["Stage 4: Retrieval, Embeddings & RAG"]
    S3 --> S5["Stage 5: APIs, Agents & Transactions"]
    S4 --> S5
    S1 --> S6["Stage 6: Fine-Tuning, Reasoning,<br/>Multimodal & Inference"]
    S5 --> S7["Stage 7: Security, Ops, Cost & DevOps"]
    S6 --> S7
```

**How to read this diagram:** Arrows indicate prerequisite dependencies (a later layer builds on mental models and verification skills from earlier layers). Real engineering teams iterate continuously between evaluation, retrieval, and operations.

---

## Reference Catalogs & Hands-On Tutorials

### Ecosystem & Historical References
- [AI Engineering Tools: Choosing and Operating a Stack](06-specialized/ai-tools-ecosystem-2025.md) — Responsibility map and Pareto stack comparison across coding tools, gateways, retrieval engines, frameworks, tracing, and inference servers.
- [Agent Frameworks Comparison](04-agents/agent-frameworks-comparison.md) — Comparing raw SDKs, LangGraph, Pydantic AI, OpenAI Agents SDK, Claude Agent SDK, and durable runtimes.
- [The LLM Landscape in 2024–2025 (Archive)](01-foundations/models-landscape-2024-2025.md) — Dated historical account of the 2024–2025 transition (use [Choosing a Model](01-foundations/models-landscape.md) for current late-2026 lineups).

### Practical Tutorials & Executable Labs
- [Tutorial: Document Q&A](07-tutorials/tutorial-document-qa.md) — PDF extraction, page citations, tenant filtering, revisions, conflicting evidence, and pluggable live/local/`--provider mock` LLM synthesis.
- [Tutorial: Conversational RAG Chatbot](07-tutorials/tutorial-rag-chatbot.md) — Session ownership, query rewriting, Qdrant hybrid-query contracts, pluggable LLM generation, and Streamlit UI (Python 3.11+ for UI).
- [Tutorial: Bounded AI Agent](07-tutorials/tutorial-ai-agent.md) — Bounded AST calculator, retrieval controller, pluggable model adapter, and cross-process LangGraph pause/resume approval with SQLite checkpoints.
- **Executable test suite:** Install `numpy` (`python -m pip install numpy` for `test_micro_transformer_lab.py`), then run all offline unit tests from the repository root:

```sh
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_*.py' -v
python3 -m unittest discover -s 400-ai-ml/examples/harness_lab -p 'test_*.py' -v
```

---

## Connecting AI Engineering to Computer Science & Systems Foundations

You do not need to finish all of computer science before building AI software. Follow these direct links whenever a production failure or bottleneck points to the layer underneath:

| Engineering Question in an AI System | Underlying Foundation Chapter |
|---|---|
| How do indexing and search costs scale? | [Big-O Complexity](../100-foundations/cs-fundamentals/big-o-complexity.md) · [Hash Tables](../100-foundations/cs-fundamentals/data-structures/hash-tables.md) · [Search Systems](../300-systems/architecture/architecture-search-systems.md) |
| Why did a streaming request drop or arrive twice? | [HTTP Evolution](../300-systems/networking/02-protocols/network-http-evolution.md) · [Real-Time Protocols (SSE/WS/WebRTC)](../300-systems/networking/02-protocols/network-realtime-protocols.md) · [Distributed Systems](../300-systems/architecture/architecture-distributed-systems.md) |
| How do we prevent duplicate refunds or stale worker writes? | [ACID Transactions](../300-systems/databases/databases-transactions-acid.md) · [2PC & Saga Recovery](../300-systems/architecture/distributed-transactions-2pc-saga.md) · [Event-Driven Architecture](../300-systems/architecture/event-driven-architecture.md) |
| Who is allowed to read a chunk or run a tool? | [Authentication & Authorization](../300-systems/security/authentication-authorization.md) · [Authorization Models](../300-systems/security/auth-authorization-models.md) |
| How do we design contracts, rate limits, and caches? | [API Design](../300-systems/architecture/api-design.md) · [REST Deep Dive](../300-systems/architecture/api-rest-deep-dive.md) · [Rate Limiting](../300-systems/architecture/architecture-rate-limiting.md) · [Caching Strategies](../300-systems/architecture/caching-strategies.md) |
| How do we ship, containerize, and observe services? | [Docker for Developers](../300-systems/devops/docker-for-developers.md) · [Kubernetes Basics](../300-systems/devops/kubernetes-basics.md) · [CI/CD Pipelines](../300-systems/devops/ci-cd-pipelines.md) · [Observability](../300-systems/devops/observability.md) |
| How do hardware memory & concurrency constrain inference? | [CPU Architecture Basics](../100-foundations/cs-foundations/06-appendix/cpu-architecture-basics.md) · [Memory Model Fundamentals](../100-foundations/cs-foundations/01-memory/memory-model-fundamentals.md) · [Concurrency vs Parallelism](../100-foundations/cs-foundations/03-concurrency/concurrency-vs-parallelism.md) |
| How do we write tests that actually catch regressions? | [Testing Fundamentals](../100-foundations/programming/04-testing/testing-fundamentals.md) · [Resilience Patterns](../300-systems/architecture/architecture-resilience-patterns.md) |

*(Broader cross-zone roadmaps—[CS Foundations Learning Path](../900-system/_plans/learning-paths/cs-foundations-learning-path.md) and [Interleaved Backend Engineer](../900-system/_plans/learning-paths/interleaved-backend-engineer.md)—are currently in Russian and scheduled for English migration in a later wave.)*
