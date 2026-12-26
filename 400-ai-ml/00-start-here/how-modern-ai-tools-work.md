---
title: "How Modern AI Tools Work: From ChatGPT, Codex & Claude Code Down to Silicon"
created: 2026-12-26
modified: 2026-12-26
type: overview
status: published
lang: en
sources_checked: 2026-12-26
review_date: 2027-03-26
difficulty: 1
tags:
  - topic/ai-ml
  - type/overview
  - level/beginner
prerequisites: []
related:
  - "../ai-engineering-moc.md"
  - "../ai-glossary.md"
  - "../04-agents/coding-agent-harnesses.md"
  - "../01-foundations/llm-fundamentals.md"
primary_sources:
  - title: "OpenAI — Projects in ChatGPT"
    url: https://help.openai.com/en/articles/10169521-projects-in-chatgpt
    accessed: 2026-12-26
  - title: "OpenAI — Responses API Overview"
    url: https://developers.openai.com/api/reference/responses/overview
    accessed: 2026-12-26
  - title: "OpenAI — Codex CLI Documentation"
    url: https://learn.chatgpt.com/docs/codex/cli
    accessed: 2026-12-26
  - title: "OpenAI — Agents API Overview"
    url: https://developers.openai.com/api/docs/guides/agents-api/overview
    accessed: 2026-12-26
  - title: "Anthropic — How Claude Code Works"
    url: https://code.claude.com/docs/en/how-claude-code-works
    accessed: 2026-12-26
  - title: "Anthropic — Claude Code Sandboxing"
    url: https://code.claude.com/docs/en/sandboxing
    accessed: 2026-12-26
  - title: "Anthropic — Building Effective Agents"
    url: https://www.anthropic.com/research/building-effective-agents
    accessed: 2026-12-26
  - title: "Grok Build (formerly Cursor) — Agent Overview & Changelog"
    url: https://cursor.com/changelog
    accessed: 2026-12-26
---

# How Modern AI Tools Work: From ChatGPT, Codex & Claude Code Down to Silicon

