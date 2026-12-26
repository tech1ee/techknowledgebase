---
title: "AI Observability & Monitoring: OpenTelemetry GenAI (`gen_ai.*`), Sampling, and SLOs"
created: 2025-01-15
modified: 2026-12-26
sources_checked: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/ai-ml
  - topic/devops
  - type/guide
  - level/intermediate
prerequisites:
  - "../02-core-skills/ai-api-integration.md"
  - "../01-foundations/ai-evaluation-foundations.md"
related:
  - "../../300-systems/devops/observability.md"
  - "../04-agents/agent-debugging-troubleshooting.md"
  - "../04-agents/agent-evaluation-testing.md"
  - "../05-production/ai-security-safety.md"
  - "../05-production/ai-cost-optimization.md"
primary_sources:
  - title: "OpenTelemetry — GenAI Semantic Conventions (`gen_ai.*`)"
    url: https://github.com/open-telemetry/semantic-conventions-genai
    accessed: 2026-12-26
  - title: "OpenTelemetry — Python Instrumentation & Sampling"
    url: https://opentelemetry.io/docs/languages/python/instrumentation/
    accessed: 2026-12-26
  - title: "Google SRE Workbook — Implementing SLOs"
    url: https://sre.google/workbook/implementing-slos/
    accessed: 2026-12-26
  - title: "Langfuse, LangSmith & Arize Phoenix Documentation"
    url: https://langfuse.com/docs/observability/overview
    accessed: 2026-12-26
---

# AI Observability & Monitoring: OpenTelemetry GenAI (`gen_ai.*`), Sampling, and SLOs

When an AI assistant slows down or starts giving bad answers, a dashboard of raw LLM call durations alone almost never finds the cause—the bottleneck might be a 3-second queue wait, a stale retrieval index, an auth lookup, or an agent repeating a failed tool call. **Observability** connects every stage of a request through structured traces, explicit denominators, and delayed quality assessments while protecting private user data.

Read [Observability](../../300-systems/devops/observability.md) for general traces/metrics/logs mechanics and [Debugging Agents](../04-agents/agent-debugging-troubleshooting.md) for turning traces into root-cause experiments.

![Defense-in-Depth Production AI Architecture: Security, Kubernetes DRA & OTel GenAI](../figures/production-ai-defense-and-otel.svg)

---

## 1. Tracing Every Boundary Across One AI Request

Instrument the complete lifecycle—not just the model SDK call—propagating trace context across async queues and linking long-running human-approval workflows by durable `workflow_id`:

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API Gateway
    participant Q as Queue
    participant W as Agent Worker
    participant R as Retriever / Tool
    participant M as Model API
    C->>A: Submit request
    A->>Q: Enqueue with trace context
    Note over Q,W: Measure queue_age separately!
    Q->>W: Claim work
    W->>R: Permitted retrieval / tool call
    R-->>W: Provenance + source_version
    W->>M: Model call (gen_ai.* span)
    M-->>W: Output + usage + cache hits
    W-->>C: Validated outcome + release_id
