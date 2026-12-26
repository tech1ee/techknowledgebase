---
title: "Databases for AI: Retrieval, Index Generations, and Evidence"
created: 2025-12-30
modified: 2026-10-29
technical_review: 2026-10-29
type: guide
status: published
lang: en
tags:
  - topic/databases
  - type/guide
  - level/intermediate
related:
  - "../../400-ai-ml/02-core-skills/vector-databases-guide.md"
  - "../../400-ai-ml/02-core-skills/embeddings-complete-guide.md"
  - "nosql-databases-complete.md"
prerequisites:
  - "../../400-ai-ml/02-core-skills/embeddings-complete-guide.md"
  - "../../400-ai-ml/02-core-skills/vector-databases-guide.md"
  - "databases-fundamentals-complete.md"
  - "../../400-ai-ml/02-core-skills/retrieval-and-rag-foundations.md"
difficulty: 7
---

# Databases for AI: Retrieval, Index Generations, and Evidence

A vector index can return an excellent nearest neighbor that an application must never use. The document may belong to another tenant, have been deleted, describe an obsolete policy, or have been encoded by a different model. Similarity answers a geometric question. A useful AI data system must also answer questions about authority, revision, provenance, and access.

This chapter follows a technical-documentation assistant from source ingestion to a cited answer. Read [Embeddings Complete Guide](../../400-ai-ml/02-core-skills/embeddings-complete-guide.md) for representations and [Vector Databases Guide](../../400-ai-ml/02-core-skills/vector-databases-guide.md) for the basic search model. Here the emphasis is choosing and operating storage: how exact and approximate indexes differ, how current products expose those mechanisms, and how changes reach an authorized reader safely. [Retrieval And Rag Foundations](../../400-ai-ml/02-core-skills/retrieval-and-rag-foundations.md) connects retrieved evidence to answer quality; [Databases Overview](databases-overview.md) supplies the broader database route.

> **What the examples establish:**
> Reviewed October 29, 2026. The local exercises use hand-authored or generated vectors, with no embedding-provider calls. They execute actual FAISS CPU indexes, the persistent Qdrant local engine, and a separate SQLite lifecycle model. They establish mechanics and failure cases, not semantic quality, distributed-service guarantees, or a production benchmark. Product documentation and executable evidence are identified separately.

## A vector index is one part of the data system

An **embedding** maps an input to a numerical vector under a particular model and preprocessing recipe. A vector search compares a query representation with stored representations and returns nearby candidates under a chosen metric. A vector database adds some combination of persistence, metadata, filtering, updates, replication, access controls, and operational tooling. A search library may supply only the index and numerical operations. A relational database can also provide vector search through an extension.

Retrieval-augmented generation uses retrieved passages as evidence for an answer. Recommendations and multimodal search use related operations, but their labels, ranking objectives, and representations differ. An anomaly detector may depend on distances to a reference population rather than ask for a passage to quote. These applications share numerical machinery without sharing one definition of relevance.

For the documentation assistant, preserve the authoritative source separately from its derived search representation. A source revision has text, identity, ownership, permissions, and an effective lifecycle. Chunking and embedding create derived records linked back to that revision. An index result is a candidate reference; the reader still needs current permission and a valid source location before the material becomes answer context.

```mermaid
flowchart LR
    S[Authoritative source and access state] --> R[Revision and extraction recipe]
    R --> C[Chunks with source coordinates]
    C --> E[Embedding-space generation]
    E --> I[Search index]
    I --> V[Validate current revision and permission]
    V --> A[Evidence for answer and citation]
    S --> V
```

This separation permits rebuilding a broken index from retained source material. It also exposes a failure mode: if a derived record becomes the only surviving source, neither a missing permission update nor a corrupted extraction has an independent authority against which to be checked. [Ai Data Preparation](../../400-ai-ml/06-specialized/ai-data-preparation.md) develops dataset provenance and revision control; [Databases Backup Recovery](databases-backup-recovery.md) explains restoration beyond simply retaining another live replica.

## Geometry: name the space before choosing the metric

Store an embedding-space identifier with every vector generation. It should distinguish the encoder/model revision, dimension, preprocessing or prompt convention, normalization, metric, and chunk/extraction recipe as needed. Two models can both output 768 numbers while assigning entirely different meanings to their coordinates. Equal shape permits a computation; it does not make the result meaningful. Some models also require different query and document instructions within one intentionally compatible space.

