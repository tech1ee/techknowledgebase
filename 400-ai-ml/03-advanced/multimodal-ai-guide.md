---
title: "Multimodal AI: Vision, Audio, Video, Generation, and Grounded Perception"
created: 2026-07-25
created_basis: first_git_commit
modified: 2026-12-26
type: guide
status: published
lang: en
sources_checked: 2026-12-26
tags:
  - topic/ai-ml
  - type/guide
  - level/intermediate
reading_time: 30
difficulty: 6
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../02-core-skills/ai-api-integration.md"
related:
  - "../01-foundations/models-landscape.md"
  - "../06-specialized/ai-data-preparation.md"
  - "../07-tutorials/tutorial-document-qa.md"
  - "../06-specialized/mobile-ai-ml-guide.md"
primary_sources:
  - title: "Radford et al. — CLIP (Contrastive Language-Image Pretraining)"
    url: https://arxiv.org/abs/2103.00020
    accessed: 2026-12-26
  - title: "Liu et al. — LLaVA (Visual Instruction Tuning)"
    url: https://arxiv.org/abs/2304.08485
    accessed: 2026-12-26
  - title: "Radford et al. — Whisper (Robust Speech Recognition)"
    url: https://arxiv.org/abs/2212.04356
    accessed: 2026-12-26
  - title: "Rombach et al. — Latent Diffusion Models & Lipman et al. — Flow Matching"
    url: https://arxiv.org/abs/2210.02747
    accessed: 2026-12-26
  - title: "OpenAI — Images, Audio & Realtime Guides"
    url: https://developers.openai.com/api/docs/guides/images-vision
    accessed: 2026-12-26
  - title: "Anthropic — Vision & Computer Use Documentation"
    url: https://platform.claude.com/docs/en/build-with-claude/vision
    accessed: 2026-12-26
  - title: "Google — Gemini Video & Multimodal Documentation"
    url: https://ai.google.dev/gemini-api/docs/video-understanding
    accessed: 2026-12-26
---

# Multimodal AI: Vision, Audio, Video, Generation, and Grounded Perception

