---
title: "How an LLM Works: Tokens, Transformers, Attention, KV Cache, and Post-Training"
created: 2025-12-24
modified: 2026-12-26
type: deep-dive
status: published
lang: en
sources_checked: 2026-12-26
difficulty: 4
tags:
  - topic/ai-ml
  - type/deep-dive
  - level/intermediate
prerequisites:
  - "ai-ml-overview-v2.md"
  - "math-and-neural-intuition.md"
related:
  - "../00-start-here/how-modern-ai-tools-work.md"
  - "models-landscape.md"
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../05-production/llm-inference-optimization.md"
  - "../05-production/ai-fine-tuning-guide.md"
  - "../03-advanced/reasoning-models-guide.md"
  - "../ai-glossary.md"
primary_sources:
  - title: "Vaswani et al. — Attention Is All You Need (2017)"
    url: https://arxiv.org/abs/1706.03762
    accessed: 2026-12-26
  - title: "Sennrich, Haddow, Birch — Subword BPE for Neural Machine Translation (2016)"
    url: https://arxiv.org/abs/1508.07909
    accessed: 2026-12-26
  - title: "Zhang & Sennrich — Root Mean Square Layer Normalization (2019)"
    url: https://arxiv.org/abs/1910.07467
    accessed: 2026-12-26
  - title: "Shazeer — GLU Variants Improve Transformer / SwiGLU (2020)"
    url: https://arxiv.org/abs/2002.05202
    accessed: 2026-12-26
  - title: "Su et al. — RoFormer / Rotary Position Embedding (2021)"
    url: https://arxiv.org/abs/2104.09864
    accessed: 2026-12-26
  - title: "Hoffmann et al. — Training Compute-Optimal LLMs / Chinchilla (2022)"
    url: https://arxiv.org/abs/2203.15556
    accessed: 2026-12-26
  - title: "Ouyang et al. — InstructGPT / RLHF (2022)"
    url: https://arxiv.org/abs/2203.02155
    accessed: 2026-12-26
  - title: "Dao et al. — FlashAttention (2022)"
    url: https://arxiv.org/abs/2205.14135
    accessed: 2026-12-26
  - title: "Ainslie et al. — GQA: Grouped-Query Attention (2023)"
    url: https://arxiv.org/abs/2305.13245
    accessed: 2026-12-26
  - title: "Rafailov et al. — Direct Preference Optimization (2023)"
    url: https://arxiv.org/abs/2305.18290
    accessed: 2026-12-26
  - title: "Shao et al. — DeepSeekMath / GRPO (2024)"
    url: https://arxiv.org/abs/2402.03300
    accessed: 2026-12-26
  - title: "DeepSeek-AI — DeepSeek-V2 / Multi-Head Latent Attention (2024)"
    url: https://arxiv.org/abs/2405.04434
    accessed: 2026-12-26
  - title: "Jay Alammar — The Illustrated Transformer"
    url: https://jalammar.github.io/illustrated-transformer/
    accessed: 2026-12-26
---

# How an LLM Works: Tokens, Transformers, Attention, KV Cache, and Post-Training

