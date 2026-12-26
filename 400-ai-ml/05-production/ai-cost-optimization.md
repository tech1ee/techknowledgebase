---
title: "AI Cost Engineering: Usage Accounting, Caching, Routing, and Capacity"
created: 2025-01-15
modified: 2026-12-26
sources_checked: 2026-12-26
type: guide
status: published
lang: en
tags:
  - topic/ai-ml
  - type/guide
  - level/advanced
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
  - "../02-core-skills/ai-api-integration.md"
  - "../01-foundations/ai-evaluation-foundations.md"
related:
  - "../04-agents/agent-cost-optimization.md"
  - "ai-observability-monitoring.md"
  - "../02-core-skills/rag-advanced-techniques.md"
  - "llm-inference-optimization.md"
  - "local-llms-self-hosting.md"
---

# AI Cost Engineering: Usage Accounting, Caching, Routing, and Capacity

Two assistants answer the same hundred support requests. One spends 10 currency units and resolves 80; the other spends 12 and resolves 96. Both spend 0.125 per resolved request before human handling is included. The second may be the cheaper service overall if its additional resolutions avoid expensive follow-up work. These are teaching figures, but they expose the essential decision: optimize the cost of an acceptable outcome, not merely the price of one model call.

Cost engineering begins with a correct ledger and a measured workload. It then asks which changes reduce resource use while preserving the required quality, latency, and control over actions. A universal promise of “60–95% savings without quality loss” cannot answer that question. Savings depend on the starting system, traffic, model, cache behavior, and acceptance criteria.

You should understand tokens and inference from [How an LLM Works](../01-foundations/llm-fundamentals.md), request handling from [Integrating LLM APIs](../02-core-skills/ai-api-integration.md), and task-level evaluation from [Evaluating AI Systems](../01-foundations/ai-evaluation-foundations.md). This chapter develops the accounting and decision methods. [Controlling Agent Cost](../04-agents/agent-cost-optimization.md) specializes the discussion to repeated decisions and tool use; [LLM Inference Optimization](llm-inference-optimization.md) covers the serving mechanisms beneath the bill.

## Construct a ledger before an optimization plan

For a text request with disjoint token categories, write the model charge as:

$$
C_{\text{model}}=\frac{U P_u + W P_w + R P_r + O P_o}{10^6}.
$$

U is ordinary uncached input, W is input charged at a cache-write rate, R is cached input read, and O is billed output. Each P is the corresponding price per million tokens. If the provider distinguishes several write lifetimes or modalities, split those categories further. These categories must not overlap. A provider's `input_tokens` field may be a total containing cache categories or only the uncached portion; the field name alone does not establish its semantics.

Prompt caching does not generally remove output-token charges. Multiplying the whole input-plus-output bill by `(1 - cache_hit_rate)` is therefore wrong. Even a cached prefix may have a nonzero read charge, and writing it may cost more than ordinary input. Cache hit rate measured per request also differs from the fraction of input tokens served from cache: one tiny hit and one large miss do not represent 50% cached tokens.

Model usage is only one part of task cost. Add embedding and reranking calls, hosted tool charges, search, sandbox compute, storage, network transfer, logging, and human review where relevant. Include failed attempts and retries. A missing usage record after a timeout is unknown cost, not zero cost. Preserve provider request identifiers so operational estimates can be reconciled with billing records.

Use decimal arithmetic for money and record currency, price effective date, model identifier, billing tier, and applicable contract. Preserve usage before display rounding. A price table copied into code without an effective date makes historical spend change whenever someone edits the table. Keep prices versioned and distinguish estimated request cost from the settled invoice, including discounts and adjustments.

## Work through the arithmetic

The [cost ledger lab](../examples/cost_ledger_lab.py) uses invented rates per million tokens: 2 for ordinary input, 2.5 for cache writes, 0.2 for reads, and 8 for output. They are deliberately not a current provider quote. Each request has a reusable 2,000-token prefix, 500 variable input tokens, and 300 output tokens.

