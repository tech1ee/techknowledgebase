---
title: "Choosing a Model: Requirements, Experiments, and a Dated Catalog"
created: 2026-07-25
modified: 2026-12-26
type: comparison
status: published
sources_checked: 2026-12-26
review_date: 2027-03-26
tags:
  - topic/ai-ml
  - type/comparison
  - level/intermediate
prerequisites:
  - "llm-fundamentals.md"
  - "ai-evaluation-foundations.md"
related:
  - "../02-core-skills/ai-api-integration.md"
  - "../05-production/local-llms-self-hosting.md"
  - "../05-production/ai-cost-optimization.md"
  - "models-landscape-2024-2025.md"
primary_sources:
  - title: "OpenAI — Models"
    url: https://developers.openai.com/api/docs/models
    accessed: 2026-10-21
  - title: "Anthropic — Models overview"
    url: https://platform.claude.com/docs/en/models/overview
    accessed: 2026-10-21
  - title: "Google — Gemini API models"
    url: https://ai.google.dev/gemini-api/docs/models
    accessed: 2026-10-21
lang: en
---

# Choosing a Model: Requirements, Experiments, and a Dated Catalog

Choose a model for a task, not for its position in a general ranking. A returns assistant needs correct conditions and citations. A voice operator also needs low latency. An overnight document processor may depend on a suitable batch mode. The same candidate can be a good fit for one case and unsuitable for another.

A selection method and a current catalog age at different rates. They are separated below: first the method, then a snapshot of official catalogs verified on **December 26, 2026**. The older [2024–2025 catalog](models-landscape-2024-2025.md) remains a historical archive rather than a basis for a current integration.

## Exclude unsuitable candidates before comparing quality

Start with mandatory requirements: modalities, language, regional availability, permitted data processing, output format, tools, latency, and budget. Check them for the exact model ID, endpoint, and access mode. A feature in a similarly named product does not establish that it exists in the API.

Then select a few candidates with different profiles. For a clear, simple task, test an inexpensive model. For a difficult task, a stronger model can establish an initial quality reference before you search for a more economical configuration. “Always start with the middle model” ignores the task and the cost of the experiment. A reasoning mode may also be a setting of one model rather than a separate product category.

Context length is a technical limit, distinct from how well the model uses information. Tests should vary the relevant passage’s position, distracting material, and output length. A large window can sometimes simplify retrieval, but that requires a comparison of quality, cost, and latency. It is neither a universal replacement for retrieval nor necessarily a last resort.

## Compare complete configurations

Fix the corpus, prompt, tools, model, reasoning mode, output limit, and retry policy. Any of these can explain a difference in results. A small case set is enough for initial diagnosis; a release decision requires coverage appropriate to the risk and desired statistical precision. [Evaluating AI Systems](ai-evaluation-foundations.md) explains the method.

When quality is poor, locate the failure first. A missing document calls for changes to data or retrieval. An ambiguous instruction calls for a prompt change. A broken parser calls for a code fix. Then compare model alternatives. Sometimes changing the model is the cheapest improvement; a sensible engineering sequence should not become a dogma that prevents an experiment.

Public benchmarks help identify candidates and reveal properties that a small internal set may miss. They do not replace task-specific evaluation. Compare scores together with their conditions: attempts, tools, budgets, and possible data leakage. Neither a small private dataset nor a public leaderboard is automatically the more reliable source in every respect.

## Calculate the cost of the whole process

For a text API, a basic calculation adds billed token categories at their respective rates. Assuming the categories do not overlap:

$$
C=\frac{N_{in}P_{in}+N_{cache}P_{cache}+N_{out}P_{out}}{10^6}+C_{tools}+C_{other}.
$$

Here, $N_{in}$ excludes cached input; otherwise cached tokens would be counted twice. Billed output may include reasoning tokens that are not visible to the user. Check the documentation and usage records for the chosen service. This expression is simplified: cache writes, audio, images, batch processing, and infrastructure may have separate billing categories.

At hypothetical rates of 2 per million input tokens and 10 per million output tokens, a request with 2,000 input and 500 output tokens costs 0.009 before other expenses. One hundred requests cost 0.9. If they resolve 75 tasks, the model-call cost per success is 0.012. These figures illustrate arithmetic, not a price quote. A higher output rate does not prove that output dominates cost: a very long input may cost more than a short answer.

