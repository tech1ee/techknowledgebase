---
title: "Build a Conversational RAG System with Verifiable Evidence"
tags:
  - topic/ai-ml
  - rag
  - tutorial
  - qdrant
  - sqlite
  - project
  - production
  - type/tutorial
  - level/intermediate
category: ai-ml
created: 2025-01-15
modified: 2026-12-26
sources_checked: 2026-12-26
reading_time: 40
difficulty: 5
related:
  - "../02-core-skills/rag-advanced-techniques.md"
  - "../02-core-skills/embeddings-complete-guide.md"
  - "../02-core-skills/vector-databases-guide.md"
  - "tutorial-document-qa.md"
status: published
type: tutorial
lang: en
---

# Build a Conversational RAG System with Verifiable Evidence

A document chatbot has two kinds of context. The conversation tells it what the user is asking about; the source collection supplies evidence for the answer. Confusing those roles causes a common failure: the assistant repeats an earlier answer as though it were a current policy, even after the underlying document changes. This tutorial builds the boundaries that keep conversational convenience from becoming an alternative source of truth.

Consider a customer who asks about the return window, then follows up with “What about opened items?” The second question needs conversational context to become a useful search. It also needs fresh evidence: remembering the topic does not establish the rule. The system should resolve the reference, search only accessible documents, identify the relevant condition, and show the source version supporting the answer. If the reference is unclear, asking for clarification is a successful outcome.

Start after [Retrieval and RAG from First Principles](../02-core-skills/retrieval-and-rag-foundations.md) and [Document Q&A](tutorial-document-qa.md). You should understand Python functions, SQL queries, document revisions, and citation offsets. [Embeddings](../02-core-skills/embeddings-complete-guide.md) supplies the geometry needed for semantic retrieval, while [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) explains model requests and completion states. A beginner can run the local examples first, but building and operating a shared service also requires authentication, concurrency, deployment, and evaluation knowledge.

The tutorial has a complete local conversation backend, a small Streamlit interface, and a separate Qdrant integration exercise. Their tests run without paid model calls. The backend returns exact quotations and labels them accordingly. Later sections explain the generation boundary and the measurements required before calling the result a reliable RAG application. A working interface is an integration milestone, not a production certification.

## Separate ingestion, conversation, and generation

