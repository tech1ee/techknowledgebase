---
title: "Embeddings: Geometry, Dense vs Sparse vs Multi-Vector Retrieval, and Compression"
created: 2026-07-25
created_basis: first_git_commit
modified: 2026-12-26
sources_checked: 2026-12-26
lang: en
type: guide
status: published
difficulty: 5
tags:
  - topic/ai-ml
  - type/guide
  - level/intermediate
prerequisites:
  - "../01-foundations/math-and-neural-intuition.md"
  - "../02-core-skills/retrieval-and-rag-foundations.md"
related:
  - "../02-core-skills/vector-databases-guide.md"
  - "../02-core-skills/rag-advanced-techniques.md"
  - "../../300-systems/databases/aiml-databases-complete.md"
  - "../01-foundations/ai-evaluation-foundations.md"
primary_sources:
  - title: "Reimers & Gurevych — Sentence-BERT (Siamese BERT-Networks)"
    url: https://arxiv.org/abs/1908.10084
    accessed: 2026-12-26
  - title: "Khattab & Zaharia — ColBERT (Late Interaction & MaxSim)"
    url: https://arxiv.org/abs/2004.12832
    accessed: 2026-12-26
  - title: "Formal et al. — SPLADE (Sparse Lexical and Expansion Model)"
    url: https://arxiv.org/abs/2107.05720
    accessed: 2026-12-26
  - title: "Kusupati et al. — Matryoshka Representation Learning"
    url: https://arxiv.org/abs/2205.13147
    accessed: 2026-12-26
  - title: "Günther et al. — Late Chunking: Contextual Chunk Embeddings"
    url: https://arxiv.org/abs/2409.04701
    accessed: 2026-12-26
  - title: "Muennighoff et al. — MTEB (Massive Text Embedding Benchmark)"
    url: https://arxiv.org/abs/2210.07316
    accessed: 2026-12-26
  - title: "OpenAI — Embeddings Guide"
    url: https://developers.openai.com/api/docs/guides/embeddings
    accessed: 2026-12-26
---

# Embeddings: Geometry, Dense vs Sparse vs Multi-Vector Retrieval, and Compression