For self-hosting, account for hardware rental or depreciation, utilization, redundancy, operations, and model quality. Hosting the model yourself does not automatically guarantee privacy: logs, external dependencies, and operator access still matter. Open weights do not necessarily come with an unrestricted license. [Local LLMs and self-hosting](../05-production/local-llms-self-hosting.md) develops deployment considerations.

## Official catalog snapshot: December 26, 2026

This table records current frontier API lineups and open-weight families verified against official provider documentation on **2026-12-26**. Availability in a particular account and exact per-token rates change frequently—verify the exact API model ID, supported endpoints, rate limits, and pricing page before deployment.

| Provider / Ecosystem | Entries verified on 2026-12-26 | Primary reference & selection guidance |
|---|---|---|
| OpenAI (API) | GPT-6.3 Astra (`gpt-6.3-astra`), GPT-6.2 Sol (`gpt-6.2-sol`), GPT-6.1 Terra (`gpt-6.1-terra`), GPT-6 Luna (`gpt-6-luna`), GPT-Live-1.2 | [OpenAI Models](https://developers.openai.com/api/docs/models) distinguishes flagship reasoning/coding (`Astra`), balanced agentic/large-context (`Sol`), vision/fast multimodal (`Terra`), and low-cost high-volume (`Luna`) tiers. |
| Anthropic (API) | Claude Fable 5.2 (`claude-fable-5-2`), Claude Opus 5.6 (`claude-opus-5-6`), Claude Sonnet 5.6 (`claude-sonnet-5-6`), Claude Haiku 5.5 (`claude-haiku-5-5`) | [Anthropic Models Overview](https://platform.claude.com/docs/en/models/overview) maps each family across ultra-deep architecture (`Fable`), flagship coding/reasoning (`Opus`), everyday workhorse (`Sonnet`), and low-latency routing/extraction (`Haiku`). |
| Google (Gemini API) | Gemini 4 Neon (`gemini-4-neon`), Gemini 4 Carbon (`gemini-4-carbon`), Gemini Helium / Hydrogen, Gemini 3.8 Flash | [Google Gemini API Models](https://ai.google.dev/gemini-api/docs/models) distinguishes frontier multimodal (`Neon` 1M context), heavy analytical (`Carbon`), and fast high-volume tiers. Note: `gemini-4-argon` was deprecated and existing-project traffic routes to Carbon effective December 15, 2026. |
| Open-weight families (Self-hosted / Managed) | **DeepSeek** (V3 / R1 MoE lineage, mostly MIT), **Alibaba Qwen** (dense + Coder + VL, mostly Apache 2.0), **Meta Llama** (Llama Community License with MAU cap), **Mistral** (Small Apache 2.0 / Large custom license), **Google Gemma** (compact local models, custom terms) | Evaluate via [Hugging Face Hub](https://huggingface.co/models): check the exact model card, weight revision, quantization format (FP8 / AWQ / GGUF / NVFP4), serving runtime (`vLLM`, `SGLang`, `llama.cpp`), and commercial license terms before adopting. |

## Keep the choice reversible without hiding differences

Separate provider settings from business logic and record the model ID used in each experiment. A fixed snapshot, when available, helps reproducibility, although its support lifetime still needs monitoring. A moving alias is convenient, but reevaluation must detect changes in its behavior.

An API adapter reduces the code changes needed to switch providers. It does not make tool schemas, refusals, streaming, conversation state, retention, or billing identical. A fallback provider needs its own quality evaluation and authorization for the relevant data transfer. [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) examines this boundary through a concrete request.

## Check your understanding

<details>
<summary>A stronger model solves all 20 trial tasks. Should you select it immediately?</summary>

It is a candidate with a promising initial result. Check whether the cases are representative, whether mandatory constraints are satisfied, and what it costs in time and money. Then compare alternatives. Twenty successes do not establish the absence of rare failures.

</details>

<details>
<summary>Output costs more per token than input. Does that mean shortening the answer should be the first optimization?</summary>

No. Calculate actual token counts by category, including caching, reasoning, and retries. A long input can dominate despite a lower rate.

</details>

<details>
<summary>Can one text request establish compatibility between providers?</summary>

It checks only that scenario. Applications using refusals, errors, tools, streaming, structured output, or data restrictions need separate cases for those behaviors.

</details>