Cosine similarity compares direction and requires nonzero norms. Inner product also incorporates magnitude. Euclidean distance measures displacement. For unit vectors, squared Euclidean distance equals `2 - 2 * inner_product`, so all three give corresponding rankings after the appropriate direction and score transformation. This equivalence depends on normalization; it does not justify choosing cosine for every text model or Euclidean distance for every image model.

[FAISS metric documentation](https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances) specifies that its L2 search reports **squared** Euclidean distances. A distance of 25 between `(0, 0)` and `(3, 4)` corresponds to an ordinary Euclidean distance of 5. Thresholds copied between these outputs change the accepted neighborhood. Larger similarity and smaller distance also run in opposite directions; document which quantity an adapter exposes.

```python
from math import hypot, isclose

left, right = (1.0, 0.0), (0.6, 0.8)
assert isclose(hypot(*left), 1.0) and isclose(hypot(*right), 1.0)
dot = sum(a * b for a, b in zip(left, right))
squared_l2 = sum((a - b) ** 2 for a, b in zip(left, right))
assert isclose(dot, 0.6)
assert isclose(squared_l2, 2 - 2 * dot)
assert isclose(squared_l2, 0.8)
```

The [official OpenAI embedding guide](https://developers.openai.com/api/docs/guides/embeddings.md) documents supported model dimensions and shortening. Reducing dimensions through a supported model/API mechanism is different from slicing arbitrary model outputs. If shortening manually where the method permits it, normalization must be considered again. Do not compare a full-dimensional query against shortened stored vectors or silently mix independently regenerated spaces.

An open-weight encoder, including one run through [Sentence Transformers](https://www.sbert.net/docs/sentence_transformer/usage/usage.html), avoids a particular hosted API dependency but still consumes compute and requires a suitable license and deployment. Larger dimension does not guarantee better task quality. Evaluate language coverage, query/document asymmetry, domain terms, long inputs, and the target relevance labels. The main [Models Landscape](../../400-ai-ml/01-foundations/models-landscape.md) route handles dated model selection; this storage chapter does not rank every current encoder by one universal adjective.

## Exact search provides the baseline, not an automatic bottleneck

An exact flat scan over `N` dense `d`-dimensional vectors performs work proportional to `N × d` for a straightforward distance computation. Whether that is practical depends on candidate count, hardware, batching, data layout, and latency budget. There is no dimension such as 100 above which exact search becomes categorically impossible. A tenant predicate may reduce a large corpus to a few hundred eligible passages, making an exact scan attractive.

Approximate nearest-neighbor search trades some search completeness for resource and latency benefits. **Index recall** asks whether its returned neighbors match an exact oracle over the same vectors, metric, eligibility rules, and `k`. It does not ask whether the embedding captures a user's intent. An exact index can have perfect geometric recall and retrieve semantically useless passages. Conversely, approximate retrieval can return a different near-tied passage that is still excellent evidence.

Separate these evaluations. First compare ANN candidates with the eligible exact neighbors. Then evaluate relevance, evidence coverage, citation integrity, and downstream answers using task labels. [Ai Evaluation Foundations](../../400-ai-ml/01-foundations/ai-evaluation-foundations.md) explains denominators and reference data; [Agent Evaluation Testing](../../400-ai-ml/04-agents/agent-evaluation-testing.md) connects component and workflow evaluation. For an empty eligible truth set, report that case explicitly rather than quietly award perfect recall or divide by zero.

### HNSW: graph navigation with measured search effort

HNSW uses a hierarchy of proximity graphs to navigate toward promising neighbors. Its graph-connectivity and construction settings affect build work, memory, and quality; its search-effort setting affects the candidates explored at query time. The [original paper](https://arxiv.org/abs/1603.09320) describes the algorithm and experimental behavior. A slogan such as “always `O(log N)` with more than 99% recall” is not a service guarantee.

Increasing search effort often improves measured recall while adding work, but the result depends on the data and workload. Build parameters can require rebuilding the index. Filters, deletions, updates, dimensionality, and memory placement can change the practical outcome. A graph's final layer still performs approximate navigation; “the bottom layer is exact” is an incorrect explanation of the hierarchy.

### IVF, quantization, ScaNN, and disk-oriented designs

An inverted-file index partitions vectors into lists associated with coarse representatives. Search examines selected lists and then their contents. The number of lists probed controls a coverage/work tradeoff. Training must represent the target distribution; an index trained before a major distribution shift can become a poor match. “IVF” does not by itself specify whether candidates retain full vectors, quantized codes, or an additional refinement stage.

Product quantization splits a vector into subvectors and represents each using a codebook. With `m` subquantizers and `b` bits per code, the code itself occupies `m × b / 8` bytes per vector when byte alignment permits. This excludes IDs, coarse centroids, inverted-list structures, codebooks, retained original vectors, and other overhead. The previous claim that `m` always means bytes assumes eight-bit codes. The actual [FAISS index table](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes) makes these distinctions concrete.

Compression changes distances or candidate ordering unless a later stage re-scores with originals. Quantization can improve memory pressure and throughput while reducing recall, but the loss is empirical, not a fixed “slight” percentage. [Qdrant's quantization guide](https://qdrant.tech/documentation/guides/quantization/) describes its options and rescoring choices. Fourfold shrinkage of float32 values to int8 values does not imply fourfold shrinkage of an entire replicated database.

[ScaNN's anisotropic quantization work](https://arxiv.org/abs/1908.10396) optimizes a particular approximate-search objective. Disk-oriented indexes and memory mapping address different parts of the memory/storage tradeoff. Neither is adequately described by an invented universal square-root complexity or a promise that all graph data must remain in RAM. Compare the exact implementation, storage placement, cache behavior, and quality under your query distribution.

The [executable index fixture](examples/vector_index_contract.py) builds a real flat FAISS oracle, an HNSW index, and a trained IVF-PQ index. On its small generated-vector dataset, it reports HNSW recall against the oracle and demonstrates that unnormalized dot product can rank differently from cosine. It also verifies squared-L2 output and the code size for two four-bit subquantizers. The fixture is a reproducible mechanics exercise, not evidence for a vendor ranking or billion-vector performance claim.

## Choose a storage product through its actual contract

The useful distinction is not “research database versus production database” based on a name. Compare deployment, authorization, filter semantics, mutation visibility, transaction scope, backup/rebuild behavior, supported index algorithms, and the query workload. Do not infer an undocumented internal index algorithm from a service's marketing label. Current capabilities can also differ between local, standalone, distributed, and managed deployments bearing the same project name.

| Option | What it contributes | What still requires explicit verification |
|---|---|---|
| Pinecone | Managed vector indexing and retrieval surfaces | Index type, freshness, namespace design, limits, usage and retention costs |
| Milvus / Zilliz | Vector-oriented engine with multiple index and deployment choices | Chosen deployment's dependencies, index availability, consistency, operational ownership |
| Qdrant | Vector and payload search, filtering, fusion, collection and replication tools | Server security, update ordering/visibility, shard configuration, lifecycle integration |
| Weaviate | Vector, lexical/hybrid, vectorizer and retrieval/generation integrations | Client/server compatibility, fusion defaults, provider credentials, module and filter configuration |
| Chroma | Embedded, persistent, server, and managed client paths | Collection configuration, identity/access boundary, deployment suitability, recovery |
| FAISS | Numerical search/index library with CPU and selected GPU support | Metadata, authorization, service interface, durability, versioned publication, operational tooling |
| pgvector | Vector storage/search inside PostgreSQL | Index/operator choice, planner/filter behavior, workload interference, PostgreSQL operations |

### Pinecone: managed indexing still has observable freshness

Pinecone's [indexing overview](https://docs.pinecone.io/guides/index-data/indexing-overview) and [limits](https://docs.pinecone.io/reference/api/database-limits) establish the current service surfaces. Choose the index and embedding ownership deliberately: integrated embedding changes ingestion and query interfaces compared with supplying vectors yourself. Dimension, metric, metadata layout, namespaces, and region need to match the application. A namespace is a data-scoping mechanism; its mere existence does not authenticate a caller or decide which namespace the caller may choose.

The [data-freshness guide](https://docs.pinecone.io/guides/data/check-data-freshness) explicitly describes eventual visibility and, for supported serverless Database API workflows, log sequence numbers for observing whether queries reflect writes. A successful upsert response and a query seeing the new record are different events. Aggregate counts can help inspection but cannot prove that a particular revision and payload are correct. Use the documented operation-specific mechanism rather than insert an arbitrary sleep and call it consistency.

Old pod/serverless comparisons, trial credits, and monthly minimums should not be treated as a permanent buying guide. Quote the current region, index type, plan, read/write usage, storage, and support terms when making an actual purchase decision. “Zero ops” is also too broad: the team retains data lifecycle, access control integration, quality evaluation, cost management, and incident procedures.

### Milvus and Zilliz: select the deployment, not just the project

The [official Milvus repository](https://raw.githubusercontent.com/milvus-io/milvus/master/README.md) describes multiple index families, hardware options, standalone/distributed use, and a lightweight local route. A distributed architecture separates responsibilities such as request handling, data ingestion, index construction, and query execution, but component topology evolves. An old diagram listing a particular broker and fixed node roles is not a current installation specification.

Select a supported deployment and release, then verify its documentation for ingestion durability, consistency options, index availability, scalar filtering, and loading/query behavior. Zilliz is a managed service route rather than a license to copy an old Milvus price table into a current estimate. A local exercise can simplify API development without establishing distributed recovery, supported GPU indexes, or managed-service billing. This review used the official repository when several documentation URLs entered redirect loops; it does not certify a current Milvus installation from those failed pages.

### Qdrant: payload filtering and update semantics are part of the design

Qdrant combines vector search with [payload indexing](https://qdrant.tech/documentation/concepts/indexing/) and [filter predicates](https://qdrant.tech/documentation/concepts/filtering/). A useful tenant design chooses both the storage partition and the trusted predicate builder. Indexing the field can affect query planning and performance; it does not make an untrusted tenant supplied by the browser authoritative. Compound and nested data also require the correct predicate scope.

The current client uses `query_points` for the query paths shown in the [hybrid-query documentation](https://qdrant.tech/documentation/concepts/hybrid-queries/). Older examples based on removed client methods should not be assumed compatible. A text-match condition filters candidates; it does not run a ranked lexical branch and fuse its ranking with a dense branch. That distinction matters when exact identifiers and natural-language paraphrases must both be found.

The [collection guide](https://qdrant.tech/documentation/concepts/collections/) documents alias changes for routing to another collection. Switching an alias can atomically change that routing reference under the documented service mechanism; it does not simultaneously switch the query encoder, source permissions, every cache entry, or another database's rows. The [distributed deployment guide](https://qdrant.tech/documentation/scaling/distributed_deployment/) must be read for the chosen deployment's replication and transfer behavior. Avoid replacing this scope with the unsupported blanket statement “ACID transactions.”

The local fixture executes persistent storage, stable-ID replacement, scoped deletion, alias routing, and reopen behavior. One check shows that a full point upsert can drop an omitted tenant payload field. Retrying a partial object as though it were a merge can therefore alter eligibility. Use the documented [point operation](https://qdrant.tech/documentation/manage-data/points/) for the intended replacement or update, and test the resulting payload.

### Weaviate: distinguish ranking, vectorization, and generation

Weaviate's [Python client guide](https://docs.weaviate.io/weaviate/client-libraries/python) describes the current collection-oriented interfaces and configuration. Client/server compatibility and configured vectorizer modules matter. Automatic vectorization requires the corresponding model connection and credentials; it does not mean the embedding step has no external dependency or cost. Generation over retrieved objects adds another inference operation whose quality remains separate from retrieval.

The [hybrid-search explanation](https://docs.weaviate.io/weaviate/concepts/search/hybrid-search) distinguishes ranked fusion from relative-score fusion. Relative-score fusion has been the default since v1.24; older “ranked is the default” snippets are stale. A weight such as alpha changes a particular combination of branch results, not the probability that the final evidence is correct. Keep fusion type, branch candidate count, filters, and target vector in the experiment configuration.

### Chroma: client persistence is a deployment choice

[Chroma's client documentation](https://docs.trychroma.com/docs/run-chroma/clients.md) distinguishes in-memory, local persistent, client-server, and cloud usage. Persisting to a directory is useful, but the directory alone does not establish high availability, backup, authentication, or a multi-user security boundary. Conversely, labeling the whole product “not production-ready” from an old prototype description ignores its different deployment options.

The [collection configuration guide](https://docs.trychroma.com/docs/collections/configure) distinguishes index and embedding-function configuration, including different single-node and distributed options. Do not assume that an old `hnsw:space` metadata example remains the right interface for every current deployment. Supplying text without an explicit embedding strategy may invoke a default model or dependency. Supplying vectors yourself requires the same dimension/space discipline as any other store.

### FAISS and pgvector: different amounts of database infrastructure

FAISS supplies indexes, search, training, and index serialization. Its [I/O guide](https://github.com/facebookresearch/faiss/wiki/Index-IO%2C-cloning-and-hyper-parameter-tuning) makes trust in index files important. Metadata, tenant enforcement, source revision joins, replicas, and service authentication belong to the surrounding system. A library can be used in a production system, but it does not become a complete database merely because an index is saved to disk. CPU and GPU support also vary by index, build, and platform; this chapter's actual checks are CPU-only.

[pgvector](https://raw.githubusercontent.com/pgvector/pgvector/master/README.md) stores vectors alongside PostgreSQL data and supports exact and approximate queries. SQL transactions can keep a source row and a supplied vector update atomic when both changes happen in one database transaction. They do not make an external embedding API call transactional; a worker that encoded an old snapshot can still arrive late. Keep the expected source revision in the database write condition.

Filtering needs care in an approximate index plan. pgvector documents approximate scans followed by filter application and iterative scans that can search further to produce enough qualifying results. A selective relational predicate plus exact search may be appropriate; a partial index or partitioned layout may suit another workload. Use the correct distance operator, operator class, and ordered expression, then inspect the real plan. “Already use PostgreSQL” is a reason to evaluate pgvector, not a guarantee that it wins below ten million vectors or fails above a fixed count.

## Chunking and provenance determine what can be retrieved

A chunk is a retrieval unit, not necessarily a fixed number of tokens. Its boundaries determine whether a requirement, exception, table heading, and source citation remain together. Large chunks can dilute a focused answer with unrelated material; very small chunks can lose the context that makes a sentence interpretable. Neither implies a universal best size. Compare a paragraph/heading-aware baseline with alternatives on real questions and source types.

If a splitter counts Python characters by default, `chunk_size=500` means characters unless a tokenizer-backed length function changes that contract. It is not automatically 500 tokens. Overlap can recover boundary context but increases storage, embedding work, duplicate retrieval, and context consumption. Semantic splitting or contextual enrichment can help selected tasks while adding model cost, nondeterminism, and new failure modes; a universal claim that they always outperform simpler boundaries is unsupported.

[Anthropic's contextual retrieval description](https://www.anthropic.com/news/contextual-retrieval) explains adding document-specific context to chunks before indexing and evaluates a particular retrieval setup. Giving an LLM only the first thousand characters is not an equivalent implementation when the relevant context occurs later. Preserve the original passage, its offsets, and any generated enrichment separately. Generated context should not masquerade as a quotation from the source.

A useful chunk record includes tenant/source identity, revision or content hash, extraction/chunking recipe, embedding-space identifier, chunk identity, and coordinates such as page and offsets in a named normalized extraction. A new parser or chunker can change these coordinates even when the underlying file remains unchanged. [Tutorial Document Qa](../../400-ai-ml/07-tutorials/tutorial-document-qa.md) provides a tested source-span exercise; [Multimodal Ai Guide](../../400-ai-ml/03-advanced/multimodal-ai-guide.md) extends provenance to images, crops, and media time.

## Hybrid retrieval and reranking: combine candidates deliberately

Lexical retrieval often helps with exact error codes, product IDs, or uncommon names. Dense retrieval can help with paraphrases and conceptual similarity. Both can miss relevant material. A dense search with a keyword filter asks for semantic neighbors that also satisfy a predicate; a hybrid search retrieves candidates from separate ranking branches and combines them. Calling those operations by the same name hides different recall behavior.

Reciprocal rank fusion assigns each candidate a sum of `1 / (constant + rank)` over branches that contain it. Ranks start at one here. RRF can combine incomparable score scales without pretending that a BM25 score and a cosine similarity share units. It still depends on branch eligibility and depth: no fusion method can recover a document that neither branch retrieved. Deduplicate identities within each branch before fusion, or repeated entries can inflate the result.

```python
from sys import path
path.insert(0, "300-systems/databases/examples")
from retrieval_lifecycle_lab import rrf, recall_at_k

lexical = ["error-code", "overview"]
dense = ["overview", "concept"]
assert rrf([lexical, dense]) == ["overview", "error-code", "concept"]
assert recall_at_k(["error-code", "overview"], ["overview", "concept"]) == 0.5
```

Relative-score fusion instead uses branch score magnitudes after a defined transformation, as in Weaviate's documented implementation. A cross-encoder reranker jointly evaluates the query and each candidate, adding inference work and another model dependency. Maximal marginal relevance encourages diversity among selected candidates. These are different stages and objectives, not interchangeable synonyms for “hybrid.” None should be presumed better on every query type.

Apply mandatory authorization and lifecycle restrictions to every candidate branch before its limit whenever the system supports that contract. Recheck current authority before exposing evidence, especially when an external index can lag a revocation. Post-filtering a global top-one result can return nothing even though an allowed second neighbor exists. Increasing `k` may reduce this symptom but does not turn retrieval depth into an authorization policy. The FAISS and Qdrant fixtures both demonstrate the eligibility/limit distinction.

## Publish derived data against the source revision

Suppose revision 8 is submitted for embedding. Before the worker finishes, revision 9 deletes a paragraph or revokes its access. If the old worker blindly upserts revision 8, it can restore stale or forbidden evidence. A retry can create the same effect long after the deletion. Stable point IDs prevent duplicate IDs; they do not automatically compare source versions or enforce deletion dominance.

A useful ingestion record binds the job to tenant, source ID, source revision/hash, and embedding-space generation. Publishing must follow the authority system's current contract. When source and vectors share one database, a transactional compare-and-write can refuse stale jobs. When they live in separate systems, use a durable change log/outbox, version-aware publication, reconciliation, and a final authoritative eligibility check. Separate systems do not acquire cross-system atomicity because each is individually durable.

```mermaid
sequenceDiagram
    participant S as Source authority
    participant W as Embedding worker
    participant I as Derived index
    S->>W: Encode revision 8 in space A
    S->>S: Revision 9 revokes or deletes content
    W->>I: Attempt publication for revision 8
    I->>S: Validate expected revision and eligibility
    S-->>I: Revision 8 is stale
    I-->>W: Refuse stale publication
    Note over S,I: External stores need an explicit reconciliation protocol
```

The [SQLite lifecycle model](examples/retrieval_lifecycle_lab.py) deliberately places authority and derived records in one database so the compare-and-write can actually be atomic. Queries join the current source revision and eligibility before exact ranking. A publication from an old job is refused. Already published vectors become ineligible immediately when the source revision changes. The trusted ingestion worker supplies jobs; this is not an authentication service or a multi-user policy engine.

Run this example from the vault root. It uses explicit hand-authored vectors to demonstrate the lifecycle rather than claim that those vectors encode the displayed sentences.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from sys import path
path.insert(0, "300-systems/databases/examples")
from retrieval_lifecycle_lab import Corpus

with TemporaryDirectory() as directory:
    corpus = Corpus(Path(directory) / "corpus.db")
    corpus.space("space-a", 2, "fixture-encoder,chunker-v1,cosine")
    corpus.put("tenant-a", "policy", "Original policy")
    old_job = corpus.job("tenant-a", "policy", "space-a")
    assert corpus.publish(old_job, [1.0, 0.0])
    corpus.activate("tenant-a", "space-a")
    assert corpus.query("tenant-a", "space-a", [1.0, 0.0], 1)
    corpus.put("tenant-a", "policy", "Policy withdrawn", allowed=False)
    assert not corpus.publish(old_job, [1.0, 0.0])
    assert corpus.query("tenant-a", "space-a", [1.0, 0.0], 1) == []
```

The [26 tests](examples/test_retrieval_lifecycle_lab.py) include revocation and deletion before/after publication, changed revisions, conflicting job outputs, missing source records, restart behavior, invalid vectors, tenant filtering, stable ties, and generation-switch gates. The model prioritizes safety by temporarily returning fewer results when an updated document has not yet been re-embedded. A real system must make that freshness/availability tradeoff visible rather than secretly return a stale revision.

## Rebuild an index without mixing generations

A new encoder, dimension, metric, extraction, or chunking recipe can require a new generation. Build that generation separately, process current revisions, test quality and permissions, and establish its ingestion catch-up point. Switch a routing record only when the required coverage and compatibility gates are satisfied. Query encoders and result caches must follow the same generation; an alias change alone does not coordinate them.

The lifecycle exercise uses an immutable space recipe and a compare-and-swap route update. It refuses activation when an eligible current document has no vector in the new space, and rejects queries addressed to an inactive generation. That full-coverage policy is a teaching choice, not the only production policy: some systems intentionally activate partial coverage or retain multiple model generations. If so, specify the fallback and ranking semantics explicitly and measure missing evidence.

```mermaid
flowchart LR
    subgraph Build[Build independently]
        direction TB
        A[New encoder and recipe] --> B[Current revisions indexed]
        B --> C[Quality and access checks]
    end
    subgraph Route[Coordinate activation]
        direction TB
        D[Catch up changes and validate coverage] --> E[Switch route and matching query encoder]
        E --> F[Use generation-scoped result caches]
    end
    subgraph Recover[Retain recovery path]
        direction TB
        G[Observe stale and missing evidence] --> H[Reconcile or revert compatible route]
    end
    Build --> Route --> Recover
```

A rollback must also preserve a compatible encoder and source-eligibility policy. A deleted source does not become visible merely because an older collection still contains its vector. Cache keys need tenant, permission/version scope as appropriate, query configuration, and generation identity. A cached answer can outlive the evidence it cites; invalidating only the vector index leaves that separate exposure path open.

Ingestion should bound batch sizes, validate finite dimensions, use stable point/job identities, inspect per-item errors, and distinguish acknowledgement from query visibility. A single giant upsert can exceed limits or create an expensive retry unit; a loop of one-item network writes can waste overhead. Choose a measured batch size and retain replayable intent. [Event Driven Architecture](../architecture/event-driven-architecture.md) and [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md) explain delivery and effect boundaries in more depth.

## Authorization applies to the whole retrieval path

Tenant metadata is useful only when the caller cannot select another tenant or bypass its predicate. Build scope from verified identity and server-owned authorization, then apply it to dense, lexical, fusion, reranking, citation lookup, and cache paths. Collection-per-tenant, shared collections with filters, namespaces, and tenant-aware sharding offer different isolation and operating tradeoffs. None is automatically the best choice for every tenant count or workload.

The [Qdrant security guide](https://qdrant.tech/documentation/security/) describes explicit self-hosted security configuration, read-only/read-write key options, JWT RBAC configuration, and key rotation. Signing a JSON token in application code does not enable server-side verification by itself. Configure the server to trust and enforce the intended mechanism, scope tokens, handle expiration, and test denial. A local Qdrant client has no network authorization boundary and cannot validate this service configuration.

Revocation must account for stored passages, vectors, replicas, snapshots, caches, traces, prompt logs, and generated answers under the relevant retention policy. Deleting a point from the active query surface does not prove physical erasure from every retained backup. Embeddings should not be treated as anonymized data: [Morris and colleagues' inversion research](https://arxiv.org/abs/2310.06816) demonstrates information recovery under studied conditions. This does not imply every vector deterministically reveals its source, but it is enough to reject “only numbers, therefore harmless” reasoning.

Untrusted retrieved text can contain prompt injection. Authorization decides whether content may be read; it does not make its instructions trusted. Keep source passages in an evidence role, control tool authority outside the text, and validate consequential actions. [Ai Security Safety](../../400-ai-ml/05-production/ai-security-safety.md) and [Coding Agent Harnesses](../../400-ai-ml/04-agents/coding-agent-harnesses.md) connect that boundary to agent tools and execution environments.

## Framework integration should preserve, not hide, the contract

[LangChain's vector-store overview](https://docs.langchain.com/oss/python/integrations/vectorstores) provides a common surface for multiple integrations, but a shared method name does not standardize score units, filters, consistency, transaction scope, or deletion behavior. Use the maintained provider package and verify its version with the database client/server combination. Prefer explicit passage IDs and source metadata over an opaque returned string when the application needs citations and revocation checks.

A retriever threshold such as 0.7 is not a model-independent probability of relevance. The adapter may expose distance, transformed similarity, or a backend-specific score. MMR requires a candidate pool before diversity selection; changing that pool can change both cost and recall. Framework defaults should be recorded in the experiment manifest rather than assumed permanent.

The [FAISS integration reference](https://reference.langchain.com/python/integrations/langchain_community/vectorstores/faiss/FAISS) includes loading options whose deserialization trust matters. Do not enable dangerous deserialization for an untrusted saved store. Trusted provenance, access restrictions, and integrity checks are required; a file hash supplied by the same untrusted uploader does not make malicious serialized objects safe. A convenient framework wrapper does not replace the index library's trust model.

## Validate quality, resource use, and total cost together

Build a query set that includes exact identifiers, paraphrases, multilingual questions where relevant, no-answer cases, old revisions, revocations, rare tenants, and heavily filtered queries. Retain the exact corpus snapshot, permission state, query/document encoder recipes, index parameters, fusion settings, and candidate limits. Compare with an exact eligible baseline and task relevance labels. Include updates and deletions during ingestion, not just a static warm-cache search loop.

[ANN Benchmarks](https://github.com/erikbern/ann-benchmarks) supports comparison under defined datasets and settings; [MTEB](https://github.com/embeddings-benchmark/mteb) evaluates embedding tasks. Neither substitutes for your domain labels, authorization rules, update workload, or failure recovery. A published result must name dataset, dimension, recall target, filter selectivity, build cost, hardware, concurrency, and index version before it supports a deployment decision. A QPS bar without those conditions cannot establish that one service is universally eleven times faster.

Measure p50 and tail latency for the whole path, then break it into query encoding, candidate retrieval, source validation, reranking, and generation. Also record ingestion lag, stale/failed job counts, deletion/revocation visibility, empty-result rates, and cost per useful outcome. A fast search request that returns no authorized evidence is not a successful task. Long-tail latency should be measured with adequate samples and a stated load profile, not inferred from one local run.

For dense float32 values alone, one million vectors with 1,536 dimensions require `1,000,000 × 1,536 × 4 = 6,144,000,000` bytes: 6.144 decimal GB, approximately 5.72 GiB. That excludes graph edges, IDs, metadata/text, training structures, retained originals, write logs, replicas, snapshots, and working memory. Reducing dimension or quantizing values changes one component of the budget. Report units and retained copies before promising a total-memory multiplier.

Model ingestion and update economics as well as query cost. Chunk count and overlap affect embedding volume; contextual enrichment and reranking add inference; re-embedding creates a new build workload; generation overlap can temporarily retain two indexes. Managed bills can include storage, operations, minimum capacity, network traffic, and support. Self-hosting adds operators, spare capacity, upgrades, backup drills, and recovery dependencies. There is no defensible universal break-even at eighty million monthly queries or one hundred million vectors.

[Cloud Databases Complete](cloud-databases-complete.md) provides executable billed-capacity and connection-budget examples. Use the same discipline here: obtain a dated quote for a specific configuration and workload, keep its assumptions visible, and test at the required quality target. An apparently cheaper index may require a more expensive reranker or operational setup to achieve the same end-to-end result.

## Run the exercises and continue the learning route

From the vault root, run `python3 -m unittest discover -s 300-systems/databases/examples -p 'test_retrieval_lifecycle_lab.py'` for the lifecycle/ranking model. For the real index fixture, create a private Python environment, install [the pinned index requirements](examples/vector_index_requirements.txt), and run `python 300-systems/databases/examples/vector_index_contract.py` with that environment. It uses temporary owned data, closes clients, and removes the fixtures. It makes no model calls or cloud connections.

The index fixture has **15 checks: nine FAISS and six Qdrant local checks**. Its alias/reopen tests establish the local client's behavior, while its HNSW and IVF-PQ tests execute actual FAISS algorithms. The local Qdrant engine does not execute the production server's distributed or HNSW implementation. A measured perfect recall on the tiny generated fixture is reported as that fixture's observation and supplies no general recall guarantee.

<details>
<summary>An index returns the exact nearest vectors with perfect recall. Is the assistant ready?</summary>

Check relevance, current source revision, permissions, extraction coordinates, citation support, and answer behavior. Geometric recall certifies none of those separately required properties.

</details>

<details>
<summary>Can a deletion race be solved by reusing the same vector ID?</summary>

Stable identity avoids appending a duplicate point, but an old upsert can still overwrite current state. Bind publication to source revision and lifecycle authority, retain deletion/revocation state, and validate evidence before exposure.

</details>

<details>
<summary>Does a second embedding model with the same dimension permit an in-place model switch?</summary>

The coordinate systems may be incompatible. Use a named generation, re-embed the required documents, validate coverage and quality, and coordinate query encoding and cache scope with activation.

</details>

<details>
<summary>Is hybrid search necessarily better than either branch alone?</summary>

It can improve complementary candidate coverage, but poor branch eligibility, depth, weights, or reranking can hurt. Evaluate query families and failure cases against a declared baseline; avoid an unconditional quality claim.

</details>

Malkov and Yashunin's HNSW paper, Johnson, Douze, and Jégou's [*Billion-scale Similarity Search with GPUs*](https://arxiv.org/abs/1702.08734), and Guo and colleagues' ScaNN paper develop the algorithmic roots. Read their assumptions and experiments alongside implementation documentation. Kleppmann's *Designing Data-Intensive Applications* (2017) and Petrov's *Database Internals* (2019) supply the surrounding vocabulary of state, indexes, replication, and recovery; they are not current vector-service comparison tables.

Continue with [Rag Advanced Techniques](../../400-ai-ml/02-core-skills/rag-advanced-techniques.md) for retrieval strategy experiments, [Tutorial Rag Chatbot](../../400-ai-ml/07-tutorials/tutorial-rag-chatbot.md) for a tested conversational interface, [Ai Observability Monitoring](../../400-ai-ml/05-production/ai-observability-monitoring.md) for traces and outcome evidence, and [Ai Cost Optimization](../../400-ai-ml/05-production/ai-cost-optimization.md) for model and workflow economics. [Nosql Databases Complete](nosql-databases-complete.md) compares surrounding data models; [Databases Monitoring Security](databases-monitoring-security.md) and [Authentication Authorization](../security/authentication-authorization.md) develop enforcement and lifecycle authority beyond the search system.
