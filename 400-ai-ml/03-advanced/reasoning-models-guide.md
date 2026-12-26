---
title: "Reasoning Models: Test-Time Compute, RLVR/GRPO, Verification, and API Controls"
created: 2025-12-24
modified: 2026-12-26
reading_time: 30
difficulty: 7
type: guide
status: published
lang: en
sources_checked: 2026-12-26
tags:
  - topic/ai-ml
  - type/guide
  - level/intermediate
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
  - "../02-core-skills/prompt-engineering-masterclass.md"
related:
  - "../01-foundations/models-landscape.md"
  - "../02-core-skills/ai-api-integration.md"
  - "../04-agents/agent-evaluation-testing.md"
  - "../05-production/ai-fine-tuning-guide.md"
primary_sources:
  - title: "Snell et al. — Scaling LLM Test-Time Compute Optimally"
    url: https://arxiv.org/abs/2408.03314
    accessed: 2026-12-26
  - title: "DeepSeek-AI — DeepSeek-R1"
    url: https://arxiv.org/abs/2501.12948
    accessed: 2026-12-26
  - title: "Shao et al. — DeepSeekMath (GRPO)"
    url: https://arxiv.org/abs/2402.03300
    accessed: 2026-12-26
  - title: "Lightman et al. — Let's Verify Step by Step (Process Supervision)"
    url: https://arxiv.org/abs/2305.20050
    accessed: 2026-12-26
  - title: "Turpin et al. — Language Models Don't Always Say What They Think"
    url: https://arxiv.org/abs/2305.04388
    accessed: 2026-12-26
  - title: "OpenAI — Reasoning Guide"
    url: https://developers.openai.com/api/docs/guides/reasoning
    accessed: 2026-12-26
  - title: "Anthropic — Adaptive Thinking"
    url: https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking
    accessed: 2026-12-26
  - title: "Google — Gemini Thinking Guide"
    url: https://ai.google.dev/gemini-api/docs/thinking
    accessed: 2026-12-26
---

# Reasoning Models: Test-Time Compute, RLVR/GRPO, Verification, and API Controls