**[Multimodal models](../ai-glossary.md#multimodal-model)** process and generate more than text—images, PDF pages, spoken audio, video streams, and live UI screenshots—either by projecting modality encoders (such as a Vision Transformer) into the LLM token stream or via native omni tokenization. The hardest engineering work is rarely calling the API; it is **preserving exact evidence across preprocessing** (crops, pixel coordinates, audio sample rates, video timestamps) and separating **perception** from **generation**.

Read [How an LLM Works](../01-foundations/llm-fundamentals.md) and [Embeddings Complete Guide](../02-core-skills/embeddings-complete-guide.md) first.

---

## 1. Core Architectures Across Modalities

- **Dual encoders ([CLIP](https://arxiv.org/abs/2103.00020) / SigLIP):** Map images and text into one shared embedding space using symmetric contrastive loss ($\mathcal{L}_i = -\log \frac{\exp(s(v_i, t_i)/\tau)}{\sum_j \exp(s(v_i, t_j)/\tau)}$) for cross-modal retrieval and zero-shot classification.
- **Vision-Language Models (VLMs — [LLaVA](https://arxiv.org/abs/2304.08485), AnyRes / dynamic tiling):** Split high-resolution images into patches or dynamic aspect-preserving tiles, encode them via a Vision Transformer (ViT), and project visual tokens into the LLM context so text and visual regions attend jointly.
- **Cascaded vs Native Omni Audio:** **Cascaded voice** chains STT → text LLM → TTS (transparent transcripts, easy deterministic guardrails, higher turn latency). **Native speech-to-speech** models process audio tokens end-to-end (preserving tone/prosody and slashing turn latency, requiring dedicated barge-in cancellation and short-lived WebRTC/WebSocket session tokens minted by a trusted backend).
- **Generative Media (Diffusion, DiT & Flow Matching):** Modern image and video generators evolved from U-Net [Latent Diffusion](https://arxiv.org/abs/2112.10752) to **Diffusion Transformers (DiT)** and **[Flow Matching](https://arxiv.org/abs/2210.02747)** transporting noise smoothly along learned vector fields. Always run media generation via async job IDs + idempotency keys, and inspect lifecycle notices (e.g., DALL-E 2/3 shut down May 12, 2026; OpenAI Sora 2 Videos API shut down Sept 24, 2026; `whisper-1` scheduled for shutdown Feb 26, 2027 in favor of `gpt-transcribe`—verify [OpenAI Deprecations](https://developers.openai.com/api/docs/deprecations)).

---

## 2. Preserving Evidence Across Crops, Audio Rates & Video Sampling

Preprocessing silently destroys evidence unless you track a canonical **transformation manifest** (original hash + crop/resize + timestamps + model revision):

```mermaid
flowchart LR
    O["Original media + SHA-256"] --> T["Recorded transform manifest (crop / rate / fps)"]
    T --> M["Multimodal model / OCR / ASR"]
    M --> P["Proposed answer + box / timestamp"]
    P --> V["Map coordinates back & validate"]
    O --> V
    T --> V
    V --> A["Grounded output or explicit uncertainty"]
```

**How to read this diagram:** Any bounding box or timestamp emitted by the model lives in the *processed* coordinate space (`T`); mapping back through `T` to `O` ensures citations highlight the true pixel region or video second in the original file.

Three quantitative traps to check every time:
1. **Image crops & aspect ratios:** Cropping `(200, 100)→(1000, 700)` and resizing `800×600 → 400×300` requires applying both the `2×` scale **and** the `(+200, +100)` offset to map model boxes back to original pixels!
2. **Audio PCM duration & WER:** Uncompressed PCM duration is `frames / sample_rate` (a stereo frame holds 2 channels; rewriting a WAV header from `48 kHz` to `16 kHz` without true resampling breaks pitch and duration!). Word Error Rate is $\mathrm{WER} = \frac{S + D + I}{N}$ (can exceed 100% with heavy insertions; always grade critical names, amounts, and negations separately).
3. **Video frame-sampling blind spots:** Sampling at 1 fps (e.g., frames at `0.0s` and `1.0s`) misses a 500 ms warning flash at `0.5s`—for interval $\Delta$ and event duration $d$, uniform random-phase detection probability is roughly $\min(1, d / \Delta)$. Never report *"no event occurred"* when you only inspected sparse frames! Use decoder presentation timestamps for variable-frame-rate video.

### Run the Offline Multimodal Evidence Contract Lab

Verify coordinate back-projection, sparse frame-sampling blind spots, stereo PCM validation, and manifest-based cache keys locally via [`400-ai-ml/examples/multimodal_evidence_lab.py`](../examples/multimodal_evidence_lab.py):

```sh
python3 400-ai-ml/examples/multimodal_evidence_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_multimodal_evidence_lab.py' -v
```

---

## 3. Computer Use & Security Boundaries

GUI **computer-use agents** ([Anthropic Computer Use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool)) observe screenshots and emit scaled `(x, y)` click/type proposals. Because UI state can shift between screenshot and click—and screenshots/webpages can contain **visual prompt injections**—always prefer typed APIs/MCP when available, run GUI agents inside isolated sandboxes/VMs, re-observe postconditions after clicks, and gate irreversible actions behind explicit human approval ([Securing AI Applications](../05-production/ai-security-safety.md)).

---

## Where This Breaks

- **Decompression bombs & SSRF on media URLs:** Always bound decoded pixel dimensions and memory (not just compressed upload bytes) and block private/metadata IP redirects when fetching remote images.
- **Treating generated images as factual evidence:** A generated illustration explains a concept under a brief; it never proves a real-world event occurred.
- **Leaking keys in realtime voice clients:** Never embed static provider API keys inside browser/mobile apps—mint short-lived scoped tokens from your backend.

---

## Check Your Understanding

<details>
<summary>1. A video pipeline samples 1 frame per second and sees nothing unusual at t=0s and t=1s. Can it truthfully tell the user no warning LED flashed?</summary>

No. Sparse sampling never observed the interval between `0s` and `1s`. The honest statement is that no flash appeared in the sampled frames; short events require denser or adaptive inspection.

</details>

<details>
<summary>2. Why can a speech recognizer achieve 3% average WER and still cause severe production incidents?</summary>

If the 3% errors fall on critical entities—account numbers, medication dosages, decimal prices, or `"not"` negations—the downstream decision fails despite an impressive headline WER. Always evaluate critical fields separately.

</details>

---

## Sources and Further Reading

- **[CLIP (2021)](https://arxiv.org/abs/2103.00020), [LLaVA (2023)](https://arxiv.org/abs/2304.08485), [Whisper (2022)](https://arxiv.org/abs/2212.04356), & [Flow Matching (2022)](https://arxiv.org/abs/2210.02747):** Foundational papers across vision-language, speech, and generative media.
- **[OpenAI Vision & Audio](https://developers.openai.com/api/docs/guides/images-vision), [Anthropic Vision](https://platform.claude.com/docs/en/build-with-claude/vision), & [Google Gemini Video](https://ai.google.dev/gemini-api/docs/video-understanding):** Current input contracts, resolution rules, and video sampling modes.
- **Next in this curriculum:** Practice page-level document grounding in [Tutorial: Document Q&A](../07-tutorials/tutorial-document-qa.md) or on-device multimodal constraints in [Mobile AI & ML Guide](../06-specialized/mobile-ai-ml-guide.md).
