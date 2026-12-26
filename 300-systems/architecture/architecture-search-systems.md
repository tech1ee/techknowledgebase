---
title: "Search Systems: Analysis, Ranking, and Reliable Indexes"
created: 2025-12-22
modified: 2026-10-29
technical_review: 2026-10-29
type: concept
status: published
lang: en
tags:
  - topic/architecture
  - search
  - elasticsearch
  - full-text
  - relevance
  - type/concept
  - level/intermediate
related:
  - "architecture-overview.md"
  - "../databases/databases-overview.md"
  - "caching-strategies.md"
  - "../../400-ai-ml/01-foundations/ai-ml-overview-v2.md"
prerequisites:
  - "api-design.md"
  - "../databases/databases-fundamentals-complete.md"
  - "caching-strategies.md"
difficulty: 6
---

# Search Systems: Analysis, Ranking, and Reliable Indexes

A search system turns an information need into eligible candidates and then orders those candidates. A customer looking for running shoes may want a broad category, a specific model, or an exact stock-keeping unit. Those requests need different matching rules even when they use the same search box. The system must also keep unpublished, deleted, and foreign-tenant products out of results, counts, suggestions, and snippets.

This chapter follows a product catalog from source records to ranked results. It develops inverted indexes, text analysis, BM25, mappings, queries, facets, distributed execution, indexing visibility, and pagination. Read [Databases Fundamentals Complete](../databases/databases-fundamentals-complete.md) for source records and transactions, [Api Design](api-design.md) for request boundaries, and [Caching Strategies](caching-strategies.md) for retained result validity. [Aiml Databases Complete](../databases/aiml-databases-complete.md) extends this route into vector indexes and generation management.

> **Review and executable scope:**
> Reviewed October 29, 2026. The linked exercises execute SQLite FTS5, source/index triggers, WAL snapshots, and a separate declared BM25/ranking model. Elasticsearch examples are current source-reviewed JSON illustrations, not a claim that an Elasticsearch cluster was run. A local lexical engine can verify mechanisms without proving distributed-service or semantic-relevance behavior.

## Decide what “matching” means

A substring predicate asks whether a sequence of characters occurs in a value. A token query asks whether analyzed terms occur, possibly in particular positions. An exact identifier query asks whether a structured field equals a specified value. A semantic retriever compares learned representations. These are different operations; changing from one to another can change the result even if execution takes the same time.

`LIKE '%run%'` may match `running`, `brunch`, and other strings containing those characters. A stemmed token query for `run` may match `running` while excluding `brunch`. Neither behavior is automatically more correct: a code-search request and a natural-language catalog request can prefer different semantics. An analyzer does not infer every synonym, product relationship, or intent merely because it tokenizes text.