```

**How to read this diagram:** Measuring queue delay, retrieval, model generation, and tool execution as separate child spans prevents slow queues or broken tools from masquerading as "slow LLM latency."

---

## 2. Standardizing Telemetry with OpenTelemetry GenAI (`gen_ai.*`)

Rather than locking traces into proprietary vendor schemas, emit standard **[OpenTelemetry GenAI (`gen_ai.*`)](../ai-glossary.md#opentelemetry-genai-gen_ai)** semantic conventions ([`semantic-conventions-genai`](https://github.com/open-telemetry/semantic-conventions-genai))—still evolving rapidly, so pin your instrumentation and validate emitted schemas (e.g., via OpenTelemetry Weaver):

| Standard Attribute | What It Records | Operational Value |
|---|---|---|
| `gen_ai.operation.name` | `chat`, `embeddings`, `execute_tool`, `invoke_agent` | Separates LLM calls from retrieval and tools |
| `gen_ai.request.model` / `gen_ai.response.model` | Requested alias vs actual resolved checkpoint | Detects silent provider alias drift |
| `gen_ai.usage.input_tokens` / `output_tokens` | Exact billed token counts (+ cache read/write fields) | Joins cost directly to routes and releases |
| `gen_ai.response.finish_reasons` | `stop`, `length`, `tool_calls`, `content_filter` | Catches silent output truncation and refusals |
| Application metadata (`app.release_digest`, `app.corpus_version`) | Exact release bundle & index generation | Enables instant before/after canary comparison |

**Separate transport health from task quality:** A model call can return `HTTP 200` with span status `UNSET` (clean transport) while a delayed evaluation rubric marks the answer unsupported (`app.answer.supported = false`). Join delayed human or judge scores asynchronously by durable `task_id` rather than overloading span error flags.

---

## 3. Run the Local OpenTelemetry Lab

Run [`400-ai-ml/examples/telemetry_lab.py`](../examples/telemetry_lab.py) in an isolated environment (uses the real Python OpenTelemetry SDK with `InMemorySpanExporter`, zero API keys, and proves sensitive prompts/responses are excluded from spans while preserving parent-child relationships and explicit dependency errors):

```sh
python3 -m venv /tmp/tech-telemetry-lab
/tmp/tech-telemetry-lab/bin/python -m pip install 'opentelemetry-sdk==1.45.1'
/tmp/tech-telemetry-lab/bin/python 400-ai-ml/examples/telemetry_lab.py
```

---

## 4. Metrics, Tail Sampling Pitfalls, Privacy, and SLOs

- **Explicit denominators & low-cardinality labels:** Never put `user_id`, `request_id`, or raw prompts into metric labels (causes cardinality explosions and PII leaks). Never average per-server `p95` latencies—merge compatible histograms! Always include timeouts and cancellations in latency denominators.
- **Tail sampling bias warning:** Retaining 100% of errors and 1% of successes is great for debugging, **terrible for unweighted error-rate math** (10 errors + 10 sampled successes out of 1,000 requests looks like a 50% error rate when the true rate is 1%!). Always compute SLO rates from exact population counters or properly weighted samples ([OpenTelemetry Sampling](https://opentelemetry.io/docs/concepts/sampling/)).
- **Redaction at the collection boundary:** Keep API keys, bearer tokens, and unredacted PII out of telemetry spans. Store full debug payloads only in an access-controlled, retention-bounded evidence store referenced by ID.
- **Actionable SLOs & error budgets ([Google SRE Workbook](https://sre.google/workbook/implementing-slos/)):** Alert on conditions requiring action—rising queue age, exhausted budget reservations, uncertain write reconciliations, or error-budget burn—not noisy uncalibrated LLM-judge fluctuations.
- **Evaluating backends:** Open-source and managed backends like [Langfuse](https://langfuse.com/docs/observability/overview), [LangSmith](https://docs.langchain.com/langsmith/observability), and [Arize Phoenix](https://arize.com/docs/phoenix) (plus Datadog/Grafana OTel pipelines) integrate directly with `gen_ai.*` traces; compare them on trace completeness, PII redaction, delayed-eval attachment, and deletion workflows.

---

## Where This Breaks

- **Double-counting retries:** Instrumenting both a logical LLM operation and each automatic SDK retry without clear parent-child separation doubles reported token spend.
- **Treating reasoning summaries as ground truth:** Recorded model explanations describe observable output text, not a causal proof of internal attention weights; use controlled replay interventions to verify root causes.
- **Synchronous telemetry exporters blocking user latency:** Export spans asynchronously with bounded queues and drop counters, keeping mandatory compliance audit logs in durable application storage rather than best-effort tracing.

---

## Check Your Understanding

<details>
<summary>1. After enabling tail sampling (100% of errors, 1% of successes), 40% of traces in your dashboard are errors. Is 40% of production traffic failing?</summary>

No. Tail sampling intentionally enriches failures for debugging. Compute production error rates and SLOs from exact population counters (or properly inverse-probability-weighted samples), never raw tail-sampled trace ratios.

</details>

<details>
<summary>2. Why should an unsupported hallucinated answer keep its HTTP/LLM span status clean while recording failure separately?</summary>

Transport success (`HTTP 200`, `stop_reason="end_turn"`) and semantic task quality are orthogonal failure modes. Keeping them separate tells on-call engineers immediately whether the provider API is degraded or the retrieval/prompt pipeline needs fixing.

</details>

<details>
<summary>3. Why can you not estimate end-to-end p95 latency by summing retrieval p95 + LLM p95?</summary>

Percentiles are not additive—the slowest 5% of retrieval calls and the slowest 5% of LLM calls rarely happen on the exact same requests, and parallel branches overlap. Measure end-to-end duration histograms directly.

</details>

---

## Sources and Further Reading

- **[OpenTelemetry GenAI Semantic Conventions](https://github.com/open-telemetry/semantic-conventions-genai) & [OTel Python Docs](https://opentelemetry.io/docs/languages/python/instrumentation/):** Standard `gen_ai.*` span attributes, instrumentation patterns, and sampling rules.
- **[Google SRE Workbook — Implementing SLOs](https://sre.google/workbook/implementing-slos/):** Turning raw measurements into actionable indicators and error budgets.
- **Next in this curriculum:** Use traces to isolate root causes in [Debugging Agents](../04-agents/agent-debugging-troubleshooting.md), or see how all production planes connect in [AI System Design Blueprints](ai-system-design-blueprints.md).