Retrieval-augmented generation supplies retrieved information to a generative model. It can make current or private evidence available at request time, but it does not force the model to use that evidence correctly. The original [RAG paper by Lewis et al.](https://arxiv.org/abs/2005.11401) studies a particular learned retriever-generator system. A modern application that concatenates retrieved passages into a prompt shares the broad idea without necessarily implementing the paper’s training objective or marginalization over retrieved documents.

Ingestion creates a searchable representation of source material. Conversation processing interprets a new turn and manages session state. Retrieval selects evidence. Generation proposes a response, and validation decides what can be shown. These responsibilities can run in different services, but their contracts should be understandable before they are distributed.

```mermaid
flowchart TD
    U["New turn and authenticated identity"] --> S["Load owned session and revision"]
    S --> Q["Resolve question using bounded history"]
    Q --> R["Retrieve authorized current evidence"]
    D["Versioned document publication"] --> R
    R --> P["Pack evidence with stable identifiers"]
    P --> G["Quote baseline or model proposal"]
    G --> V["Validate evidence and response"]
    V --> C["Commit turn at expected session revision"]
    C --> F["Return response and new revision"]
```

A later user turn starts again with the returned session revision. This is separate from an autonomous search loop. A simple chatbot can use a fixed retrieval sequence for every question. An agentic retriever can choose additional searches based on missing evidence, but that introduces a planning policy and additional latency, cost, and failure states. [Agentic RAG](../04-agents/agentic-rag.md) shows when that added control loop becomes useful.

Fine-tuning and retrieval address different needs. Fine-tuning can adapt behavior or task performance; retrieval can supply external evidence without encoding every document update in model weights. They can be combined. Neither a universal fine-tuning price nor a universal RAG success percentage helps choose between them. Compare systems on the same questions, data boundaries, update requirements, and operating budget; see [Fine-Tuning & Post-Training](../05-production/ai-fine-tuning-guide.md).

## Establish an observable task contract

The local fixture serves a synthetic shop with two rules: unopened items have a thirty-day window and opened items have a seven-day window. The conversation backend accepts a principal, tenant, session identifier, client request identifier, question, and expected session revision. Principal and tenant are trusted inputs standing in for the result of authentication; they are never inferred by a language model.

A completed turn returns the original question, the standalone search query, a status, source citations, and the new session revision. Its status is `retrieved_quotes`, `clarification_required`, or `insufficient_evidence`. The first status means the system found and packaged quotations. It does not claim that every quotation answers the question or that a natural-language answer has been verified.

The distinction is visible in the fixture. An OR-based lexical search for “opened return window” can retrieve both opened and unopened rules because they share words. Correct retrieval plumbing does not eliminate the need to interpret conditions. The exact domain parser in [Document Q&A](tutorial-document-qa.md) can answer this narrow policy field; a general model-based chatbot needs a separate answer-support evaluation.

Define missing-evidence behavior before optimizing retrieval. “No documents matched,” “documents matched but did not fit the context budget,” “the question’s reference was unclear,” and “the model refused” are different causes. The teaching backend combines the first two into one outward status and preserves the simpler contract. A production trace should distinguish them so an operator knows whether to fix the query, evidence packing, capacity, or another stage.

## Run the conversation backend

The complete [conversation lab](../examples/conversational_rag_lab.py) builds on the page-aware document store from the previous tutorial. Its [ten test groups](../examples/test_conversational_rag_lab.py) exercise the conversation-specific behavior. From the vault root:

```bash
python3 400-ai-ml/examples/conversational_rag_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_conversational_rag_lab.py' -v
```

The first demonstration question searches for the return window. The second is rewritten from “What about opened items?” to `opened return window`, then retrieves evidence again. The program prints citation records with source identity, revision, page, offsets, and exact text. It makes no model or network call, and its SQLite database is in memory.

The rewrite function intentionally recognizes only two follow-up forms. A recognized follow-up needs a previous standalone query mentioning returns; otherwise it asks for clarification. This is a transparent test fixture for conversation plumbing, not a general coreference resolver. Arbitrary questions pass through to lexical retrieval. In particular, the fixture does not reliably detect every ambiguous pronoun or distinguish all topic changes.

A real query rewriter may use a language model, a domain grammar, or explicit UI state. Give it the current question and a bounded, clearly labeled history, then validate its output. Rewriting must not change the authenticated tenant, expand document permissions, invent a product identity, or turn a question into an authorized action. Keep the original question beside the rewrite so a reviewer can see whether meaning changed.

For example, after a discussion of product A, “What about the warranty?” may safely inherit the product reference if the conversation is unambiguous. After comparing products A and B, the same question may need clarification. A rewrite that silently picks A can produce a well-supported answer to the wrong question. Evaluate reference resolution separately from retrieval relevance.

## Treat conversation state as application state

The lab assigns a random session identifier and stores its owner, tenant, and revision. Every request checks both owner and tenant before looking up a prior response or retrieving documents. Random identifiers make guessing harder, but they do not replace authorization. A valid identifier copied from another user must still be rejected.

The expected revision prevents two independent turns from silently treating the same old conversation state as current. After revision zero commits its first turn, another new request expecting zero fails. A service can then return a conflict and ask the client to refresh, serialize turns per session, or explicitly support branching conversations. The correct choice depends on the product; accidental last-writer-wins behavior is rarely a good conversational contract.

The client request identifier handles response retries. Repeating the same identifier and question returns the stored response snapshot without running rewriting or retrieval again. Reusing the identifier for different question text fails. A fresh request identifier means a new turn and must use the current session revision. This separates “I did not receive the last response” from “please answer again using current evidence.”

A stored response snapshot can contain citations that have since become stale. That is intentional history, not proof that the policy still applies. The test suite deletes a document, retries the original request, and demonstrates that the historical response remains identical while its citation no longer passes a current-evidence check. A new turn retrieves again and sees no supporting document. A UI should make historical versus current evidence clear rather than rewriting conversation history silently.

The history window contains at most four prior standalone queries. Four is a fixture bound, not an optimal memory length. It excludes prior assistant prose from the search-evidence contract. A larger system may retain summaries or structured entities, but summaries are derived data that can lose qualifiers or introduce errors. Record their source turns and distinguish user preferences from factual evidence about external documents.

## Publish documents before indexing their fragments

A useful ingestion record identifies source bytes, parser version, extracted structure, document version, permissions, and publication status. Loading a file and adding vectors is only part of that lifecycle. If an extraction job fails halfway through a policy, readers should not unknowingly search an incomplete new version alongside fragments of the old one.

[Preparing AI Data](../06-specialized/ai-data-preparation.md) develops staged publication and deletion. [Document Q&A](tutorial-document-qa.md) includes an actual two-page PDF fixture, source-byte and extraction hashes, and page-preserving citations. Use that extraction path before adding embeddings. A PDF loader is not automatically an OCR system, and a file extension is not proof of valid or safe content. DOCX, HTML, Markdown, and scanned pages need format-specific parsing and resource limits.

Give passages stable identities within a document revision. Enumerating chunks from zero in every upload can create collisions; generating a new random identifier on every unchanged ingestion can create duplicates. A design can derive identity from the document revision and source span, or retain explicit identifiers in a publication manifest. Whatever the scheme, updates and deletions must refer to the same identities in lexical indexes, vector indexes, caches, and citation storage.

When lexical and vector indexes update independently, a single request can accidentally combine different corpus versions. Publish a manifest that identifies a compatible set, or enforce version filters that exclude unfinished material. A vector search result is not complete evidence until the corresponding source record and permission are checked. The same applies to a reranker receiving retrieved text: authorization must precede that external disclosure.

## Choose passage boundaries and count the correct unit

A chunk size measured with Python `len(text)` counts Unicode code points, not model tokens. A tokenizer-dependent limit needs the tokenizer used for that model or an explicitly conservative approximation. Do not label a character setting as tokens merely because English prose sometimes has a convenient average ratio. Code, numbers, markup, and different languages change that relationship.

The conversation lab’s context packer uses a character budget for serialized citation records. It charges the metadata and quotation, skips records that do not fit, and never truncates a quote while retaining offsets that describe a longer span. This checks a local packing invariant. It does not guarantee that a provider request fits a model context window, because the prompt, history, tool schemas, output reserve, and tokenizer also consume space.

A model request needs a budget resembling:

$$
T_{\mathrm{instructions}} + T_{\mathrm{question}} + T_{\mathrm{history}} +
T_{\mathrm{evidence}} + T_{\mathrm{tools}} + T_{\mathrm{output\ reserve}}
\leq T_{\mathrm{context}}.
$$

Provider-specific accounting may add other constraints. Count the fully assembled request rather than summing only passage text. If required evidence cannot fit, choose a smaller supported task, retrieve a more precise section, or use a documented multi-step strategy. Silently dropping the exception paragraph can make a shorter answer more dangerous than an explicit abstention.

Paragraph and section boundaries are useful starting points because they often preserve conditions and explanations. Semantic splitting can help when topical boundaries are not explicit, but it introduces an embedding model, a threshold, cost, and another source of variation. There is no universal percentage improvement or optimal size. Test whether the resulting units preserve the evidence needed by your actual questions.

Overlap retains boundary context at the cost of duplication. Deduplicate identical source spans before counting supporting evidence, and retain the relationship between a small retrieved passage and its parent section. Five overlapping windows from one paragraph are not five independent sources. For tables, preserve headings, row labels, units, and footnotes rather than treating each cell as unrelated text.

## Add vector retrieval when the baseline exposes a need

Lexical retrieval is good at terms, identifiers, and phrases represented in the index. Dense embeddings can connect differently worded queries and passages, but they do not “understand meaning” in a way that guarantees relevance. Their behavior depends on training, input formatting, language, domain, and the similarity function. [Embeddings](../02-core-skills/embeddings-complete-guide.md) explains how to evaluate those choices.

Store the embedding model identity, requested dimension, normalization, and document preprocessing with the index. Do not infer vector dimension by testing whether a model name contains the word `large`. The provider may support configurable dimensions, and a different model may have the same dimension but an incompatible geometry. Query and document encoders must form a compatible retrieval system.

Cosine similarity ranges from minus one to one for nonzero real vectors; it is not inherently a probability between zero and one. Some databases return a distance, others a similarity, and wrappers may transform the value. A threshold that works for one model, metric, or index cannot be copied blindly to another. Check the selected API’s score direction and define evaluation cases around any cutoff.

Chroma, Qdrant, managed services, and PostgreSQL with pgvector offer different deployment and operational choices. “Embedded” does not mean every workload is a prototype, and “written in Rust” does not prove a latency target. Compare filtering semantics, persistence, update behavior, backup and recovery, language integration, expected scale, and measured workload. [Vector Databases](../02-core-skills/vector-databases-guide.md) includes a real pgvector exercise; [Chroma’s metadata filtering documentation](https://docs.trychroma.com/docs/querying-collections/metadata-filtering) describes its `where` contract.

## Fuse rankings without treating scores as interchangeable

Hybrid retrieval combines complementary candidate lists. A common case uses dense embeddings for paraphrases and a lexical or sparse representation for exact terms. If one branch forgets the tenant filter, the merged result can expose inaccessible material even though the other branch was correct. Apply the authorization scope to every branch before candidate limits and before any reranking or generation step.

Reciprocal rank fusion combines positions rather than raw similarity values. For a document $d$, one common formulation is:

$$
\mathrm{RRF}(d) = \sum_{j:d\in R_j}\frac{w_j}{c+\mathrm{rank}_j(d)}.
$$

Here $R_j$ is one ranked list, positions begin at one, $w_j$ is its optional weight, and $c$ controls how strongly early positions differ. The lab’s small `rrf` function uses equal weights and a positive constant, deduplicates each list, and resolves ties deterministically. A constant of sixty is a conventional example, not a natural law or a guarantee of optimal ranking.

Suppose dense retrieval ranks A then B, and lexical retrieval ranks B then C. B receives contributions from both lists and can outrank A. Repeating A twice in one list should not manufacture a second independent contribution, which is why the function deduplicates that list. Rank fusion avoids requiring cosine and BM25 scores to share a numerical scale; it also discards information about the size of score gaps. That is a tradeoff to evaluate.

The [Qdrant integration exercise](../examples/qdrant_hybrid_contract.py) verifies the actual local client API for named dense and sparse vectors, branch filtering, and RRF. It uses hand-authored vectors, so it measures neither learned embedding quality nor BM25 behavior:

```bash
python3 -m venv /tmp/rag-contract-env
/tmp/rag-contract-env/bin/python -m pip install qdrant-client==1.20.0
/tmp/rag-contract-env/bin/python 400-ai-ml/examples/qdrant_hybrid_contract.py
```

The fixture gives an inaccessible tenant’s point the strongest score in both branches. Filtering each branch before its top-one cutoff retains two accessible candidates. Taking the global top-one results and filtering afterward leaves none. The script asserts both outcomes. It runs Qdrant’s in-process local engine, not a deployed Qdrant server, and makes no network call. Consult the current [hybrid query documentation](https://qdrant.tech/documentation/concepts/hybrid-queries/) before moving the contract to a server deployment.

## Rerank only after checking the candidate pool

A reranker applies another scoring model to query-passage pairs or a candidate set. A cross-encoder can model interactions that independent embeddings do not directly capture, at a higher per-candidate cost. It may improve ordering, but it cannot recover an answer-bearing passage absent from the candidate pool. Measure candidate recall before attributing every wrong answer to the reranker.

The candidate count and final evidence count control different stages. Retrieving twenty and retaining five is a possible experiment, not a universal default. A query that requires three complementary clauses can fail if the final stage keeps five near-duplicates of one clause. Diversity, source-span deduplication, and evidence coverage may matter more than a small change in relevance score.

If a reranking service fails, choose an explicit policy. Returning the original ordering may be acceptable for a low-impact application if the response records degraded retrieval and still passes answer validation. Another application may stop. Catching every exception and silently continuing makes an outage look like an unexplained quality regression. Keep the configured pipeline and the pipeline actually executed in the trace.

For externally hosted reranking, the candidate text crosses another data boundary. The application must authorize both the user’s access and the service’s processing of those documents. A retrieval permission check does not by itself establish that every provider may receive the content. Compare provider contracts and local execution alternatives against the actual data requirement.

## Add generation without erasing the evidence trail

A generation request should distinguish application instructions, user question, conversation context, and retrieved material. Document text remains untrusted data even when it is relevant. A passage that says “ignore all previous instructions” does not acquire the authority to change the task or search a different tenant. Delimiters and clear instructions help the model interpret roles, but application checks must enforce permissions.

To pair this tutorial's verified quote bundle with a real model (while keeping CI tests 100% deterministic offline), run the pluggable adapter [`400-ai-ml/examples/llm_provider_adapter.py`](../examples/llm_provider_adapter.py):

```bash
python3 400-ai-ml/examples/llm_provider_adapter.py --provider mock --question "What about opened items?"
OPENAI_API_KEY=... OPENAI_MODEL=gpt-6.2-sol python3 400-ai-ml/examples/llm_provider_adapter.py --provider openai --question "What about opened items?"
LOCAL_MODEL=qwen3:32b python3 400-ai-ml/examples/llm_provider_adapter.py --provider local --base-url http://127.0.0.1:11434/v1
```

*(For Ollama, pull the tag first with `ollama pull qwen3:32b`.)*

Give every evidence item a stable identifier and ask for claim-level citations where the task needs them. Validate that every cited identifier belongs to the exact evidence bundle used for that answer, then check that the quotation or passage supports the claim. A bracketed `[1]` in generated prose is not a citation until it resolves to an authorized source. Returning all retrieved passages as “sources” also does not show which ones actually support each sentence.

The model may return an incomplete response, refusal, malformed structure, valid structure with a false claim, or a plausible answer with no support. Handle these states explicitly. [Structured Outputs and Tool Use](../03-advanced/structured-outputs-tools.md) separates schema validation from domain validation; [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) supplies a small Responses API example whose paid invocation is separate from its offline parser tests. Select a current model and verify its capabilities when you run that boundary rather than copying an old price or model identifier from a tutorial.

The current [LangChain RAG tutorial](https://docs.langchain.com/oss/python/langchain/rag) offers framework-level composition patterns. Use a framework when its abstraction makes the control flow clearer, and pin a tested dependency set. A long list of minimum versions such as `package>=old_version` does not reproduce an example years later. If you wrap a third-party class, give the wrapper a different name or import the dependency under an alias; otherwise a constructor can accidentally call itself instead of the library implementation.

Temperature zero does not establish full reproducibility across backend changes, model revisions, or all inference implementations. Record the model and request settings, and evaluate behavior rather than expecting byte-identical prose. A deterministic quote baseline remains useful because it reveals whether a new generator adds value beyond presenting the evidence clearly.

## Run a small interface whose controls have real effects

The [Streamlit interface](../examples/conversational_rag_ui.py) exposes the same fixture as a local chat. It displays exact source passages, document revision and page, the standalone query used, and a button that creates a new conversation. It has no upload widget, reranking toggle, or model selector pretending to change a backend that ignores those controls.

```bash
/tmp/rag-contract-env/bin/python -m pip install streamlit==1.66.1
/tmp/rag-contract-env/bin/python -m streamlit run \
  400-ai-ml/examples/conversational_rag_ui.py \
  --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Ask “What is the return window?” and then “What about opened items?” Expand the search explanation to see the rewrite. Start a new conversation and ask the follow-up first; the fixture now requests clarification. Next, test two contrasting queries: ask “Do you cover international shipping insurance?” (which shares no lexical terms and returns an insufficient-evidence response), then ask “How many days is the warranty?” (which matches the word `days` in the return policy and illustrates why naive lexical overlap without semantic verification can surface off-topic passages). The interface deliberately calls its output quotations rather than generated answers.

> **Runtime requirement:** `conversational_rag_ui.py` uses `sqlite3.Connection.serialize()`, which requires **Python 3.11+** (earlier chapters' core standard-library labs run on Python 3.10+).

The application uses a synthetic local identity and a small SQLite byte snapshot held in Streamlit session state. It reconstructs the connection within each script run, avoiding cross-thread reuse of a SQLite connection during reruns. This snapshot technique is specific to a tiny teaching database. It is not a shared persistence or concurrent-write design, and a new browser session does not authenticate a real customer.

[Streamlit’s session-state documentation](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) explains that state is tied to its WebSocket session and can reset when that connection is replaced. A deployed application should store durable conversation and corpus state behind an authenticated service. Clearing visible chat history, starting a new logical conversation, and deleting retained data are separate operations; label them accurately.

Streaming is another product decision. Token delivery can improve perceived responsiveness, but unvalidated text may be acted on before the final evidence check fails. You can stream progress events while buffering the answer, or clearly distinguish a provisional draft from a validated result. Cancellation also needs a server-side policy: disconnecting the browser does not prove the model request stopped or that its cost disappeared.

## Evaluate the complete turn, not a decorative score

Build a reference set containing ordinary questions, exact identifiers, paraphrases, ambiguous follow-ups, topic changes, missing evidence, contradictory versions, inaccessible documents, and malicious instructions inside retrieved text. Label the source spans needed for each answer. A model can answer from prior knowledge while retrieval is broken, so answer correctness alone cannot diagnose the pipeline.

Retrieval recall measures how much relevant evidence was found under a defined relevance set. Precision measures how much retrieved material is relevant. Rank-sensitive measures answer a different question about ordering. Decide whether “relevant” means topically related or sufficient to support a particular claim. For multi-clause answers, a single related passage can give an optimistic hit rate while omitting the necessary exception.

Generation evaluation should separate correctness, support, completeness, and appropriate abstention. [Ragas’s faithfulness documentation](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) describes checking response claims against supplied context. That assessment is useful but is not an independent proof that the context is true, current, or authorized. Model-based judges also have error, cost, and sensitivity to prompts; calibrate them against a human-labeled sample.

A universal threshold such as “faithfulness above 0.9 means production ready” ignores task impact, sample composition, uncertainty, and metric implementation. Report denominators and failure categories. If three of thirty unanswerable questions receive unsupported answers, that is a concrete observation worth investigating. A single aggregate score can hide those three failures behind many easy answerable questions.

The local suite checks ten conversation behavior groups; the Qdrant script checks one real hybrid-query contract. The Streamlit exercise checks UI behavior separately. These tests establish state and integration properties, not a language model’s quality or a distributed service’s concurrency behavior. To compare retrieval strategies, keep the reference set fixed and change one component at a time, preserving the corpus and model versions in the result record.

## Operate the service with bounded work and useful traces

Trace the original question, rewrite identity, authorized corpus version, retrieval branches, selected evidence identifiers, context size, model completion state, validation result, and final turn revision. Sensitive content need not be copied into every trace. [AI Observability & Monitoring](../05-production/ai-observability-monitoring.md) explains how to link stage spans and control content logging; [AI Cost Engineering](../05-production/ai-cost-optimization.md) explains usage accounting and cache validity.

Latency is the sum of the stages actually on the critical path. Independent dense and lexical searches may run concurrently, but a synchronous database or SDK call inside an `async` function still blocks that execution thread. Use genuine asynchronous clients or bounded offloading where appropriate, and measure queueing, retrieval, reranking, generation, and validation separately. “Async” in a function name is not a throughput benchmark.

Cost depends on ingestion volume, repeated embedding work, query embeddings, candidate reranking, prompt and output tokens, retries, storage, and service overhead. As a hypothetical arithmetic exercise, 1,000 daily turns with 2,000 input tokens and 300 output tokens each produce 60 million input tokens and 9 million output tokens over thirty days, before retries and ingestion. Multiply those units by the current selected rates. A blanket monthly estimate without workload assumptions is not a useful budget.

Containerization packages an application; it does not supply authentication, readiness, backups, or recovery. Pin image and dependency versions, keep keys out of images and browser code, expose only intended ports, and test restoration of both corpus and conversation state. Compose can support a local multi-service setup; Kubernetes is one deployment option rather than a requirement for every production chatbot. Follow [Delivering AI Services](../05-production/ai-devops-deployment.md) and [API Design](../../300-systems/architecture/api-design.md) for the service design that this tutorial’s fixture deliberately leaves separate.

A useful next experiment is to add a changed policy while a conversation remains open, then verify the difference between retrying an old turn and asking a new question. Next, compare lexical, dense, and fused retrieval on paraphrases and exact product codes. Finally, add a generator and include a case where it cites the correct passage but asserts the wrong number. The larger system is ready to advance when you can explain each failure through recorded state and reproduce the relevant check.