| Request | Calculation | Cost |
|---|---|---:|
| No cache | `(2500 × 2 + 300 × 8) / 1,000,000` | 0.0074 |
| First write | `(500 × 2 + 2000 × 2.5 + 300 × 8) / 1,000,000` | 0.0084 |
| Later full-prefix hit | `(500 × 2 + 2000 × 0.2 + 300 × 8) / 1,000,000` | 0.0038 |

Ten requests without caching cost 0.074. One write followed by nine hits costs 0.0426, a reduction of about 42.4%. The reduction is smaller than the 90% difference between the ordinary-input and cache-read rates because output and variable input still cost money, and the first write has a premium.

Run the complete example and its tests:

```sh
python3 400-ai-ml/examples/cost_ledger_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_cost_ledger_lab.py' -v
```

The implementation uses `Decimal` and rejects negative or malformed counts. Its adapter for an inclusive total subtracts writes and reads to obtain ordinary input. If the categories exceed the total, it raises an error instead of silently recording a negative charge. The tests specifically verify that output remains billed on a cache hit. A request with zero successful outcomes has no finite observed cost per success; the helper returns `None` rather than a misleading zero.

For a reusable prefix with no expiration or other charges, n requests favor caching when:

$$
P_w+(n-1)P_r<nP_u,
\quad\text{or}\quad
n>\frac{P_w-P_r}{P_u-P_r},
$$

assuming the read rate is below the ordinary-input rate. In this fixture, the right side is about 1.278, so one write and one reuse are already cheaper for the prefix. Real traffic may miss the cache, vary the prefix, or arrive after expiration. The arithmetic establishes a break-even condition under stated assumptions; measurement establishes whether the workload meets it.

## Prompt caching, result caching, and semantic caching

**Prompt caching** reuses internal computation for an eligible input prefix. It still generates a response. Put stable material before variable material when that arrangement is correct for the task and supported by the provider. Tool definitions, system text, images, formatting, and model settings can affect eligibility or prefix matching. Do not add irrelevant text merely to chase a higher cache-hit statistic without evaluating the resulting quality and total bill.

**Result caching** returns a previously computed result. Its validity depends on everything that determines that result: task parameters, permissions, data version, model or prompt behavior where relevant, and freshness requirements. A public unit-conversion answer has different cache requirements from a customer-specific refund decision. A tenant ID alone may be insufficient if users within the tenant have different access.

**Semantic caching** uses similarity to select a previous result for a differently worded request. Similarity is not equivalence. “Can I return an opened item?” and “Can I return an unopened item?” may be nearby in an embedding space while requiring different answers. A high hit rate can conceal false reuse. Evaluate false hits, stale responses, and cross-scope reuse alongside latency and spend. [Embeddings](../02-core-skills/embeddings-complete-guide.md) explains why vector proximity does not establish logical identity.

```mermaid
flowchart TD
    A[Incoming request and trusted scope] --> B{Valid exact result available?}
    B -->|Yes| C[Return permitted current result]
    B -->|No| D[Build task and evidence context]
    D --> E[Model call with eligible prefix reuse]
    E --> F[Validate result and record usage]
    F --> G[Store result only under its validity contract]
```

The diagram deliberately gives result reuse a validity check before the model call. A prompt-cache hit happens inside the provider's processing and does not authorize reuse of another user's answer. Treat these caches as different mechanisms with different correctness conditions.

## Current provider behavior is model- and API-specific

The following details were checked against primary documentation through **2026-12-26**. Read the provider documentation for the exact endpoint, model, and contract you use.

| Provider | Verified behavior to account for | Measurement consequence |
|---|---|---|
| OpenAI | The current guide distinguishes GPT-5.6-and-later cache writes, reads, and configurable lifetimes from earlier behavior. It documents 1.25× ordinary input for default 30-minute writes and 2.5× for eligible 12-hour writes; read multipliers vary by model. | Preserve write counts by lifetime as well as reads. Do not apply a single cached-token discount to all input. |
| Claude | Prompt caching supports a top-level automatic mode as well as explicit block breakpoints. The documented write multipliers are 1.25× for five minutes and 2× for one hour; read multipliers vary by model. | `input_tokens`, cache creation, and cache read fields are disjoint in the documented breakdown; sum them when you need total input. |
| Gemini | The current guide documents implicit caching and distinguishes endpoint and model support. The Interactions API does not support explicit cache objects, and explicit caching is not supported for Gemini 4 models (note: Gemini 4 Argon was deprecated and requests from existing projects route to Carbon effective December 15, 2026). | Do not copy an older explicit-cache example into a different API or model family. Verify eligibility and actual reported usage. |

