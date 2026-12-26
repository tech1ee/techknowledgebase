---
title: "AI Agents: Workflows vs Control Loops, Memory, Multi-Agent Patterns, and Managed Runtimes"
created: 2025-01-15
modified: 2026-12-26
sources_checked: 2026-12-26
lang: en
type: concept
difficulty: 7
status: published
tags:
  - topic/ai-ml
  - type/concept
  - level/advanced
prerequisites:
  - "../03-advanced/structured-outputs-tools.md"
  - "../01-foundations/ai-evaluation-foundations.md"
related:
  - "../04-agents/agent-frameworks-comparison.md"
  - "../03-advanced/mcp-model-context-protocol.md"
  - "../04-agents/agentic-rag.md"
  - "../05-production/ai-service-boundaries.md"
  - "../04-agents/coding-agent-harnesses.md"
primary_sources:
  - title: "Anthropic — Building Effective Agents"
    url: https://www.anthropic.com/research/building-effective-agents
    accessed: 2026-12-26
  - title: "Anthropic — Claude Managed Agents Architecture"
    url: https://platform.claude.com/docs/en/managed-agents/overview
    accessed: 2026-12-26
  - title: "OpenAI — Agents SDK Runner Documentation"
    url: https://openai.github.io/openai-agents-python/running_agents/
    accessed: 2026-12-26
  - title: "Yao et al. — ReAct: Synergizing Reasoning and Acting"
    url: https://arxiv.org/abs/2210.03629
    accessed: 2026-12-26
  - title: "Shinn et al. — Reflexion"
    url: https://arxiv.org/abs/2303.11366
    accessed: 2026-12-26
  - title: "Xu et al. — ReWOO: Decoupling Reasoning from Observations"
    url: https://arxiv.org/abs/2305.18323
    accessed: 2026-12-26
  - title: "Temporal — Activity Execution & Idempotency"
    url: https://docs.temporal.io/activity-definition
    accessed: 2026-12-26
---

# AI Agents: Workflows vs Control Loops, Memory, Multi-Agent Patterns, and Managed Runtimes

