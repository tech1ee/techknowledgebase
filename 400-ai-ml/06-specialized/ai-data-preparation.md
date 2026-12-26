---
title: "Preparing AI Data: Evidence, Chunking, Dataset Design, and Corpus Lifecycles"
created: 2026-01-11
modified: 2026-10-27
sources_checked: 2026-10-27
type: guide
status: published
lang: en
tags:
  - topic/ai-ml
  - type/guide
  - level/intermediate
prerequisites:
  - "../01-foundations/llm-fundamentals.md"
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../02-core-skills/vector-databases-guide.md"
related:
  - "../02-core-skills/rag-advanced-techniques.md"
  - "../05-production/ai-fine-tuning-guide.md"
  - "../07-tutorials/tutorial-rag-chatbot.md"
  - "../../300-systems/databases/database-design-optimization.md"
---

# Preparing AI Data: Evidence, Chunking, Dataset Design, and Corpus Lifecycles

A return-policy assistant retrieves the sentence “Items may be returned within thirty days.” The original document immediately qualifies it: opened items have a seven-day window. During extraction, that qualification became a detached footnote; during indexing, it became a separate chunk. The answer is wrong even though the model accurately repeats the text it received.

Data preparation determines what a system can observe, which distinctions survive transformation, and how an answer can be traced back to its source. It is broader than removing empty rows or choosing a chunk size. A useful pipeline preserves meaning and access boundaries, makes versions explicit, and supplies evidence that its output is fit for a particular use.

This chapter assumes the embedding and retrieval mechanisms in [Embeddings](../02-core-skills/embeddings-complete-guide.md) and [Vector Databases](../02-core-skills/vector-databases-guide.md). By the end, you should be able to design an ingestion contract, explain a chunking tradeoff, detect a leaking dataset split, and reproduce a corpus update that leaves no obsolete chunks visible.

## Distinguish the three uses of data

A retrieval corpus supplies evidence at inference time. A training dataset changes model behavior through optimization. An evaluation dataset measures behavior under a defined task distribution and rubric. The same source document can contribute to all three, but the transformations and separation rules differ.

For retrieval, preserve source identity, structure, effective dates, and permissions. For training, decide which input-output behavior should be learned and whether the examples demonstrate it correctly. For evaluation, establish an independent criterion for success and avoid leaking answers or closely related cases into development. A single folder named `clean_data` obscures these responsibilities.

A document's presence in the retrieval corpus is not automatically evaluation leakage: a grounded question may intentionally require consulting that document. Leakage occurs when the experimental setup gives access to information that should not be available under the intended task, or when test examples influence development choices. State whether the evaluation tests answering from a known corpus, generalization to new documents, future policies, or unseen task types.

