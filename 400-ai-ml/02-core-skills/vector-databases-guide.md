---
title: "Vector Databases: HNSW, IVF, Quantization, Filtering, and Hybrid Search"
created: 2025-12-24
modified: 2026-12-26
sources_checked: 2026-12-26
lang: en
type: guide
difficulty: 6
status: published
tags:
  - topic/ai-ml
  - type/guide
  - level/intermediate
prerequisites:
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../02-core-skills/retrieval-and-rag-foundations.md"
related:
  - "../../300-systems/databases/databases-fundamentals-complete.md"
  - "../../300-systems/databases/aiml-databases-complete.md"
  - "../02-core-skills/rag-advanced-techniques.md"
  - "../05-production/ai-service-boundaries.md"
primary_sources:
  - title: "Malkov & Yashunin — HNSW Graphs"
    url: https://arxiv.org/abs/1603.09320
    accessed: 2026-12-26
  - title: "Subramanya et al. — DiskANN"
    url: https://proceedings.neurips.cc/paper/2019/hash/09853c7fb1d3f8ee67a61b6bf4a7f8e6-Abstract.html
    accessed: 2026-12-26
  - title: "Gao & Long — RaBitQ: Quantizing High-Dimensional Vectors with a Theoretical Error Bound"
    url: https://arxiv.org/abs/2405.12497
    accessed: 2026-12-26
  - title: "pgvector — Open-Source Vector Similarity Search for Postgres"
    url: https://github.com/pgvector/pgvector
    accessed: 2026-12-26
  - title: "Faiss — Index Reference Wiki"
    url: https://github.com/facebookresearch/faiss/wiki/Faiss-indexes
    accessed: 2026-12-26
  - title: "PostgreSQL — Row Security Policies (RLS)"
    url: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
    accessed: 2026-12-26
---

# Vector Databases: HNSW, IVF, Quantization, Filtering, and Hybrid Search

