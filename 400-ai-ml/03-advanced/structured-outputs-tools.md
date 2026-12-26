---
title: "Structured Outputs and Tool Use: Constrained Decoding, Schemas, and Execution Contracts"
created: 2025-12-24
modified: 2026-12-26
sources_checked: 2026-12-26
lang: en
difficulty: 5
type: guide
status: published
tags:
  - topic/ai-ml
  - type/guide
  - level/intermediate
prerequisites:
  - "../01-foundations/python-for-ai-engineering.md"
  - "../02-core-skills/ai-api-integration.md"
related:
  - "../03-advanced/mcp-model-context-protocol.md"
  - "../../100-foundations/programming/07-tooling/type-systems-theory.md"
  - "../05-production/ai-service-boundaries.md"
  - "../03-advanced/ai-agents-advanced.md"
primary_sources:
  - title: "JSON Schema — Object Reference"
    url: https://json-schema.org/understanding-json-schema/reference/object
    accessed: 2026-12-26
  - title: "Dong et al. — XGrammar: Flexible and Efficient Structured Generation Engine"
    url: https://arxiv.org/abs/2411.15100
    accessed: 2026-12-26
  - title: "guidance-ai — llguidance High-Performance Grammar Engine"
    url: https://github.com/guidance-ai/llguidance
    accessed: 2026-12-26
  - title: "OpenAI — Structured Outputs & Function Calling"
    url: https://developers.openai.com/api/docs/guides/structured-outputs
    accessed: 2026-12-26
  - title: "Anthropic — Structured Outputs"
    url: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
    accessed: 2026-12-26
  - title: "Google — Gemini Structured Output"
    url: https://ai.google.dev/gemini-api/docs/structured-output
    accessed: 2026-12-26
---

# Structured Outputs and Tool Use: Constrained Decoding, Schemas, and Execution Contracts

