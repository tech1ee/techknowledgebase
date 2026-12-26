---
title: "Fine-Tuning & Post-Training: SFT, LoRA/QLoRA, DPO, and GRPO + RLVR"
created: 2025-12-22
modified: 2026-12-26
type: concept
reading_time: 27
difficulty: 7
status: published
lang: en
sources_checked: 2026-12-26
tags:
  - topic/ai-ml
  - fine-tuning
  - lora
  - grpo
  - rlvr
  - type/concept
  - level/intermediate
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
  - "../06-specialized/ai-data-preparation.md"
related:
  - "../01-foundations/ai-ml-overview-v2.md"
  - "../03-advanced/reasoning-models-guide.md"
  - "../04-agents/agent-evaluation-testing.md"
  - "../05-production/llm-inference-optimization.md"
primary_sources:
  - title: "Hu et al. — LoRA: Low-Rank Adaptation of Large Language Models"
    url: https://arxiv.org/abs/2106.09685
    accessed: 2026-12-26
  - title: "Dettmers et al. — QLoRA: Efficient Finetuning of Quantized LLMs"
    url: https://arxiv.org/abs/2305.14314
    accessed: 2026-12-26
  - title: "Rafailov et al. — Direct Preference Optimization (DPO)"
    url: https://arxiv.org/abs/2305.18290
    accessed: 2026-12-26
  - title: "Shao et al. — DeepSeekMath (GRPO)"
    url: https://arxiv.org/abs/2402.03300
    accessed: 2026-12-26
  - title: "DeepSeek-AI — DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via RL"
    url: https://arxiv.org/abs/2501.12948
    accessed: 2026-12-26
  - title: "Hugging Face TRL — SFT, DPO, and GRPOTrainer Documentation"
    url: https://huggingface.co/docs/trl/en/grpo_trainer
    accessed: 2026-12-26
  - title: "OpenAI — Deprecations Timeline (Self-Serve Fine-Tuning Shutdown)"
    url: https://developers.openai.com/api/docs/deprecations
    accessed: 2026-12-26
---

# Fine-Tuning & Post-Training: SFT, LoRA/QLoRA, DPO, and GRPO + RLVR