The [Datasheets for Datasets proposal by Gebru and colleagues](https://arxiv.org/abs/1803.09010) offers a useful documentation structure: motivation, composition, collection, processing, intended use, and maintenance. For an application, supplement it with operational facts such as the responsible source owner, update contract, permitted audience, and deletion path. Documentation makes assumptions inspectable; it does not establish that the dataset is accurate by itself.

## Define the ingestion contract

Begin with source authority. An official policy, an employee's draft, and a customer discussion can contain the same keywords while carrying different evidential weight. Record which source is authoritative for which question. Preserve effective dates separately from retrieval dates: a document downloaded today may describe an expired policy, and a future policy may not apply yet.

A practical document record contains a stable source ID, source location, content revision, extraction version, and access scope. Derived chunks need a connection to the source version and location within it. Record the embedding model and relevant configuration at the index level or per vector when mixed versions are deliberately supported. Equal dimensions do not imply compatible embedding spaces.

| Field | Why it matters | Failure it helps diagnose |
|---|---|---|
| Source ID and revision | Identify the original item and its version | Two URLs contain different copies of the same policy |
| Effective interval | Decide when a rule applies | A future deadline is used for today's request |
| Extractor version and text hash | Identify the transformation output | A parser upgrade changes reading order |
| Source offsets or page/region references | Reconstruct evidence in context | A sentence loses its table header or exception |
| Trusted access scope | Restrict evidence before exposure | A search result crosses a tenant boundary |
| Chunker and embedding configuration | Explain how searchable units were produced | A reindex mixes incompatible representations |

A content hash detects exact byte or text equality under its chosen representation. It is not a stable business identity, proof of authorship, or semantic equivalence test. Hash the original bytes if you need to identify the source artifact, and hash normalized extracted text separately if you need to identify that transformation. Name the two hashes accordingly.

Preserve the original artifact when permitted and necessary for verification. A normalized text copy cannot reveal whether an OCR engine dropped a minus sign or whether a table had merged cells. Keep transformation lineage so an investigator can move from an answer to its chunk, extracted passage, original document, and applicable version.

## Extraction is a structural interpretation

A PDF is often a layout description rather than a clean sequence of paragraphs. Multi-column pages, repeated headers, footnotes, tables, and scanned images complicate reading order. Text extraction and optical character recognition solve different problems: extracting embedded text does not recognize characters in a scan, and running OCR on a digitally generated PDF can introduce new errors.

The [pypdf extraction guide](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) explains these ambiguities and its distinction from OCR. [Docling](https://docling-project.github.io/docling/) provides document conversion with structured representations and layout-related capabilities, while [Apache Tika](https://tika.apache.org/) focuses on extracting text and metadata across many formats. Choose by testing representative documents and required structure, not by assuming one parser is best for every corpus. Record the version and configuration used.

Inspect extracted tables as tables. A cell reading “7” is meaningless without its unit, row key, and column heading. A flattened sequence can accidentally associate one product's price with another product's name. Preserve those relationships in structured fields or a faithful textual representation. For code, retain language, indentation, file path, and enclosing definitions where needed. For HTML, distinguish article content from navigation and repeated page furniture; do not discard notices or definitions merely because they look like boilerplate.

Normalization should have a purpose. Standardizing line endings can simplify comparison. Removing hyphenation introduced at page breaks may improve search, but deleting every hyphen damages identifiers and negative numbers. Lowercasing everything can corrupt case-sensitive code or product names. Unicode normalization can change offsets, so either preserve a mapping to the original text or define offsets relative to a specific transformed representation.

Use extraction checks that reflect the source. An empty result from a previously substantial document may mean a parser failure, not an intentionally empty policy. Sudden changes in page counts, table counts, text length, or missing headings deserve review. A high character count does not prove correct reading order. Keep a representative visual comparison set for parser upgrades, including documents known to stress layout and OCR.

## Choose chunks for the retrieval task

A chunk is a unit selected for indexing or retrieval. It need not be the exact unit shown to the generator. You can retrieve a small passage and then expand to its parent section, table, or neighboring context. This separates the need for a focused search representation from the need for sufficient evidence to answer.

Small chunks can make specific facts easier to match, but they may detach a condition from the rule it qualifies. Large chunks preserve more context while increasing processing cost and potentially diluting the matching signal. Overlap can reduce boundary loss but repeats content, increases storage, and can crowd the top results with near-duplicates. No fixed size or overlap percentage is optimal across languages, document types, queries, and embedding models.

| Strategy | Mechanism | Useful condition | Important failure case |
|---|---|---|---|
| Fixed length | Cut at a character or token budget | A controlled baseline or uniform short records | Splits a sentence, definition, or table row |
| Recursive separators | Prefer paragraphs, then smaller boundaries | Mostly prose with useful delimiters | Formatting does not match logical dependencies |
| Structure-aware | Follow headings, tables, code, or document elements | Reliable document structure exists | Parser assigns the wrong hierarchy |
| Similarity-based | Detect changes between adjacent representations | Topic shifts lack explicit headings | A nearby exception differs semantically but belongs with the rule |
| Model-assisted | Ask a model to identify coherent units | Complex material justifies extra processing | Invented boundaries, inconsistent output, additional cost |

Hearst's [TextTiling](https://aclanthology.org/J97-1003/) is a historical example of segmenting text into subtopic passages. It is not evidence for a universal percentage improvement from modern embedding-based chunking. A claim such as “semantic chunking improves accuracy by 70%” requires a named dataset, baseline, model, metric, and experimental conditions. Chunking is one component of retrieval quality; source coverage, parsing, permissions, ranking, and generation can dominate the observed result.

Consider the return policy again. Keeping the general rule and its opened-item exception together may be more useful than separating them at a detected semantic boundary. If the entire section is too large, represent the exception as a linked dependency and expand it when retrieving the general rule. [Advanced RAG](../02-core-skills/rag-advanced-techniques.md) develops this evidence-coverage approach, including contextual retrieval and late chunking. Those techniques add different information at different stages; they are not interchangeable names for better splitting.

Measure chunking with a fixed evaluation setup. Keep the corpus revision, query set, model, and retrieval budget controlled where possible. Compare evidence coverage, answer support, latency, and total cost, not just whether the expected keyword appears among the results. If one method retrieves twice as many tokens, attribute improvements to the complete configuration rather than to its boundary detector alone.

## Publish versions without exposing mixed state

An update can change the number and identities of chunks. Upserting only the newly produced chunks leaves obsolete ones behind when a document shrinks. Deleting old chunks before a replacement is ready creates a window with missing evidence. Publishing the document metadata and chunks separately can expose a new revision with old content.

For a local transactional store, publish the new manifest and complete chunk set in one transaction. For a separate vector service, stage the new generation, verify it, and switch an active-version reference through an appropriate consistency mechanism. Readers must apply that reference consistently. An index alias switch is not by itself a transaction over source storage, permissions, caches, and every replica.

Use expected revisions or another concurrency-control mechanism to reject an ingestion worker that started from stale source state. Deletions need similar care. A tombstone can preserve the fact that a revision was removed, so a delayed worker cannot silently resurrect it with an old update. Authorization changes may require immediate exclusion even while a slower physical deletion or reindex proceeds. Invalidate derived answer caches and materialized evidence where their validity depends on the removed content.

```mermaid
flowchart LR
    S[Source revision and permissions] --> E[Extract and validate]
    E --> C[Build chunks and provenance]
    C --> V[Stage searchable generation]
    V --> G{Checks pass and revision current?}
    G -->|Yes| P[Publish active generation]
    G -->|No| Q[Quarantine or reject]
    P --> R[Retrieve permitted current evidence]
```

The decision before publication protects the serving corpus from a failed extraction or stale update. It does not certify the source's factual accuracy; that is a separate assessment of authority and content.

## A runnable corpus-lifecycle exercise

The [corpus lifecycle lab](../examples/corpus_lifecycle_lab.py) stores a document manifest and paragraphs in SQLite. It uses literal substring retrieval so you can isolate lifecycle behavior from embedding quality. The source text is a fictional return policy, and the trusted tenant argument represents a boundary that a real API must derive from authenticated identity.

Run it from the vault root:

```sh
python3 400-ai-ml/examples/corpus_lifecycle_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_corpus_lifecycle_lab.py' -v
```

The first version contains “Opened: 14 days.” The replacement contains “Opened: 7 days.” Retrieval returns only the new revision after publication. Deletion removes the searchable chunks and advances the document revision; a worker holding the older revision is rejected.

The paragraph splitter preserves exact character offsets into the supplied text. These are Python string offsets, not UTF-8 byte offsets or model token positions. It rejects oversized paragraphs rather than silently cutting a table or discarding text. That policy makes the next design decision visible: the application must supply a justified splitting strategy for the document type. The lab is intentionally not a Markdown or PDF parser.

The tests cover Unicode offsets, empty and oversized extraction, tenant filtering, obsolete-chunk removal, stale updates, deletion, and transactional rollback. One test makes chunk insertion fail after the manifest update; the previous version remains readable because the transaction rolls back both changes. The manifest's `text_hash` identifies the supplied extracted text, not the original PDF bytes. These details define what the exercise verifies and what must be added for a real ingestion service.

## Clean datasets without erasing meaning

Deduplication reduces repeated material, but exact and approximate duplicates require different policies. Exact hashes find identical representations. Near-duplicate detection may use normalized strings, token shingles, or similarity measures; thresholds trade missed duplicates against merging distinct examples. “Refund within seven days” and “refund after seven days” must not be merged simply because almost all tokens match.

Lee and colleagues' [Deduplicating Training Data Makes Language Models Better](https://arxiv.org/abs/2107.06499) documents repetition and memorization issues in studied language-model datasets. Its results motivate checking duplication; they do not establish that deleting every similar passage improves every task. Repeated legal conditions across distinct policies may be necessary evidence with separate provenance.

Quality has several dimensions. Accuracy concerns whether the content is correct. Completeness concerns whether required cases or fields are present. Consistency concerns compatible representations and labels. Timeliness concerns applicability at the required date. Representativeness concerns the population the dataset is meant to describe. A dataset can pass a schema validator while failing every one of these semantic criteria.

Keep rejected records and reasons in a controlled quarantine when appropriate. Otherwise, filtering can silently remove an entire language, unusual customer category, or difficult task. Compare distributions before and after transformations. Inspect examples near thresholds and a random sample of accepted records, not only obvious rejects. Document whether missing values mean unknown, inapplicable, absent, or failed extraction.

## Separate data before learning from it

Split by the unit that carries shared information. If twenty questions come from one support ticket, putting ten in training and ten in testing can leak wording, facts, and templates. Group related records by customer case, document family, repository issue, or another appropriate origin before splitting. For temporal prediction, a later-period test may be more meaningful than a random split, provided the evaluation reflects the intended deployment.

Fit learned transformations on the training portion. Vocabulary selection, imputation statistics, normalization parameters, and feature selection can leak test information even when the target labels are hidden. The [scikit-learn common-pitfalls guide](https://scikit-learn.org/stable/common_pitfalls.html) illustrates this and the role of pipelines. In an LLM application, analogous leakage occurs when prompt examples, retrieval tuning, or synthetic training cases are chosen from held-out failures and the same set is still presented as independent evidence.

A stable hash-based assignment can keep a group in the same partition across runs, but it does not guarantee balanced classes, independence, or representative time coverage. Stratification and group constraints may conflict; choose the split to match the question being measured. Retain the split manifest so a later transformation cannot silently move records between partitions.

For large datasets, map-style and iterable processing have different access patterns. The [Hugging Face Datasets guide](https://huggingface.co/docs/datasets/en/about_mapstyle_vs_iterable) distinguishes random-access datasets from streaming iterable datasets and explains buffer-based approximate shuffling. A streaming shuffle is not automatically a uniform permutation of an entire corpus. Record shard order, random seeds, buffer settings, and resume behavior when reproducibility matters.

## Generate synthetic data as a controlled experiment

Synthetic examples can expand task coverage, create counterexamples, and supply preliminary training or evaluation candidates. Their value depends on what they add beyond the generator's existing habits. Hundreds of paraphrases of one easy case do not cover hundreds of independent failure modes.

Begin with an explicit coverage plan: required policy conditions, missing inputs, exceptions, conflicting sources, and acceptable clarification behavior. Generate against controlled source material and retain the source links. Validate deterministic fields in code, review semantic labels, and sample difficult cases independently. The generator's explanation that its answer is correct is not an independent label.

For fine-tuning, check that examples demonstrate the behavior you want rather than merely sounding fluent. For evaluation, prevent the same generation template or source family from leaking across development and held-out sets. Synthetic users can also bias agent testing by volunteering facts or accepting incorrect answers too readily. [Evaluating Agents](../04-agents/agent-evaluation-testing.md) explains how those simulator assumptions affect a score.

The original [Stanford Alpaca report](https://crfm.stanford.edu/2023/03/13/alpaca.html) describes LLaMA 7B fine-tuned on 52,000 instruction-following demonstrations generated using `text-davinci-003`. Read its evaluation and known deficiencies in their original setting rather than extrapolating a universal synthetic-versus-human quality ratio across unrelated tasks.

Research on [model collapse under recursive training](https://arxiv.org/abs/2305.17493) studies how repeatedly learning from generated data can distort distributions and lose coverage. It is a reason to examine data provenance, selection, and retention of real observations, not a claim that all synthetic augmentation is harmful. Evaluate the mixture and training procedure actually used. [Fine-Tuning & Post-Training](../05-production/ai-fine-tuning-guide.md) connects these choices to optimization and held-out assessment.

## Practice with a data failure

<details>
<summary>A parser returns no text for the newest policy. Should ingestion replace the old index with an empty document?</summary>

Only if an empty source is a validated, intended change. Treat an unexplained empty extraction as a failure to investigate. The old version may remain available with its known applicability, or the service may need to mark the source unavailable; silently claiming freshness is wrong.

</details>

<details>
<summary>Two chunks have nearly identical text but different access scopes. Can deduplication merge their metadata?</summary>

Not indiscriminately. Shared storage may be possible, but retrieval must preserve each source's authority and permissions. A union of access scopes can expose restricted evidence.

</details>

<details>
<summary>A source is deleted from the vector index. Is it gone from the application?</summary>

It may still exist in answer caches, logs, replicas, staged generations, and stored conversations. Define and verify the complete deletion and access-revocation contract.

</details>

Extend the lab with document effective dates and a query time. Then create a future policy that must not answer today's question. Add an evaluation case where a table header carries the unit, and show how a naive flattening loses the answer's meaning. Continue through [Database Design and Optimization](../../300-systems/databases/database-design-optimization.md) for transactional data design and [Build a Conversational RAG System with Verifiable Evidence](../07-tutorials/tutorial-rag-chatbot.md) for application integration; use [AI Engineering](../ai-engineering-moc.md) to keep the prerequisites connected.