A **[vector database](../ai-glossary.md#vector-database)** stores high-dimensional **[embeddings](../ai-glossary.md#embedding)** alongside metadata (tenant IDs, permissions, document versions) and finds the closest matching vectors in milliseconds instead of comparing every document one by one. In production, fast similarity search is only one third of the job: the database must also enforce strict access filters, keep vectors synchronized when source records change or get deleted, and recover cleanly from crashes.

Read [Embeddings Complete Guide](embeddings-complete-guide.md) first for vector geometry and similarity metrics, and [Databases Fundamentals](../../300-systems/databases/databases-fundamentals-complete.md) for indexing and transactional guarantees.

---

## 1. Exact Scan vs Approximate Nearest Neighbors (ANN)

Given a query vector $q$ and an eligible document set $E$ (matching tenant, ACLs, and active version), an **exact (flat) scan** computes the distance from $q$ to every vector in $E$ in $O(|E| \cdot d)$ operations. Exact scan is often **faster and simpler than an ANN index** for small corpora or highly selective tenant filters, and it serves as your mandatory ground-truth baseline when measuring index quality.

At larger scales, **[ANN (Approximate Nearest Neighbor)](../ai-glossary.md#ann-approximate-nearest-neighbor)** indexes examine a small subset of candidates to trade a tiny drop in exact-neighbor recall for orders-of-magnitude lower latency.

![Vector Indexing & Quantization: HNSW vs IVF Traversal & Payload Footprint](../figures/vector-indexing-hnsw-ivf-quantization.svg)

---

## 2. How the Major Index & Compression Families Work

| Index / Compression | Mechanism | Key Knobs | Tradeoff |
|---|---|---|---|
| **Flat (Exact)** | Linear SIMD / GPU distance scan | None | 100% ANN recall; linear latency growth |
| **[HNSW](../ai-glossary.md#hnsw)** ([Malkov & Yashunin, 2016](https://arxiv.org/abs/1603.09320)) | Multi-layer skip-list proximity graph (sparse upper layers take big hops, Layer 0 refines) | `M` (edges/node), `ef_construction`, `ef_search` | High recall & low query latency; higher RAM footprint & build cost |
| **[IVF](../ai-glossary.md#ivf)** ([Faiss Wiki](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)) | Clusters vectors into `nlist` Voronoi centroid partitions; searches top `nprobe` lists | `nlist`, `nprobe` | Lower RAM than HNSW; queries near cell boundaries miss neighbors unless `nprobe` is high enough |
| **DiskANN** ([Subramanya et al., 2019](https://proceedings.neurips.cc/paper/2019/hash/09853c7fb1d3f8ee67a61b6bf4a7f8e6-Abstract.html)) | Graph stored on NVMe SSD with compressed vectors in RAM | Cache budget, beam width | Scales to huge corpora cheaply; tail latency sensitive to cold SSD reads |
| **SQ8 / Binary / [PQ & RaBitQ](../ai-glossary.md#product-quantization-pq--rabitq)** | Compress coordinates from 32-bit float down to 8-bit, codebook IDs, or 1-bit randomized codes ([RaBitQ](https://arxiv.org/abs/2405.12497)) | Subspaces / oversampling factor | Cuts raw payload 4×–64× (Panel B above); pair with oversampled **FP16/FP32 rescoring** to recover ranking precision |

Notice Panel B in the figure above: 1,000,000 × 1,024-d `float32` vectors take **3.81 GiB** of raw payload alone—excluding HNSW graph edges, IDs, metadata, WAL, and replicas. Compressing to `SQ8` (`0.95 GiB`) or `1-bit + RaBitQ` (`0.12 GiB`) and rescoring the top-100 candidates from disk/FP16 is a standard way to cut RAM bills dramatically.

---

## 3. Why Filtering Breaks Naive Vector Search (Hands-On Lab)

Suppose two documents from Tenant B happen to be closest to a query, and the next two belong to Tenant A. If a system retrieves the global top-2 vectors and **post-filters** by `tenant_id = 'tenant-a'`, it discards both hits and returns **empty (`[]`)** even though two valid Tenant A documents exist!

Reproduce this exact candidate-starvation bug and hybrid RRF fusion locally using [`400-ai-ml/examples/vector_search_lab.py`](../examples/vector_search_lab.py):

```sh
python3 400-ai-ml/examples/vector_search_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_vector_search_lab.py' -v
```

Output shows `filter then rank: ['local-a', 'local-b']` versus `rank two then filter: []` (`neighbor recall: 0.0`) and `fusion: ['policy', 'sku', 'faq']`.

Production vector engines solve filtered search through **inline / iterative filtered traversal**, **selective metadata pre-filtering + exact scan**, or **per-tenant partitioning**.

---

## 4. Working Through Filtered Search in PostgreSQL (`pgvector`)

SQL is not an obstacle to vector search—[pgvector](https://github.com/pgvector/pgvector) adds native vector types and HNSW/IVFFlat indexes directly inside PostgreSQL alongside ACID transactions and [Row-Level Security (RLS)](https://www.postgresql.org/docs/current/ddl-rowsecurity.html):

```sql
CREATE EXTENSION IF NOT EXISTS vector;

SELECT id, body, source_version,
       embedding <=> $1::vector AS cosine_distance
FROM policy_vectors
WHERE tenant_id = $2 AND source_version = $3
ORDER BY embedding <=> $1::vector
LIMIT $4;
```

Watch four critical `pgvector` operational rules:
1. **Operator conventions:** `<=>` is **cosine distance** (`1 - cosine_similarity`, smaller is closer), `<->` is L2 distance, and `<#>` is **negative inner product** (so `ORDER BY ASC` returns the largest dot product). Match your HNSW index operator class (`vector_cosine_ops`) strictly to the query operator!
2. **Iterative HNSW scans (`pgvector >= 0.8.0`):** When a selective `WHERE` clause starves a standard HNSW scan, enable iterative exploration scoped to one transaction via `SET LOCAL`:

```sql
BEGIN;
SET LOCAL hnsw.ef_search = 100;
SET LOCAL hnsw.iterative_scan = strict_order;
SELECT id, body FROM policy_vectors
WHERE tenant_id = $2 AND source_version = $3
ORDER BY embedding <=> $1::vector
LIMIT $4;
COMMIT;
```

*(Note: `strict_order` orders visited results strictly by distance, but the search remains approximate—not exact. Always inspect `EXPLAIN (ANALYZE, BUFFERS)`.)*
3. **Test RLS with the real application role:** Superusers and `BYPASSRLS` roles **always** bypass PostgreSQL RLS. Table owners bypass RLS by default unless `FORCE ROW LEVEL SECURITY` is set ([PostgreSQL RLS docs](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)).
4. **Online index builds:** Use `CREATE INDEX CONCURRENTLY` outside a transaction block to avoid blocking writes, and monitor for invalid indexes after failures ([PostgreSQL CREATE INDEX docs](https://www.postgresql.org/docs/current/sql-createindex.html)).

---

## 5. Combining Lexical (BM25) and Vector Results via RRF

Because dense vectors miss exact identifiers (`ORD-1042`, `ERR_504`) while [BM25](../ai-glossary.md#bm25-best-matching-25) misses paraphrases, hybrid search merges both filtered lists using **[Reciprocal Rank Fusion (RRF)](../ai-glossary.md#rrf-reciprocal-rank-fusion)**:

$$
\mathrm{RRF}(d) = \sum_{j : d \in L_j} \frac{1}{c + \mathrm{rank}_{L_j}(d)}
$$

Ranks start at `1` and $c$ (commonly `60`) dampens top-rank dominance. RRF needs no score-scale normalization (unlike naive weighted sums of unbounded BM25 scores and `[-1, 1]` cosines). Always deduplicate IDs inside each retriever list before fusing so duplicate chunks cannot double-vote, and apply the exact same tenant/ACL filter to **both** retrievers.

---

## 6. Choosing an Engine & Synchronizing Index State

| Engine | Best Starting Fit | Key Operational Check |
|---|---|---|
| **PostgreSQL + [pgvector](https://github.com/pgvector/pgvector)** | Apps already running Postgres needing ACID joins, RLS, and moderate scale | Verify filtered HNSW tail latency + iterative scan limits under production concurrency |
| **[Qdrant](https://qdrant.tech/documentation/concepts/filtering/)** | Dedicated vector + payload filtering, sparse + dense hybrid, quantization | Create explicit payload indexes for every filter column; test snapshot recovery |
| **[Pinecone](https://docs.pinecone.io/guides/index-data/implement-multitenancy)** | Managed serverless vector scale with tenant namespaces | Derive namespaces strictly from server auth; measure p99 latency & egress cost |
| **[Faiss](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)** | In-process ML research, custom GPU indexing, batch nearest-neighbor | You own persistence, replication, concurrency, auth, and updates |
| **[Chroma](https://docs.trychroma.com/docs/collections/manage-collections)** | Local prototypes and lightweight collection workflows | Check persistence guarantees; note `get_or_create_collection` ignores new args on existing collections |

**Index synchronization & deletion:** When a source document is edited or deleted in your primary database, stale vectors left in a separate vector service keep surfacing revoked or private text! Use versioned document keys (`doc_id + source_version + chunk_idx`), transactional outbox / CDC pipelines, and periodic reconciliation jobs—and build a separate parallel index when migrating embedding models ([AI & ML Databases](../../300-systems/databases/aiml-databases-complete.md)).

---

## Where This Breaks

- **Confusing ANN recall with relevance recall:** An HNSW index can hit 99.5% ANN recall against exact vector search while returning unhelpful answers because the embeddings or chunking are flawed. Always measure both on a consistent snapshot.
- **Unindexed metadata filters:** Filtering on unindexed JSON payload fields forces full scans or catastrophic recall collapse during graph traversal.
- **Forgetting derived deletions:** Deleting a row in Postgres while leaving its embedding or cached chunk in Qdrant/Pinecone violates data-deletion and privacy requirements.

---

## Check Your Understanding

<details>
<summary>1. Why can an exact brute-force scan outperform an HNSW index on a multi-tenant table?</summary>

When a tenant filter narrows 10 million rows down to 400 eligible vectors, directly scoring those 400 contiguous vectors via SIMD is faster and gives 100% recall—whereas traversing a shared 10M-node HNSW graph while discarding 99.99% of visited nodes wastes work and risks missing neighbors.

</details>

<details>
<summary>2. Does enabling `hnsw.iterative_scan = strict_order` in `pgvector` turn HNSW into exact nearest-neighbor search?</summary>

No. `strict_order` ensures the returned candidates are ordered strictly by distance while scanning further to satisfy filters, but an unvisited closer vector can still be missed.

</details>

<details>
<summary>3. Why does RRF avoid adding raw BM25 scores and cosine similarities together?</summary>

BM25 scores are unbounded positive numbers (e.g., `0` to `40+`) while cosine similarity lies in `[-1, 1]`. Adding raw values lets BM25 dominate arbitrarily; RRF uses only list rank positions.

</details>

---

## Sources and Further Reading

- **[Malkov & Yashunin (2016) — HNSW](https://arxiv.org/abs/1603.09320), [DiskANN (2019)](https://proceedings.neurips.cc/paper/2019/hash/09853c7fb1d3f8ee67a61b6bf4a7f8e6-Abstract.html), & [RaBitQ (2024)](https://arxiv.org/abs/2405.12497):** Algorithmic foundations for proximity graphs, SSD-backed search, and bounded-error vector quantization.
- **[pgvector](https://github.com/pgvector/pgvector) & [Faiss Index Wiki](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes):** Practical indexing, quantization, and filtered search mechanics.
- **Next in this curriculum:** Combine hybrid vector search with query planning, contextual retrieval, and reranking in [RAG Advanced Techniques](rag-advanced-techniques.md).
