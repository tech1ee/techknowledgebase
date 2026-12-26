---
title: "LLM Inference Optimization: Roofline Physics, Paged/RadixAttention, FP4, EAGLE-3, and Disaggregation"
tags:
  - topic/ai-ml
  - inference
  - performance
  - quantization
  - type/concept
  - level/advanced
category: ai-ml
created: 2025-01-15
modified: 2026-12-26
reading_time: 30
difficulty: 8
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
related:
  - "../05-production/local-llms-self-hosting.md"
  - "../05-production/ai-cost-optimization.md"
  - "../05-production/ai-devops-deployment.md"
  - "../../300-systems/devops/devops-overview.md"
primary_sources:
  - title: "Kwon et al. — Efficient Memory Management for Large Language Model Serving with PagedAttention (vLLM)"
    url: https://arxiv.org/abs/2309.06180
    accessed: 2026-12-26
  - title: "Dao et al. — FlashAttention: Fast and Memory-Efficient Exact Attention"
    url: https://arxiv.org/abs/2205.14135
    accessed: 2026-12-26
  - title: "Ainslie et al. — GQA: Training Generalized Multi-Query Transformer Models"
    url: https://arxiv.org/abs/2305.13245
    accessed: 2026-12-26
  - title: "Leviathan, Kalman, Matias — Fast Inference from Transformers via Speculative Decoding"
    url: https://arxiv.org/abs/2211.17192
    accessed: 2026-12-26
  - title: "vLLM — Optimization & Prefix Caching Documentation"
    url: https://docs.vllm.ai/en/latest/configuration/optimization/
    accessed: 2026-12-26
  - title: "SGLang — Serving & RadixAttention Documentation"
    url: https://docs.sglang.ai/advanced_features/hyperparameter_tuning.html
    accessed: 2026-12-26
status: published
type: concept
lang: en
sources_checked: 2026-12-26
---

# LLM Inference Optimization: Roofline Physics, Paged/RadixAttention, FP4, EAGLE-3, and Disaggregation

