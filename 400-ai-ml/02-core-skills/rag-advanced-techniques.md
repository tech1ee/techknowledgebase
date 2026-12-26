---
title: "Advanced RAG: Contextual Retrieval, Query Planning, Reranking, GraphRAG, and Evals"
created: 2025-12-24
modified: 2026-12-26
sources_checked: 2026-12-26
lang: en
type: guide
difficulty: 7
status: published
tags:
  - topic/ai-ml
  - type/guide
  - level/advanced
prerequisites:
  - "../02-core-skills/retrieval-and-rag-foundations.md"
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../02-core-skills/vector-databases-guide.md"
  - "../01-foundations/ai-evaluation-foundations.md"
related:
  - "../02-core-skills/prompt-engineering-masterclass.md"
  - "../03-advanced/structured-outputs-tools.md"
  - "../04-agents/agentic-rag.md"
  - "../04-agents/coding-agent-harnesses.md"
  - "../05-production/ai-observability-monitoring.md"
primary_sources:
  - title: "Lewis et al. — Retrieval-Augmented Generation"
    url: https://arxiv.org/abs/2005.11401
    accessed: 2026-12-26
  - title: "Anthropic — Contextual Retrieval"
    url: https://www.anthropic.com/research/contextual-retrieval
    accessed: 2026-12-26
  - title: "Gao et al. — HyDE (Precise Zero-Shot Dense Retrieval without Relevance Labels)"
    url: https://arxiv.org/abs/2212.10496
    accessed: 2026-12-26
  - title: "Liu et al. — Lost in the Middle"
    url: https://arxiv.org/abs/2307.03172
    accessed: 2026-12-26
  - title: "Asai et al. — Self-RAG"
    url: https://arxiv.org/abs/2310.11511
    accessed: 2026-12-26
  - title: "Yan et al. — Corrective RAG (CRAG)"
    url: https://arxiv.org/abs/2401.15884
    accessed: 2026-12-26
  - title: "Edge et al. — From Local to Global: GraphRAG"
    url: https://arxiv.org/abs/2404.16130
    accessed: 2026-12-26
  - title: "Microsoft GraphRAG — Query Overview"
    url: https://microsoft.github.io/graphrag/query/overview/
    accessed: 2026-12-26
  - title: "Ragas — Faithfulness Metric Documentation"
    url: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/
    accessed: 2026-12-26
---

# Advanced RAG: Contextual Retrieval, Query Planning, Reranking, GraphRAG, and Evals

