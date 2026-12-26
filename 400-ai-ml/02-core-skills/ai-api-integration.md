---
title: "Integrating LLM APIs: Wire Protocols, Streaming SSE, Caching, and Failures"
created: 2025-12-28
modified: 2026-12-26
type: tutorial
status: published
sources_checked: 2026-12-26
review_date: 2027-03-26
tags:
  - topic/ai-ml
  - type/tutorial
  - level/intermediate
prerequisites:
  - "../01-foundations/python-for-ai-engineering.md"
  - "../01-foundations/llm-fundamentals.md"
  - "../../300-systems/architecture/api-design.md"
related:
  - "../02-core-skills/prompt-engineering-masterclass.md"
  - "../03-advanced/structured-outputs-tools.md"
  - "../05-production/ai-service-boundaries.md"
  - "../01-foundations/models-landscape.md"
primary_sources:
  - title: "OpenAI — Responses API & Text Generation"
    url: https://developers.openai.com/api/docs/guides/text
    accessed: 2026-12-26
  - title: "OpenAI — Structured Model Outputs"
    url: https://developers.openai.com/api/docs/guides/structured-outputs
    accessed: 2026-12-26
  - title: "Anthropic — Messages API & Prompt Caching"
    url: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
    accessed: 2026-12-26
  - title: "Google — Gemini API (`google-genai`) Documentation"
    url: https://ai.google.dev/gemini-api/docs
    accessed: 2026-12-26
lang: en
---

# Integrating LLM APIs: Wire Protocols, Streaming SSE, Caching, and Failures