An **[embedding](../ai-glossary.md#embedding)** turns a piece of text, code, image, or audio into a fixed-length list of numbers (a **[vector](../ai-glossary.md#vector)**) so a computer can measure similarity geometrically instead of matching exact characters. When a user searches for `"money back"` or `"database schema upgrade"`, literal keyword search misses documents saying `"return policy"` or `"run migrations"`—a well-trained embedding model maps both phrases into nearby directions in vector space.

By the end of this chapter you will understand similarity metrics (dot product vs cosine vs L2), contrastive training, modern retrieval families (**bi-encoders**, **cross-encoders**, **learned sparse SPLADE**, and **multi-vector ColBERT/MaxSim**), **Matryoshka** shortening, quantization memory math, and safe model migration.

---

## 1. Coordinates Are Learned Features, Not Human Dictionary Axes

A real embedding has hundreds or thousands of coordinates (commonly `768`, `1,024`, `1,536`, or `3,072`). Individual coordinates rarely correspond to human labels like *"refund"* or *"urgency"*; meaning is distributed across directions. If you apply an orthogonal rotation to every vector in an index, every coordinate changes, yet all pairwise angles and Euclidean distances—and therefore every search ranking—stay identical.

Also distinguish **token embeddings** inside a decoder-only LLM ([How an LLM Works](../01-foundations/llm-fundamentals.md)) from **retrieval embeddings**: token embeddings help the Transformer predict the next token, whereas retrieval encoders are trained explicitly with contrastive objectives so whole queries land near relevant passages.

---

## 2. Similarity Metrics & Why Dot Product Can Disagree with Cosine

For vectors $a, b \in \mathbb{R}^d$, the **[dot product](../ai-glossary.md#dot-product)** and L2 norm are:

$$
a \cdot b = \sum_{i=1}^{d} a_i b_i, \qquad
\lVert a \rVert_2 = \sqrt{\sum_{i=1}^{d} a_i^2}
$$

**[Cosine similarity](../ai-glossary.md#cosine-similarity)** strips out vector length by dividing by both norms:

$$
\cos(a, b) = \frac{a \cdot b}{\lVert a \rVert_2 \thinspace \lVert b \rVert_2} \in [-1, 1]
$$

For **unit-normalized** vectors ($\lVert u \rVert_2 = \lVert v \rVert_2 = 1$), squared Euclidean distance satisfies $\lVert u - v \rVert_2^2 = 2 - 2(u \cdot v)$, so maximizing dot product, maximizing cosine, and minimizing L2 produce the exact same nearest-neighbor order. When vectors are *not* unit-normalized, raw dot product rewards larger vector norms and can invert the cosine ranking:

![Mathematical Intuition: Dot Product vs Cosine Similarity & Softmax Temperature](../figures/vector-dot-cosine-geometry.svg)

### Run the Exact Geometry & Rotation Lab

Run [`400-ai-ml/examples/embedding_geometry.py`](../examples/embedding_geometry.py) and its unit tests from the vault root (pure Python standard library):

```sh
python3 400-ai-ml/examples/embedding_geometry.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_embedding_geometry.py' -v
```

With query `(1, 0)`, `aligned = (0.9, 0)` wins on cosine (`1.0` vs `0.7071`), while `large_norm = (100, 100)` wins on raw dot product (`100` vs `0.9`). The tests also confirm rotation invariance, zero-vector rejection, and strict dimension checking.

**Crucial caveat:** Cosine `-1.0` does **not** mean "antonym." An embedding encoder often places `"refund approved"` and `"refund denied"` very close together in cosine similarity because both discuss the exact same domain topic.

---

## 3. How Retrieval Encoders Are Trained (Contrastive Learning)

Modern contextual encoders—building from static Word2Vec ([Mikolov et al., 2013](https://arxiv.org/abs/1301.3781)), GloVe ([Pennington et al., 2014](https://aclanthology.org/D14-1162/)), and subword fastText ([Bojanowski et al., 2017](https://aclanthology.org/Q17-1010/)) through bidirectional contextual representations ([ELMo](https://aclanthology.org/N18-1202/), BERT, and decoder-derived encoders)—train retrieval geometry with a **contrastive (InfoNCE) loss**:

$$
\mathcal{L}(q, d^+, D^-) = -\log \frac{\exp(s(q, d^+) / \tau)}{\exp(s(q, d^+) / \tau) + \sum_{d^- \in D^-} \exp(s(q, d^-) / \tau)}
$$

Here $d^+$ is a relevant positive passage, $D^-$ is a set of negative passages, and $\tau > 0$ is temperature. **Hard negatives** (documents that look superficially similar, such as an outdated policy or a different product tier) teach much sharper boundaries than random unrelated articles—provided you filter out **false negatives** (passages in the batch that actually answer the query).

**Asymmetric query/document prefixes:** Many retrieval encoders expect explicit prefixes or instruction prompts (e.g., `"query: ..."` vs `"passage: ..."`). Omitting or swapping them silently degrades recall; always pin preprocessing templates alongside the encoder version.

---

## 4. Choosing Among Four Modern Representation Families

Single-vector dense embeddings are only one point on the speed-vs-precision spectrum:

| Family | How It Represents a Document | Query-Time Scoring | Best Fit & Tradeoff |
|---|---|---|---|
| **Dense Bi-Encoder** ([Sentence-BERT](https://arxiv.org/abs/1908.10084)) | 1 fixed vector ($d = 512\text{–}3072$) per chunk | Fast ANN vector search (HNSW/IVF) | Great semantic recall & lowest storage; compresses whole passage into one point, can miss rare exact IDs |
| **Learned Sparse ([SPLADE](../ai-glossary.md#splade-learned-sparse-retrieval))** ([Formal et al., 2021](https://arxiv.org/abs/2107.05720)) | Weighted sparse vocabulary vector (expanded synonyms + exact terms) | Fast inverted index (like BM25) | Keeps exact code/SKU precision while adding learned synonym expansion |
| **Multi-Vector Late Interaction ([ColBERT / MaxSim](../ai-glossary.md#colbert--maxsim-late-interaction))** ([Khattab & Zaharia, 2020](https://arxiv.org/abs/2004.12832)) | 1 compact contextual vector per document token (or per PDF patch in ColPali) | $\mathrm{MaxSim}(q, d) = \sum_{i} \max_{j} (q_i \cdot d_j)$ | Fine-grained token/visual matching without full cross-encoder latency; higher storage footprint than single-vector |
| **[Cross-Encoder Reranker](../ai-glossary.md#cross-encoder-reranker)** | No precomputed document vector; encodes `(query, passage)` jointly | Full cross-attention over top-$K$ candidates | Highest precision on top 20–100 candidates; too slow for full-corpus search, cannot recover missing candidates |

**Multimodal embeddings** project text, images, PDF pages, or audio into a **shared vector space** (CLIP/SigLIP for image-text, ColPali-style vision-document encoders for complex tables and slides), letting a text query retrieve screenshots or PDF diagrams directly without brittle OCR.

---

## 5. Chunking, Late Chunking, Matryoshka Shortening, and Compression

Compressing a 20-page manual into one vector blurs its distinct clauses. Structure-aware chunking (splitting on headings, tables, and functions) keeps each vector focused, while **[Late Chunking](https://arxiv.org/abs/2409.04701)** runs the full document through a long-context embedding transformer *first* and pools token vectors per chunk *second*, preserving cross-paragraph pronouns and entity context inside each chunk vector.

### Payload Math, Matryoshka (MRL), and Quantization

For $N$ vectors of dimension $d$ stored as `float32` (4 bytes), raw vector payload is $4 N d$ bytes. For 1,000,000 × 1,024-d vectors, that is **3.81 GiB** before HNSW graph edges, IDs, metadata, or replicas:

![Vector Indexing & Quantization: HNSW vs IVF Traversal & Payload Footprint](../figures/vector-indexing-hnsw-ivf-quantization.svg)

Two orthogonal levers shrink that footprint:
1. **[Matryoshka Representation Learning (MRL)](../ai-glossary.md#matryoshka-embeddings-mrl)** ([Kusupati et al., 2022](https://arxiv.org/abs/2205.13147)): Encoders trained with nested prefix losses (such as OpenAI's `text-embedding-3-large` with its `dimensions` parameter) pack the most important variance into earlier coordinates so shortening from 3,072 to 1,024 or 512 keeps strong recall—always test on your own domain queries and re-normalize if documented. Never truncate arbitrary non-MRL vectors blindly!
2. **Numeric Quantization (`FP16`, `SQ8`, `Binary`, `PQ`, `RaBitQ`):** Shrinks bytes per coordinate by 2×–64×. The standard production pattern retrieves an oversampled candidate pool using compact quantized vectors (`SQ8` or `1-bit`) and **rescores** the top candidates with full-precision `FP16`/`FP32` vectors ([Vector Databases Guide](vector-databases-guide.md)).

---

## 6. Evaluating & Migrating Embedding Models Safely

- **Separate relevance recall from ANN recall:** Compare exact brute-force search against your labeled queries first. If exact search misses the right document, swapping vector databases will not help—fix chunking, hybrid lexical search, or the encoder.
- **Do not trust aggregate MTEB scores blindly:** [MTEB](https://arxiv.org/abs/2210.07316) averages many tasks; check retrieval slices matching your language, code/domain jargon, and query length.
- **Never mix embeddings from different models:** Two unrelated models can both emit 1,024 numbers whose coordinate axes are completely incompatible. Version every index by `(encoder_id, revision, dimensions, normalization, preprocessing_template)`. To migrate, build a new parallel index, re-embed the corpus, validate on held-out queries, and switch query encoding + index routing atomically.

---

## Where This Breaks

- **High cosine score ≠ factual agreement:** Opposite statements (*"service is deprecated"* vs *"service is actively supported"*) frequently score high in cosine similarity because they share vocabulary and topic.
- **Fixed similarity thresholds drift across models:** A score cutoff like `0.78` calibrated on Model A is meaningless on Model B; calibrate thresholds per encoder using labeled true/false pairs.
- **Cross-tenant semantic caching leaks private data:** Caching answers by embedding similarity without partitioning keys by verified `tenant_id`, user ACLs, and `source_version` serves one user's private answer to another.

---

## Check Your Understanding

<details>
<summary>1. Two embedding providers both return 1,024-dimensional unit vectors. Can you store them in the same vector index?</summary>

No. Matching dimensions does not align learned coordinate systems. Vectors from different encoders live in unrelated geometric spaces and produce meaningless similarity scores when compared.

</details>

<details>
<summary>2. Exact nearest-neighbor search recovers the exact same top-10 as your HNSW index, yet user search quality is poor. What is broken?</summary>

The index is working perfectly (100% ANN recall). Investigate chunking, missing lexical/BM25 matching for exact IDs, missing query/document encoder prefixes, stale documents, or encoder domain fit.

</details>

<details>
<summary>3. How does ColBERT / MaxSim differ from a standard dense bi-encoder and a cross-encoder?</summary>

A bi-encoder collapses each passage into one vector; a cross-encoder recomputes full joint attention over `(query, passage)` pairs at query time; ColBERT precomputes token-level document vectors and scores query tokens against document tokens via lightweight `MaxSim` late interaction.

</details>

---

## Sources and Further Reading

- **[Sentence-BERT (Reimers & Gurevych, 2019)](https://arxiv.org/abs/1908.10084):** Why siamese bi-encoders make large-scale semantic search practical.
- **[ColBERT (Khattab & Zaharia, 2020)](https://arxiv.org/abs/2004.12832) & [SPLADE (Formal et al., 2021)](https://arxiv.org/abs/2107.05720):** Late-interaction multi-vector and learned sparse retrieval foundations.
- **[Matryoshka Representation Learning (2022)](https://arxiv.org/abs/2205.13147), [Late Chunking (2024)](https://arxiv.org/abs/2409.04701), & [MTEB (2022)](https://arxiv.org/abs/2210.07316):** Nested dimension truncation, contextual chunk pooling, and retrieval evaluation benchmarks.
- **Next in this curriculum:** Scale search and metadata filtering in [Vector Databases Guide](vector-databases-guide.md), or combine dense + lexical + reranking in [RAG Advanced Techniques](rag-advanced-techniques.md).