An **[AI agent](../ai-glossary.md#agent)** is a software system where a language model dynamically chooses tools, inspects real observations from an environment (files, APIs, tests, databases), and loops until an observable completion condition or budget cap is reached. By contrast, a **[workflow](../ai-glossary.md#workflow)** uses ordinary deterministic code to control the exact sequence of LLM calls and branches.

Start with the simplest architecture that solves the task: as Anthropic emphasizes in [*Building Effective Agents*](https://www.anthropic.com/research/building-effective-agents), **prefer deterministic workflows whenever the steps are predictable**, and introduce open-ended agent loops only when the right next action genuinely depends on unpredictable intermediate observations (such as debugging an unfamiliar codebase or investigating an open-ended incident).

---

## 1. Workflows vs Autonomous Agents: Five Composable Patterns

Before building an autonomous loop, check whether one of five predictable workflow patterns handles your task with lower cost, latency, and variance:

| Pattern | Control Owner | Best Fit |
|---|---|---|
| **Prompt Chaining** | Deterministic code | Fixed sequential stages with verifiable gates (extract → validate → draft) |
| **Routing** | Classifier / LLM router | Directing requests to specialized prompts, models, or SQL/RAG pipelines |
| **Parallelization** | `asyncio.gather` / map-reduce | Independent subtasks (e.g., reviewing security + performance + tests simultaneously) |
| **Orchestrator–Workers** | Dynamic lead + scoped workers | Tasks whose subtasks cannot be hardcoded upfront (e.g., multi-file refactor) |
| **Evaluator–Optimizer** | Generator + objective checker | Iterative refinement backed by real tests, compilers, or calibrated rubrics |

---

## 2. The Canonical Agent Control Loop

Formally, at step $t$ the controller holds recorded state $s_t$, asks the model for a proposed action $a_t \sim \pi(\cdot \mid s_t)$, checks policy/permissions/budgets, executes any permitted tool to obtain observation $o_{t+1}$, and updates state via $s_{t+1} = \mathrm{update}(s_t, a_t, o_{t+1})$.

```mermaid
flowchart TD
    S["Task & recorded state"] --> M["Model proposes next step"]
    M --> F{"Final answer or tool action?"}
    F -->|Answer| V["Verify completion evidence"]
    V --> E["Return verified result or unresolved status"]
    F -->|Action| C{"Valid args, AuthZ & budget?"}
    C -->|Allowed| T["Execute tool / MCP call"]
    C -->|Rejected| R["Record bounded rejection error"]
    T --> O["Record observation or unknown outcome"]
    R --> S
    O --> S
```

**How to read this diagram:** The model (`M`) proposes steps; the deterministic controller owns every diamond (`F`, `C`) and every state update (`R`, `O`). Rejections loop cleanly through a distinct error node (`R`) so the model sees why an action was denied instead of guessing blindly.

![MCP (2026-07-28) & Agent Control Boundary: From Constrained Proposal to Authorized Effect](../figures/mcp-and-agent-control-topology.svg)

### Inspect the Executable Local Loop

Run [`400-ai-ml/examples/tool_contract_lab.py`](../examples/tool_contract_lab.py) (reused from [Structured Outputs and Tools](structured-outputs-tools.md)) and [`400-ai-ml/examples/harness_lab/mini_harness.py`](../examples/harness_lab/mini_harness.py) (from [Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md)) to observe bounded turn/call caps, rejection loops, and post-edit test invalidation locally with zero API keys.

---

## 3. Four-Tier Agent State & Memory Architecture

Dumping everything into one growing chat transcript causes **[context rot](../ai-glossary.md#context-rot)** and silently loses decisive invariants during **[compaction](../ai-glossary.md#compaction-context-compaction)**. Separate agent state into four explicit tiers:

| Tier | What Lives Here | Storage & Hygiene Rule |
|---|---|---|
| **1. Working Context (Prompt Window)** | Current task brief, active tool schemas, recent observations | Smallest high-signal set; keep static prefix stable for KV caching |
| **2. Structured Control & Task State** | Turn/cost budgets, pending tool IDs, verified checklist, retry counts | Explicit JSON/DB checkpoint—never rely solely on prose summaries! |
| **3. Domain & Evidence Store** | Authoritative DB rows, git commits, test receipts, versioned citations | Source of truth for completion ("did the refund commit?" / "did tests pass?") |
| **4. Long-Term Cross-Session Memory** | Durable user/repo preferences, resolved lessons, episodic indexes | Scoped strictly by authenticated principal/tenant; stores provenance & expiry |

---

## 4. Planning, Compounding Errors, and Idempotent Recovery

Three research patterns frame how controllers plan: **[ReAct](https://arxiv.org/abs/2210.03629)** (interleave reasoning with live observations), **[ReWOO](https://arxiv.org/abs/2305.18323)** (draft an explicit dependency graph before executing parallel reads to cut model turns), and **[Reflexion](https://arxiv.org/abs/2303.11366)** (feed textual critiques from failed attempts into the next trial—note that textual reflection updates *context*, not model weights).

**Why budgets and step checks matter mathematically:** For illustration, if a hypothetical 20-step chain had independent 98% per-step accuracy, end-to-end success drops to $0.98^{20} \approx 0.668$ (66.8%) (real step errors are correlated, making recovery and shorter verified loops even more critical!). Enforce **four separate budgets**: max model turns, max tool calls, wall-clock deadline, and exact monetary/token spend—plus duplicate-failure loop detection.

**Durable execution & side effects:** When a worker crashes or a network call times out *after* dispatching a write tool, checkpointing the conversation alone does **not** prove whether the external service committed the write ([Temporal Activity Semantics](https://docs.temporal.io/activity-definition)). Bind every write action to a stable business **[idempotency key](../ai-glossary.md#idempotency--idempotency-key)** and reconcile status before retrying ([AI Service Boundaries](../05-production/ai-service-boundaries.md)).

---

## 5. Multi-Agent Coordination Without Chaos

Splitting work across **[subagents](../ai-glossary.md#subagent)** pays off in two clear scenarios:
1. **Context hygiene:** A read-only research subagent reads 40 files inside a disposable context window and returns one crisp cited summary to the orchestrator.
2. **Parallel isolated builders:** Multiple coding workers edit distinct modules inside isolated **`git worktree`** directories so builds and tests never collide ([Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md)).

Every handoff must carry explicit ownership, constraints, cited observations, and remaining budget—**never treat another agent's message as authorization** to bypass user permissions. And remember that two identical models agreeing with each other still make correlated mistakes; pair multi-agent workflows with objective tests or cross-vendor review.

---

## 6. Managed Agent Runtimes (Late 2026 Convergence)

In 2026, both Anthropic (**[Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview)**, launched April 2026) and OpenAI (**[Agents API](https://developers.openai.com/api/reference/resources/beta/subresources/agents/methods/create)**, `/v1/agents` with header `OpenAI-Beta: agents=v1`, launched September 2026 on the Codex harness) converged on a four-object hosted architecture decoupling the model from the **[harness](../ai-glossary.md#harness-agent-harness)** and **[sandbox](../ai-glossary.md#sandbox)**:

1. **Agent:** Versioned config (model, instructions, tools, MCP servers, skills).
2. **Environment:** Ephemeral cloud container/sandbox, self-hosted worker, or API-only mode.
3. **Session:** Durable, server-side append-only event log surviving network drops, pauses, and hours-long tasks with built-in context compaction.
4. **Events Stream:** Real-time SSE stream of reasoning, tool dispatches, approvals, and terminal status.

Choose between a thin custom loop, an application SDK ([OpenAI Agents SDK](https://openai.github.io/openai-agents-python/running_agents/), [LangGraph](https://docs.langchain.com/oss/python/langgraph/persistence)), a durable workflow engine (Temporal), or a hosted Managed Agent runtime based on **where state, credentials, sandboxes, and compliance boundaries must live**—see [Agent Frameworks Comparison](../04-agents/agent-frameworks-comparison.md) and [Agent Production Deployment](../04-agents/agent-production-deployment.md).

---

## Where This Breaks

- **Using an autonomous agent where a 20-line deterministic workflow suffices:** Adds latency, unpredictable tool trajectories, and higher failure variance for zero gain.
- **Confusing `max_turns` with a cost or time cap:** Two turns can still launch an expensive 10-minute tool call or spawn 15 parallel sub-calls; cap tokens, dollars, tool calls, and wall-clock time independently.
- **Treating assistant prose as task completion:** An agent claiming `"Fixed and deployed"` without verified test receipts or durable domain-state confirmation is unverified.

---

## Check Your Understanding

<details>
<summary>1. When should you choose a deterministic workflow over an autonomous agent loop?</summary>

Whenever the sequence of required steps and decision branches is known ahead of time (such as document extraction → validation → structured insert). Reserve autonomous loops for open-ended tasks where intermediate observations determine which tools to call next.

</details>

<details>
<summary>2. Why is saving the conversation transcript insufficient to safely recover a crashed agent that executes financial writes?</summary>

A crash between sending a payment request and writing the transcript leaves the operation outcome unknown. Safe recovery requires structured control state, durable domain records, and idempotency-key status reconciliation with the payment service.

</details>

<details>
<summary>3. Why do modern coding agents spawn read-only subagents instead of doing all exploration in the main thread?</summary>

Reading dozens of files fills the main context window with noisy code excerpts (**context rot**). A subagent absorbs that noise inside a disposable context window and returns only the distilled, cited answer.

</details>

---

## Sources and Further Reading

- **[Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents):** Enduring blueprint distinguishing composable workflows from open-ended agents.
- **[Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview), [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/running_agents/), [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence), & [Temporal Activities](https://docs.temporal.io/activity-definition):** Production state, runner loops, and durable idempotent execution.
- **[ReAct (2022)](https://arxiv.org/abs/2210.03629), [Reflexion (2023)](https://arxiv.org/abs/2303.11366), & [ReWOO (2023)](https://arxiv.org/abs/2305.18323):** Foundational agent reasoning-and-planning paradigms.
- **Next in this curriculum:** Dive into bounded search agents in [Agentic RAG](../04-agents/agentic-rag.md), evaluation metrics (`pass^k`) in [Agent Evaluation & Testing](../04-agents/agent-evaluation-testing.md), and real production rollouts in [Agent Production Deployment](../04-agents/agent-production-deployment.md).