Sources: [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching), [Claude prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), and [Gemini caching](https://ai.google.dev/gemini-api/docs/caching). These are documentation snapshots, not promises about a particular account's retention policy or negotiated bill.

For example, the current OpenAI usage example contains 12,000 total input tokens, 4,000 reads, and 7,000 writes, leaving 1,000 ordinary input tokens. The writes split into 3,000 at one lifetime and 4,000 at another. Charging 12,000 ordinary tokens and adding the write and read charges would double-count. In contrast, the documented Claude `input_tokens` value is already the portion after the cache breakpoint, so subtracting cache categories from it would be wrong.

The [OpenAI price schedule](https://developers.openai.com/api/docs/pricing) and [Claude price schedule](https://platform.claude.com/docs/en/about-claude/pricing) also distinguish model families, context tiers, and other charges. Billed output can differ from visible answer text, particularly with reasoning or multimodal processing. Normalize usage through an adapter tested against the chosen API's actual response contract; do not infer billed usage from the displayed character count.

## Route by measured task requirements

A router selects which model or workflow handles a request. It may use a deterministic task category, input features, a learned classifier, or an initial cheaper attempt followed by escalation. This application-level choice is distinct from mixture-of-experts routing inside a model's neural network. The fact that both use the word “routing” does not transfer performance or cost guarantees between them.

Evaluate the entire route, including classification, failed attempts, escalation, and selection of the final result. If every request first costs a small-model amount cₛ and a fraction q then incurs a large-model amount cₗ, the average model cost is `cₛ + q × cₗ`, before the router and other work. It is not `(1-q) × cₛ + q × cₗ`, because escalated requests paid for both attempts.

Escalation requires a useful failure signal. A model's confidence statement is not automatically calibrated. Deterministic validation can detect missing fields, but not every incorrect answer. A judge adds its own errors and cost. Measure whether the router sends difficult cases to the more capable path and whether the cheaper path quietly accepts unsupported answers. Evaluate per task class, especially where the consequences of error differ.

Retries also change expected cost. Under an idealized independent success probability p and at most m attempts, expected attempts equal:

$$
E[A]=\sum_{j=0}^{m-1}(1-p)^j=\frac{1-(1-p)^m}{p},
$$

for p > 0. When p = 0, every request consumes m attempts. Real attempts can be correlated, and a transient failure may be retriable while a wrong policy interpretation is not improved by repetition. Set retry policies by failure category rather than treating every unsuccessful result as another chance to sample.

## Batch work when its deadline allows it

Provider batch APIs schedule independent requests asynchronously. They differ from server-side continuous batching, which combines inference work to use an accelerator efficiently. A client using a batch API is choosing a delivery and billing contract; it is not directly configuring the provider's GPU scheduler.

As checked on 2026-10-27, [OpenAI Batch](https://developers.openai.com/api/docs/guides/batch) advertises 50% lower costs and a 24-hour processing window, while [Claude Message Batches](https://platform.claude.com/docs/en/build-with-claude/batch-processing) documents a 50% discount and expiration for work not completed within 24 hours. These are provider-specific terms, not a universal discount for every model or service. Inspect eligible endpoints and how batch terms interact with caching and other pricing rules.

Use stable custom IDs to join results to inputs. Do not depend on output order, and do not retry an entire batch blindly when only some items failed. Persist submitted item IDs, terminal states, error categories, and results so interrupted processing can resume safely. Evaluation runs, document extraction, and offline classification often tolerate this mode; an interactive conversation usually cannot wait for it.

## Reduce work while preserving the task

A shorter prompt costs less only if it still supplies the necessary instruction and evidence. Removing repeated prose is usually less risky than removing a negation, unit, exception, or source boundary. Summarization and learned compression introduce a transformation that needs evaluation. There is no general guarantee that an aggressively compressed prompt retains everything a downstream task needs.

RAG can replace an entire corpus with relevant evidence, but it adds ingestion, embedding, indexing, retrieval, and sometimes reranking costs. A small static document may be cheaper to pass directly than to maintain an elaborate retrieval service. A large changing corpus may justify retrieval for access control and relevance even before cost savings are considered. [Advanced RAG](../02-core-skills/rag-advanced-techniques.md) provides failure-specific choices rather than a fixed percentage reduction.

Fine-tuning can reduce repeated instruction length or enable a smaller model for a stable task. Include dataset creation, training, evaluation, deployment, and refresh work in the comparison. It does not automatically supply current facts or replace retrieval. A high-volume classification task and an assistant answering changing policies have different economics and evidence needs.

Optimize output length through the product contract. If the user needs a category and a short explanation, asking for an essay creates unnecessary work. If the user needs a detailed analysis, truncating at a tiny token limit may produce an unusable partial answer and more retries. Measure successful completion, not only mean output tokens.

## Compare self-hosting with a capacity model

Self-hosting changes the shape of cost from mostly per-use charges toward provisioned capacity plus operations. Let F be a period's fixed cost, v the marginal cost per completed request, and N the number of acceptable completed requests. A simplified unit cost is `F/N + v`. This is useful only when the chosen hardware and software can serve that workload at the required latency and quality.

Measure realistic prompt lengths, output lengths, concurrency, cache reuse, and peak demand. Include idle time, redundancy, model loading, memory requirements, storage, networking, engineering work, and incident response. A benchmark's maximum tokens per second is not the same as throughput at an interactive latency objective. A queue can produce high utilization while making the product unusably slow.

Compare equivalent outcomes. A cheaper local model that needs more attempts or additional human review may not replace the hosted system economically. Conversely, a stable high-volume workload with suitable models and operational expertise may benefit from dedicated capacity. [Local LLMs and self-hosting](local-llms-self-hosting.md) and [Performance Optimization](../../300-systems/architecture/performance-optimization.md) develop the serving and measurement questions; no universal requests-per-day threshold settles the decision.

## Enforce budgets across concurrent work

An alert after a bill exceeds its limit is useful monitoring, but it is not a spending control. A controller can reserve an estimated upper bound before starting work, debit actual usage afterward, and release unused reservation. Concurrent workers must coordinate that reservation atomically; each reading the same remaining balance can otherwise overspend it.

Bound calls, tool executions, tokens, elapsed time, and concurrency at the task level. A per-call output limit does not bound an agent that makes hundreds of calls. Reserve capacity for necessary cleanup or reconciliation so exhausting a generation budget does not strand a partially completed operation. Unknown remote outcomes may require holding a reservation until the bill or operation status is reconciled.

Connect the ledger to [AI Observability & Monitoring](ai-observability-monitoring.md) with model, prompt, route, and release versions. Compare cost distributions as well as averages: a small group of looping tasks can dominate spend. Investigate changes in tokens per successful task, retry rate, escalation rate, cache categories, and human handling. Optimize one mechanism at a time where practical, then confirm the complete system on held-out cases.

## Check the economic reasoning

<details>
<summary>A cache reads 90% of input tokens. Can you reduce the entire bill by 90%?</summary>

No. Reads may still be billed, writes can have a premium, and output, tools, and other services remain. Apply rates to disjoint usage categories.

</details>

<details>
<summary>A cheaper first model escalates half its requests. What is the average two-model cost?</summary>

Every request pays the first model, and half also pay the second: `cₛ + 0.5 × cₗ`, before routing and other costs. Measure the final task quality as well.

</details>

<details>
<summary>A semantic cache has a high hit rate. What evidence is missing?</summary>

Whether the reused answer is correct, current, and permitted for the new request. Test meaning-changing details and access boundaries, not only text similarity.

</details>

Extend the ledger with separate cache-write lifetimes and a tool-call charge. Add a fixture with a timeout whose usage is unknown, and ensure the reporting distinguishes unknown spend from zero. Then compare two complete configurations using both cost per successful outcome and the human cost of unresolved cases. Return to [AI Engineering](../ai-engineering-moc.md) for the surrounding evaluation and deployment path.