When you type a question into **ChatGPT**, ask **Claude Code** to fix a bug across six files, run **OpenAI Codex** in your terminal, or press Tab inside **Grok Build (formerly Cursor)**, you are not talking directly to a bare neural network. You are interacting with a **seven-layer software stack**. The language model in the middle predicts one [token](../ai-glossary.md#token--tokenizer) at a time—it has no hands, no disk access, no web browser, and no memory outside the text passed into the current request. Everything that makes modern AI tools feel alive—web search, running Python on a spreadsheet, editing your repository, remembering preferences, and stopping before deleting a file—lives in the engineering layers built around that model.

This chapter requires **no programming background**. By the end, you will be able to trace one real request from the moment you press Enter all the way down to GPU memory, explain the real architectural differences between ChatGPT, Codex, Claude Code, and Grok Build, and use the rest of this textbook to zoom into every layer with confidence. Keep the [AI Engineering Glossary](../ai-glossary.md) open whenever an unfamiliar term appears.

![Conceptual cutaway of the 7-layer modern AI stack from product surface to silicon](../figures/ai-stack-cutaway-hero.jpg)

---

## The Recurring Map: Seven Layers Behind Every AI Product

Every modern AI product—whether a consumer chat app, a terminal coding agent, or an enterprise search assistant—organizes its work across seven stacked layers plus two cross-cutting engineering planes. Bookmark this map: every later chapter in this curriculum opens one of these seven boxes and shows the code, math, and failure modes inside it.

![The 7-Layer Modern AI Stack: From Product Surface to Silicon](../figures/modern-ai-stack-architecture.svg)

| Layer | Core Question It Answers | Concrete Example | Where This Textbook Goes Deeper |
|---|---|---|---|
| **Layer 0: Product Surface** | How does a human steer, inspect, and approve work? | Chat thread, Canvas editor, diff viewer, terminal prompt, voice stream | This chapter · [AI Tools Stack](../06-specialized/ai-tools-ecosystem-2025.md) |
| **Layer 1: Harness & Control Plane** | What loop orchestrates context, tools, permissions, and sandboxes? | `CLAUDE.md` / `AGENTS.md`, hooks, subagents, OS `seatbelt` / Linux `bubblewrap`, approval prompts | [Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md) · [AI Agents](../03-advanced/ai-agents-advanced.md) |
| **Layer 2: Context, Retrieval & Tools** | Which facts enter the prompt, and what capabilities can run? | Hybrid search ([BM25](../ai-glossary.md#bm25-best-matching-25) + [embeddings](../ai-glossary.md#embedding)), [MCP](../ai-glossary.md#mcp-model-context-protocol) servers, `grep`, Python VM | [Retrieval & RAG](../02-core-skills/retrieval-and-rag-foundations.md) · [MCP](../03-advanced/mcp-model-context-protocol.md) |
| **Layer 3: Model API & Protocol** | How does software send requests and receive reliable streams/JSON? | OpenAI Responses API, Anthropic Messages API, Google Gemini API, [SSE](../ai-glossary.md#sse-server-sent-events), JSON Schema | [AI API Integration](../02-core-skills/ai-api-integration.md) · [Structured Outputs](../03-advanced/structured-outputs-tools.md) |
| **Layer 4: Inference Engine** | How do servers run thousands of concurrent requests fast? | vLLM ([PagedAttention](../ai-glossary.md#pagedattention)), SGLang ([RadixAttention](../ai-glossary.md#radixattention)), [KV cache](../ai-glossary.md#kv-cache), continuous batching | [LLM Inference Optimization](../05-production/llm-inference-optimization.md) · [Local LLMs](../05-production/local-llms-self-hosting.md) |
| **Layer 5: Neural Network** | How do weights turn token IDs into next-token probabilities? | [BPE](../ai-glossary.md#bpe-byte-pair-encoding) tokenizer, [Transformer](../ai-glossary.md#transformer) attention, [RoPE](../ai-glossary.md#rope-rotary-position-embedding), [MoE](../ai-glossary.md#moe-mixture-of-experts), [RLVR](../ai-glossary.md#rlvr-reinforcement-learning-with-verifiable-rewards) / [GRPO](../ai-glossary.md#grpo-group-relative-policy-optimization) | [Math & Neural Intuition](../01-foundations/math-and-neural-intuition.md) · [How an LLM Works](../01-foundations/llm-fundamentals.md) |
| **Layer 6: Hardware & Compute** | What physical bottlenecks govern speed, memory, and cost? | GPU Tensor Cores, [HBM](../ai-glossary.md#hbm-high-bandwidth-memory) bandwidth, NVLink/RDMA, Apple Unified Memory | [LLM Inference Optimization](../05-production/llm-inference-optimization.md) · [CPU Architecture](../../100-foundations/cs-foundations/06-appendix/cpu-architecture-basics.md) |

One architectural rule cuts across every layer: **the model predicts; the application enforces.** An [LLM](../ai-glossary.md#llm-large-language-model) can emit text saying `"I have deleted the file"` or propose JSON asking to run `rm -rf /`, but nothing happens unless the [harness](../ai-glossary.md#harness-agent-harness) authorizes and executes it.

---

## Inside ChatGPT: What Happens When You Press Enter

Most people first meet AI inside a browser or mobile chat app such as ChatGPT, Claude, or Gemini. Behind that simple text box sits an application platform that manages authentication, conversation trees, memory, files, tools, safety checks, and live token streaming.

![Anatomy of a ChatGPT Request: Illustrative Contract-Level Architecture](../figures/chatgpt-request-anatomy.svg)

Trace an illustrative contract-level flow when you open a [ChatGPT Project](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) containing a 40-page supplier CSV and ask: *"Compare Q3 vs Q4 return rates by category, check current EU cooling-off rules online, and plot the chart."* (Exact internal prompt ordering, router logic, and container details inside closed consumer apps are proprietary; this walkthrough models the documented public capabilities and standard platform architecture.)

1. **Client & Session Plane (Layers 0–1):** Your browser sends the prompt over HTTPS to the platform's edge servers. The service authenticates your account, enforces plan rate limits, loads your conversation history, and binds the workspace's project scope (including project-only [Memory](https://help.openai.com/en/articles/8590148-memory-faq) settings so shared team projects do not expose personal memories).
2. **Context Assembly (Layer 2):** Before calling a neural network, the backend assembles the prompt payload. Keeping static instructions and tool definitions before dynamic history enables [prompt caching](../ai-glossary.md#prompt-caching-prefix-caching) over the [KV cache](../ai-glossary.md#kv-cache). Saved memories, project instructions, uploaded file references, and recent turns follow.
3. **Model Routing & First Forward Pass (Layers 3–6):** The platform routes the request to the selected model tier and [reasoning effort](../ai-glossary.md#reasoning-model-test-time-compute). The inference engine runs **prefill** (processing input tokens in parallel to populate the KV cache) and starts **decoding** token by token. Instead of guessing Q3 totals or EU legal updates from training weights, the model emits structured **[tool calls](../ai-glossary.md#function-calling--tool-use)**.
4. **Application-Controlled Tool Loop (Layers 1–2):**
   - **Code Interpreter (Data Analysis Container):** Platform infrastructure runs Python inside a sandboxed Linux container with your uploaded CSV mounted on disk ([OpenAI Data Analysis docs](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt); outbound network access is restricted/proxied rather than open internet), executes the model's script, captures stdout/stderr and charts, and feeds the result back into context. If the script raises a `KeyError`, the model inspects the traceback and writes a corrected script.
   - **Web Search & Fetch:** Another service queries a live search index, fetches candidate pages, and returns cited excerpts—treated as **untrusted external text**, never as system commands.
   - **Deep Research & Canvas:** For exhaustive multi-step research questions, [Deep Research](https://openai.com/index/introducing-deep-research/) runs a prolonged autonomous loop combining browsing, PDF reading, and Python analysis to produce a cited report. For collaborative editing, [Canvas](https://openai.com/index/introducing-canvas/) opens a side-by-side document/code buffer that applies targeted edits instead of rewriting the whole file in chat.
5. **Safety, Citations & Streaming Response (Layers 3 → 0):** Once the model has enough evidence, it writes the final answer. Tokens stream incrementally (commonly via **[Server-Sent Events (SSE)](../ai-glossary.md#sse-server-sent-events)** in web chat APIs) while the platform attaches clickable citations and renders generated charts inline.

> **Developer bridge:** The same stateful tool-orchestration paradigm powers OpenAI's [Responses API](https://developers.openai.com/api/reference/responses/overview) (and equivalents from Anthropic and Google), letting your own software run built-in web search, file search, remote [MCP](../ai-glossary.md#mcp-model-context-protocol) servers, and structured outputs.

---

## Inside Coding Agents: Codex, Claude Code & Grok Build (formerly Cursor)

Now compare a chat app with modern coding tools. Suppose you give the **exact same repository task** to all four products:

> *"Our `test_retrieval_lab.py` tenant-isolation test is failing. Find the root cause, fix it cleanly, run the test suite, and explain the diff."*

In a plain chat window, you have to copy-paste files in and copy-paste patches out. A **coding agent** wraps the model in an execution [harness](../ai-glossary.md#harness-agent-harness) that can inspect the repository, edit files surgically, run tests, observe failures, and iterate—subject to permissions and [sandboxing](../ai-glossary.md#sandbox).

| Capability | ChatGPT (Web/App) | Claude Code (Anthropic) | OpenAI Codex (CLI + Cloud/Agents API) | Grok Build (formerly Cursor) |
|---|---|---|---|---|
| **Primary surface** | Browser / desktop / mobile chat, Projects, Canvas | Terminal CLI, IDE plugin, desktop & web ([overview](https://code.claude.com/docs/en/how-claude-code-works)) | Open-source Rust CLI ([Codex CLI](https://learn.chatgpt.com/docs/codex/cli)), IDE, cloud & [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview) | Rebuilt desktop Agents Window + `grok` TUI ([changelog](https://cursor.com/changelog)) |
| **Repo instructions** | Project instructions + uploaded files | Hierarchical `CLAUDE.md` + path-scoped rules | Hierarchical `AGENTS.md` + `config.toml` | `.cursor/rules/*.mdc`, `.grok/rules/*.md`, `AGENTS.md` |
| **How it finds code** | Uploaded file search / connectors | Just-in-time `Glob`, `Grep` (`ripgrep`), `Read`, LSP | Just-in-time repo search, shell & file reads | Semantic + AST codebase index + `grep`/LSP + `@` mentions |
| **Reusable workflows** | Custom GPTs / Projects | Lazy-loaded `SKILL.md` packs + slash commands | Open `SKILL.md` standard (lazy metadata loading) | Rules, execution modes (`Plan` / `Agent`), slash commands |
| **Deterministic guardrails** | Platform safety & container isolation | **Hooks** (`PreToolUse` exit `2` blocks, `PostToolUse`, `Stop`) + permission modes + opt-in Bash sandbox | Separate **`sandbox_mode`** (`read-only`, `workspace-write`) + **`approval_policy`** | Explicit execution modes (`Plan` vs `Agent`), approval policies, `.cursorignore` |
| **Parallel / long-horizon isolation** | Background Deep Research jobs | Isolated **Subagents** (Explore/Plan/Worker) + **Git worktrees** | Local OS sandbox (`seatbelt`/`bubblewrap`) or cloud containers / BYO sandboxes | Multi-agent window + local worktrees + cloud/SSH VMs |
| **External integrations** | Built-in web, Python VM, remote MCP | Local `stdio` & remote Streamable HTTP **MCP** servers | `codex mcp add` (`stdio` & HTTP **MCP**) | **MCP** tools + Slack/GitHub/Linear (`@Build`) |

Notice what all three coding agents share under the hood:

1. **Just-in-time context beats dumping the whole repo:** Stuffing 500 files into a prompt triggers [context rot](../ai-glossary.md#context-rot) and wastes tokens. Modern harnesses load small durable rules upfront (`CLAUDE.md` / `AGENTS.md`), index short skill descriptions lazily, and fetch exact files on demand using `grep`, `glob`, or codebase search.
2. **Two separate safety controls:** **Approval policies** decide *when to ask the human*; **sandboxes** enforce *what the OS or container physically allows* if a command runs anyway.
3. **Designed for closed-loop verification:** A well-configured harness encourages the agent not to stop when a patch looks plausible—it runs a real test command (`python3 -m unittest ...`), reads the actual exit code and traceback, and iterates until the check genuinely passes. (Without explicit verification commands or hooks, an agent can still stop early or run the wrong test!)

If you are brand new to coding, start with [AI Engineering Intro](../01-foundations/ai-engineering-intro.md) and [Python for AI Engineering](../01-foundations/python-for-ai-engineering.md) first; if you already work in a terminal and git, jump straight into [Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md) for the deep dive into hooks, patch formats, subagent context isolation, OS sandboxes, and prompt-cache preservation.

---

## Peeling Deeper: From Tools to Math and Silicon

Once you see how a product harness orchestrates a model, every remaining mystery in AI engineering reduces to concrete, learnable mechanics:

1. **Why does the same model succeed on turn 1 and lose track on turn 30?** Because every turn re-sends the growing conversation history into a finite [context window](../ai-glossary.md#context-window), diluting signal ([Context Engineering](../02-core-skills/prompt-engineering-masterclass.md)) and multiplying input token bills unless the static prefix hits the [KV cache](../ai-glossary.md#kv-cache) ([Agent Cost Optimization](../04-agents/agent-cost-optimization.md)).
2. **Why can a model emit valid JSON with a completely invented order number?** Because [constrained decoding](../ai-glossary.md#constrained-decoding) masks out invalid syntax tokens at decode time, which guarantees *grammar*, not *truth* ([Structured Outputs and Tools](../03-advanced/structured-outputs-tools.md)).
3. **Why does streaming start after a pause ([TTFT](../ai-glossary.md#latency-ttft-vs-itl--tpot)) and then flow at a steady speed?** Because reading your prompt (**prefill**) runs in parallel across GPU Tensor Cores, whereas generating each next word (**decode**) must stream billions of weights plus the KV cache out of GPU [HBM](../ai-glossary.md#hbm-high-bandwidth-memory) one token at a time ([LLM Inference Optimization](../05-production/llm-inference-optimization.md)).
4. **How does a neural network predict the next token at all?** Through [vectors](../ai-glossary.md#vector), [dot products](../ai-glossary.md#dot-product), [self-attention](../ai-glossary.md#attention-self-attention), and [gradient descent](../ai-glossary.md#gradient-descent) over trillions of training tokens, followed by [SFT](../ai-glossary.md#sft-supervised-fine-tuning) and [RLVR / GRPO](../ai-glossary.md#rlvr-reinforcement-learning-with-verifiable-rewards) ([Math and Neural Intuition](../01-foundations/math-and-neural-intuition.md) → [How an LLM Works](../01-foundations/llm-fundamentals.md)).

---

## Where This Mental Model Breaks (Important Boundaries)

- **Closed-product internals are not public source code:** OpenAI, Anthropic, and xAI document public APIs, harness controls, and architectural patterns, not every internal router weight or classifier threshold. Treat the ChatGPT and coding-agent diagrams above as **contract-level engineering models**, verified against official late-2026 documentation.
- **Product names evolve faster than underlying mechanics:** In late 2026 alone, Cursor rebranded to **Grok Build**, Windsurf's Cascade docs moved to Devin, and frontier model snapshots updated multiple times. Master the seven-layer mechanics rather than memorizing UI buttons.
- **A smooth demo is not a reliable service:** When you move from *using* AI tools to *building* AI products for customers, you must add [evaluation](../01-foundations/ai-evaluation-foundations.md), [service boundaries](../05-production/ai-service-boundaries.md), [security](../05-production/ai-security-safety.md), and [observability](../05-production/ai-observability-monitoring.md).

---

## Check Your Understanding

<details>
<summary>1. You upload a 50,000-row CSV to ChatGPT and ask for the exact sum of column B. Why does ChatGPT launch a Python Code Interpreter VM instead of letting the LLM add the rows directly?</summary>

An autoregressive LLM predicts probable next tokens rather than executing exact multi-digit arithmetic over 50,000 rows in hidden activations. Launching a sandboxed Python VM lets deterministic code compute the exact sum while the LLM writes the script, checks any errors, and explains the verified result.
</details>

<details>
<summary>2. You add the line "NEVER run destructive shell commands or read ~/.ssh" to <code>CLAUDE.md</code> or <code>AGENTS.md</code>. Is your machine now protected against an indirect prompt injection inside a cloned repository?</summary>

No. Instruction files are **advisory context** inside Layer 1/2—an untrusted file or tool output can still persuade the model to propose a dangerous command. Real protection requires **hard enforcement**: an OS/container [sandbox](../ai-glossary.md#sandbox) that physically blocks access outside the workspace, deterministic [hooks](../ai-glossary.md#hook-lifecycle-hook), and an [approval policy](../ai-glossary.md#approval-policy).
</details>

<details>
<summary>3. A friend says: "My model has a 1M-token context window, so I should paste my entire codebase into every prompt." Name two architectural reasons modern coding harnesses avoid doing that.</summary>

First, **[context rot](../ai-glossary.md#context-rot)**: accuracy and instruction recall degrade as irrelevant code crowds out key evidence, even below the advertised token cap. Second, **latency and cost**: prefill compute and KV-cache memory scale with prompt size, and mutating files invalidates cached prefixes—so harnesses load lightweight rules upfront and use `grep`/`glob`/subagents to fetch only relevant code just-in-time.
</details>

---

## Where to Go Next

- **Start building AI software from scratch:** [AI Engineering Intro](../01-foundations/ai-engineering-intro.md) → [Python for AI Engineering](../01-foundations/python-for-ai-engineering.md) → [Math and Neural Intuition](../01-foundations/math-and-neural-intuition.md) → [How an LLM Works](../01-foundations/llm-fundamentals.md).
- **Already comfortable with terminal & Git? Dive into coding tools:** [Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md) (Claude Code, OpenAI Codex, Grok Build, hooks, subagents, sandboxes, and a runnable Python harness lab).
- **See the entire 8-stage roadmap:** [AI Engineering MOC](../ai-engineering-moc.md).

---

## Sources and Further Reading

- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents): The clearest architectural boundary between deterministic workflows and autonomous agent loops.
- [Anthropic — How Claude Code Works](https://code.claude.com/docs/en/how-claude-code-works) and [Claude Code Sandboxing](https://code.claude.com/docs/en/sandboxing): Official documentation for Claude Code's agentic loop, tools, hooks, subagents, and opt-in OS Bash sandboxing.
- [OpenAI — Codex CLI](https://learn.chatgpt.com/docs/codex/cli), [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), and [Agents API Overview](https://developers.openai.com/api/docs/guides/agents-api/overview): Official documentation for Codex CLI, skills, sandboxing, approvals, and managed execution.
- [OpenAI — Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt), [Data Analysis](https://help.openai.com/en/articles/8437071-data-analysis-with-chatgpt), [Canvas](https://openai.com/index/introducing-canvas/), and [Responses API Overview](https://developers.openai.com/api/reference/responses/overview): Official references for ChatGPT workspaces, Python containers, Canvas, and OpenAI's stateful tool-calling API.
- [Grok Build (formerly Cursor) Changelog](https://cursor.com/changelog) and [Agent Overview](https://docs.grok.com/build/agents-window/agent/overview): Documents the late-2026 Cursor → Grok Build transition, rebuilt Agents Window, rules, and TUI.
- [Chip Huyen — AI Engineering (supporting repository)](https://github.com/chiphuyen/aie-book): Broad systems view connecting foundation models to evaluation, data, and production operations.
