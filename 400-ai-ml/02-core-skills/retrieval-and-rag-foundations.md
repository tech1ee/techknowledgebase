---
title: "Retrieval and RAG from First Principles: BM25, Grounding, and Permissions"
created: 2026-10-21
modified: 2026-12-26
type: tutorial
status: published
sources_checked: 2026-12-26
tags:
  - topic/ai-ml
  - type/tutorial
  - level/beginner
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
  - "../01-foundations/python-for-ai-engineering.md"
related:
  - "../01-foundations/ai-evaluation-foundations.md"
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../02-core-skills/vector-databases-guide.md"
  - "../02-core-skills/rag-advanced-techniques.md"
  - "../../300-systems/databases/databases-transactions-acid.md"
primary_sources:
  - title: "Lewis et al. — Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
    url: https://arxiv.org/abs/2005.11401
    accessed: 2026-12-26
  - title: "Robertson & Zaragoza — The Probabilistic Relevance Framework: BM25 and Beyond"
    url: https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf
    accessed: 2026-12-26
  - title: "Manning, Raghavan, Schütze — Introduction to Information Retrieval"
    url: https://nlp.stanford.edu/IR-book/
    accessed: 2026-12-26
  - title: "Jurafsky & Martin — Speech and Language Processing (3rd ed.)"
    url: https://web.stanford.edu/~jurafsky/slp3/
    accessed: 2026-12-26
lang: en
---

# Retrieval and RAG from First Principles: BM25, Grounding, and Permissions

**[RAG (Retrieval-Augmented Generation)](../ai-glossary.md#rag-retrieval-augmented-generation)** gives an [LLM](../ai-glossary.md#llm-large-language-model) up-to-date, private, verifiable knowledge at query time by running a search step *before* generation and passing the matching source excerpts into the prompt. Without retrieval, a model guesses from frozen training weights—hallucinating outdated APIs, wrong internal policies, or non-existent release dates.

Every reliable RAG system splits into two pipelines: an **offline ingestion pipeline** that parses, chunks, tags permissions, and indexes documents, and an **online query pipeline** that enforces access control, retrieves candidates, packs evidence, generates a cited answer, and abstains when evidence is missing.

![End-to-End Hybrid RAG Architecture: Offline Ingestion & Online Grounded Retrieval](../figures/hybrid-rag-architecture.svg)

---

## 1. Three Independent Properties: Relevance, Authority, and Access

Before touching embeddings or vector databases, separate three questions that beginners routinely mix up:

1. **Access permission (who may see this?):** Derived from server-verified identity (`tenant_id`, role, ACLs)—**never** from model arguments or user-editable prompt fields. Unauthorized documents must be filtered out *before* ranking or context assembly.
2. **Authority & version (does this rule apply now?):** An archived 2024 deployment runbook or another organization's SLA may look highly relevant while being completely inapplicable.
3. **Relevance (does this passage answer the question?):** Only *after* filtering to permitted, applicable documents should ranking score similarity.

---

## 2. Build and Inspect a Baseline Retriever First

Run the standard-library baseline in [`400-ai-ml/examples/retrieval_lab.py`](../examples/retrieval_lab.py) and its unit tests from the vault root (no API key or external packages required):

```sh
python3 400-ai-ml/examples/retrieval_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_retrieval_lab.py' -v
```

It prints `['returns-v2', 'opened-v2']`, then `1.0` (top-1 hit on the labeled test case), then `[]` (honest empty result for an unindexed topic `"warranty"`). Look at its core invariant:

```python
allowed = [doc for doc in DOCUMENTS if doc.tenant == tenant]
ranked = [(len(query_terms & terms(doc.text)), doc) for doc in allowed]
ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
return [doc for score, doc in ranked if score > 0][:limit]
```

Restricting `DOCUMENTS` by `tenant` **first** guarantees that no unauthorized tenant document can ever enter ranking or generation—even if its wording matches 100% of the query.

---

## 3. From Word Overlap to BM25 and Hybrid Search

Simple set overlap treats `"the"` and `"ERR_TLS_CERT_EXPIRED"` equally and ignores whether a word appears once or ten times. Production lexical search upgrades to **[BM25](../ai-glossary.md#bm25-best-matching-25)** ([Robertson & Zaragoza, 2009](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf)), which scores a document $D$ against query terms $q_i$ via three intuitive ingredients:

$$
\mathrm{BM25}(D, Q) = \sum_{i} \mathrm{IDF}(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\mathrm{avgdl}}\right)}
$$

- **IDF (Inverse Document Frequency):** Rare terms (`ERR_TLS_CERT_EXPIRED`, `ORD-1042`) carry high weight; ubiquitous words (`the`, `policy`) carry near-zero weight.
- **Term-frequency saturation ($k_1$, typically `1.2–1.5`):** Mentioning `"timeout"` 3 times matters more than 1 time, but mentioning it 50 times does not make a document 50× better.
- **Length normalization ($b$, typically `0.75`):** Prevents giant 40-page documents from unfairly beating crisp 2-paragraph explanations purely by containing more words.

