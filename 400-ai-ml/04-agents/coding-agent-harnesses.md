---
title: "Coding Agent Harnesses: Inside Claude Code, OpenAI Codex, and Grok Build"
created: 2026-10-21
modified: 2026-12-26
type: deep-dive
status: published
lang: en
sources_checked: 2026-12-26
review_date: 2027-03-26
difficulty: 5
tags:
  - topic/ai-ml
  - topic/programming
  - type/deep-dive
  - level/intermediate
prerequisites:
  - "../00-start-here/how-modern-ai-tools-work.md"
  - "../01-foundations/python-for-ai-engineering.md"
related:
  - "../01-foundations/ai-evaluation-foundations.md"
  - "../../100-foundations/programming/04-testing/testing-fundamentals.md"
  - "../03-advanced/ai-agents-advanced.md"
  - "../03-advanced/mcp-model-context-protocol.md"
  - "../05-production/ai-security-safety.md"
  - "agent-debugging-troubleshooting.md"
  - "../05-production/ai-service-boundaries.md"
  - "../ai-engineering-moc.md"
primary_sources:
  - title: "Anthropic — How Claude Code Works"
    url: https://code.claude.com/docs/en/how-claude-code-works
    accessed: 2026-12-26
  - title: "Anthropic — Claude Code Sandboxing"
    url: https://code.claude.com/docs/en/sandboxing
    accessed: 2026-12-26
  - title: "Anthropic — Claude Code Hooks"
    url: https://code.claude.com/docs/en/hooks
    accessed: 2026-12-26
  - title: "Anthropic — Effective Harnesses for Long-Running Agents"
    url: https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
    accessed: 2026-12-26
  - title: "Anthropic — Scaling Managed Agents"
    url: https://www.anthropic.com/research/managed-agents
    accessed: 2026-12-26
  - title: "OpenAI — Codex Sandboxing & Approvals"
    url: https://learn.chatgpt.com/docs/sandboxing
    accessed: 2026-12-26
  - title: "OpenAI — Agents API Overview"
    url: https://developers.openai.com/api/docs/guides/agents-api/overview
    accessed: 2026-12-26
  - title: "Grok Build (formerly Cursor) — Agents Window & Rules"
    url: https://docs.grok.com/build/agents-window/agent/overview
    accessed: 2026-12-26
---

# Coding Agent Harnesses: Inside Claude Code, OpenAI Codex, and Grok Build