Calling a hosted or self-hosted [LLM](../ai-glossary.md#llm-large-language-model) is a network RPC with non-deterministic latency, streaming chunks, partial failure states, and token billing. Unlike a local function that either returns a value or throws an exception, a remote model call introduces a third state: **timeout with unknown outcome**—the request may have failed before arrival, succeeded remotely and billed your account, or still be running. Production AI integration therefore starts with explicit response states, bounded retries, streaming buffers, and stable prefix layout for [prompt caching](../ai-glossary.md#prompt-caching-prefix-caching).

**HTTP** carries requests and responses between your backend and the model endpoint ([HTTP Evolution](../../300-systems/networking/02-protocols/network-http-evolution.md)); **[SSE (Server-Sent Events)](../ai-glossary.md#sse-server-sent-events)** streams incremental text and tool-call chunks ([Real-Time Protocols](../../300-systems/networking/02-protocols/network-realtime-protocols.md)); official SDKs wrap those wire messages without eliminating network uncertainty ([API Design](../../300-systems/architecture/api-design.md)).

![Model API Lifecycle: Streaming SSE Events, Retries & Prompt-Cache Prefix Layout](../figures/streaming-api-and-prefix-cache.svg)

---

## 1. Comparing the Three Major Model APIs (Late 2026)

Modern frontier providers expose similar capabilities through distinct wire contracts. Never hide meaningful state differences (such as refusals, reasoning blocks, or cache read tokens) behind a naive `return response.text` wrapper:

| Capability | OpenAI Responses API | Anthropic Messages API | Google Gemini API (`google-genai`) |
|---|---|---|---|
| **Endpoint / SDK** | `POST /v1/responses` (`client.responses.create` / `.parse`) | `POST /v1/messages` (`client.messages.create` / `.stream`) | `client.interactions.create` (recommended since June 2026; `models.generate_content` is legacy) |
| **System instructions** | Put cache-eligible reusable rules in a leading `developer` message inside `input` (from GPT-6.2 on, top-level `instructions` are appended after `input` and billed uncached) | Top-level `system` string or typed text blocks | `system_instruction` inside the Interactions request (or `GenerateContentConfig` in legacy calls) |
| **Streaming transport** | SSE events (`response.output_text.delta`, tool-arg deltas, `response.completed`) | SSE events (`content_block_start`, `text_delta`, `input_json_delta`, `message_delta`) | Interactions SSE stream (`stream=True`) or legacy `generate_content_stream` |
| **Structured JSON output** | `text.format` (`json_schema`, `strict: true`) or `text_format=Model` | `output_config.format` (or `output_format` helper) | `response_format={"type": "text", "mime_type": "application/json", "schema": ...}` (legacy `generate_content` uses `response_json_schema`) |
| **Prompt / Context Caching** | Automatic KV prefix caching on matching prefixes above model min length + cache diagnostics | Exact prefix order (**Tools → System → Messages**) with `cache_control: {"type": "ephemeral"}` or auto-cache (min token threshold ≥512+ depending on model; cache writes incur a write surcharge) | **Gemini 4 supports implicit prefix caching only**; explicit `client.caches.create(...)` with TTL applies only to pre-Gemini 4 models |
| **Terminal status to check** | `status == "completed"`, check `incomplete_details` & refusal items | `stop_reason` (`end_turn`, `tool_use`, `max_tokens`, `refusal`) | Interaction terminal status / `finish_reason` & safety feedback |

---

## 2. One Live API Call with the Raw HTTP Exchange Visible

The companion client [`400-ai-ml/examples/responses_client.py`](../examples/responses_client.py) uses only the Python standard library (`urllib.request` + `json`) so the exact HTTP headers, JSON request body, and response parser are completely transparent.

Configure an API key and model ID from [Choosing a Model](../01-foundations/models-landscape.md) in your shell environment (never hardcode keys in source files), then run from the vault root:

```sh
python3 400-ai-ml/examples/responses_client.py
```

The request sends `model`, `input`, `max_output_tokens=512`, and `store: false`. Note that `store: false` disables Responses API object storage—it does not replace reading your provider's zero-data-retention (ZDR) and regional data-processing terms.

### Why HTTP 200 Does Not Guarantee a Usable Answer

Receiving `HTTP 200 OK` only means the server returned a JSON envelope. Inside that payload:
- Generation may have stopped early (`status: "incomplete"` because `max_output_tokens` was exhausted by hidden reasoning tokens).
- The `output` array may begin with a reasoning item or tool call rather than a text message—**never index blindly into `output[0].content[0].text`** ([OpenAI text generation guide](https://developers.openai.com/api/docs/guides/text)).
- The model may return an explicit `refusal` item rather than an answer.

Run the 5 offline contract tests (zero API key or network needed) to verify how `answer_text` handles multi-item output arrays, refusals, incomplete generations, and empty text:

```sh
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_responses_client.py' -v
```

---

## 3. Streaming SSE Safely Without Breaking Tool Execution

Streaming over [SSE](../ai-glossary.md#sse-server-sent-events) shrinks perceived wait time (**[TTFT](../ai-glossary.md#latency-ttft-vs-itl--tpot)**) because tokens appear as soon as the model starts decoding, even though total generation time remains roughly unchanged.

Follow two strict streaming rules shown in Panel A above:
1. **Render prose incrementally, but mark state visibly:** If an SSE stream breaks after streaming `"Your deployment is approved..."`, the UI must mark the message as **incomplete** and query backend state rather than leaving an interrupted sentence looking final.
2. **Buffer tool-call JSON until completion:** Tool arguments arrive as partial string fragments (`input_json_delta` / function-argument deltas). **Never** parse or execute a tool mid-stream—wait for the terminal block/completion event, parse the complete JSON, validate schema and domain rules, and check server-owned permissions ([Structured Outputs and Tools](../03-advanced/structured-outputs-tools.md)).

Illustrative Anthropic Messages streaming loop declaring a tool schema, buffering parallel tool-call JSON fragments **keyed by `event.index`** (preserving each call's `id` and `name`), and inspecting the SDK's final assembled message for `stop_reason` and cache `usage` *(note: prompt caching requires a static prefix above the model's minimum token threshold—typically 512 to 4,096+ tokens depending on model—and the first write pays a cache-creation surcharge before subsequent reads discount input cost)*:

```python
import json
import anthropic


def stream_with_tools_and_cache(
    static_repo_guide: str,
    user_prompt: str,
    model: str,
) -> dict[str, object]:
    client = anthropic.Anthropic()
    tools = [
        {
            "name": "read_file_excerpt",
            "description": "Read a line range from an authorized repository file.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer", "minimum": 1},
                },
                "required": ["path", "start_line"],
                "additionalProperties": False,
            },
            "cache_control": {"type": "ephemeral"},
        }
    ]
    text_parts: list[str] = []
    tool_buffers: dict[int, dict[str, object]] = {}

    with client.messages.stream(
        model=model,
        max_tokens=1024,
        tools=tools,
        system=[
            {
                "type": "text",
                "text": static_repo_guide,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        for event in stream:
            if event.type == "content_block_start" and event.content_block.type == "tool_use":
                tool_buffers[event.index] = {
                    "id": event.content_block.id,
                    "name": event.content_block.name,
                    "chunks": [],
                }
            elif event.type == "content_block_delta":
                if event.delta.type == "text_delta":
                    text_parts.append(event.delta.text)
                elif event.delta.type == "input_json_delta" and event.index in tool_buffers:
                    tool_buffers[event.index]["chunks"].append(event.delta.partial_json)
        final_message = stream.get_final_message()

    parsed_tools = [
        {
            "id": buf["id"],
            "name": buf["name"],
            "arguments": json.loads("".join(buf["chunks"]) or "{}"),
        }
        for _, buf in sorted(tool_buffers.items())
    ]
    return {
        "stop_reason": final_message.stop_reason,
        "text": "".join(text_parts),
        "tool_calls": parsed_tools,
        "usage": final_message.usage,
    }
```

---

## 4. Retries, Backoff, Jitter, and Idempotency

| Error Category | Typical HTTP Status | Correct Client Action |
|---|---|---|
| **Malformed request / bad schema** | `400`, `422` | Do **not** retry; fix payload and alert developer |
| **Auth / permission error** | `401`, `403` | Do **not** retry; check API key, org scope, or model access |
| **Rate limit / transient overload** | `429`, `500`, `502`, `503`, `529` | Retry with **exponential backoff + random jitter**, honoring `Retry-After` headers and a strict total deadline |
| **Client timeout / stream reset** | Transport timeout | Safe to retry **read-only** LLM generations within budget; **reconcile first** if an external side effect (refund, ticket, write) may have been dispatched |

**Avoid retry multiplication:** Official SDKs often enable automatic retries by default (`max_retries=2`). Wrapping an SDK call in your own 3-attempt retry loop quietly turns one failing call into `3 × 3 = 9` paid requests and amplifies rate-limit storms. Configure retry ownership in **one** layer, cap total request wall-clock time (distinct from per-socket `timeout=20`), and bind every consequential business write to a durable **[idempotency key](../ai-glossary.md#idempotency--idempotency-key)** ([AI Service Boundaries](../05-production/ai-service-boundaries.md)).

---

## 5. Designing Payloads for Prompt Caching & Observability

Look at Panel B of the figure above. Provider prompt caching makes a request **cache-eligible** when consecutive requests share an exact byte-identical leading prefix above the provider's minimum token threshold (subject to cache TTL, routing locality, and provider-specific section ordering—cache hits are never guaranteed unconditionally):
- Put **static & append-only content first**: tool definitions, system/developer instructions (on OpenAI GPT-6.2+, place reusable rules in a leading `developer` message inside `input` rather than top-level `instructions`), shared repository guides, and **append-only conversation history**.
- Put **volatile per-turn metadata last**: current timestamps, request IDs, and the new user message. Putting `Current time: 18:04:12` at byte 0 busts cache eligibility for every tool schema, instruction, and historical turn after it!

Record structured telemetry around every API call using [OpenTelemetry GenAI (`gen_ai.*`)](../ai-glossary.md#opentelemetry-genai-gen_ai) conventions: internal `request_id`, provider `response_id`, exact `model`, `prompt_version`, `ttft_ms`, total `latency_ms`, `input_tokens`, `cache_read_input_tokens`, `output_tokens`, and terminal `outcome` (`completed` / `incomplete` / `refusal` / `timeout`). Never log raw `Authorization` headers or unredacted PII ([AI Observability & Monitoring](../05-production/ai-observability-monitoring.md)).

---

## Where This Breaks

- **Schema validity is not factual accuracy:** Constrained JSON prevents malformed syntax, but cannot verify that an extracted order ID exists or that a cited policy supports a claim.
- **Socket timeout is not an end-to-end SLA:** A `20s` socket read timeout can still run for minutes if a slow server drips one SSE keep-alive byte every 15 seconds; always enforce an overall wall-clock deadline (`asyncio.wait_for` or request context deadline).
- **Silent provider swap assumptions:** Switching from OpenAI to Anthropic or Gemini changes cache prefix ordering, refusal fields, tool-call correlation IDs, and rate-limit headers; always run your adapter contract test suite after any provider change.

---

## Check Your Understanding

<details>
<summary>1. Your HTTP client times out after sending an LLM request that can trigger a refund tool. Can you safely assume no refund happened?</summary>

No. A client timeout only proves no response arrived before the deadline. If the backend already dispatched a write action, check durable operation state by its logical idempotency key before retrying.

</details>

<details>
<summary>2. Why should you never read `output[0].content[0].text` directly from a modern model API response?</summary>

Reasoning items, tool-call proposals, or safety refusals can occupy `output[0]`, and generation can terminate with `status="incomplete"`. Always check terminal status first and iterate over typed output items.

</details>

<details>
<summary>3. Your team added `Today's timestamp: 2026-12-26T18:04:12Z` to the top of the system prompt and input costs tripled. Why?</summary>

Prompt caching requires an exact matching prefix from the start of the payload (and meeting minimum token thresholds). Mutating a timestamp at byte 0 breaks cache eligibility for every tool schema, instruction, and append-only conversation turn that follows it. Move volatile per-turn metadata to the dynamic suffix.

</details>

---

## Sources and Further Reading

- **[OpenAI Responses API & Text Generation Guide](https://developers.openai.com/api/docs/guides/text):** Current wire structure, output items, refusals, and streaming semantics.
- **[Anthropic Messages API Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching):** Prefix evaluation order (Tools → System → Messages), cache breakpoints, and cache usage fields.
- **[Google Gemini API (`google-genai`) Documentation](https://ai.google.dev/gemini-api/docs):** Unified Python SDK for streaming, Pydantic structured outputs, and explicit context caches.
- **Next in this curriculum:** Design high-signal prompts and cache-friendly layouts in [Prompt & Context Engineering](prompt-engineering-masterclass.md), then lock down tool contracts in [Structured Outputs and Tools](../03-advanced/structured-outputs-tools.md).