**Structured outputs** force an [LLM](../ai-glossary.md#llm-large-language-model) to return machine-readable data matching a strict **[JSON Schema](../ai-glossary.md#json-schema)** or grammar so downstream software can parse it reliably without brittle regexes. **[Function calling / tool use](../ai-glossary.md#function-calling--tool-use)** uses that exact same schema machinery so a model can emit a *proposal* to invoke an external operation (`{name, arguments, call_id}`), which your application then validates, authorizes, executes, and feeds back as an observation.

The golden rule of this layer: **valid syntax is NOT factual truth, and a valid tool call is NOT authorization.**

![MCP (2026-07-28) & Agent Control Boundary: From Constrained Proposal to Authorized Effect](../figures/mcp-and-agent-control-topology.svg)

---

## 1. Five Layers Every AI Data Contract Must Clear

A model output can pass layers 1–2 with 100% reliability and still fail catastrophically at layers 3–5:

| Layer | Question Answered | Concrete Failure Example |
|---|---|---|
| **1. Syntax** | Does this byte stream parse cleanly as JSON? | Truncated output mid-string when hitting `max_tokens` |
| **2. Schema** | Are required fields, enums, and types present with `additionalProperties: false`? | `order_id` arrives as a list instead of a string |
| **3. Domain Rules** | Does the value satisfy business invariants? | `order_id` matches string type, but `"ORD-99999"` does not exist |
| **4. Authorization** | May *this* server-verified identity act on *this* resource? | User A asks `read_order` for User B's order |
| **5. Execution & Evidence** | Did the external side effect actually commit? | Network timeout hides a committed refund; blind retry double-charges |

Runtime JSON Schema checks enforce a specific data contract (related conceptually to [Type Systems Theory](../../100-foundations/programming/07-tooling/type-systems-theory.md)), **never** factual accuracy or access control.

---

## 2. How Constrained Decoding Works Under the Hood (XGrammar & `llguidance`)

How do modern APIs and serving engines like vLLM and SGLang achieve near-zero JSON syntax failures without endlessly retrying? Through **[constrained decoding](../ai-glossary.md#constrained-decoding)** right before the sampler picks each next token:

1. Compile your JSON Schema, regex, or Context-Free Grammar (CFG) into a state machine / pushdown parser.
2. At every decode step, determine which tokens in the ~128,000-token vocabulary can legally continue the current partial string (remembering that one subword token can span multiple characters or escaped quotes!).
3. Add $-\infty$ to the **[logits](../ai-glossary.md#logit)** of every illegal token before `softmax`, making forbidden syntax have **exact probability 0**.

Naive per-step masking used to stall GPUs on 128K vocabularies. Modern engines solve this at microsecond CPU overhead:
- **[XGrammar](https://arxiv.org/abs/2411.15100)** splits the vocabulary into **context-independent tokens** (precomputed into an adaptive bitmask cache) and **context-dependent tokens** (evaluated via a fast persistent stack), overlapping CPU mask building with GPU forward passes.
- **[`llguidance`](https://github.com/guidance-ai/llguidance)** (written in Rust) combines an **Earley CFG parser**, a regex lexer, and token-trie traversal to enforce JSON Schema, regexes, and arbitrary context-free grammars at microsecond-per-token CPU overhead inside vLLM, SGLang, and `llama.cpp`.

**Crucial distinction:** If both `"return"` and `"delivery"` are legal enum members, constrained decoding guarantees you get one of those two strings—it has zero ability to know which one is factually true.

---

## 3. Designing Schemas & Comparing Provider Contracts

Design schemas around real downstream decisions, with **explicit missing-information states** (`"type": ["string", "null"]` or `"status": "needs_information"`) so the model never feels forced to invent values:

```json
{
  "type": "object",
  "properties": {
    "category": {"type": "string", "enum": ["return", "delivery", "billing", "other"]},
    "order_id": {"type": ["string", "null"]},
    "needs_clarification": {"type": "boolean"}
  },
  "required": ["category", "order_id", "needs_clarification"],
  "additionalProperties": false
}
```

Never add decorative fields like `verified: boolean` (the model cannot self-verify external actions) or uncalibrated `confidence: number`. Version schemas like public APIs ([API Design](../../300-systems/architecture/api-design.md)).

### Provider Contract Comparison (Late 2026)

| Provider | Structured Output Wire Parameter | Tool Calling Contract | Essential Edge Cases to Handle |
|---|---|---|---|
| **OpenAI Responses** ([docs](https://developers.openai.com/api/docs/guides/structured-outputs)) | `text.format` (`type: "json_schema"`, `strict: true`) or `client.responses.parse(..., text_format=Model)` | `tools` with `strict: true`; correlate results by `call_id` in `function_call_output` | Separate `refusal` items, `status == "incomplete"`, required `additionalProperties: false` & all properties listed in `required` |
| **Anthropic Messages** ([docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)) | `output_config.format` (SDK helper `output_format`) | `tools` (`input_schema`, optional strict mode); correlate `tool_use.id` ↔ `tool_result.tool_use_id` | SDKs may strip unsupported JSON Schema keywords before sending and validate locally afterward; check `stop_reason` |
| **Google Gemini (`google-genai`)** ([docs](https://ai.google.dev/gemini-api/docs/structured-output)) | Interactions API `response_format={"type": "text", "mime_type": "application/json", "schema": ...}` (legacy `generate_content` uses `response_json_schema`) | Function declarations + `function_response` turn correlation | Complex recursive schemas may be rejected; check terminal status / `finish_reason` and always validate locally |

---

## 4. Tool Execution Boundary & Hands-On Contract Lab

A custom tool call is **an untrusted proposal**, never an authorized command:
- **Never put identity or privilege in tool arguments:** Expose `read_order(order_id)` and inject `tenant_id` / `user_id` strictly from server-side authentication ([Authentication & Authorization](../../300-systems/security/authentication-authorization.md))—never `read_order(order_id, user_id, is_admin)`.
- **Dispatch via explicit allowlist:** Map declared tool names to concrete functions; never `eval` or dynamically import model-supplied names.
- **Correlate strictly by `call_id` (not array position)**, and keep protocol `call_id` separate from business **[idempotency keys](../ai-glossary.md#idempotency--idempotency-key)** for write operations ([AI Service Boundaries](../05-production/ai-service-boundaries.md)).

```mermaid
sequenceDiagram
    participant A as Application Controller
    participant M as Model API
    participant V as Schema & AuthZ Guard
    participant T as Downstream Service
    A->>M: Prompt + allowed tool schemas
    M-->>A: Proposed read_order(ORD-100), call_id=C1
    A->>V: Validate JSON + server-owned identity
    V-->>A: Permitted
    A->>T: Read authorized order ORD-100
    T-->>A: Actual status (delivered)
    A->>M: Tool observation linked to call_id=C1
    M-->>A: Grounded explanation for user
```

**How to read this diagram:** The model (`M`) never touches the downstream service (`T`). Every proposal passes through deterministic validation and server-side authorization (`V`) before execution, and real execution evidence flows back under `call_id=C1`.

### Run the Offline Tool-Contract Lab

Execute [`400-ai-ml/examples/tool_contract_lab.py`](../examples/tool_contract_lab.py) and its 11 contract tests from the vault root (Python standard library, zero API keys):

```sh
python3 400-ai-ml/examples/tool_contract_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_tool_contract_lab.py' -v
```

Notice the crucial security invariants tested:
- Cross-tenant and cross-customer order lookups return the identical error `not_found_or_not_allowed` (preventing ID enumeration).
- Unknown tools, malformed/duplicate-key JSON, duplicate `call_id`s, and turn/call budget overflows all fail cleanly.
- A scripted model returning *"Your order was refunded"* without executing any tool leaves an **empty tool-event log**—proving why UIs and downstream code must trust durable application records, never assistant prose.

---

## 5. Parallel Tool Calls & Streaming Arguments

- **Dependency-aware concurrency:** Independent read-only tool calls can execute concurrently; dependent calls or competing writes to the same record must serialize. Provider flags like `parallel_tool_calls: false` are protocol hints—enforce concurrency policy in your executor too.
- **Buffer streamed arguments:** Never launch a tool call while JSON tokens are still streaming in. Wait for the complete block, validate the full JSON payload and permissions, then dispatch.

---

## Where This Breaks

- **Grammar distortion of reasoning:** Extremely rigid schemas that force the answer token *before* any explanation field can degrade reasoning quality on complex classification tasks; either use a reasoning model or include a concise rationale field before the final enum when benchmarks show it helps.
- **Auto-repairing broken JSON silently mutates values:** Heuristic "JSON fixer" libraries can turn a truncated price `19.` into `19` or drop trailing array items silently. Fail explicitly and handle `incomplete` states honestly.
- **Hidden SDK schema rewrites:** SDK wrappers sometimes drop unsupported regex/numeric constraints silently before sending schemas to the API—always run your own server-side domain validator after parsing.

---

## Check Your Understanding

<details>
<summary>1. A model output passes `strict: true` JSON Schema constrained decoding and returns `{"tool": "read_order", "order_id": "ORD-202"}`. Is it safe to return order ORD-202 to the caller?</summary>

No. Constrained decoding checked syntax and schema shape only. Your backend must still verify that the authenticated caller owns `ORD-202` and that the record exists in their tenant.

</details>

<details>
<summary>2. How do XGrammar and `llguidance` enforce JSON Schema with near-zero latency overhead?</summary>

Both mask illegal token logits to `-infinity` before sampling, using distinct fast algorithms: **XGrammar** precomputes an adaptive bitmask cache for context-independent tokens and uses a persistent stack for context-dependent states (overlapped with GPU work), while **`llguidance`** pairs a Rust Earley CFG parser with a regex lexer and token-trie traversal.

</details>

<details>
<summary>3. Why must you keep a model's `call_id` separate from a payment service's business idempotency key?</summary>

`call_id` correlates a single model turn with its tool output. If an agent turn times out and retries, the model generates a brand-new `call_id` for the exact same logical refund—only a durable business idempotency key prevents double charging.

</details>

---

## Sources and Further Reading

- **[XGrammar (Dong et al., 2024)](https://arxiv.org/abs/2411.15100) & [`llguidance`](https://github.com/guidance-ai/llguidance):** Internals of high-speed context-free grammar constrained decoding.
- **[OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Anthropic Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs), & [Google Gemini Structured Output](https://ai.google.dev/gemini-api/docs/structured-output):** Exact provider schema subsets, refusal semantics, and strict tool calling contracts.
- **Next in this curriculum:** Standardize how hosts discover and invoke external tools safely in [Model Context Protocol (MCP)](mcp-model-context-protocol.md), then build bounded multi-step loops in [AI Agents](ai-agents-advanced.md).