At the center of ChatGPT, Claude, Gemini, and every open-weight model sits a surprisingly uniform core loop: an **[autoregressive](../ai-glossary.md#autoregressive-generation) decoder-only [Transformer](../ai-glossary.md#transformer)** takes a sequence of integer **[token](../ai-glossary.md#token--tokenizer) IDs**, passes their numerical vectors through dozens of stacked attention and feed-forward blocks, outputs a score (**[logit](../ai-glossary.md#logit)**) for every token in its vocabulary, picks one next token ID, appends that integer ID directly to the sequence, and repeats until it emits a stop token.

That single loop explains almost every strength and failure mode you see in practice: why models can write subtle code yet confidently invent a fake return deadline, why pasting a huge file slows down the first word ([TTFT](../ai-glossary.md#latency-ttft-vs-itl--tpot)), why long chats consume gigabytes of GPU memory, and why lowering [temperature](../ai-glossary.md#temperature) does not stop hallucinations. If vectors, dot products, softmax, or cross-entropy feel unfamiliar, read [Math and Neural Intuition](math-and-neural-intuition.md) first—it builds all five pieces in ten minutes.

---

## 1. Tokenization: Turning Text into Integer IDs (BPE)

A neural network never reads raw characters or words directly; it reads a 1D list of integer IDs (`[464, 15242, 373]`). A **[tokenizer](../ai-glossary.md#token--tokenizer)** translates text into IDs using a fixed vocabulary (commonly 100,000–200,000 entries in modern frontier models).

Why not assign one ID per dictionary word? Because new names, typos, identifiers (`getUserOrderV2`), and code symbols would constantly produce `<UNK>` unknown tokens. Why not assign one ID per raw byte? Because sequences would become 4×–5× longer, multiplying attention cost.

**Subword [Byte Pair Encoding (BPE)](../ai-glossary.md#bpe-byte-pair-encoding)**—adapted to neural language modeling by [Sennrich, Haddow, and Birch (2016)](https://arxiv.org/abs/1508.07909)—solves this neatly:
1. Start from a base alphabet—in modern **byte-level BPE** (like GPT/tiktoken), the base alphabet is all 256 raw UTF-8 bytes so *any* string in *any* language can always be encoded without unknown tokens (note: older character-level BPE still encounters unseen Unicode characters).
2. Scan a large training corpus and find the most frequent adjacent pair of symbols (say `u` + `r` → `ur`).
3. Merge that pair into a new vocabulary symbol and repeat until reaching the target vocabulary size.

### Worked BPE Trace (Runnable)

In [`micro_transformer_lab.py`](../examples/micro_transformer_lab.py), we train 6 character-level BPE merges on the small corpus `["return", "return", "returns", "returned"]` (note that `"nonreturnable"` is **not** in the training corpus). The 6 learned merge rules in order are:

```text
1. ('u', 'r')     -> 'ur'
2. ('ur', 'n')    -> 'urn'
3. ('t', 'urn')   -> 'turn'
4. ('r', 'e')     -> 're'
5. ('re', 'turn') -> 'return'
6. ('return', '</w>') -> 'return</w>'
```

Applying those learned merges to the genuinely unseen compound word `"nonreturnable"` produces:

```text
['n', 'o', 'n', 'return', 'a', 'b', 'l', 'e', '</w>']
```

The tokenizer recognizes the whole learned root `'return'` in one token while falling back to individual base symbols for the unseen prefix and suffix.

**Three practical engineering consequences of BPE:**
- **Token ≠ word:** Spaces attach to the start of tokens (`" return"` ≠ `"return"`), and non-English scripts or dense JSON/code often use 2×–4× more tokens per word (**token fertility**), raising latency and API cost.
- **Chat templates & special tokens:** Conversations are serialized into flat token streams using reserved special tokens (e.g., system, developer, user, assistant, and tool-call markers). Loading an open-weight model with the wrong [chat template](../ai-glossary.md#chat-template) breaks instruction following and tool calling immediately.
- **Exact budgets require the model's own tokenizer:** Never guess billing from word counts; use the provider's token-counting API or the model's exact tokenizer (`tiktoken` / Hugging Face `AutoTokenizer`).

---

## 2. Inside the Decoder-Only Transformer Block

Once text becomes token IDs `ids: [B, T]` (where `B` = batch size and `T` = sequence length), every ID looks up its learned row in the **Token Embedding Table** $W_E \in \mathbb{R}^{V \times d_{\text{model}}}$, turning integer IDs into a tensor of vectors $x_0$ of shape $[B, T, d_{\text{model}}]$. (Do not confuse these per-token internal input vectors with whole-document vectors from a retrieval encoder in [Embeddings Complete Guide](../02-core-skills/embeddings-complete-guide.md).)

That tensor then flows through **$N$ identical Transformer blocks** (for example, $N = 32$ in an 8B model, or $N = 80+$ in frontier models). Study the exploded schematic below carefully—especially the **green autoregressive decode arrow** at the bottom.

![Inside a Decoder-Only Transformer: Tensor Shapes & Autoregressive KV-Cache Loop](../figures/transformer-block-exploded.svg)

Every modern Transformer block runs **four tightly coupled operations** on top of the **[residual stream](../ai-glossary.md#residual-stream--rmsnorm)** (`x = x + SubLayer(RMSNorm(x))`):

### A. Pre-Norm with RMSNorm
Before entering attention or the feed-forward block, **[RMSNorm](https://arxiv.org/abs/1910.07467)** rescales each token vector by its root-mean-square magnitude so activations stay numerically stable across 80+ stacked layers without the extra mean-subtraction step of classic LayerNorm. Keeping the residual addition *outside* normalization ("Pre-Norm") gives gradients a clean highway during training.

### B. Causal Self-Attention ($Q, K, V$) & Positional Rotation (RoPE)
Consider `"The parcel was cracked"`. To represent `"cracked"` accurately, the model needs to pull context from `"parcel"`. **[Self-attention](../ai-glossary.md#attention-self-attention)** ([Vaswani et al., 2017](https://arxiv.org/abs/1706.03762)) lets every token gather a weighted mix of earlier tokens:

1. Three learned linear projections create **Query** ($Q = h W_Q$, *"what am I looking for?"*), **Key** ($K = h W_K$, *"what do I contain?"*), and **Value** ($V = h W_V$, *"what information do I pass forward if matched?"*).
2. **[RoPE (Rotary Position Embedding)](https://arxiv.org/abs/2104.09864)** rotates pairs of coordinates in $Q$ and $K$ by angles proportional to each token's position $t$. Because the dot product of two rotated vectors depends only on the *difference* of their angles ($t_q - t_k$), attention naturally encodes **relative token distance**. Extending RoPE beyond its training context length uses frequency-scaling methods such as YaRN, always verified via long-context retrieval tests.
3. Compute scaled dot-product attention with a **[causal mask](../ai-glossary.md#causal-mask)** $M$ (zero on and below the diagonal; $-\infty$ strictly above the diagonal so no token can peek at future tokens):

$$
\mathrm{Attention}(Q, K, V) = \mathrm{softmax}\left(\frac{Q K^\top}{\sqrt{d_k}} + M\right) V
$$

Dividing by $\sqrt{d_k}$ prevents large dot products from pushing softmax into flat zero-gradient regions. In **Multi-Head Attention**, the model runs $H$ smaller attention heads in parallel (capturing different syntactic, semantic, and positional relations simultaneously), concatenates their outputs, and mixes them with $W_O$.

### C. Position-Wise SwiGLU FFN — or Mixture of Experts (MoE)
Attention mixes information **across tokens**; the **[FFN / MLP](../ai-glossary.md#ffn--mlp-feed-forward-network--swiglu)** processes each token **independently** through a wider intermediate dimension and a gated non-linearity—typically **[SwiGLU](https://arxiv.org/abs/2002.05202)**:

$$
\mathrm{SwiGLU}(h) = \bigl(\mathrm{SiLU}(h W_{\text{gate}}) \odot (h W_{\text{up}})\bigr) W_{\text{down}}
$$

In dense models, FFNs account for roughly two-thirds of all parameters. In a **[Mixture of Experts (MoE)](../ai-glossary.md#moe-mixture-of-experts)** model, each layer replaces one giant FFN with many smaller "expert" FFNs (say 64 or 256) plus a lightweight learned router that activates only the top $k$ experts per token (plus optional always-on shared experts).
- **Active parameters** govern compute FLOPs per token (fast generation).
- **Total parameters** govern how much GPU memory is needed to hold all expert weights (a 671B-total / 37B-active MoE still needs multi-GPU VRAM!).

### D. Output Logits, Decoding & The Correct Autoregressive Loop
After the final layer and final `RMSNorm`, the **LM Head** projects the last token's hidden vector into vocabulary **[logits](../ai-glossary.md#logit)** of shape $[B, V]$. The sampler then applies optional [constrained-decoding](../ai-glossary.md#constrained-decoding) grammar masks (`-infinity` on forbidden syntax tokens), divides by **[temperature](../ai-glossary.md#temperature)** $T$, applies `softmax`, filters the tail via **[top-k / top-p](../ai-glossary.md#top-p-nucleus-sampling--top-k)** (or `min-p`), and samples one **integer token ID**.

Notice two crucial details shown in our diagram above:
- The **detokenizer** converts that token ID into UTF-8 text only to stream output to the user.
- The **autoregressive decode loop** feeds the chosen **integer token ID directly back into Step 2 (Token Embeddings)**—*never* back into the tokenizer—because re-tokenizing raw strings mid-stream would change subword boundaries and break alignment with the cached keys and values.

---

## 3. Prefill, Decode, KV Cache, GQA, MLA & FlashAttention

Why do long prompts affect waiting time and GPU memory so dramatically? Because inference splits into two physically different phases:

1. **[Prefill](../ai-glossary.md#prefill):** All $T$ prompt tokens are known upfront, so the GPU processes them in parallel (**compute-bound**). Dense attention computes $O(T^2)$ token pairs; **[FlashAttention](https://arxiv.org/abs/2205.14135)** tiles the calculation inside fast on-chip SRAM with online softmax so the $T \times T$ matrix never hits slower GPU HBM, keeping exact math while slashing memory traffic.
2. **[Decode](../ai-glossary.md#decode-decode-phase):** Generating each new token depends on the previous one. Instead of recomputing keys and values for all earlier tokens at every step, the engine stores past $K$ and $V$ tensors in the **[KV cache](../ai-glossary.md#kv-cache)** and passes only the **1 newest token** through the layers.

![Causal Attention Masking & KV-Cache Memory Scaling (MHA vs GQA vs FP8)](../figures/kv-cache-and-attention-viz.svg)

Look at Panel B above for an illustrative 32-layer model (`d_head = 128`) at 128K context length:

$$
\mathrm{KV\ bytes} = 2 \times L \times H_{\mathrm{kv}} \times d_{\mathrm{head}} \times T \times b \times B
$$

where $L$ is the number of layers, $H_{\mathrm{kv}}$ is the number of key/value heads, $d_{\mathrm{head}}$ is per-head dimension, $T$ is sequence length, $b$ is bytes per element (`2` for FP16/BF16, `1` for FP8), and $B$ is batch size (divide by $1024^3$ for **GiB**).

- **Classic Multi-Head Attention (32 KV heads, FP16):** $2 \times 32 \times 32 \times 128 \times 131{,}072 \times 2 \text{ bytes} = \mathbf{64\text{ GiB}}$ for *one single request*!
- **[Grouped-Query Attention (GQA)](https://arxiv.org/abs/2305.13245) (8 shared KV heads, FP16):** drops 4× to **16 GiB**.
- **GQA + FP8 KV Cache:** drops 8× to **8 GiB**.
- **[Multi-Head Latent Attention (MLA)](https://arxiv.org/abs/2405.04434)** (DeepSeek-V2/V3): compresses keys and values into a compact shared latent vector before caching, cutting KV memory even further without losing multi-head expressiveness.

Explore the full hardware roofline, PagedAttention, RadixAttention, quantization, and disaggregated serving in [LLM Inference Optimization](../05-production/llm-inference-optimization.md).

---

## 4. Hands-On: Run a Real Micro-Transformer & Prove KV-Cache Equivalence

Rather than staring at equations, run our pure-Python + NumPy decoder-only Transformer in [`400-ai-ml/examples/micro_transformer_lab.py`](../examples/micro_transformer_lab.py). It implements **real BPE merges**, **RMSNorm**, **causal masked attention**, **SwiGLU FFN**, **residual streams**, **temperature/top-p sampling**, and proves numerically that **cached single-token decode matches full-sequence recomputation to $10^{-10}$**.

Run the lab and its 6 unit tests from the vault root (Python 3.10+ with NumPy):

```sh
python3 400-ai-ml/examples/micro_transformer_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_micro_transformer_lab.py' -v
```

Expected output confirms:
- BPE learns shared subword merges on `"return"` / `"returns"` / `"returned"` and segments held-out `"nonreturnable"` into subword pieces.
- Causal attention strictly zeros all upper-triangular future entries and every row sums to `1.0`.
- Step-4 decode using the 3-token KV cache + `[4]` matches a fresh `[1, 2, 3, 4]` forward pass with `max abs diff <= 1e-10`.

---

## 5. How Models Are Trained: Pretraining to RLVR / GRPO

Every capable assistant passes through distinct training stages—each optimizing a different objective:

```mermaid
flowchart LR
    P["1. Pretraining<br/>Next-token cross-entropy<br/>on trillions of tokens"] --> S["2. Supervised Fine-Tuning (SFT)<br/>Curated instruction, code,<br/>tool-use & refusal demos"]
    S --> A["3. Preference Alignment<br/>RLHF (Reward Model + PPO)<br/>or DPO (paired preferences)"]
    A --> R["4. Reasoning RL (RLVR / GRPO)<br/>Programmatic verifiers:<br/>unit tests, math & SQL checks"]
```

**How to read this diagram:** Boxes represent sequential training stages starting from random weights (`1`) to a frontier reasoning assistant (`4`). Arrows mean the output checkpoint of one stage initializes the next stage (real labs often iterate between SFT, preference alignment, and RLVR across multiple rounds).

1. **[Pretraining](../ai-glossary.md#pretraining):** Models the joint probability of a token sequence autoregressively and minimizes the **average negative log-likelihood** ([cross-entropy loss](../ai-glossary.md#cross-entropy-loss)) across trillions of web, book, and code tokens:

   $$
   p_\theta(x_1, \dots, x_T) = \prod_{t=1}^{T} p_\theta(x_t \mid x_{<t}), \qquad
   \mathcal{L}(\theta) = -\frac{1}{T}\sum_{t=1}^{T}\log p_\theta(x_t \mid x_{<t})
   $$

   Because all target tokens in a training document are known, the causal mask allows computing loss across all $T$ positions **in parallel** in one forward pass. Scaling research ([Hoffmann et al. / Chinchilla, 2022](https://arxiv.org/abs/2203.15556)) showed compute-optimal training balances parameter count against token count (~20 tokens per parameter), while modern serving-focused models deliberately **over-train** smaller checkpoints on far more tokens to make inference cheaper.
2. **[Supervised Fine-Tuning (SFT)](../ai-glossary.md#sft-supervised-fine-tuning):** A raw pretrained checkpoint might continue a question with another question. SFT trains on curated `(prompt, ideal_response)` examples (computing loss on assistant tokens) to teach dialogue structure, tool calls, coding discipline, and safe refusals.
3. **Preference Alignment ([RLHF](../ai-glossary.md#rlhf-reinforcement-learning-from-human-feedback) & [DPO](../ai-glossary.md#dpo-direct-preference-optimization)):** Classic RLHF ([Ouyang et al., 2022](https://arxiv.org/abs/2203.02155)) trains a reward model on human rankings and optimizes the LLM with PPO + a KL penalty. **DPO** ([Rafailov et al., 2023](https://arxiv.org/abs/2305.18290)) learns directly from `(chosen, rejected)` pairs relative to a frozen reference model without a separate reward network.
4. **[RLVR](../ai-glossary.md#rlvr-reinforcement-learning-with-verifiable-rewards) & [GRPO](../ai-glossary.md#grpo-group-relative-policy-optimization) (Modern Reasoning Post-Training):** Instead of relying solely on subjective human or neural reward scores, **RLVR** scores model rollouts using deterministic, programmatic verifiers (Python unit tests, math equivalence parsers, compilers, SQL engines). **GRPO** ([Shao et al., 2024](https://arxiv.org/abs/2402.03300)) removes PPO's separate critic network—substantially cutting training memory—by generating a group of $G$ candidate solutions per prompt and reinforcing completions that beat the group's average verified reward. Deterministic verifiers reduce subjective reward bias, though models can still **reward-hack weak verifiers** (hardcoding test cases or exploiting spec loopholes; see [Anthropic's training interventions research](https://alignment.anthropic.com/training/interventions/)). See [Reasoning Models Guide](../03-advanced/reasoning-models-guide.md) and [Fine-Tuning Guide](../05-production/ai-fine-tuning-guide.md).

---

## Where This Breaks (Verification Boundaries)

- **Next-token likelihood ≠ ground truth:** Pretraining and preference alignment optimize predictive and reward objectives over training corpora; they do not give the model live access to your database, current prices, or today's code changes. Use [RAG](../02-core-skills/retrieval-and-rag-foundations.md) and [verified tools](../03-advanced/structured-outputs-tools.md) for authoritative external state.
- **`temperature = 0` is neither truthfulness nor bit-exact determinism:** Greedy decoding repeats the highest-logit mistake every time, and remote multi-tenant GPU batching can still introduce tiny floating-point nondeterminism.
- **Architectural diversity:** While decoder-only Transformers dominate modern LLMs, hybrid state-space/recurrent layers (such as Mamba/Jamba hybrids) and diffusion-based media models also exist. Closed-model internals are never guaranteed to match open-weight reference diagrams identically.
- **Micro-Transformer scope:** `micro_transformer_lab.py` uses random initialized weights (`d_model=4`, single layer, single head, no RoPE) to make tensor shapes and KV-cache equivalence inspectable in 0.02 seconds—it is a mechanistic proof, not a trained language model.

---

## Check Your Understanding

<details>
<summary>1. Why is the statement "a Transformer processes everything in parallel" only half true?</summary>

During **training** and inference **prefill**, all known input tokens run in parallel across GPU cores with a causal mask. During **autoregressive decode**, however, token $t+1$ depends on whichever token was sampled at step $t$, making generation inherently sequential one token at a time (mitigated—not eliminated—by speculative decoding).
</details>

<details>
<summary>2. In an autoregressive decode loop, why must the newly sampled token ID go directly into the Token Embedding Table instead of being converted back to text and re-tokenized?</summary>

The sampler already produces an exact integer vocabulary ID. Converting it to text and re-running BPE over the concatenated string could merge the new characters with the previous token into a different subword ID, invalidating the already-computed [KV cache](../ai-glossary.md#kv-cache) alignment.
</details>

<details>
<summary>3. An open-weight MoE model has 37B active parameters and 671B total parameters. Can you run it in FP16 on a single 80 GB GPU because only 37B parameters are active per token?</summary>

No. Active parameters determine compute per token, but **all 671B expert weights** must remain addressable in memory (plus KV cache and activations) because different tokens route to different experts—requiring roughly 1.3 TB in FP16 or multi-GPU FP8/INT4 clusters.
</details>

<details>
<summary>4. What problem does RLVR + GRPO solve compared to pure RLHF, and what failure mode remains?</summary>

RLHF depends on subjective human labels and a neural reward model that can reward persuasive-sounding wrong answers, and PPO maintains a separate value/critic network (adding substantial training memory). RLVR scores rollouts with programmatic verifiers (unit tests, math checkers) and GRPO estimates baselines from a group of $G$ sampled completions without a separate critic. However, RLVR is **not unhackable**: if a test suite or verifier is weak, a model can still learn to hardcode test expectations or exploit spec loopholes rather than solve the real task.
</details>

---

## Sources and Further Reading

- [Vaswani et al. — Attention Is All You Need (2017)](https://arxiv.org/abs/1706.03762): Original Transformer paper introducing scaled dot-product and multi-head attention.
- [Jay Alammar — The Illustrated Transformer](https://jalammar.github.io/illustrated-transformer/): Canonical visual companion walking through Q, K, V matrices and multi-head outputs.
- [Andrej Karpathy — Let's Build GPT: From Scratch, in Code, Spelled Out](https://karpathy.ai/zero-to-hero.html): Best end-to-end coding walkthrough turning these exact concepts into a working PyTorch Transformer.
- [Sennrich, Haddow, Birch (2016)](https://arxiv.org/abs/1508.07909): Foundational subword BPE paper.
- Modern architectural pillars: [RMSNorm (arXiv:1910.07467)](https://arxiv.org/abs/1910.07467), [SwiGLU (arXiv:2002.05202)](https://arxiv.org/abs/2002.05202), [RoPE (arXiv:2104.09864)](https://arxiv.org/abs/2104.09864), [FlashAttention (arXiv:2205.14135)](https://arxiv.org/abs/2205.14135), [GQA (arXiv:2305.13245)](https://arxiv.org/abs/2305.13245), [DeepSeek-V2 MLA (arXiv:2405.04434)](https://arxiv.org/abs/2405.04434).
- Training & post-training: [Chinchilla Scaling (arXiv:2203.15556)](https://arxiv.org/abs/2203.15556), [InstructGPT RLHF (arXiv:2203.02155)](https://arxiv.org/abs/2203.02155), [DPO (arXiv:2305.18290)](https://arxiv.org/abs/2305.18290), [DeepSeekMath GRPO (arXiv:2402.03300)](https://arxiv.org/abs/2402.03300).
- Continue to [Choosing a Model](models-landscape.md), [AI API Integration](../02-core-skills/ai-api-integration.md), and [LLM Inference Optimization](../05-production/llm-inference-optimization.md).