SQL is not limited to substring scans. [PostgreSQL full-text search](https://www.postgresql.org/docs/current/textsearch.html) provides text-search representations and queries, while [pg_trgm](https://www.postgresql.org/docs/current/pgtrgm.html) supports indexed similarity and applicable `LIKE`/regular-expression searches. [SQLite FTS5](https://www.sqlite.org/fts5.html) provides another real full-text engine. Whether a separate search service helps depends on capabilities, workload, and operational separation, not a universal claim that SQL is dozens of times slower.

Define the search contract before benchmarking it. Record language and punctuation rules, required structured restrictions, phrase behavior, typo handling, ranking objective, source freshness, and response shape. A fast query that finds a different population is not an equivalent-performance comparison. Keep an exact SKU lookup available when the user supplied an exact SKU, rather than force every identifier through a linguistic analyzer.

## From documents to an inverted index

A forward view maps a document to its terms. An **inverted index** maps a term to a postings list of matching document identities. Depending on the index configuration, postings can also carry term frequencies, positions, and offsets. Frequencies support scoring, positions support phrase/proximity queries, and offsets can help identify source spans for presentation.

For example, after simple lowercasing, `quick fox` and `quick rabbit` produce `quick → {1,2}`, `fox → {1}`, and `rabbit → {2}`. An AND query intersects postings; an OR query forms a union. Ranking adds more work after identifying potential matches. Phrase search needs ordering/position information: a document containing both `running` and `shoes` need not contain the phrase `running shoes`.

Do not summarize all this as constant-time search. Term lookup, postings traversal, phrase verification, filtering, score computation, top-k selection, and distributed coordination each contribute. A common term can have a very long postings list. Frequent phrases, broad expansions, and aggregations can require substantial work even though an inverted index avoids a naive character scan of every document.

```mermaid
flowchart LR
    S[Source records and permissions] --> A[Field mapping and text analysis]
    A --> P[Terms, postings, positions]
    Q[Query and verified scope] --> C[Eligible candidates]
    P --> C
    C --> R[Ranking and deterministic ordering]
    R --> V[Current-source validation and safe snippets]
    V --> U[Results, facets, and next-page state]
```

The index remains derived state unless the application deliberately makes it authoritative under a documented write/recovery contract. An acknowledged search-index write does not automatically update a separate product database, and a database commit does not automatically update an external index. [Event Driven Architecture](event-driven-architecture.md) connects source changes, durable intent, replay, and derived projections.

## Text analysis is a schema decision

Elasticsearch's [analysis documentation](https://www.elastic.co/docs/manage-data/data-store/text-analysis) describes character processing, tokenization, and token filters. A tokenizer does more than split on spaces: punctuation, Unicode boundaries, and language-specific conventions matter. Lowercasing, stop-word removal, stemming, and synonyms change the terms the system can match.

Use a small inspection corpus before a large import. Test `running`, `run`, an exact error code such as `E-104`, accented names, hyphenated product names, and identifiers such as `C++`. An analyzer useful for English prose can erase meaningful distinctions in programming-language names or SKUs. A stemmer maps selected word forms; it is not a general semantic interpreter and need not merge every related word.

Index-time and search-time analysis must be intentionally compatible, but they need not be identical. A field can specify a separate search analyzer. [Synonym graph processing](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter) is particularly relevant for multiword alternatives. Expanding every synonym indiscriminately can broaden candidates or alter phrase behavior; test directed versus equivalent substitutions against real queries. A changed index-time analyzer generally requires an appropriately rebuilt index for existing documents.

In Elasticsearch, a [`text` field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/text) serves analyzed text use cases. A [`keyword` field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) serves single-value term use cases such as identifiers, filters, sorting, and buckets, with its configured normalization and limits. A multi-field can expose both analyzed and structured forms of one value. “Keyword always stores every byte untouched” overlooks optional normalization and mapping settings.

## BM25: explain the score without calling it a probability

Term-frequency/inverse-document-frequency models increase the influence of terms that are informative about a document. BM25 adds saturating term frequency and a configurable length effect. A common teaching convention writes one term's contribution as:

$$
\mathrm{IDF}(t)\enspace \frac{f(t,d)(k_1+1)}{f(t,d)+k_1(1-b+b|d|/\mathrm{avgdl})},
\qquad
\mathrm{IDF}(t)=\log\left(1+\frac{N-\mathrm{df}(t)+0.5}{\mathrm{df}(t)+0.5}\right).
$$

Here `f` is the term frequency, `df` the number of documents containing the term, and `avgdl` the average document length under the model's analysis/statistics convention. Increasing frequency has diminishing benefit rather than making a repeated word linearly more relevant. With a nonzero length-normalization parameter `b`, the same frequency in a longer document can receive less weight. This is a scoring preference, not proof that a short document is always a better answer.

The [current Lucene BM25 implementation](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/similarities/BM25Similarity.java) is the primary reference for its actual scoring convention. Do not expect a rounded textbook calculation to reproduce engine values exactly: constants, field statistics, norms, boosts, and implementation choices matter. Scores from different queries, index generations, or independently configured engines are not calibrated relevance probabilities.

The [ranking model](examples/search_ranking_lab.py) deliberately uses the formula above, an ASCII lowercase tokenizer without stemming, and deduplicated query terms. It makes those choices inspectable rather than claiming Lucene parity. This worked query gives the shortest document containing both requested terms the highest score under that model:

```python
from sys import path
path.insert(0, "300-systems/architecture/examples")
from search_ranking_lab import rank

documents = {
    "a": "the quick brown fox jumps",
    "b": "quick brown rabbits jump over lazy cats today",
    "c": "the fox is quick and smart",
}
assert [identity for identity, score in rank(documents, "quick fox")] == ["a", "c", "b"]
```

SQLite FTS5's `bm25()` returns a convention in which smaller values rank first; the runtime fixture checks that behavior. Blindly sorting every backend score descending can therefore invert results. An adapter must describe its quantity, direction, and normalization before another component uses a threshold or combines it with a vector score.

## Design the mapping and request together

The following Elasticsearch mapping is an illustration of an English catalog schema. It uses integer minor currency units and a currency field so a price filter has defined units. A separate keyword `doc_id` supplies a sortable logical identity; it is not the restricted metadata `_id` field. The JSON is parseable as written; creating it requires an authorized compatible cluster and an explicit index-creation request.

```json
{
  "mappings": {
    "dynamic": "strict",
    "properties": {
      "doc_id": { "type": "keyword" },
      "tenant_id": { "type": "keyword" },
      "visibility": { "type": "keyword" },
      "sku": { "type": "keyword" },
      "title": {
        "type": "text",
        "analyzer": "english",
        "fields": { "raw": { "type": "keyword" } }
      },
      "body": { "type": "text", "analyzer": "english" },
      "price_minor": { "type": "long" },
      "currency": { "type": "keyword" },
      "updated_at": { "type": "date" },
      "attributes": {
        "type": "nested",
        "properties": {
          "name": { "type": "keyword" },
          "value": { "type": "keyword" }
        }
      }
    }
  }
}
```

Nested data needs an explicit relationship scope. If one product has `{name: color, value: blue}` and `{name: size, value: medium}`, an independent test for any name `color` and any value `medium` can combine different objects. A [nested mapping/query](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/nested) preserves the within-object relationship when that is the intended contract. Flat object arrays, parent/child designs, and denormalized documents have different query and update costs.

A `match` query analyzes text; a `term` query addresses indexed terms directly and is commonly appropriate for exact keyword fields. Use structured filters for verified tenant scope, publication state, currency, ranges, and other eligibility rules. Use scoring clauses when they contribute to ordering. A title boost expresses a ranking preference; it does not guarantee that every title match outranks every body match.

The [`bool` query reference](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query) distinguishes `must`, `filter`, `should`, and `must_not`. A `should` clause is not always required: when `must` or `filter` clauses are present, its default minimum can be zero. Set `minimum_should_match` when the business contract requires those alternatives. Omitting it can turn an intended matching condition into only an optional score boost.

Filter context avoids relevance scoring for its clauses and may allow useful caching, but does not guarantee that every filter is cached or that every request becomes faster. Cardinality, query shape, reuse, planner decisions, and resource pressure matter. Apply mandatory scope at candidate selection, not by discarding foreign results after a global top-k. Reuse the same policy for counts, facets, suggestions, exports, and document fetches.

## Distributed execution, facets, and partial results

An Elasticsearch index can be divided into primary shards with replica copies. Nodes can have different roles for cluster management, data, ingest, and coordinating work. A request typically fans out to selected shard copies and gathers local results into a response; routing and other mechanisms can restrict the participating shards. It is misleading to describe every search as contacting every copy of every shard.

Fan-out introduces memory, network, merge, and tail-latency costs. More shards can distribute storage and execution, but also increase coordination and recovery overhead. More replicas can provide additional read capacity or resilience under a suitable placement, yet cannot eliminate a hot query, a saturated coordinator, or the cost of every replica update. Replicas also do not replace independent backups or a tested source-to-index rebuild.

[Shard-sizing guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) is a starting point for experiments, not a formula that turns every thirty gigabytes into one required shard. Consider document count, field count, mappings, query fan-out, update load, recovery time, and hardware. Primary shard settings are not an arbitrary live resize knob, but supported [split](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-split), [shrink](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-shrink), and reindex workflows can change the target layout under their conditions. “Shard count can never change” omits those workflows.

Facets summarize a population. Specify whether a category count uses all authorized matches, the current filters, or the current filters except the category's own selection. A price histogram is not meaningful if its values mix currencies. A facet computed outside the tenant or permission predicate can reveal information even when individual result documents are hidden.

A distributed [`terms` aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) may return approximate bucket counts under its documented collection/truncation behavior. Increasing a returned bucket count is not proof of exactness, and sub-aggregations can inherit error. Inspect completeness, error information, and the response's shard/timeout status before presenting a count as an exact business total. Search analytics and an accounting report may need different source and completeness contracts.

## Acknowledgement, refresh, and source change ordering

Elasticsearch is a near-real-time search system. Its [refresh documentation](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) describes making recent operations available to search by opening searchable segments. A successful index acknowledgement is not the same event as query visibility, and refresh is not a synonym for a durable commit in every storage system. Configure the freshness behavior required by the workflow rather than force an expensive refresh after every individual document.

For a read-after-write workflow, the relevant API refresh option or a documented visibility protocol may be appropriate. A wait-for-refresh operation still needs an application deadline, error handling, and a clear interpretation of an ambiguous response. An observed count is not enough to prove that one particular source revision was indexed correctly.

[Bulk indexing](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-bulk) amortizes request overhead but has per-item outcomes. A transport-level success does not make every item successful. Use bounded batches, inspect item errors, retain stable source identities and revisions, and retry only with the correct intent and conflict policy. A failed mapping or malformed record should not silently disappear from a supposedly complete rebuild.

A source outbox/change log makes committed update intent replayable. Late old updates must not overwrite a newer source revision or resurrect a deletion. Preserve version/tombstone state and an authoritative permission policy. The lifecycle exercises in [Aiml Databases Complete](../databases/aiml-databases-complete.md) develop this race independently of a particular search service. A query cache also needs the relevant source/index generation and identity scope, as explained in [Caching Strategies](caching-strategies.md).

```mermaid
sequenceDiagram
    participant D as Source database
    participant W as Index worker
    participant I as Search index
    participant Q as Reader
    D->>D: Commit revision and durable change intent
    D->>W: Deliver revision under replay contract
    W->>I: Version-aware index update
    I-->>W: Operation acknowledgement
    Note over I,Q: Search visibility is a separate boundary
    Q->>I: Query eligible searchable generation
    I-->>Q: Candidates with source identities
    Q->>D: Validate current access and revision as required
```

## Pagination needs both an order and a stable view

Offset pagination asks the engine to find and discard earlier hits; large offsets can increase work and consume resources across shards. Keyset-style continuation avoids treating every deep page as a fresh large offset, but `search_after` alone does not freeze the corpus. Inserts, deletes, changed scores, and unstable ties can otherwise duplicate or skip results between pages.

The [Elasticsearch pagination guide](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) describes using a point in time (PIT) with a stable sort. PIT requests add an implicit `_shard_doc` tie-breaker. Preserve the complete returned sort array, the unchanged query/sort contract, and the appropriate current PIT identifier for subsequent requests. Do not invent a cursor by copying only the score and document ID when another returned sort value participates.

The metadata [`_id` field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-id-field) is restricted from sorting and aggregations. Use a suitable doc-values-enabled field for an explicit logical identifier, or the documented PIT tie-breaker behavior. Application cursors should also be bound to the authorized query/scope, sort, and snapshot; an opaque token is not itself an authorization decision.

After creating a suitable PIT, the first search body could have this shape. The application supplies the verified scope and actual PIT ID; this is a source-reviewed illustration rather than an executed Elasticsearch request:

```json
{
  "pit": { "id": "<pit-id>", "keep_alive": "1m" },
  "size": 20,
  "_source": ["doc_id", "title", "sku", "price_minor", "currency"],
  "query": {
    "bool": {
      "must": [
        { "multi_match": { "query": "running shoes", "fields": ["title^3", "body"] } }
      ],
      "filter": [
        { "term": { "tenant_id": "tenant-a" } },
        { "term": { "visibility": "published" } },
        { "term": { "currency": "USD" } },
        { "range": { "price_minor": { "lte": 10000 } } }
      ]
    }
  },
  "sort": [{ "_score": "desc" }, { "doc_id": "asc" }]
}
```

A PIT gives a stable search view under its contract; it does not make previously visible content safe after a new permission revocation. Decide whether current authoritative access/revision checks must reject a hit even if that means fewer results on a retained snapshot. Filtering hits afterwards does not repair counts or suggestions computed over revoked content; those surfaces need the corresponding current-policy decision. Protect and release snapshot resources, impose continuation lifetimes, and distinguish an expired snapshot from “no more matches.”

The [fixed-ranking pagination model](examples/search_ranking_lab.py) isolates the ordering problem. It captures a supplied immutable ranking, advances after an exact last-row tuple, and rejects a tuple absent from that ranking. This is not a network-safe signed cursor or an Elasticsearch PIT implementation. It gives a small oracle for tests without pretending to simulate a distributed index.

## Typo handling, autocomplete, snippets, and semantic retrieval

[Fuzzy term queries](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-fuzzy-query) use a defined edit-distance expansion rather than general intent recognition. Expansion limits and prefix choices affect cost and recall. Autocomplete can use purpose-built prefix/edge-ngram/completion structures, each with ingestion and memory costs. An unrestricted leading wildcard or broad expansion is not an inexpensive replacement for a designed suggestion index.

Suggestions can leak private names or document titles even if the main search route is scoped correctly. Apply the relevant authorization and lifecycle rules to them as well. Test identifier lookups, misspellings, empty queries, short prefixes, and unsupported syntax separately; these query families can have different relevance and resource objectives.

[Highlighting](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/highlighting) identifies presentation fragments; it is not proof that every highlighted term satisfied the complete Boolean condition. Snippet text remains untrusted source content. Escape or sanitize it under a deliberate rendering policy rather than concatenate raw source and markup into a page. The SQLite fixture demonstrates a snippet that contains both match markers and a raw `<img>` tag; adding markers did not sanitize the original bytes.

Dense retrieval can add candidates with similar learned representations when lexical overlap is weak. It can also miss exact codes or retrieve a plausible but wrong topic. A text filter over dense candidates is different from retrieving a ranked lexical branch and fusing the branches. [Vector Databases Guide](../../400-ai-ml/02-core-skills/vector-databases-guide.md) and [Aiml Databases Complete](../databases/aiml-databases-complete.md) explain exact/ANN baselines, eligible candidate selection, reciprocal-rank fusion, and generation identity.

Reranking can improve ordering within the supplied candidate set but cannot recover evidence excluded from all branches. Do not promise that hybrid search always wins or that vector search “understands meaning” without error. Evaluate language, identifier, paraphrase, stale-source, and no-answer cases under the same access policy. [Rag Advanced Techniques](../../400-ai-ml/02-core-skills/rag-advanced-techniques.md) connects those experiments to downstream evidence and answers.

## Run a real lexical engine before trusting an abstraction

The [SQLite FTS5 fixture](examples/sqlite_search_contract.py) creates an external-content index over a catalog table, with insert/update/delete triggers and a `porter unicode61` tokenizer. It executes stemming, phrase positions, Boolean matching, exact SKU lookup, quoted user phrases, tenant filtering before ranking limits, facet population, weighted BM25 order, and snippet extraction. Its tokenizer differs deliberately from the ASCII ranking model and from an Elasticsearch `english` analyzer; their outputs are not assumed identical.

The same fixture updates source rows and postings in one SQLite transaction, verifies rollback, and holds a WAL reader snapshot across a committed writer update. A new reader sees the committed source/index state while the existing snapshot retains its earlier view. This is actual SQLite snapshot behavior, not a demonstration of Elasticsearch refresh or PIT internals.

It also deliberately removes derived postings while leaving the source row intact. An external-content FTS row count can still equal the source count even though a matching query misses the document. A rebuild restores the postings from the source. This counterexample is useful well beyond SQLite: counts alone do not prove that the searchable content, fields, revision, or access metadata are correct.

Run `python3 300-systems/architecture/examples/sqlite_search_contract.py` from the vault root for **19 actual engine checks**. The fixture creates private temporary files, closes its connections, and removes its data. The [18 ranking/model tests](examples/test_search_ranking_lab.py) run with `python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_search_ranking_lab.py'`. No search cluster, embedding provider, or external account is required for these exercises.

## Evaluate relevance and operate the whole path

Construct a query set with judged relevant documents, graded usefulness where appropriate, exact known-item queries, spelling variations, ambiguous queries, language cases, stale documents, and empty eligible populations. Record the corpus snapshot, analysis/mapping, query configuration, eligibility policy, and index generation. Query latency and relevance are only comparable when those conditions are known.

Precision measures the relevant share of retrieved results; recall measures the retrieved share of the relevant reference population. Ranking metrics add position sensitivity. An NDCG convention can use gain `(2^grade - 1)` discounted by `log2(rank + 1)`, normalized by the ideal ranking under the same labels and cutoff. Other gain conventions exist, so state yours. Unjudged is not necessarily irrelevant in the world; treating it as zero is an evaluation convention that can bias an incomplete test set.

```python
from sys import path
path.insert(0, "300-systems/architecture/examples")
from search_ranking_lab import ndcg

labels = {"exact-answer": 3, "background": 1}
assert ndcg(["exact-answer", "background"], labels, 2) == 1.0
assert ndcg(["background", "exact-answer"], labels, 2) < 1.0
```

A graded relevance score does not establish current permission, source freshness, or factual entailment. Keep those as separate acceptance dimensions. [Ai Evaluation Foundations](../../400-ai-ml/01-foundations/ai-evaluation-foundations.md) develops the evaluation contract, while [Ai Observability Monitoring](../../400-ai-ml/05-production/ai-observability-monitoring.md) explains how to retain stage and outcome evidence without logging private passages indiscriminately.

Operational measurements should include indexing/backlog lag, rejected and retried items, refresh/visibility behavior, query and end-to-end tail latency, fan-out, resource pressure, partial-result rates, empty eligible responses, and recovery/rebuild time. Expensive aggregations, sorting, large source fields, broad expansions, and over-sharding deserve profiling before an architectural rewrite. Source filtering can reduce response work but is not a document-authorization mechanism.

Separate a schema/index migration from an application release. Build a new generation, replay/catch up source changes, verify mappings, search results and access rules, then use a documented [alias operation](https://www.elastic.co/docs/manage-data/data-store/aliases) where appropriate to change routing. The alias does not simultaneously update another database, query encoder, cache, or client. Keep a compatible rollback/reconciliation plan and preserve deletion/revocation state across generations.

Elasticsearch and [OpenSearch](https://opensearch.org/about.html) are distinct evolving projects. Assess the intended release, deployment, client/API compatibility, license, and required features rather than assume a fork relationship makes every current interface interchangeable. A familiar Python wrapper can hide transport details but not partial bulk failures, unsupported mappings, refresh semantics, or a missing authorization predicate.

## Foundations, connections, and questions

Manning, Raghavan, and Schütze's *Introduction to Information Retrieval* (2008) develops the classical vocabulary from postings and evaluation through probabilistic models. Its [publisher record](https://www.cambridge.org/core/product/identifier/9780511809071/type/book) provides a stable reading entry point. Robertson and Zaragoza's *The Probabilistic Relevance Framework: BM25 and Beyond* (2009) develops the probabilistic model family; Gerard Salton's work supplies historical roots for vector-space retrieval. Read these foundations alongside current engine documentation rather than treat an implementation's present scoring convention as the only possible IR model.

Continue with [Databases Replication Sharding](../databases/databases-replication-sharding.md) and [Architecture Distributed Systems](architecture-distributed-systems.md) for fan-out, replicas, and failure behavior; [Database Design Optimization](../databases/database-design-optimization.md) for typed schemas and query plans; and [Caching Strategies](caching-strategies.md) for query/result cache identity. [Architecture Overview](architecture-overview.md) connects this to the wider architecture route. The practical search question is how the entire system produces a useful, authorized, current result under its measured resource budget.

<details>
<summary>Why can an index contain a document while a query still misses it?</summary>

Check analysis, field mapping, candidate restrictions, revision, searchable visibility, and postings integrity. The SQLite external-content example even retains a matching row count after its postings are deliberately removed.

</details>

<details>
<summary>Does a `should` clause always require at least one listed alternative?</summary>

No. Its effective minimum depends on the containing Boolean query and explicit settings. A query with mandatory filters can leave those alternatives optional unless the request sets the required minimum.

</details>

<details>
<summary>Does stable pagination make a revoked document safe to return?</summary>

Stable ordering and snapshot consistency are separate from current access authority. A retained snapshot can contain content whose eligibility changed. Apply the workflow's required current-policy check.

</details>

<details>
<summary>Can a perfect BM25 arithmetic test certify search relevance?</summary>

It verifies a declared scoring model. Relevance still needs domain judgments, query-family evaluation, analysis tests, and appropriate evidence/freshness/access checks.

</details>