Basic [RAG](../ai-glossary.md#rag-retrieval-augmented-generation) works well when a single document directly answers a single question. It breaks down on **comparison, multi-hop, version-sensitive, and corpus-wide synthesis questions**—for example, *"How did our API rate-limit policy change between v2 and v3, and which rule governs Enterprise customers onboarded before March?"* Answering requires retrieving *both* versions, fetching account metadata, checking effective-date rules, and verifying that every claim is grounded.

Effective RAG improvement comes from **diagnosing the earliest failing stage** and adding the simplest targeted fix verified on held-out evaluations.

![End-to-End Hybrid RAG Architecture: Offline Ingestion & Online Grounded Retrieval](../figures/hybrid-rag-architecture.svg)

---

## 1. Diagnose the Earliest Broken Stage Before Adding Complexity

Trace every failing question through the six stages below before tuning prompts or swapping models:

| Observed Symptom | First Stage to Check | Targeted Engineering Fix |
|---|---|---|
| Answer text is absent from the index | Parsing / OCR / ingestion | Fix PDF table/code extraction; inspect raw indexed chunks |
| Passage exists, never enters top-50 candidates | Representation / filtering / query | Add BM25 hybrid search, **[Contextual Retrieval](../ai-glossary.md#contextual-retrieval)**, query rewrite, or iterative filtering |
| Passage enters top-50, disappears before LLM prompt | Reranker / context packing | Add **[cross-encoder reranking](../ai-glossary.md#cross-encoder-reranker)**, deduplicate overlaps, enforce multi-facet coverage |
| Both versions sit in prompt, LLM picks the wrong one | Applicability / version rules | Resolve active versions in code; tag `effective_date` & `version` explicitly |
| Answer cites real `doc_id` while misstating facts | Generation / entailment | Add claim-level entailment evals & abstention rubric |
| Assistant leaks another tenant's passage | Authorization boundary | Fix pre-retrieval server-side ACL/tenant enforcement immediately |

---

## 2. Fixing Ingestion First: Contextual Retrieval, Parent-Child & Late Chunking

Many recurring RAG accuracy failures start at **ingestion and chunking**, where splitting a document strips away who, when, or which product a paragraph refers to (*"Revenue rose 8% in Q3"* without saying *which company or year*).

- **Structure-aware parent-child chunking:** Index small focused child chunks (with section headings & table headers preserved) for sharp vector/BM25 matching, then expand to the bounded parent section when packing the LLM context.
- **[Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval) (Anthropic):** At ingestion time, prepend a short LLM-generated situating sentence (*"This excerpt is from Acme Corp's Q3 2026 SEC filing describing Enterprise API rate limits."*) to each chunk **before** computing both its dense embedding and its BM25 index entry. Always retain the verbatim original passage alongside the derived context prefix so citations point to ground-truth text.
- **[Late Chunking](https://arxiv.org/abs/2409.04701):** Runs the full long document through a long-context embedding transformer *before* mean-pooling chunk vectors—injecting cross-paragraph context into vector representations without LLM-per-chunk ingestion cost.

---

## 3. Query Transformation & Dependency-Aware Decomposition

Raw user queries are often elliptical (*"What about after opening it?"*) or phrased very differently from reference docs:
- **Conversational rewrite:** Expand pronouns using prior turns while **preserving the original user query** so a bad rewrite cannot destroy exact identifiers (`HX-104`, error codes).
- **Multi-query & [HyDE](../ai-glossary.md#hyde-hypothetical-document-embeddings) ([Gao et al., 2022](https://arxiv.org/abs/2212.10496)):** Generate alternative search formulations or embed a hypothetical answer passage to match answer-style prose. **Strict rule:** a HyDE draft is a *search query aid only*—never pass fabricated hypothetical text into the final generator as evidence!
- **Dependency-aware decomposition:** Split multi-part questions into parallel independent lookups (e.g., old spec + new spec + authorized user metadata) followed by dependent synthesis:

```mermaid
flowchart TD
    Q["Compare policy versions & applicability"] --> O["Retrieve earlier version"]
    Q --> N["Retrieve current version"]
    Q --> P["Read authorized account/order facts"]
    O --> C["Align clauses by source version"]
    N --> C
    C --> A["Apply effective-date rule"]
    P --> A
    A --> D{"Complete evidence?"}
    D -->|Yes| R["Generate cited comparison"]
    D -->|No| M["Report exact missing fact / clarify"]
```

**How to read this diagram:** Parallel branches fetch independent facts concurrently; the merge step applies explicit version/applicability logic before checking whether sufficient evidence exists to answer honestly.

### Measure Evidence Coverage, Not Chunk Count

Retrieving 5 chunks that all repeat the same clause scores high on chunk count while missing the decisive second fact. Verify **requirement coverage** explicitly:

```python
def requirement_coverage(
    found_ids: list[str], required_facets: dict[str, set[str]]
) -> tuple[float, set[str]]:
    if not required_facets or any(not ids for ids in required_facets.values()):
        raise ValueError("each requirement facet needs at least one valid source ID")
    found = set(found_ids)
    covered = {facet for facet, ids in required_facets.items() if found & ids}
    missing = set(required_facets) - covered
    return len(covered) / len(required_facets), missing


facets = {
    "old_rule": {"policy-v1", "policy-v1-mirror"},
    "new_rule": {"policy-v2"},
    "account_date": {"order-100"},
}
assert requirement_coverage(["policy-v1", "policy-v1-mirror", "policy-v2"], facets) == (2 / 3, {"account_date"})
assert requirement_coverage(["policy-v1", "policy-v2", "order-100"], facets) == (1.0, set())
```

---

## 4. Reranking, Context Packing, Long Context, and Agentic Search

1. **Two-stage retrieve-then-rerank:** Pull top 30–100 candidates cheaply via Hybrid BM25 + Dense + [RRF](../ai-glossary.md#rrf-reciprocal-rank-fusion), then score `(query, chunk)` pairs with a **[cross-encoder reranker](../ai-glossary.md#cross-encoder-reranker)** to select the best 5–12 chunks.
2. **Diversity & position sensitivity:** Deduplicate overlapping chunks, preserve exact numbers/negations (avoid lossy summaries), and remember [Lost in the Middle (Liu et al., 2023)](https://arxiv.org/abs/2307.03172)—test how your specific model handles relevant facts placed at the start, middle, and end of long contexts.
3. **Adaptive loops ([Self-RAG](https://arxiv.org/abs/2310.11511), [CRAG](https://arxiv.org/abs/2401.15884)) & [Agentic RAG](../04-agents/agentic-rag.md):** When first-pass evidence is insufficient, a bounded controller can issue a targeted follow-up search or ask the user—strictly capping hops, tracking tried queries, and **never** falling back to public web search with confidential private user data.
4. **Vector RAG vs Long-Context vs Filesystem Agentic Search:** If an entire authorized knowledge base fits cleanly in a prompt cache (e.g., 40K tokens), benchmark direct long-context + prompt caching against RAG! Similarly, for live codebases, coding harnesses like Claude Code and Codex frequently prefer **just-in-time `Glob` + `ripgrep` + `Read` + LSP** over stale vector indexes ([Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md)).

---

## 5. When GraphRAG Is Actually Worth Its Cost

Standard chunk RAG struggles with **global corpus-wide synthesis** (*"What recurring root causes link our P0 outages, rollback postmortems, and dependency upgrades across 2026?"*). **[GraphRAG](https://arxiv.org/abs/2404.16130)** ([Microsoft GraphRAG docs](https://microsoft.github.io/graphrag/query/overview/)) extracts entities and relations into a knowledge graph, partitions it into hierarchical communities, and pre-summarizes communities to support **Local**, **Global**, and **DRIFT** queries.

Only pay GraphRAG's heavy ingestion/update cost (entity resolution errors, community rebuilds) when your benchmark proves simpler hybrid RAG + structured SQL aggregation fails on global relational questions—and **never merge multi-tenant documents into shared community summaries**, because post-filtering citations cannot un-leak cross-tenant facts already baked into summary prose!

---

## 6. Evaluating RAG End-to-End Without Fooling Yourself

Evaluate retrieval and generation **separately** using held-out ablations (baseline → +BM25 → +Contextual Retrieval → +Reranker) while tracking p95 latency and cost per accepted answer:
- **Retrieval metrics:** `Recall@k`, `MRR` (Mean Reciprocal Rank), `nDCG@k` (graded relevance), and **facet coverage** on multi-source questions.
- **Generation metrics:** **Faithfulness / claim entailment** ([Ragas Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)—verifying each atomic claim against retrieved text, calibrated against human labels), **answer completeness**, and **abstention accuracy** on unanswerable queries.

---

## Where This Breaks

- **High faithfulness on an obsolete source is still a wrong answer:** Faithfulness checks alignment with *retrieved context*, not real-world truth or version currency.
- **Unbounded adaptive retrieval loops burn latency and money:** Retrying the same policy index 5 times will never conjure up a missing customer purchase date—ask the user or query the order API instead.
- **Uncalibrated LLM judges mirror generator blind spots:** Always calibrate automated RAG judges against human-labeled tricky cases (subtle negations, date mismatches, plausible wrong citations).

---

## Check Your Understanding

<details>
<summary>1. Why can a HyDE hypothetical document improve retrieval while still being dangerous if passed into the final answer prompt?</summary>

HyDE aligns query phrasing with answer-style document language in embedding space, boosting candidate recall. Because the hypothetical draft is generated without sources, it may contain invented numbers or rules—so it must be discarded after retrieval and never treated as evidence.

</details>

<details>
<summary>2. Why does multi-tenant GraphRAG create a privacy risk that simple citation filtering cannot fix?</summary>

Community summaries synthesize text across multiple source documents during ingestion. If documents from Tenant A and Tenant B are merged into one summary, facts from Tenant B remain embedded in the prose even if you hide Tenant B's citation links at query time. Scope graphs and summaries strictly per authorization boundary.

</details>

<details>
<summary>3. When is just-in-time filesystem search (`ripgrep` + `Read`) or cached long context better than building a vector RAG pipeline?</summary>

In rapidly changing codebases where exact symbol matches and zero staleness matter (`ripgrep` + LSP), or when the entire authorized document set fits comfortably inside a cached context prefix with acceptable TTFT and cost. Always benchmark against the simplest baseline first.

</details>

---

## Sources and Further Reading

- **[Anthropic — Contextual Retrieval](https://www.anthropic.com/research/contextual-retrieval):** Practical ingestion-time contextualization paired with BM25 + dense + reranking.
- **[Gao et al. — HyDE (2022)](https://arxiv.org/abs/2212.10496), [Liu et al. — Lost in the Middle (2023)](https://arxiv.org/abs/2307.03172), [Self-RAG (2023)](https://arxiv.org/abs/2310.11511), [CRAG (2024)](https://arxiv.org/abs/2401.15884), & [GraphRAG (2024)](https://arxiv.org/abs/2404.16130):** Primary research behind modern multi-stage, adaptive, and global retrieval.
- **Next in this curriculum:** Explore autonomous multi-hop retrieval loops in [Agentic RAG](../04-agents/agentic-rag.md) or lock down tool contracts in [Structured Outputs and Tools](../03-advanced/structured-outputs-tools.md).