A **[reasoning model](../ai-glossary.md#reasoning-model-test-time-compute)** allocates extra **test-time compute**—generating internal thinking tokens, checking constraints, backtracking, or interleaving tool calls—before emitting its final answer. Extra compute transforms hard coding, debugging, math, and architecture tasks **when the model has the right information and verification signal**; without missing facts or reliable checkers, extra thinking can simply produce a longer, more eloquent justification for the wrong answer.

Read [How an LLM Works](../01-foundations/llm-fundamentals.md) first, and pair this chapter with [Fine-Tuning & Post-Training](../05-production/ai-fine-tuning-guide.md) and [Agent Evaluation & Testing](../04-agents/agent-evaluation-testing.md).

![Modern LLM Post-Training Lifecycle: SFT, LoRA/QLoRA, DPO, and GRPO + RLVR](../figures/post-training-sft-dpo-grpo-rlvr.svg)

---

## 1. Three Ways to Spend Test-Time Compute

As studied by [Snell et al. (2024)](https://arxiv.org/abs/2408.03314), scaling inference compute takes distinct forms with different payoffs:

| Strategy | Mechanism | When It Wins | Failure Mode |
|---|---|---|---|
| **Longer sequential chain** | Internal thinking tokens before final answer | Multi-step deductions & constraint tracking | Early wrong assumption poisons all downstream steps |
| **Parallel candidates (`best-of-N`)** | Generate $N$ attempts; pick via verifier or majority vote | Diverse solution paths where selection is reliable | Weak verifier picks polished wrong answer ($1 - (1 - q)^N$ false-accept amplification!) |
| **Interleaved tool-assisted loop** | Think → call compiler / SQL / search → revise | Tasks needing external facts or objective execution feedback | Stale/untrusted tool output treated as ground truth |

Remember the crucial gap between **`pass@N`** ($1 - (1 - p)^N$ under independence) and **deployed accuracy**: generating 4 candidates gives $1 - 0.6^4 = 0.8704$ chance *one* is right when $p = 0.4$, **only if your selector actually picks the right one**!

---

## 2. Feasibility vs Optimality (Hands-On Verifier Lab)

For coin denominations `{1, 3, 4}` and target `6`, greedy `[4, 1, 1]` sums to 6 (feasible) while `[3, 3]` uses fewer coins (optimal). If 2 of 3 candidates output `[4, 1, 1]`, majority voting picks the suboptimal answer!

Run [`400-ai-ml/examples/reasoning_verifier_lab.py`](../examples/reasoning_verifier_lab.py) and its unit tests from the vault root (Python standard library) to inspect exact feasibility checking, dynamic-programming optimality verification ($best[a] = 1 + \min_{c \le a} best[a - c]$), and lazy candidate-budget bounds:

```sh
python3 400-ai-ml/examples/reasoning_verifier_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_reasoning_verifier_lab.py' -v
```

```mermaid
flowchart LR
    P["Define objective"] --> V["Compute exact lower bound"]
    V --> C["Inspect next candidate"]
    C --> F{"Feasible?"}
    F -->|No| B{"Budget remains?"}
    F -->|Yes| O{"Optimal?"}
    O -->|No| B
    O -->|Yes| R["Verified optimal"]
    B -->|Yes| C
    B -->|No| U["No verified candidate in budget"]
```

**How to read this diagram:** Checking feasibility (`F`) alone is insufficient; separating optimality (`O`) and budget exhaustion (`U`) prevents mistaking *"not found within 2 candidates"* for *"no optimal solution exists."*

---

## 3. How Reasoning Models Are Trained: RLVR, GRPO & DeepSeek-R1

Modern reasoning checkpoints combine cold-start SFT with **[RLVR](../ai-glossary.md#rlvr-reinforcement-learning-with-verifiable-rewards)** + **[GRPO](../ai-glossary.md#grpo-group-relative-policy-optimization)** ([DeepSeekMath](https://arxiv.org/abs/2402.03300), [DeepSeek-R1](https://arxiv.org/abs/2501.12948)):
- **R1-Zero vs R1:** R1-Zero applied pure RL without preliminary SFT (exhibiting strong math/code emergence alongside readability and language-mixing quirks); full **DeepSeek-R1** added cold-start SFT and multi-stage alignment to combine reasoning depth with clean usability.
- **Outcome vs Process Supervision:** Outcome verifiers score the final answer (tests pass / exact math match); **process reward models** ([Lightman et al., 2023](https://arxiv.org/abs/2305.20050)) score intermediate steps—useful when final answers can be guessed by luck, though learned step scorers can still be gamed.
- **Faithfulness caution ([Turpin et al., 2023](https://arxiv.org/abs/2305.04388)):** Visible reasoning summaries are helpful artifacts to inspect, **not** guaranteed causal introspection into internal neural weights. Always verify conclusions against code tests, calculations, or primary citations.

---

## 4. Late-2026 Reasoning API Controls (Side-by-Side)

| API Surface | Reasoning Control | Operational Contract to Watch |
|---|---|---|
| **OpenAI Responses** ([docs](https://developers.openai.com/api/docs/guides/reasoning)) | `reasoning: {"effort": ...}` (model-dependent levels across `none` / `minimal` / `low` / `medium` / `high` / `xhigh` / `max`) | Internal reasoning tokens count toward `max_output_tokens` AND output billing; check `status == "completed"` |
| **Anthropic Messages** ([docs](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking)) | `output_config: {"effort": ...}` (adaptive thinking) | Effort is soft guidance; `max_tokens` covers both thinking and final text; changing effort can affect prompt caching |
| **Google Gemini Interactions** ([docs](https://ai.google.dev/gemini-api/docs/thinking)) | `generation_config.thinking_level` & `thinking_summaries` | Thought blocks may carry opaque continuation signatures without visible prose; pass continuation state via the SDK |
| **Self-hosted (vLLM / SGLang)** | Model chat template + reasoning parser (`--reasoning-parser`) | Hosted API flags do not automatically translate to open-weight servers |

**Prompting reasoning models:** Skip *"think step by step"* boilerplate. Specify the **goal, exact edge-case invariants, allowed evidence, and verifiable deliverable** (e.g., *"return repeated items ordered by first appearance without mutating input, plus tests for `['a','b','b','a']` and `[]`"*).

---

## 5. Smart Routing & Unit Economics

Do not fire maximum reasoning effort at every trivial request. Benchmark **cascaded routing** (fast low-effort model + deterministic check → escalate to high-effort reasoning model only on failure or hard slices) against always-low and always-high baselines using **cost per accepted completed outcome**—including wasted failed-attempt cost and tail latency!

---

## Where This Breaks

- **Missing information cannot be thought into existence:** No amount of `high` reasoning tokens can deduce a private order date absent from context or tools.
- **Silent output truncation:** Setting `max_output_tokens=512` on a high-effort reasoning call can spend all 512 tokens thinking and return zero visible answer tokens (`status="incomplete"`).
- **Optimizing against a weak verifier:** Running `best-of-64` against a sloppy rubric magnifies false positives instead of truth.

---

## Check Your Understanding

<details>
<summary>1. Why can an OpenAI Responses call bill 1,200 output tokens while returning an empty visible text field?</summary>

Internal reasoning tokens consume `max_output_tokens` and are billed as output tokens. If the cap is exhausted during reasoning, the API stops with `status="incomplete"` before emitting visible prose.

</details>

<details>
<summary>2. Why is `pass@4` not equal to deployed production accuracy?</summary>

`pass@4` measures whether *at least one* of 4 attempts is right under an oracle check. A deployed system must select one answer—if its selector or verifier fails, real accuracy is much lower.

</details>

---

## Sources and Further Reading

- **[Snell et al. (2024)](https://arxiv.org/abs/2408.03314), [DeepSeek-R1 (2025)](https://arxiv.org/abs/2501.12948), [Lightman et al. (2023)](https://arxiv.org/abs/2305.20050), & [Turpin et al. (2023)](https://arxiv.org/abs/2305.04388):** Core science of test-time compute, RLVR/GRPO, process supervision, and explanation faithfulness.
- **[OpenAI Reasoning](https://developers.openai.com/api/docs/guides/reasoning), [Anthropic Adaptive Thinking](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking), & [Google Thinking](https://ai.google.dev/gemini-api/docs/thinking):** Current API parameters and continuation state contracts.
- **Next in this curriculum:** Handle images, audio, video, and GUI actions in [Multimodal AI Guide](multimodal-ai-guide.md) or evaluate full trajectories in [Agent Evaluation & Testing](../04-agents/agent-evaluation-testing.md).