Serving an [LLM](../ai-glossary.md#llm-large-language-model) fast and cheaply for hundreds of concurrent users comes down to **hardware physics**: moving gigabytes of weights and **[KV cache](../ai-glossary.md#kv-cache)** tensors out of GPU **[HBM](../ai-glossary.md#hbm-high-bandwidth-memory)** fast enough to keep Tensor Cores busy without blowing through VRAM limits. A model that looks fast for 1 user can stall or crash with Out-Of-Memory (OOM) at 50 users once long conversations pile up.

Read [How an LLM Works](../01-foundations/llm-fundamentals.md) first for Transformer layers and KV-cache math; read [Local LLMs & Self-Hosting](local-llms-self-hosting.md) alongside this chapter when sizing real machines.

![LLM Inference Roofline & Modern Disaggregated Serving Architecture](../figures/inference-roofline-and-serving.svg)

---

## 1. The GPU Roofline Model: Why Prefill and Decode Behave Differently

Every LLM request runs through two physically distinct phases ([Roofline Model](../ai-glossary.md#roofline-model-arithmetic-intensity)):

1. **[Prefill](../ai-glossary.md#prefill) (prompt processing):** Processes all $T$ prompt tokens in parallel. Arithmetic intensity (FLOPs per byte moved from HBM) sits high above the GPU's ridge point (~299 FLOP/byte on an illustrative 1,000 TFLOP/s, 3.35 TB/s accelerator in Panel A above), making prefill **compute-bound**. Prefill dominates **[TTFT](../ai-glossary.md#latency-ttft-vs-itl--tpot)** (Time to First Token).
2. **[Decode](../ai-glossary.md#decode-decode-phase) (token-by-token generation):** At batch size $B = 1$, generating 1 token still reads **every weight matrix and every cached $K, V$ entry** from HBM to do just one matrix-vector multiply. Arithmetic intensity sits far below the ridge point, making low-batch decode **memory-bandwidth-bound**. Decode dominates **ITL / TPOT**:

$$
\mathrm{TPOT} = \frac{t_{\mathrm{last}} - t_{\mathrm{first}}}{N - 1} \qquad (N > 1)
$$

*(Never confuse throughput with per-user latency! Compare **goodput under explicit p95 TTFT and ITL SLOs** alongside cost per completed task.)*

---

## 2. Exact Memory Accounting & Paged / Radix KV Management

For $P$ parameters stored at $b$ bits each, theoretical weight payload is $P b / 8$ bytes (e.g., 70B parameters at 4-bit = 35 billion bytes ≈ **32.60 GiB** before scales, unquantized layers, and workspaces). For standard attention, per-batch KV-cache payload is:

$$
M_{\mathrm{KV}} = 2 L H_{\mathrm{kv}} d_h s \sum_i T_i
$$

where $L$ is layer count, $H_{\mathrm{kv}}$ is **KV heads** (not query heads under [GQA](../ai-glossary.md#gqa-grouped-query-attention), [Ainslie et al., 2023](https://arxiv.org/abs/2305.13245)), $d_h$ is head dimension, and $s$ is bytes per element. Note that for **[MoE](../ai-glossary.md#moe-mixture-of-experts)** models, **active parameters** determine FLOPs per token while **total parameters** determine VRAM needed to hold resident experts.

Two breakthroughs eliminated naive contiguous KV-cache fragmentation:
- **[PagedAttention](../ai-glossary.md#pagedattention) (vLLM, [Kwon et al., 2023](https://arxiv.org/abs/2309.06180)):** Splits each sequence's KV cache into fixed-size non-contiguous pages mapped through a block table—eliminating reserved-max-length waste and allowing copy-on-write sharing of common prefixes.
- **[RadixAttention](../ai-glossary.md#radixattention) (SGLang):** Indexes KV cache blocks inside a compressed radix tree (prefix trie) with LRU eviction, automatically reusing shared prefixes across multi-turn agent loops, few-shot prompts, and parallel branches ([SGLang docs](https://docs.sglang.ai/advanced_features/hyperparameter_tuning.html)).

**FlashAttention ([Dao et al., 2022](https://arxiv.org/abs/2205.14135)):** Tiles exact attention inside on-chip SRAM with online softmax so the $T \times T$ score matrix never touches HBM. Remember: FlashAttention reduces memory traffic while dense attention remains $O(T^2)$ FLOPs—it does *not* by itself give a 4K-trained model 1M usable context!

---

## 3. Continuous Batching, Chunked Prefill & Disaggregated Serving

- **[Continuous batching](../ai-glossary.md#continuous-batching):** Inserts new requests and retires finished requests at every single decode iteration instead of waiting for the longest sequence in a static batch.
- **Chunked prefill:** Splits huge 50K-token prompts into bounded token slices (`max_num_batched_tokens` in [vLLM](https://docs.vllm.ai/en/latest/configuration/optimization/)) interleaved with decode steps so one giant prompt does not freeze streaming for 30 other users.
- **[Disaggregated Prefill / Decode](../ai-glossary.md#disaggregated-prefilldecode) (Panel B above):** Separates compute-bound Prefill GPUs from bandwidth-bound Decode GPUs so TTFT and ITL scale independently. Production stacks such as **NVIDIA Dynamo** (KV-aware smart routing + SLO planner) and **NIXL** (low-latency KV transfer over NVLink / RDMA) stream computed KV pages directly from Prefill workers to Decode workers without stalling either pool.

---

## 4. Quantization (FP8, NVFP4, MXFP4) & Speculative Decoding (EAGLE-3 / MTP)

### Quantization Shrinks Memory Traffic
Weight-only quantization (GPTQ, AWQ, GGUF `Q4_K_M`), FP8 weight+activation execution, and FP8 KV-cache quantization directly reduce HBM bytes moved per decode step. On modern 4-bit accelerators (e.g., Blackwell), two block-scaled **E2M1** floating-point formats lead:
- **NVFP4 (NVIDIA native):** 16-element micro-blocks with FP8 (`E4M3`) per-block scale + per-tensor scale (~4.5 bits/value) for higher accuracy retention on NVIDIA Tensor Cores.
- **MXFP4 (Open Compute Project open standard):** 32-element blocks with power-of-two `E8M0` scale (~4.25 bits/value) for cross-vendor hardware portability.

Always evaluate quantized checkpoints on **real task accuracy, long-context retrieval, and tool-call JSON fidelity**—small average perplexity shifts can still hide regressions in coding or arithmetic!

### Speculative Decoding & EAGLE-3
**[Speculative decoding](../ai-glossary.md#speculative-decoding)** ([Leviathan et al., 2022](https://arxiv.org/abs/2211.17192)) drafts $k$ candidate tokens cheaply and lets the large target model verify all $k$ in **one parallel forward pass** (boosting decode arithmetic intensity!). For one token with target probability $p$ and draft probability $q$, accepting with probability $\min(1, p(x)/q(x))$ and resampling rejected tokens from the normalized positive residual $\max(p(x) - q(x), 0)$ preserves the **exact target distribution**.

Modern serving engines (vLLM, SGLang) increasingly pair target models with **EAGLE-3** (direct token prediction fusing multi-layer features without rigid feature-matching bottlenecks) or native **Multi-Token Prediction (MTP)** heads trained directly into the model, achieving strong latency speedups without managing a separate standalone draft model.

---

## 5. Run the Exact Inference Accounting Lab

Verify weight payload math, GQA vs MHA KV-cache sizing, paged block allocation waste, exact speculative rejection correction across 225 probability pairs, and TTFT/TPOT formulas locally via [`400-ai-ml/examples/inference_accounting_lab.py`](../examples/inference_accounting_lab.py):

```sh
python3 400-ai-ml/examples/inference_accounting_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_inference_accounting_lab.py' -v
```

---

## 6. Choosing an Inference Engine & Parallelism Strategy

| Engine | Primary Strength | Operational Check |
|---|---|---|
| **[vLLM](https://docs.vllm.ai/en/latest/configuration/optimization/)** | Broad model coverage, PagedAttention, chunked prefill, OpenAI-compatible server | Verify exact model + quantization + grammar backend (`XGrammar`/`llguidance`) |
| **[SGLang](https://docs.sglang.ai/advanced_features/hyperparameter_tuning.html)** | RadixAttention automatic prefix-tree reuse, fast structured outputs & agent loops | Benchmark on real prefix sharing + output length mix |
| **[TensorRT-LLM](https://nvidia.github.io/TensorRT-LLM/overview.html)** | Deep NVIDIA Tensor Core & NVFP4/FP8 kernel optimization | Check engine build lifecycle and model support matrix |
| **[llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)** / **[MLX LM](https://github.com/ml-explore/mlx-lm)** | Local GGUF CPU/GPU hybrid and Apple Silicon Unified Memory serving | Measure sustained thermal/bandwidth behavior under long contexts |

*(Note: Hugging Face's legacy Text Generation Inference (TGI) entered maintenance mode—evaluate vLLM, SGLang, or TensorRT-LLM for new deployments.)*

Choose parallelism by bottleneck: **Data Parallelism (DP)** multiplies throughput by replicating models; **Tensor Parallelism (TP)** splits layers across fast NVLink GPUs to cut single-request latency and fit huge weights; **Expert Parallelism (EP)** distributes MoE experts; **Pipeline Parallelism (PP)** splits layers across slower links at the cost of pipeline bubbles. Always benchmark using **open-loop arrival-rate sweeps** (not closed-loop sequential scripts that hide queueing collapse!).

---

## Where This Breaks

- **Weight payload ≠ total GPU RAM:** A 32.6 GiB 4-bit weight file will OOM on a 40 GB GPU once KV cache, activation buffers, CUDA graphs, and concurrent requests are added.
- **Cross-tenant prefix-cache timing leaks:** Sharing KV prefix blocks across untrusted tenants leaks prefix existence via TTFT timing unless isolated by server-controlled cache salts or tenant partitions ([Securing AI Applications](ai-security-safety.md)).
- **Speculative decoding under high batch load:** Once batch size pushes decode near the compute-bound ridge, extra draft verification tokens compete for FLOPs and can slow total throughput instead of speeding it up.

---

## Check Your Understanding

<details>
<summary>1. Why does low-batch LLM decode sit in the memory-bandwidth-bound region of the GPU roofline?</summary>

Generating one token per active sequence reads every weight tensor and all past KV-cache entries from HBM to perform relatively few multiply-adds (very low FLOPs per byte moved), leaving Tensor Cores waiting on HBM bandwidth.

</details>

<details>
<summary>2. Why does exact speculative decoding resample rejected tokens from max(p(x) - q(x), 0) instead of simply resampling from p(x)?</summary>

Tokens where $q(x) > p(x)$ were already accepted at their full target probability mass $p(x)$. Resampling from $p$ would give them extra probability mass and distort the distribution; sampling from the normalized positive residual $\max(p - q, 0)$ recovers the exact target distribution $p$.

</details>

<details>
<summary>3. How do NVFP4 and MXFP4 differ?</summary>

Both are block-scaled 4-bit floating-point (`E2M1`) formats: **NVFP4** uses 16-element blocks with FP8 (`E4M3`) scales + a per-tensor scale (~4.5 bits/value) tailored to NVIDIA Blackwell Tensor Cores, whereas **MXFP4** is an Open Compute Project open standard using 32-element blocks with `E8M0` power-of-two scales (~4.25 bits/value) for cross-vendor portability.

</details>

---

## Sources and Further Reading

- **[PagedAttention (2023)](https://arxiv.org/abs/2309.06180), [FlashAttention (2022)](https://arxiv.org/abs/2205.14135), [GQA (2023)](https://arxiv.org/abs/2305.13245), & [Speculative Decoding (2022)](https://arxiv.org/abs/2211.17192):** Foundational papers behind modern serving engines.
- **[vLLM Optimization](https://docs.vllm.ai/en/latest/configuration/optimization/) & [SGLang Tuning](https://docs.sglang.ai/advanced_features/hyperparameter_tuning.html):** Current serving architecture, prefix caching, and benchmark tooling.
- **Next in this curriculum:** Apply hardware sizing in [Local LLMs & Self-Hosting](local-llms-self-hosting.md) and deploy GPU pools with Kubernetes DRA in [Delivering AI Services](ai-devops-deployment.md).