**[Fine-tuning](../ai-glossary.md#fine-tuning)** updates a model's weights (or lightweight adapters attached to them) using curated examples, preference pairs, or verifiable reward signals so desired behaviors—strict domain taxonomy, compact latency on a smaller open-weight model, or verifiable coding/math reasoning—become native rather than coaxed through giant prompts. It is **not** a live database for rapidly changing facts (use retrieval or tools for live data) and it introduces an artifact lifecycle you must version, evaluate, and maintain.

![Modern LLM Post-Training Lifecycle: SFT, LoRA/QLoRA, DPO, and GRPO + RLVR](../figures/post-training-sft-dpo-grpo-rlvr.svg)

---

## 1. Decide First: Prompting vs Retrieval vs Fine-Tuning

Always benchmark fine-tuning against your strongest prompted + retrieval baseline on the exact same held-out evaluation set:

| Observed Failure | Best First Lever | When Fine-Tuning Wins |
|---|---|---|
| Missing or changing facts (prices, policies, tickets) | Hybrid RAG / live API tools | Never bake mutable facts into weights |
| Unclear task rules | Crisp prompt + 2–4 contrastive examples | Only when rules still fail after strong context engineering |
| High-volume consistent classification / formatting / latency | Measure frontier model cost first | Distilling a large teacher into a fast 7B–32B open-weight model |
| Multi-step verifiable coding/math/SQL accuracy | Reasoning model + external verifiers | **GRPO + RLVR** on domain-specific verifiable environments |
| Unauthorized tool actions | Server-side AuthZ + hooks + sandboxes | Training never replaces deterministic access control |

---

## 2. SFT & Data Hygiene (Assistant-Only Masked Loss)

**[Supervised Fine-Tuning (SFT)](../ai-glossary.md#sft-supervised-fine-tuning)** minimizes negative log-likelihood strictly over target assistant tokens ($m_{i,t} \in \{0, 1\}$):

$$
\mathcal{L}(\theta) = -\frac{\sum_{i,t} m_{i,t} \log p_\theta(y_{i,t} \mid x_i, y_{i,<t})}{\sum_{i,t} m_{i,t}}
$$

Always decode and inspect a real tokenized training batch with its loss mask: training on user tokens wastes capacity, while a broken chat template that masks *all* tokens yields zero learning signal ([TRL SFT docs](https://huggingface.co/docs/trl/en/sft_trainer)). Split train/validation/test by **document family, customer incident, or time** so near-duplicate paraphrases never leak across splits.

---

## 3. LoRA, QLoRA, and the Runnable CPU Adapter Lab

**[LoRA (Low-Rank Adaptation)](../ai-glossary.md#lora--qlora-low-rank-adaptation)** ([Hu et al., 2021](https://arxiv.org/abs/2106.09685)) freezes the base matrix $W \in \mathbb{R}^{d_{\mathrm{out}} \times d_{\mathrm{in}}}$ and learns two tiny low-rank matrices $A \in \mathbb{R}^{r \times d_{\mathrm{in}}}$ and $B \in \mathbb{R}^{d_{\mathrm{out}} \times r}$:

$$
h = W x + \frac{\alpha}{r} B A x
$$

For a $4{,}096 \times 4{,}096$ projection with rank $r = 16$, LoRA trains $16 \times (4{,}096 + 4{,}096) = 131{,}072$ parameters—**0.78125%** of the layer's 16.78M base weights! $A$ is initialized randomly and $B$ to zero so initial output matches the base model identically. **[QLoRA](https://arxiv.org/abs/2305.14314)** stores frozen base weights in 4-bit NF4 with double quantization and paged optimizers so large models fit on smaller GPUs—remembering that activations, gradients, and long contexts still dominate peak VRAM:

$$
M_{\mathrm{peak}} = M_{\mathrm{base}} + M_{\mathrm{adapters}} + M_{\mathrm{gradients}} + M_{\mathrm{optimizer}} + M_{\mathrm{activations}} + M_{\mathrm{workspace}}
$$

Run the real PyTorch + PEFT mechanics lab [`400-ai-ml/examples/lora_mechanics_lab.py`](../examples/lora_mechanics_lab.py) locally on CPU (verifies zero-init output equality, exact first-step gradients on $A$ vs $B$, MSE drop, unchanged base weights, save/reload, and merged equivalence):

```sh
uv venv /tmp/tech-lora-lab --python 3.12
uv pip install --python /tmp/tech-lora-lab/bin/python torch==2.14.1 peft==0.21.2 transformers==5.21.0
/tmp/tech-lora-lab/bin/python 400-ai-ml/examples/lora_mechanics_lab.py
```

---

## 4. Preference Alignment (DPO) vs Reasoning RL (GRPO + RLVR)

### Direct Preference Optimization (DPO)
**[DPO](../ai-glossary.md#dpo-direct-preference-optimization)** ([Rafailov et al., 2023](https://arxiv.org/abs/2305.18290)) learns from paired `(chosen, rejected)` answers relative to a frozen reference policy $\pi_{\mathrm{ref}}$ without training a separate reward network:

$$
z = \beta \left[\log \frac{\pi_\theta(y_w \mid x)}{\pi_{\mathrm{ref}}(y_w \mid x)} - \log \frac{\pi_\theta(y_l \mid x)}{\pi_{\mathrm{ref}}(y_l \mid x)}\right], \qquad \mathcal{L}_{\mathrm{DPO}} = -\log \sigma(z)
$$

### Modern Reasoning Post-Training: GRPO + RLVR (Hugging Face TRL)
**[GRPO (Group Relative Policy Optimization)](../ai-glossary.md#grpo-group-relative-policy-optimization)** ([DeepSeekMath](https://arxiv.org/abs/2402.03300), [DeepSeek-R1](https://arxiv.org/abs/2501.12948)) eliminates PPO's giant separate critic network by sampling a group of $G$ candidate completions per prompt, scoring each with deterministic programmatic verifiers (**[RLVR](../ai-glossary.md#rlvr-reinforcement-learning-with-verifiable-rewards)**—unit tests, math parsers, SQL engines, format validators), and computing group-relative advantages:

$$
A_i = \frac{r_i - \bar{r}}{s_r + \epsilon}
$$

As shown in the figure above, completions beating the group average get reinforced while below-average completions get suppressed (subject to KL regularization toward the reference policy). Notice an important training pitfall: **zero-variance groups** (where all $G$ rollouts pass or all fail) produce zero relative advantage—curriculum difficulty tuning and strong hidden verifiers (to prevent reward hacking weak tests!) are decisive.

Illustrative open-source stack combining Hugging Face **[TRL `GRPOTrainer`](https://huggingface.co/docs/trl/en/grpo_trainer)** with LoRA/QLoRA (for large runs, TRL's `AsyncGRPOTrainer` decouples high-throughput vLLM rollout generation from gradient updates; note that TRL defaults `beta=0.0`, which disables KL regularization unless you explicitly pass a positive `beta`):

```python
from datasets import Dataset
from peft import LoraConfig
from trl import GRPOConfig, GRPOTrainer


def verifier_reward(completions: list[str], expected: list[str], **kwargs: object) -> list[float]:
    return [1.0 if ans.strip() in text else 0.0 for text, ans in zip(completions, expected)]


peft_config = LoraConfig(
    r=16,
    lora_alpha=32,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    task_type="CAUSAL_LM",
)
config = GRPOConfig(
    output_dir="grpo-out",
    learning_rate=2e-5,
    num_generations=8,
    beta=0.04,
    bf16=True,
)
dataset = Dataset.from_list([{"prompt": "Compute 17 * 23.", "expected": "391"}])
trainer = GRPOTrainer(
    model="Qwen/Qwen3-4B",
    reward_funcs=[verifier_reward],
    args=config,
    train_dataset=dataset,
    peft_config=peft_config,
)
```

---

## 5. Late-2026 Ecosystem Reality & Release Discipline

**Hosted fine-tuning shift (verified Dec 26, 2026):** OpenAI **shut down its self-serve fine-tuning API and dashboard early on December 15, 2026** (GPT-4.1 nano fine-tunes already retired October 23, 2026, and GPT-4o / 4o-mini / 4.1 / 4.1-mini `ft:` checkpoint inference ends January 14, 2027; see [OpenAI Deprecations](https://developers.openai.com/api/docs/deprecations)). Today, practical fine-tuning centers on **open-weight models** trained via Hugging Face **TRL**, **Axolotl**, **LLaMA-Factory**, or **Unsloth**, or managed cloud training platforms (Vertex AI, Amazon Bedrock).

Always ship an adapted model as a **complete versioned bundle**: `(base_revision, adapter_weights, tokenizer, chat_template, quantization_config, eval_report)`—and test the **final merged/quantized serving artifact**, not just the FP16 training checkpoint, alongside general-capability regression tests so an adapter never silently breaks tool calling or safety refusals!

---

## Where This Breaks

- **Freezing $W$ does not prevent forgetting:** Even though base weights $W$ stay untouched on disk, inference computes $W + \Delta W$, which can degrade unrelated tasks unless regression-tested.
- **Reward hacking weak RLVR verifiers:** If a coding verifier checks only 2 shallow unit tests, GRPO can quickly learn to hardcode return values instead of solving the general problem.
- **Ignoring break-even economics:** Fine-tuning only pays off when savings per successful task ($s$) over real volume exceed full annotation, compute, evaluation, serving, and maintenance costs ($F / s$).

---

## Check Your Understanding

<details>
<summary>1. Why does GRPO require substantially less training VRAM than classic PPO?</summary>

PPO trains a separate value/critic neural network roughly the size of the policy LLM to estimate baseline rewards. GRPO eliminates the critic network entirely by sampling a group of $G$ rollouts per prompt and using the group's normalized reward mean as the baseline.

</details>

<details>
<summary>2. What happens during a GRPO step if all 8 sampled rollouts for an ultra-hard prompt score 0.0?</summary>

The group has zero reward variance ($r_i - \bar{r} = 0$ for every rollout), producing no learning signal for that prompt. Effective RLVR curricula keep prompts in the difficulty zone where some rollouts succeed and others fail.

</details>

<details>
<summary>3. Your rank-16 LoRA adapter trains only 0.78% of the parameters in a linear layer. Does that mean total GPU VRAM drops by 99%?</summary>

No. Base weights (full or 4-bit QLoRA), long-sequence activations, attention workspaces, KV caches during RL rollouts, and framework overhead still consume significant GPU memory.

</details>

---

## Sources and Further Reading

- **[LoRA (2021)](https://arxiv.org/abs/2106.09685), [QLoRA (2023)](https://arxiv.org/abs/2305.14314), [DPO (2023)](https://arxiv.org/abs/2305.18290), [DeepSeekMath / GRPO (2024)](https://arxiv.org/abs/2402.03300), & [DeepSeek-R1 (2025)](https://arxiv.org/abs/2501.12948):** Core primary papers behind modern adaptation and reasoning post-training.
- **[Hugging Face TRL Docs](https://huggingface.co/docs/trl/en/grpo_trainer) & [PEFT LoRA Guide](https://huggingface.co/docs/peft/en/developer_guides/lora):** Practical implementations of SFT, DPO, GRPO, and LoRA/QLoRA.
- **Next in this curriculum:** Connect reasoning training to test-time compute controls in [Reasoning Models Guide](../03-advanced/reasoning-models-guide.md) and serving efficiency in [LLM Inference Optimization](llm-inference-optimization.md).