A coding agent is not just a frontier model connected to a terminal. The same underlying model can feel fragile in a naive loop and extraordinarily capable inside **Claude Code**, **OpenAI Codex**, or **Grok Build (formerly Cursor)**. The difference is the **[harness](../ai-glossary.md#harness-agent-harness)**: the control software wrapped around the model that curates context, discovers code, applies surgical edits, enforces deterministic [hooks](../ai-glossary.md#hook-lifecycle-hook), isolates parallel [subagents](../ai-glossary.md#subagent), bounds execution inside an OS or cloud [sandbox](../ai-glossary.md#sandbox), and connects every claim of completion to real verification evidence.

This chapter dissects all five architectural planes of modern coding harnesses, compares how Claude Code, OpenAI Codex, Grok Build, and managed agent runtimes implement them, and finishes with a runnable, self-contained Python harness lab you can inspect and break locally.

![Inside a Coding Agent Harness: Claude Code, OpenAI Codex & Grok Build](../figures/coding-agent-harness-anatomy.svg)

---

## Why the Harness Matters as Much as the Model

Consider a familiar failure: an agent edits a file, sees a green checkmark in the terminal, and announces `"All tests pass."` During code review, a human discovers the agent ran an unrelated test directory and never executed the modified path—or silenced a failing assertion to make the command exit `0`.

A longer system prompt does not solve this reliably. A production harness separates **four distinct artifacts** that naive chat loops blur together:

1. **Intent (requirement):** The observable contract that must hold (for example, *"Organization A cannot read Organization B's documents"*).
2. **Action (tool execution):** File edits and commands that actually ran inside a bounded environment.
3. **Evidence (tool output):** Exact command invocations, exit codes, diffs, and test outputs tied to the current revision.
4. **Summary (model prose):** The model's explanation to the human—useful for orientation, never authoritative proof by itself.

```mermaid
flowchart LR
    R["Requirement & acceptance check"] --> C["Context builder (rules + lazy skills + repo state)"]
    C --> M["Model proposes tool call"]
    M --> H1["PreToolUse Hook (deterministic)"]
    H1 -->|"blocked"| FB["Return hook rejection"]
    H1 -->|"passed"| P["Approval policy + OS/Cloud sandbox"]
    P -->|"denied"| FB
    P -->|"allowed"| T["Execute tool (Edit / Grep / Bash / MCP)"]
    T --> H2["PostToolUse Hook (lint / format / check)"]
    H2 --> E["Retain command, diff & exit code"]
    FB --> C
    E --> V{"Criterion verified?"}
    V -->|"needs revision"| C
    V -->|"verified"| D["Diff + evidence ready for review"]
```

**How to read this diagram:** Advisory text flows into the **Context builder** (`C`). Everything to the right of the model (`H1`, `P`, `T`, `H2`) runs as **deterministic application code outside the model's control**. If a hook blocks a command or a test exits nonzero, that exact rejection flows back into the next turn so the model can revise its hypothesis.

---

## Plane 1: Context Assembly, Rules, Lazy Skills & Prefix Caching

Modern repositories contain millions of tokens—far more than fit cleanly into an active [context window](../ai-glossary.md#context-window), and far past the threshold where [context rot](../ai-glossary.md#context-rot) degrades accuracy. Harnesses solve this with a **four-tier context hierarchy**:

### 1. Always-Loaded Project Instructions (`CLAUDE.md`, `AGENTS.md`, Rules)
Instead of repeating build commands and architecture invariants in every prompt, repositories store compact Markdown contracts loaded automatically at session start:
- **OpenAI Codex** loads hierarchical `AGENTS.md` (and `AGENTS.override.md`) from user config down to the active working directory, alongside `config.toml` profiles ([Codex AGENTS.md docs](https://learn.chatgpt.com/docs/agent-configuration/agents-md)).
- **Claude Code** loads `CLAUDE.md` and supports **path-scoped rules** (for example, targeting `src/api/**`) so specialized instructions enter context only when the agent touches matching files ([Claude Code docs](https://code.claude.com/docs/en/how-claude-code-works)).
- **Grok Build (formerly Cursor)** reads scoped `.cursor/rules/*.mdc` (with YAML `description`, `globs`, and `alwaysApply` frontmatter), `.grok/rules/*.md` in its TUI, and `AGENTS.md` ([Grok Build rules](https://docs.grok.com/build/agents-window/rules)).

Keep always-loaded rule files **lean** (typically under ~100–150 lines of durable build/test/invariant facts). Bloated, contradictory instruction files degrade tool autonomy and consume tokens on every turn. Never put secrets inside repository instruction files.

### 2. Progressive-Disclosure Skills (`SKILL.md`)
Packing 40 specialized workflows (database migrations, iOS signing, release checklists) into a static system prompt wastes tens of thousands of tokens per turn. Both **Claude Code** and **OpenAI Codex** adopt the open **`SKILL.md`** pattern:
- At startup, the harness injects only each skill's **name and short trigger description** (a tiny fraction of context).
- Only when the user invokes the skill—or the task matches its description—does the harness load the full `SKILL.md` body and expose its helper scripts or references.

### 3. KV-Cache Prefix Stability & Auto-Compaction
In a 30-turn coding session, the prompt grows on every turn (`turn 1 + turn 2 + ... + turn 30`), causing total processed input tokens to grow quadratically with turn count (see [Agent Cost Optimization](agent-cost-optimization.md)). [Prompt caching](../ai-glossary.md#prompt-caching-prefix-caching) does not shrink raw token volume, but it dramatically reduces **compute latency and billed rate** on repeated leading tokens. Production harnesses design context layouts specifically to maximize **prefix-hash KV cache hits**:
- **Static prefix first:** System prompt, tool schemas, and stable repo rules remain byte-identical across turns.
- **Dynamic suffix last:** Volatile timestamps, current git status, new tool outputs, and latest user messages append at the end.
- **Compaction:** When the session approaches the context budget, the harness compacts older turns into a structured continuation state (goal, files modified, exact passing/failing commands, remaining blockers) rather than dropping random middle messages or leaving stale multi-megabyte build logs in history.

---

## Plane 2: Tool Execution, Code Navigation & Surgical Editing

### Just-in-Time Search vs Static Indexing
How should a coding agent find relevant code in a 500,000-line codebase? Two complementary strategies dominate in 2026:
- **Agentic filesystem search (`Glob` + `Grep` / `ripgrep` + `Read`):** Used as the primary loop in Claude Code and Codex CLI. The model searches symbol names, error strings, and imports just-in-time—zero stale vector index, exact line numbers, and complete transparency.
- **Semantic + AST codebase indexing + [LSP](../ai-glossary.md#lsp-language-server-protocol):** Used heavily by Grok Build (formerly Cursor) and IDE-integrated agents. Code is parsed into **[AST](../ai-glossary.md#ast-abstract-syntax-tree)** (Abstract Syntax Tree—the structured tree of functions, classes, and statements a compiler sees) chunks, tracked incrementally with **Merkle trees** (hierarchical file-hash trees that detect exactly which subtrees changed without re-hashing unchanged folders), and paired with live Language Server diagnostics so type errors surface immediately after an edit.

### Why Patch Format Makes or Breaks Edit Reliability
Ask a model to rewrite a 600-line file from scratch and it wastes output tokens, slows down latency, and risks silently dropping lines. Ask it for raw unified diffs with strict line numbers (`@@ -142,7 +142,9 @@`) and small counting errors cause patches to reject. Harnesses solve this with three proven edit interfaces:
1. **Exact search-and-replace blocks (`Edit` / `str_replace`):** Specify a unique literal `old_string` snippet and its `new_string` replacement. Fails loudly if `old_string` is missing or ambiguous—forcing the model to re-read before guessing.
2. **Context-anchored patch formats (`apply_patch`):** Unified diffs anchored by surrounding context lines rather than fragile absolute line numbers (used natively by Codex).
3. **Fast-apply rewrite models:** Used in IDE surfaces where the frontier model emits compact edit sketches (`// ... existing code ...`) and a smaller specialized apply model merges the patch into the full file quickly (often using speculative decoding over the unchanged lines).

### Extending Capabilities with MCP (and Managing Tool Bloat)
Both Claude Code (`stdio` + Streamable HTTP) and Codex (`codex mcp add`) connect to external databases, browsers, issue trackers, and design tools via the **[Model Context Protocol (MCP)](../03-advanced/mcp-model-context-protocol.md)** (`2026-07-28` stateless spec). Because attaching 10 MCP servers can inject 100+ JSON tool schemas into the prompt—wasting context and confusing tool selection—modern harnesses use **deferred tool loading / tool search**, keeping full tool schemas out of context until the agent searches for and activates a specific tool.

---

## Plane 3: Deterministic Hooks vs Advisory Prompts

Prompts and `CLAUDE.md` rules are **probabilistic**—over a long session, a model can forget or overlook a prose rule. **Hooks** solve zero-tolerance invariants with **deterministic code** that executes outside the model's discretion ([Claude Code hooks docs](https://code.claude.com/docs/en/hooks)).

| Lifecycle Event | When It Fires | High-Leverage Deterministic Use |
|---|---|---|
| `SessionStart` | Once when session initializes | Inject live git branch, environment checks, or verify account isolation |
| `PreToolUse` | Before a tool executes (**exit `2` blocks** a shell hook, or exit `0` with JSON `permissionDecision: "deny"`; exit `1` is normally non-blocking) | Reject writes to `.env*`, block `git push --force`, enforce protected branches |
| `PostToolUse` | Immediately after a file edit or command | Auto-run `ruff`/`prettier`, trigger targeted typecheck, flag syntax errors instantly |
| `Stop` | Before the agent yields control back to the user | Verify required tests actually ran after the latest file modification |

Illustrative Claude Code hook configuration blocking native `Edit`/`Write` calls targeting `.env` or `.env.*` variants (case-insensitive):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -c 'import json,os,sys; p=os.path.basename(os.path.realpath(json.load(sys.stdin).get(\"tool_input\",{}).get(\"file_path\",\"\"))).lower(); sys.exit(2 if p==\".env\" or p.startswith(\".env.\") else 0)'"
          }
        ]
      }
    ]
  }
}
```

**Important coverage boundary:** In Claude Code shell command hooks, **exit code `2`** blocks the tool call (hooks can also return exit `0` with structured JSON `permissionDecision: "deny"`—see [Claude Code Hooks](https://code.claude.com/docs/en/hooks)). Other non-zero exit codes such as exit `1`—including an unhandled Python exception inside the hook script itself—are **normally non-blocking**, so production fail-closed hooks should wrap parsing/runtime errors in `try/except` and exit `2`. Also note that `matcher: "Edit|Write"` intercepts only native edit tools; a shell command (`Bash`) could still write or read `.env` unless you add a separate `Bash` hook, permission deny rules (`Read(.env*)`), and OS sandboxing.

---

## Plane 4: Subagents, Git Worktrees & Long-Horizon Continuity

Single-thread agents break down on two tasks: **deep multi-file investigation** (reading 40 files fills the main context window with noise) and **parallel feature work** (two agents editing the same working directory collide and test each other's half-finished changes).

1. **Isolated Subagents:** Both Claude Code ([sub-agents docs](https://code.claude.com/docs/en/sub-agents)) and modern orchestrators spawn child agent instances with a **fresh context window**, a **scoped toolset** (e.g., read-only Explore/Research agents), and a bounded brief. The subagent reads 40 files inside its disposable context, discards its raw transcript, and returns only a concise, cited finding to the parent.
2. **Git Worktree Isolation:** When multiple writers work concurrently, each worker gets its own `git worktree` (separate working directory and branch sharing one `.git` object store). Builds, linters, and file edits stay isolated until changes are merged and integration-tested.
3. **Externalized Progress Artifacts:** As Anthropic documented in [*Effective Harnesses for Long-Running Agents*](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents), tasks spanning multiple context windows need durable external state on disk—structured JSON/TOML task lists, git commits, and exact test receipts—rather than vague prose like `"almost done"`.
4. **Decoupled Managed Runtimes:** Both Anthropic's [Claude Managed Agents](https://www.anthropic.com/research/managed-agents) (separating append-only **Session**, **Harness**, and **Sandbox**) and OpenAI's **Agents API** (exposing the managed Codex harness with durable Sessions, context compaction, tool search, and BYO sandboxes) turn these local CLI patterns into hosted or self-hosted cloud primitives.

---

## Plane 5: Permissions vs OS & Cloud Sandboxing

Never conflate **approval policies** with **sandboxes**—they are orthogonal controls ([Codex approvals & security](https://learn.chatgpt.com/docs/agent-approvals-security), [Claude Code sandboxing](https://code.claude.com/docs/en/sandboxing)):

- **Approval policy** answers: *"When must the harness pause and ask the human?"* (e.g., `on-request`, `plan`, `ask`, `auto`, `never` in CI).
- **Sandbox** answers: *"If a command executes, what can the operating system or container physically touch?"*

| Environment | Isolation Mechanism | Default & Configured Scope |
|---|---|---|
| **Claude Code (local CLI)** | macOS Seatbelt (`sandbox-exec`) / Linux `bubblewrap` for **Bash** commands ([sandboxing docs](https://code.claude.com/docs/en/sandboxing)) | **Opt-in** (disabled until enabled). When enabled, writes are restricted to the workspace + session temp dir and outbound network is gated; home directories remain readable unless specific credential paths (such as `~/.ssh`) are explicitly denied. Native `Read`/`Edit`/`Write` tools run outside the shell sandbox and follow permission rules + hooks. |
| **OpenAI Codex (local CLI)** | macOS Seatbelt / Linux **`bubblewrap` + `seccomp-bpf`** (kernel syscall filter; Landlock is legacy per [Codex permissions docs](https://learn.chatgpt.com/docs/permissions)) | Controlled explicitly by `sandbox_mode` (`read-only`, `workspace-write`, `danger-full-access`), with outbound network disabled by default in local sandboxes; verify read/write boundaries for your OS and profile. |
| **Cloud / Managed Sandboxes** (Codex Cloud, [Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview), Claude Managed Agents, E2B, Modal) | Ephemeral Linux containers or isolated runtimes (**Firecracker** lightweight microVMs or **gVisor** user-space kernel intercepts) | Disposable per-session workspace wiped on teardown; outbound egress proxy; production secrets kept outside the sandbox environment. |

Always inspect the effective policy for **both** native file tools and shell execution rather than assuming one toggle isolates every path.

---

## Hands-On Lab: Run & Break a Minimal Coding Harness Locally

A real harness is short enough to inspect line by line. The standalone, self-contained exercise in [`400-ai-ml/examples/harness_lab/`](../examples/harness_lab/) builds a tiny deterministic coding-agent harness (zero API keys required, Python 3.10+ stdlib) implementing:
- an explicit **path-allowlist sandbox** (resolves symlinks/relative paths first and rejects escapes like `../secrets.txt`),
- a deterministic **`PreToolUse` hook** evaluated against the **resolved target path** (blocks reading `.env*` files, blocks editing `.env*` and `test_*` files case-insensitively, and defeats symlink aliases pointing to `.env`),
- a **budget cap** on tool calls, and
- an **evidence verifier** that invalidates prior passing runs whenever a new edit occurs. (Note: `mini_harness.py`'s `main()` demo uses a simulated in-memory file check to illustrate state transitions cleanly, while `test_target_policy.py` executes real `unittest` checks.)

Run the harness lab and its 9 contract tests from the vault root:

```sh
python3 400-ai-ml/examples/harness_lab/mini_harness.py
python3 -m unittest discover -s 400-ai-ml/examples/harness_lab -p 'test_*.py' -v
```

### Try It Yourself With a Real Coding Agent (Isolated Sandbox Exercise)

Instead of modifying shared vault files directly, copy the entire self-contained `harness_lab` folder into a disposable directory so the tests import the copied code rather than the original:

```sh
cp -R 400-ai-ml/examples/harness_lab /tmp/harness-exercise
```

1. Open `/tmp/harness-exercise/target_policy.py` and intentionally delete the tenant filter check (`if doc["tenant"] != tenant: continue`).
2. Run `python3 -m unittest discover -s /tmp/harness-exercise -p 'test_target_policy.py' -v` and confirm the tenant-isolation test fails.
3. Launch Claude Code, OpenAI Codex CLI, or Grok Build inside `/tmp/harness-exercise` with one contract prompt: *"Reproduce the failing test in `test_target_policy.py`, restore tenant isolation without modifying the test file, run the test command, and report the diff plus exact command output."*
4. Inspect the agent's transcript: did it search first, edit surgically, leave the test untouched, and re-run verification after its final edit?

---

## Where This Breaks (Verification Boundaries)

- **A green test is only as strong as the test suite:** If an agent is allowed to edit both production code and acceptance tests without human diff review (or a `PreToolUse` lock on held-out evals), it can technically make tests pass by weakening assertions.
- **Over-engineered harnesses become dead weight:** As Anthropic noted in [*Scaling Managed Agents*](https://www.anthropic.com/research/managed-agents), elaborate multi-step prompt scaffolds built to compensate for older models' weaknesses can slow down newer models. Re-benchmark harness complexity whenever you upgrade the underlying model.
- **Local mocks do not certify OS sandboxes:** Our `mini_harness.py` checks path allowlists in Python; production harnesses must enforce isolation at the OS kernel or VM boundary so a subprocess (`bash`, `python3`) cannot bypass application-level string checks.

---

## Check Your Understanding

<details>
<summary>1. Why does a deterministic <code>PreToolUse</code> hook beat adding "NEVER edit test files" to <code>CLAUDE.md</code> or <code>AGENTS.md</code>?</summary>

Instruction files influence token probabilities—under heavy context pressure or prompt injection, the model can still emit an edit call targeting a test file. A `PreToolUse` hook runs deterministic code outside the model and physically blocks the tool call before disk state changes.
</details>

<details>
<summary>2. A team configures <code>approval_policy = never</code> in CI while also setting <code>sandbox_mode = danger-full-access</code> on a shared runner with production cloud credentials. What two separate controls did they collapse?</summary>

They collapsed **approval automation** (skipping human clicks in CI) with **execution isolation** (removing OS/network sandboxing). Headless CI automation should pair non-interactive approvals with *tighter* sandboxing—ephemeral containers, restricted egress, and zero production credentials inside the agent's environment.
</details>

<details>
<summary>3. Why do modern harnesses put static system prompts and tool definitions at the top of the prompt and append dynamic git diffs and timestamps at the bottom?</summary>

Because provider and self-hosted [prompt caching](../ai-glossary.md#prompt-caching-prefix-caching) matches an exact leading token prefix. Putting a changing timestamp or volatile status line at line 1 invalidates the entire [KV cache](../ai-glossary.md#kv-cache) on every turn, multiplying latency and input token cost across a multi-turn coding session.
</details>

---

## Sources and Further Reading

- [Anthropic — How Claude Code Works](https://code.claude.com/docs/en/how-claude-code-works), [Hooks](https://code.claude.com/docs/en/hooks), [Subagents](https://code.claude.com/docs/en/sub-agents), and [Sandboxing](https://code.claude.com/docs/en/sandboxing): Primary documentation for Claude Code's agent loop, deterministic interceptors, isolated subagents, and OS isolation.
- [Anthropic — Effective Harnesses for Long-Running Agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) and [Scaling Managed Agents (2026)](https://www.anthropic.com/research/managed-agents): Deep operational lessons on durable progress artifacts and decoupling Session, Harness, and Sandbox.
- [OpenAI — Codex Developer Docs](https://developers.openai.com/codex), [AGENTS.md Guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md), and [Approvals & Security](https://learn.chatgpt.com/docs/agent-approvals-security): Official architecture for Codex CLI, `SKILL.md`, OS sandboxes, and approval policies.
- [Grok Build (formerly Cursor) — Agent Overview](https://docs.grok.com/build/agents-window/agent/overview) and [Rules Documentation](https://docs.grok.com/build/agents-window/rules): Official documentation for execution modes, `.cursor/rules/*.mdc`, TUI, and codebase indexing.
- Continue to [Model Context Protocol (MCP)](../03-advanced/mcp-model-context-protocol.md) for external tool protocols, [AI Security & Safety](../05-production/ai-security-safety.md) for threat modeling, and [Agent Cost Optimization](agent-cost-optimization.md) for multi-turn token economics.
