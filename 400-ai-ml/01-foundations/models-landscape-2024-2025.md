---
title: "The LLM Landscape in 2024–2025: A Historical Guide"
type: concept
status: archived
created: 2026-07-25
created_basis: first_git_commit
modified: 2026-12-26
lang: en
sources_checked: 2026-10-28
tags:
  - topic/ai-ml
  - type/concept
  - level/intermediate
reading_time: 25
difficulty: 5
related:
  - "llm-fundamentals.md"
  - "../03-advanced/reasoning-models-guide.md"
  - "../02-core-skills/ai-api-integration.md"
---

# The LLM Landscape in 2024–2025: A Historical Guide

> **Info: Historical scope**
> This chapter explains developments across **2024 and 2025**. It was translated and substantively corrected on October 28, 2026, but remains an archive. Model availability, prices, and recommended deployments should be checked through [Choosing a Model](models-landscape.md) and current provider documentation. The original article mixed several release periods under one date; this version separates them.

The important story of this period is broader than a succession of benchmark winners. Multimodal interfaces became more practical, smaller models became more capable, reasoning-oriented models made inference-time computation more visible, and downloadable weights expanded the range of deployment choices. Each development changed what an application could attempt. None eliminated the need to evaluate the complete application.

Read [How an LLM Works](llm-fundamentals.md) before the model families below. In particular, distinguish a token from a word, a parameter from a context token, and training from inference. Then use the historical examples to practice reading a model announcement: identify what was released, what was measured, what remained a preview, and which conclusions the evidence actually supports.

## What a model family name does and does not identify