**Why Hybrid Search wins in practice:** BM25 excels on exact error codes, function names, SKUs, and proper nouns, while **dense embeddings** ([Embeddings Complete Guide](embeddings-complete-guide.md)) excel on paraphrases (`"money back"` ↔ `"return"`). Combining both via **[RRF (Reciprocal Rank Fusion)](../ai-glossary.md#rrf-reciprocal-rank-fusion)** and optional **[cross-encoder reranking](../ai-glossary.md#cross-encoder-reranker)** covers both failure classes ([RAG Advanced Techniques](rag-advanced-techniques.md)).

---

## 4. Chunking Without Destroying Meaning

A **[chunk](../ai-glossary.md#chunk--chunking)** is the unit you index and feed into the model prompt. Naive fixed-character splitting slices right through tables, code blocks, or exceptions—turning *"Unopened items: 30 days. Opened items: support review required"* into a standalone chunk saying only *"30 days."*

- Split along **document structure** first (Markdown headings, code AST functions, table boundaries).
- Attach **provenance metadata** to every chunk: `doc_id`, `source_version`, `tenant_id`, section heading, and offset/URL.
- **Parent-child retrieval:** Index small focused child chunks for sharp search matching, then fetch the bounded parent section to give the generator full surrounding conditions.
- **Atomic version updates:** Ingestion is a stateful backend pipeline ([ACID Transactions](../../300-systems/databases/databases-transactions-acid.md), [AI Data Preparation](../06-specialized/ai-data-preparation.md)). Publish updated versions cleanly and retire stale chunks so old and new rules never collide in the same search.

---

## 5. Grounded Generation, Citations, and Abstention

Once retrieval returns verified, permitted chunks, the **generation step** assembles them into a structured model API call ([AI API Integration](ai-api-integration.md)):
1. Keep **developer instructions** separate from retrieved passages (which are untrusted external data).
2. Require the model to cite `doc_id` (and `source_version`) for every factual claim, and explicitly return an **abstention / clarification** when retrieved passages do not answer the question.
3. **Distinguish empty retrieval from outage:** Zero matching chunks means *"not found in indexed docs"* (ask to clarify or escalate); a search timeout means *"retrieval service unavailable"* (return a retryable service error, never pretend no document exists).

### Why Citation Existence Alone Does Not Prove Faithfulness

The companion lab's `validate_answer` function checks that every cited ID actually appeared in the retrieved context—and includes a deliberate counterexample: an answer claiming `"return within 900 days"` while citing `returns-v2` (which says `30 days`) **passes** structural citation validation! Structural checks catch invented IDs; **entailment evaluation** (human spot checks + calibrated LLM-as-judge rubrics on held-out cases) is still required to verify that the cited text actually supports the claim ([AI Evaluation Foundations](../01-foundations/ai-evaluation-foundations.md)).

---

## Where This Breaks

- **Garbage in, persuasive garbage out:** If the indexed source document itself is outdated or wrong, a perfectly faithful RAG pipeline will confidently quote the wrong rule with impeccable citations.
- **Post-filtering leaks or empties results:** Retrieving global top-5 chunks and filtering by `tenant_id` afterward either leaks cross-tenant data (if filtered after generation) or drops all 5 results and returns nothing when another tenant's documents scored closer.
- **Retrieval is not always the right tool:** For structured counts (`"How many open P0 incidents exist today?"`), run a parameterized SQL query or typed API tool rather than embedding database rows into a vector store.

---

## Check Your Understanding

<details>
<summary>1. Retrieval returns Organization B's policy for a user in Organization A. Should you switch to a better embedding model?</summary>

No. That is an authorization and search-scope defect, not a semantic similarity defect. Enforce server-derived tenant filtering before ranking and generation.

</details>

<details>
<summary>2. Why does BM25 still belong in modern LLM retrieval pipelines alongside dense embeddings?</summary>

Dense embeddings compress text into smooth semantic neighborhoods and frequently blur exact identifiers like `ERR_4091`, SKU codes, or function signatures. BM25 weights rare exact terms via IDF and complements dense recall cleanly in hybrid search.

</details>

<details>
<summary>3. Your RAG validator checks that every `[doc_id]` citation exists in the retrieved chunks, and passes 100% of requests. Does that mean hallucinations are solved?</summary>

No. Citation membership proves only that the ID was present in context—the model can still misread a condition, invert a negation, or state `"900 days"` while citing a `"30 days"` excerpt. Measure claim-level entailment on held-out evaluation sets.

</details>

---

## Sources and Further Reading

- **[Lewis et al. (2020) — Retrieval-Augmented Generation](https://arxiv.org/abs/2005.11401):** Original trainable RAG paper contrasting RAG-Sequence and RAG-Token.
- **[Robertson & Zaragoza (2009) — The Probabilistic Relevance Framework: BM25](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf) & [Manning, Raghavan, Schütze — Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/):** Canonical references for inverted indexes, TF-IDF, BM25, and IR evaluation metrics.
- **[Jurafsky & Martin — Speech and Language Processing](https://web.stanford.edu/~jurafsky/slp3/):** Connects classical IR with neural language models.
- **Next in this curriculum:** Dive into vector representations in [Embeddings Complete Guide](embeddings-complete-guide.md), scaling indexes in [Vector Databases Guide](vector-databases-guide.md), and production multi-stage RAG in [RAG Advanced Techniques](rag-advanced-techniques.md).