A foundation model is trained on broad data and can be adapted to many downstream tasks. The term emphasizes this reuse and the consequences of deploying a shared foundation across applications. It does not mean that the model is trained only once, that every task uses the same checkpoint, or that the training data and process are public. The [Stanford report by Bommasani and colleagues](https://arxiv.org/abs/2108.07258) is the conceptual starting point.

A model family may contain base models, instruction-tuned models, reasoning variants, different sizes, and specialized versions. A commercial product can route requests between models or surround them with retrieval and tools. A downloadable checkpoint, an API identifier, and a chat product subscription are therefore different things. A result observed in one does not automatically transfer to the others.

For example, “supports images” can mean that a particular API accepts image inputs. It does not necessarily mean that it generates images, accepts live video, or exposes the same audio interface as a consumer application. Likewise, “supports tools” normally means the model can produce a structured tool request; the application still executes the tool and controls its authority.

This distinction explains many apparently contradictory comparisons. Two reviewers may both say they tested the same family while using different snapshots, prompts, tools, and output budgets. A historical account must retain those details where they are available and acknowledge their absence where they are not.

## Three changes in the economics of capability

The first change was continued improvement in pretrained models and post-training. Pretraining supplies broad statistical structure; supervised examples, preference optimization, and reinforcement learning can alter how that capability is expressed. A coding-oriented or instruction-following model is not simply a larger copy of a base model.

The second change was greater attention to the balance between model size and training data. Hoffmann and colleagues' [compute-optimal training research](https://arxiv.org/abs/2203.15556), often associated with Chinchilla, studied how to allocate a fixed training-compute budget. The frequently repeated token-to-parameter heuristic is not a universal prescription. A model intended to serve enormous inference volume may justify more training to make a smaller deployed model competitive. Data quality, architecture, and the objective also matter.

The third change was inference-time computation. Reasoning-oriented systems can spend more computation on a difficult request through longer generation, search, checking, or multiple attempts. More computation can improve some outcomes, but it adds latency and cost and may still produce an incorrect answer. It complements training; it does not make training scale irrelevant. [Reasoning Models](../03-advanced/reasoning-models-guide.md) examines the mechanisms and limits.

These changes help explain why “largest model” and “best application” diverged. A smaller model with appropriate evidence and a reliable tool can outperform a larger model asked to guess. Conversely, a cheap model that triggers repeated retries and human repair may be the expensive choice for a difficult task.

## Dense models, experts, and the memory they require

In a dense model, the main parameter blocks participate in each token's computation. A mixture-of-experts model routes tokens through selected expert blocks while other components remain shared. The number of parameters activated for a token can therefore be much smaller than the total parameter count.

That reduces some computation relative to using all experts for every token. It does not mean that the unused experts cease to exist. Deployment still needs a strategy for storing, distributing, or loading the model's weights. Routing, communication, batching, and memory bandwidth affect practical throughput. Active parameters alone are not a hardware specification.

Also avoid filling gaps in public disclosures. Closed model providers do not necessarily publish enough architecture detail to classify a released model as dense or MoE. The absence of a public expert count is not evidence of a dense architecture. Historical tables should say “not publicly specified” rather than inventing comparable numbers.

## Reading the chronology without mixing eras

The following milestones are anchors for the narrative, not an exhaustive release calendar. Model snapshots and announcement dates are different kinds of evidence; where a snapshot is used, it is labeled as such.

| Period | Evidence-backed milestone | What it illustrates |
|---|---|---|
| May–July 2024 | GPT-4o has a May 13 snapshot; GPT-4o mini has a July 18 snapshot | General multimodal interfaces and a smaller cost-oriented model line |
| June and October 2024 | Claude 3.5 Sonnet announcement and later model/computer-use announcement | Same family name can span materially different releases |
| July 2024 | Mistral Large 2 and Mistral NeMo announcements | Different sizes and licenses within one vendor's portfolio |
| September–December 2024 | Qwen2.5, Llama 3.3, and DeepSeek-V3 releases | Downloadable model families with distinct architecture and deployment choices |
| January–April 2025 | DeepSeek-R1, Claude 3.7 Sonnet, Gemini 2.5 Pro, Llama 4, and Qwen3 | Reasoning, hybrid modes, multimodality, and expert architectures developed along different paths |
| August–November 2025 | GPT-5's August 7 snapshot and Claude Opus 4.5's November 24 announcement | Later releases cannot be placed in a “December 2024” comparison |

The linked model documentation and announcements in the sections below support these distinctions. A current documentation page can establish a snapshot identifier or a lifecycle status, but it is not automatically a preserved copy of the API behavior at launch. For a reproducible historical benchmark, archive the actual configuration and documentation version used in the experiment.

## OpenAI: model capabilities and product surfaces

GPT-4o's significance was its multimodal direction. The [GPT-4o system card](https://arxiv.org/abs/2410.21276) describes an autoregressive model capable of accepting combinations of text, audio, images, and video and producing text, audio, and images. That architectural description should not be read as a claim that every public endpoint exposed every modality on release day. Product rollout, API access, and evaluated model capability are separate layers.

The [GPT-4o API model page](https://developers.openai.com/api/docs/models/gpt-4o.md) records named snapshots, including `gpt-4o-2024-05-13`, and a 128,000-token context window for the documented API model. The page is live and now includes lifecycle information. It should be consulted for current availability rather than assuming that a historical identifier remains usable.

GPT-4o mini extended the smaller-model line. Its [model page](https://developers.openai.com/api/docs/models/gpt-4o-mini.md) identifies the July 18, 2024 snapshot and a 128,000-token context window. The pedagogical point is not that “mini” is always sufficient. It is that routine extraction or classification may need a different quality/cost tradeoff from a difficult programming task. Evaluate both on the same acceptance criteria before routing requests by complexity.

The o-series made reasoning-oriented behavior a prominent API choice. The [o1 documentation](https://developers.openai.com/api/docs/models/o1.md) describes the model's reasoning role, but its currently documented features should not be retroactively assigned to an earlier preview. Restrictions and capabilities can change between preview and released snapshots. The same caution applies to o3: an announcement, a preview evaluation, and a generally available API are different events.

GPT-5 belongs to the later part of the historical period. The [model documentation](https://developers.openai.com/api/docs/models/gpt-5.md) records `gpt-5-2025-08-07`; it is therefore not a 2024 baseline. Do not carry its documented context or output budget into a table for an earlier GPT model. Family labels make a useful index, but exact identifiers are the unit for experiments and migrations.

Across these lines, the surrounding ecosystem mattered: structured outputs, tool invocation, multimodal input, and different API execution patterns shaped what developers could build. An application should test those interfaces directly. A provider's output schema support is useful for parsing; it does not prove the truth of the values inside the schema. [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) demonstrates this separation.

## Anthropic: Sonnet revisions, reasoning, and computer use

Anthropic's [June 2024 Claude 3.5 Sonnet announcement](https://www.anthropic.com/news/claude-3-5-sonnet) and [October 2024 announcement](https://www.anthropic.com/news/3-5-models-and-computer-use) are distinct historical sources. Referring only to “3.5 Sonnet” can hide the revision being discussed. The October announcement also introduced computer use in beta, making interaction with a desktop an explicit tool-mediated workflow.

Computer use should be understood as perception and action through a provided interface. The model can interpret a screenshot and request a click or keyboard action; the surrounding system determines which environment it can affect. A successful demonstration does not prove reliable behavior across arbitrary websites or permission to perform every available action. Prompt injection, ambiguous UI state, and irreversible operations remain application concerns.

[Claude 3.7 Sonnet](https://www.anthropic.com/news/claude-3-7-sonnet), announced on February 24, 2025, emphasized hybrid reasoning and introduced Claude Code as a limited research preview. This is a useful example of a model release and a coding-tool release occurring together without becoming the same product. Claude Code's current capabilities belong in [AI Engineering Tools](../06-specialized/ai-tools-ecosystem-2025.md), not in an unchanged description of its first preview.

Extended thinking adds an inference budget and an interface contract. It should not be described as guaranteed access to a faithful transcript of every internal operation. Exposed reasoning content, summaries, and budgets depend on the model and API version. A plausible explanation is not itself a verification of the result; calculations and code should still be checked with appropriate tools.

[Claude Opus 4.5](https://www.anthropic.com/news/claude-opus-4-5) was announced on November 24, 2025. The announcement quoted $5 per million input tokens and $25 per million output tokens. These are historical launch figures for that release, not a current price promise or a price for every Claude product. Its presence in the old article was one reason a single “December 2024” heading was misleading.

The Haiku, Sonnet, and Opus names identify different product lines, but they are not timeless rankings for every task. A later smaller model may differ substantially from an earlier larger one. Nor should a long-context option offered for one release or endpoint be assigned to all Claude models. Record the exact snapshot and enabled features when comparing them.

## Google: long context, multimodal input, and thinking models

Gemini's historical importance includes long context and multimodal input. These capabilities invite applications that examine a large document collection, a video, or a repository. They also make evaluation more demanding. Accepting a large input is not equivalent to reliably identifying the relevant evidence in it.

The [March 25, 2025 Gemini 2.5 announcement](https://blog.google/technology/google-deepmind/gemini-model-thinking-updates-march-2025/) introduced Gemini 2.5 Pro as a thinking model. It stated that the model shipped with a one-million-token context window and that two million was “coming soon.” The second number was a roadmap statement at that time. Historical comparisons must not turn a promised future capacity into an available launch capability.

A context budget is also shared with the rest of the request according to the endpoint's rules. Tokenization, media accounting, output limits, and billing may differ. A million-token capacity does not imply that inserting a million tokens is economical or that every position receives equal practical attention. For a policy question, a short current authoritative passage may outperform a large bundle containing obsolete contradictions.

The Gemini 2.0 Flash and Flash Thinking labels in older material need the same release discipline: experimental variants, stable models, and product integrations are separate artifacts. Google AI Studio is a development surface; Vertex AI is a broader cloud platform. Deep Research or a coding agent can use models and tools together, so their end-to-end results should not be attributed to a bare model endpoint without examining the harness.

For application design, the useful historical lesson is to test both evidence location and evidence conflict. Put the relevant fact at different positions, add a newer contradictory policy, and ask for a source. A long-context model that repeats the older policy has accepted the input but failed the task. [Advanced RAG](../02-core-skills/rag-advanced-techniques.md) connects this problem to retrieval and evidence selection.

## Meta: downloadable models and the meaning of “17B active”

[Llama 3.3's model card](https://github.com/meta-llama/llama-models/blob/main/models/llama3_3/MODEL_CARD.md) describes a 70-billion-parameter text model. [Llama 4's model card](https://github.com/meta-llama/llama-models/blob/main/models/llama4/MODEL_CARD.md) describes expert models with a different accounting structure. Scout has approximately 109 billion total parameters and 17 billion active parameters; Maverick has approximately 400 billion total and 17 billion active. Their documented expert counts and context capacities also differ.

The Llama 4 card lists 16 experts and a ten-million-token context capacity for Scout, versus 128 experts and one million for Maverick. Those figures belong to those models; they do not establish equal latency, memory use, or effective retrieval quality. The same active count does not make the two checkpoints equivalent deployment objects.

A rough weight-only estimate shows why. Four bits per parameter is half a byte, so Scout's 109 billion parameters correspond to about 54.5 GB of raw four-bit payload; Maverick's 400 billion correspond to about 200 GB. These are decimal gigabytes before quantization metadata, unquantized components, runtime allocations, caches, and serving overhead. They are arithmetic lower-level estimates, not claims that a particular quantized release runs in that memory.

```python
for name, parameters in [("Scout", 109_000_000_000),
                         ("Maverick", 400_000_000_000)]:
    payload_bytes = parameters * 4 // 8
    print(name, payload_bytes / 10**9, "decimal GB of 4-bit payload")
```

An efficient routing scheme can reduce per-token computation while the full model remains large. Offloading and expert distribution introduce further tradeoffs. Calling Scout a “17B phone model” from its active count alone confuses computation with storage. [Local LLMs and self-hosting](../05-production/local-llms-self-hosting.md) and [LLM Inference Optimization](../05-production/llm-inference-optimization.md) develop the capacity model.

Llama's community license and associated conditions also need to be read for the exact release. Downloadable weights do not make the license Apache 2.0. Research announcements about an unreleased model such as Behemoth should not appear as deployable options merely because benchmark results were discussed. A usable artifact requires an actual checkpoint or service and applicable terms.

## DeepSeek: efficiency claims need a defined boundary

DeepSeek-V3 is a strong case study because its public [technical report](https://arxiv.org/html/2412.19437v1) explains architecture and training accounting in detail. It describes 671 billion total parameters, 37 billion activated per token, and pretraining on 14.8 trillion tokens. These figures help explain the system, but none alone predicts the cost of serving a particular application.

The report's efficiency story also involves mechanisms, not just parameter counts. Multi-head Latent Attention compresses the key/value representation used during attention, reducing cache requirements under its design. Expert routing activates a subset of the network, while load balancing prevents a few experts from becoming overloaded. The headline “auxiliary-loss-free” balancing method should be read alongside the report's separately described complementary sequence-wise auxiliary loss; it does not mean that the entire training objective contains no auxiliary terms.

FP8 mixed-precision training reduces the precision of selected computation and storage, with higher-precision handling where the design needs it. It is not the same as converting every training tensor to eight bits. Multi-token prediction adds a training objective for future tokens and can support inference techniques discussed in the report. These choices interact with kernels, communication, and hardware. Reproducing a low compute figure requires the whole implementation context, not merely selecting an MoE checkpoint.

The often-quoted $5.576 million figure is a scoped calculation. The report gives 2.664 million H800 GPU-hours for pretraining, 119,000 for context extension, and 5,000 for post-training. At an assumed $2 per GPU-hour, the sum is $5.576 million. The report explicitly excludes earlier research and ablation experiments involving architecture, algorithms, and data.

```python
from decimal import Decimal

hours = 2_664_000 + 119_000 + 5_000
estimated_compute_cost = Decimal(hours) * Decimal("2")
assert hours == 2_788_000
assert estimated_compute_cost == Decimal("5576000")
print(estimated_compute_cost)
```

This is not the total cost of the organization, the complete research program, or a guaranteed rental invoice available to another team. It also does not imply that the model was trained in 3.7 days. The report's 3.7-day figure refers to processing one trillion tokens on 2,048 H800 GPUs; pretraining covered substantially more tokens. The denominator changes the meaning of the headline.

The V3 repository distinguishes its MIT code license from its [model license](https://github.com/deepseek-ai/DeepSeek-V3#7-license). Do not transfer a license claim from another DeepSeek release to V3. Commercial use and unrestricted open-source status are not synonyms.

[DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) supplies another important distinction. R1-Zero explored reinforcement learning without a preliminary supervised fine-tuning stage. R1 incorporated cold-start data before reinforcement learning and additional training stages. Describing the released R1 simply as “pure RL without supervised data” erases the difference the authors explicitly studied.

The repository also provides distilled models based on Qwen and Llama families. A distilled model is a separately trained artifact that learns from another model's outputs; it is not just a smaller file containing the original expert model. Base-model licenses remain relevant. The R1 repository and weights being MIT-licensed does not mean every underlying model family has identical terms.

Its benchmark table illustrates the need for narrow interpretation. The authors report 79.8 on AIME 2024 pass@1 for R1 and 79.2 for the compared o1 configuration. That is evidence about one evaluation setup, not proof of universal superiority, equal latency, or a statistically decisive difference. Read the sampling protocol and compare complete task costs before drawing an application conclusion.

## Mistral: one vendor, several licensing and deployment stories

[Mistral Large 2](https://mistral.ai/news/mistral-large-2407) was announced as a 123-billion-parameter model with a 128,000-token context window. Its release used the Mistral Research License for research and noncommercial use, with a separate commercial licensing path for self-deployment. A description of the company as an “open-source vendor” cannot substitute for this model-specific distinction.

[Mistral NeMo](https://mistral.ai/news/mistral-nemo) was a different offering: a 12-billion-parameter model with a 128,000-token context window, released under Apache 2.0. This made the choice about more than quality. Model size, hardware fit, deployment rights, and required operational effort could change the feasible application architecture.

The broader portfolio also included specialized names such as Codestral, Pixtral, Mathstral, and Mamba-based work. Treat these as pointers to distinct objectives and architectures, not interchangeable quality tiers. Coding, visual understanding, mathematical reasoning, and alternative sequence architectures require different evaluations. Check each artifact's model card, license, and supported runtime rather than extending Large or NeMo's properties to the whole portfolio.

A useful selection exercise is to compare a smaller model that fits your deployment constraints with a larger hosted alternative on your actual task. The smaller model may be sufficient for extraction with reliable validation; the larger model may reduce failures on ambiguous documents. The outcome depends on evidence, acceptance rules, and cost, not on whether the model comes from a particular region or carries a favorable label.

## Qwen: family breadth and hybrid reasoning

The [Qwen2.5 announcement](https://qwenlm.github.io/blog/qwen2.5/) describes a family spanning 0.5, 1.5, 3, 7, 14, 32, and 72 billion parameters. The breadth made it possible to explore deployment tradeoffs within a related family. It did not mean that all variants had identical context limits, performance, or licenses.

The announcement explicitly excepted the 3B and 72B variants from its general Apache 2.0 statement. This is exactly the detail lost when a comparison table puts one license beside an entire family. Read the license in the repository for the exact artifact. Similarly, a context-extension configuration or instruction variant should not be treated as the default for every base model.

Qwen2.5-Coder and hosted offerings such as Qwen-Max occupy different places in the ecosystem. A specialized checkpoint can be downloaded and evaluated under its own terms; a hosted product is an API contract whose architecture and revision may not be fully disclosed. Comparing them requires identifying the actual endpoint or weight revision.

[Qwen3's April 29, 2025 release](https://qwenlm.github.io/blog/qwen3/) combined dense and expert models. Its announced MoE models included Qwen3-235B-A22B and Qwen3-30B-A3B, where the active parameter count is much smaller than the total. The release also emphasized thinking and non-thinking modes, allowing an application to vary reasoning effort by task.

A hybrid mode is a control surface, not an automatic optimizer for your workload. If a quick mode misses a critical condition, escalating after failure may cost more than selecting the stronger configuration initially. If long reasoning adds nothing to a simple classification task, it wastes time. Evaluate the routing policy as a system, including the cost of detecting when escalation is needed.

## How to compare historical results without inventing a league table

A benchmark name identifies only part of an experiment. MMLU and MMLU-Pro are different evaluations. HumanEval-style function completion and SWE-bench-style repository issue resolution test different behaviors. A percentage from one cannot be placed beside a percentage from another as a common measure of intelligence.

Even within one benchmark, the harness matters. File retrieval, available tools, retry limits, sampled attempts, context preparation, and test execution can change the result. A coding agent with access to an efficient repository search system is a different evaluated system from a model given a fixed prompt. The harness is part of the claim.

```mermaid
flowchart LR
    D[Dataset and split] --> H[Prompt tools and harness]
    C[Model snapshot and configuration] --> H
    H --> R[Attempts outputs and resource use]
    R --> J[Acceptance rule and evaluator]
    J --> O[Score with scope and uncertainty]
```

Pass@1 estimates success for one sampled attempt under the stated protocol. Pass@k concerns success among multiple attempts and depends on how the evaluation is calculated. Majority voting, best-of-N selection, and agent retries add resources and selection mechanisms. Their results should not be labeled as the same cost or interaction pattern as one response.

Preference-based rankings answer another question: which response a judge or user prefers in a comparison. Style, length, and the task distribution can influence those preferences. A rating is not a percentage of all tasks solved. Contamination, benchmark saturation, and uncertainty further limit broad conclusions. [Evaluating AI Systems](ai-evaluation-foundations.md) explains how to build a useful application evaluation instead.

For a historical result, record the model identifier, date, dataset version, task count, prompt, tools, sampling settings, reasoning/output budget, evaluator, and cost boundary. If the original source omits one of these, say so. Missing detail is not an invitation to reconstruct an apparently precise number from memory.

## What the archive teaches an application builder

Long context changed what could be supplied, not what was necessarily understood. Reasoning changed how much work a model could perform before answering, not whether the answer was guaranteed. Open weights changed deployment control, not whether the full training process was reproducible. Lower token prices changed one cost component, not the total cost of an accepted outcome.

The [Open Source Initiative's Open Source AI Definition](https://opensource.org/ai/open-source-ai-definition) makes clear why access to weights alone is not the whole open-source question. In practical engineering, separately record access to weights, source code, training information, modification rights, redistribution rights, and service restrictions. A single “open/closed” column hides decisions that affect reproducibility and deployment.

A useful final exercise is to reconstruct one narrow comparison from the sources above. Choose two actual artifacts, define a task, and explain why they are comparable. Calculate a memory or cost estimate with units. Then list what the estimate excludes. Finally, identify a counterexample where the apparent winner would be unsuitable: a licensing constraint, unsupported modality, unacceptable latency, or failure on a critical task slice.

You should now be able to explain why Scout's active parameter count does not determine its weight memory, why R1 and R1-Zero have different training stories, why “two million coming soon” is not a launch capability, and why DeepSeek's reported compute estimate is not a complete research budget. These distinctions remain useful after every model name in this archive becomes historical.

Continue with [Choosing a Model](models-landscape.md) for current selection, [AI Engineering Tools](../06-specialized/ai-tools-ecosystem-2025.md) for the surrounding stack, [AI Cost Engineering](../05-production/ai-cost-optimization.md) for accounting, and [Evaluating AI Systems](ai-evaluation-foundations.md) for experimental design. The enduring skill is reading evidence precisely enough to build and operate a system whose behavior you can explain.
