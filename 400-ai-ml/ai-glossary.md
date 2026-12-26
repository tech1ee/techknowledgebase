---
title: "AI Engineering Glossary: Plain-English Terms from Products to Silicon"
created: 2026-12-26
modified: 2026-12-26
type: reference
status: published
lang: en
sources_checked: 2026-12-26
tags:
  - topic/ai-ml
  - type/reference
  - level/beginner
related:
  - "ai-engineering-moc.md"
  - "00-start-here/how-modern-ai-tools-work.md"
  - "01-foundations/llm-fundamentals.md"
  - "04-agents/coding-agent-harnesses.md"
primary_sources:
  - title: "Jurafsky & Martin — Speech and Language Processing (3rd ed. draft)"
    url: https://web.stanford.edu/~jurafsky/slp3/
    accessed: 2026-12-26
  - title: "Anthropic — Building Effective Agents"
    url: https://www.anthropic.com/research/building-effective-agents
    accessed: 2026-12-26
  - title: "Model Context Protocol Specification (2026-07-28)"
    url: https://modelcontextprotocol.io/specification/2026-07-28
    accessed: 2026-12-26
  - title: "OWASP GenAI Security Project"
    url: https://genai.owasp.org/
    accessed: 2026-12-26
---

# AI Engineering Glossary: Plain-English Terms from Products to Silicon

Every specialized term used across the AI Engineering track is defined here in plain English. Each entry explains **what it is**, **where you feel it in real tools** (ChatGPT, OpenAI Codex, Claude Code, or Grok Build / Cursor), **common misconceptions** where a term is often misunderstood, and **where to read the full mechanism**.

Use the letter bar to jump directly: [A](#a) · [B](#b) · [C](#c) · [D](#d) · [E](#e) · [F](#f) · [G](#g) · [H](#h) · [I](#i) · [J](#j) · [K](#k) · [L](#l) · [M](#m) · [O](#o) · [P](#p) · [Q](#q) · [R](#r) · [S](#s) · [T](#t) · [V](#v) · [W](#w)

---

## A

### Activation Function
A non-linear mathematical function (such as ReLU, GELU, or SiLU/SwiGLU) applied inside each neural network layer so that stacking multiple layers can model curves and complex relationships instead of collapsing into one straight-line formula.
- **Where you feel it:** Enables models to represent nuance, code syntax, and conditional logic rather than linear averages.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [How an LLM Works](01-foundations/llm-fundamentals.md)

### Agent
An AI system in which a language model dynamically chooses its next action—such as reading a file, searching the web, calling a tool, or running a command—based on the results of previous steps, running in a loop until a stopping condition is reached.
- **Where you feel it:** Claude Code debugging a failing test suite across five files, or ChatGPT Deep Research opening dozens of sources before writing a report.
- **What it is not:** A single prompt-and-answer call, or a fixed deterministic pipeline (that is a [workflow](#workflow)).
- **Read deeper:** [AI Agents](03-advanced/ai-agents-advanced.md) · [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### Agentic RAG
A retrieval pattern where the model decides *whether* to search, *what* query to run, *which* source to inspect next, and *when* the gathered evidence is sufficient, rather than running one fixed top-k vector lookup before every answer.
- **Where you feel it:** Coding agents running `grep` and reading specific files on demand, or Deep Research refining queries mid-investigation.
- **Read deeper:** [Agentic RAG](04-agents/agentic-rag.md)

### AGENTS.md / CLAUDE.md
Plain Markdown instruction files stored inside a repository (or user home directory) that coding-agent harnesses automatically load at session start to teach the agent project conventions, architecture rules, and test commands.
- **Where you feel it:** Codex reading `AGENTS.md` and Claude Code reading `CLAUDE.md` so you do not repeat build commands in every session.
- **What it is not:** A security boundary. Instructions guide the model; OS sandboxes and permission policies enforce hard limits.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### ANN (Approximate Nearest Neighbor)
A family of indexing algorithms (such as [HNSW](#hnsw) and [IVF](#ivf)) that find vectors *very close* to a query vector in milliseconds without comparing against every vector in the database.
- **Where you feel it:** Instant semantic search across millions of document chunks or code files.
- **What it is not:** Guaranteed exact top-k search—ANN trades a small, measurable recall loss for huge speedups.
- **Read deeper:** [Vector Databases Guide](02-core-skills/vector-databases-guide.md)

### Approval Policy
The rule set in an agent harness deciding which proposed actions can run automatically and which must pause for explicit human approval (such as modifying files outside a workspace, pushing to git, or issuing a refund).
- **Where you feel it:** Codex or Claude Code pausing with a diff preview and asking you to approve a shell command.
- **What it is not:** OS isolation—approval policies control *when a human is asked*; [sandboxes](#sandbox) control *what the OS physically permits*.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md) · [Securing AI Applications](05-production/ai-security-safety.md)

### AST (Abstract Syntax Tree)
The structured tree of functions, classes, statements, and expressions produced by a programming language parser—used by compilers, safe expression evaluators, and code-indexing agents to reason about code structure instead of fragile plain text.
- **Where you feel it:** IDE codebase indexing in Grok Build (formerly Cursor) and safe arithmetic parsing in [Tutorial: Bounded AI Agent](07-tutorials/tutorial-ai-agent.md).
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md) · [Compilation Pipeline](../100-foundations/cs-foundations/02-compilation/compilation-pipeline.md)

### Attention (Self-Attention)
The core calculation inside a [Transformer](#transformer) that lets every token position compute a weighted blend of information from earlier relevant tokens using three learned projections: **Query ($Q$)**, **Key ($K$)**, and **Value ($V$)**.
- **Where you feel it:** Resolving pronouns ("the parcel arrived, but *it* was cracked") or matching a closing bracket to an opening function 200 lines earlier.
- **What it is not:** Literal human focus or a trustworthy explanation of the model's "thoughts."
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Autoregressive Generation
Generating a sequence one [token](#token--tokenizer) at a time, where each newly chosen token ID is appended to the sequence and fed into the model to compute the probability distribution for the next token.
- **Where you feel it:** Words appearing progressively left-to-right in ChatGPT, Claude, or Gemini streams.
- **What it is not:** Parallel generation of an entire paragraph in one pass (unlike [prefill](#prefill), which processes the known prompt in parallel).
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

---

## B

### Backpropagation
The algorithm that uses the calculus chain rule to measure how much each model weight contributed to the prediction [loss](#loss-function), producing the [gradients](#gradient-descent) needed to update weights during training.
- **Where you feel it:** Invisible during normal chat ([inference](#inference)), essential during pretraining and [fine-tuning](#fine-tuning).
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md)

### Baseline
The simplest reasonable working solution—such as keyword search, a rule-based check, or a cheap model with a clean prompt—built first so you can prove whether added complexity actually improves outcomes.
- **Where you feel it:** Comparing a 20-line lexical search against a vector-database RAG stack before paying for extra infrastructure.
- **Read deeper:** [AI Engineering Intro](01-foundations/ai-engineering-intro.md) · [AI Evaluation Foundations](01-foundations/ai-evaluation-foundations.md)

### BM25 (Best Matching 25)
A classic lexical (word-based) ranking formula that scores documents by how often query terms appear (with diminishing returns), how rare those terms are across the corpus (IDF), and document length.
- **Where you feel it:** Finding exact error codes (`ERR_409`), order IDs (`ORD-1042`), or function names where dense vector embeddings often blur exact matches.
- **Read deeper:** [Retrieval and RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md) · [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

### BPE (Byte Pair Encoding)
A subword tokenization algorithm that starts from raw bytes or characters and repeatedly merges the most frequent adjacent pairs in a training corpus until reaching a fixed vocabulary size (e.g., 100k–200k tokens).
- **Where you feel it:** Why common English words take 1 token while rare jargon, indentation, or non-Latin scripts often take 2–4 tokens (costing more context and money).
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

---

## C

### Causal Mask
A triangular mask applied inside decoder attention that blocks every token position from reading future tokens (`-infinity` before [softmax](#softmax) becomes `0` weight).
- **Where you feel it:** Prevents the model from "cheating" by peeking ahead during parallel pretraining on complete documents.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Chat Template
The structured formatting convention (special delimiter tokens such as system, developer, user, assistant, and tool roles) that turns a list of structured conversation messages into the exact flat token sequence the model was trained to expect.
- **Where you feel it:** Why self-hosted open-weight models produce gibberish or ignore tools when loaded with the wrong tokenizer template.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [Local LLMs & Self-Hosting](05-production/local-llms-self-hosting.md)

### Chunk / Chunking
Splitting long source documents into smaller passages (chunks) before indexing them for retrieval so relevant clauses fit cleanly inside the model's context without drowning in irrelevant pages.
- **Where you feel it:** Uploading a 200-page PDF to ChatGPT or a RAG app and getting citations pointing to specific sections.
- **Read deeper:** [Retrieval and RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md) · [AI Data Preparation](06-specialized/ai-data-preparation.md)

### CLI (Command-Line Interface)
A text-based terminal interface (such as `claude`, `codex`, `grok`, `git`, or `python3`) where developers and scripts invoke tools directly via flags and standard input/output streams.
- **Read deeper:** [How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md) · [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### Code Interpreter (Execution Sandbox)
An isolated, hosted programming environment (typically a locked-down Linux VM or container) where an AI assistant can write and execute Python scripts on uploaded files, inspect tracebacks, and return verified calculations or charts.
- **Where you feel it:** Uploading a CSV to ChatGPT and watching it run Python to compute exact totals and render a chart instead of guessing arithmetic in text.
- **Read deeper:** [How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md)

### ColBERT / MaxSim (Late Interaction)
A multi-vector retrieval architecture ([Khattab & Zaharia, 2020](https://arxiv.org/abs/2004.12832)) that stores one compact contextual vector per document token (rather than compressing the whole passage into one vector) and computes relevance via **MaxSim**: summing, for each query token, its highest similarity against any document token.
- **Where you feel it:** High-precision document and visual-PDF retrieval (e.g., ColPali) where a single passage covers multiple distinct details.
- **Read deeper:** [Embeddings Complete Guide](02-core-skills/embeddings-complete-guide.md)

### Compaction (Context Compaction)
Summarizing or pruning older turns and bulky tool outputs in a long-running conversation into a compact state artifact so the session stays within the [context window](#context-window) and avoids [context rot](#context-rot).
- **Where you feel it:** Claude Code or Codex automatically compacting a 40-turn coding session so you can keep working without starting from scratch.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### Constrained Decoding
Enforcing a formal grammar (such as JSON Schema or a regex) at every decoding step by masking out invalid vocabulary [logits](#logit) (`-infinity`) before sampling, making syntactically invalid output impossible.
- **Where you feel it:** OpenAI Structured Outputs, Anthropic structured formats, and vLLM/SGLang grammar backends (XGrammar, `llguidance`).
- **What it is not:** A truth check—valid JSON can still contain an invented order ID or wrong date.
- **Read deeper:** [Structured Outputs and Tools](03-advanced/structured-outputs-tools.md)

### Context Engineering
The engineering discipline of curating the smallest, highest-signal set of tokens—system instructions, project rules, lazy-loaded skills, retrieved evidence, tool outputs, and conversation history—entering the model on each turn.
- **Where you feel it:** Why Claude Code loads `CLAUDE.md` upfront, indexes only skill descriptions, and searches code via `grep` just-in-time rather than dumping an entire repo into the prompt.
- **Read deeper:** [Prompt Engineering & Context Engineering](02-core-skills/prompt-engineering-masterclass.md) · [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### Context Rot
Observable degradation in recall, instruction following, and reasoning accuracy as a conversation fills up with noisy logs, stale tool outputs, or distracting documents—even well below the model's advertised maximum context limit.
- **Where you feel it:** An agent that starts crisp on turn 1 but forgets earlier rules or repeats failed edits on turn 35.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md) · [Prompt Engineering & Context Engineering](02-core-skills/prompt-engineering-masterclass.md)

### Context Window
The maximum total token sequence (instructions, history, tool definitions, retrieved documents, and generated output) a model or API endpoint accepts in a single forward pass.
- **Where you feel it:** Seeing a `200K` or `1M` token limit indicator in an AI product or hitting a context-length error on a huge repository dump.
- **What it is not:** Permanent cross-session storage or a guarantee of uniform accuracy at every position.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Contextual Retrieval
An ingestion-time technique (documented by [Anthropic](https://www.anthropic.com/research/contextual-retrieval)) that prepends a brief document-level explanation to each chunk before generating its dense embedding and BM25 entry, preserving crucial context (such as company, date, or product) that chunk splitting would otherwise strip away.
- **Read deeper:** [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

### Continuous Batching
An inference-engine scheduling technique (used in vLLM and SGLang) that inserts new requests and retires finished requests at every single token-generation step instead of waiting for the longest sequence in a fixed batch to finish.
- **Where you feel it:** High throughput and lower wait times on shared inference servers under concurrent traffic.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Cosine Similarity
A measure of how closely two [vectors](#vector) point in the same direction, computed as their [dot product](#dot-product) divided by the product of their lengths ($\cos(a,b) \in [-1, 1]$), ignoring vector magnitude.
- **Where you feel it:** Ranking candidate document [embeddings](#embedding) against a user query embedding in semantic search.
- **What it is not:** A probability or proof of factual agreement—"returns allowed" and "returns forbidden" often have high cosine similarity.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [Embeddings Complete Guide](02-core-skills/embeddings-complete-guide.md)

### Cross-Encoder (Reranker)
A scoring model that reads a `(query, document)` pair *together* through full cross-attention to produce a sharper relevance score than comparing separate precomputed embeddings.
- **Where you feel it:** The second stage of production RAG that takes the top 50 fast retrieval candidates and re-orders them to pick the best 5 for the LLM.
- **Read deeper:** [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

### Cross-Entropy Loss
The standard training loss for language models: the negative logarithm ($-\log p$) of the probability the model assigned to the actual next token. Predicting $p=0.99$ gives near-zero penalty; predicting $p=0.01$ gives a steep penalty.
- **Where you feel it:** The training-loss curve shrinking smoothly as a model learns syntax, facts, and code patterns.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [How an LLM Works](01-foundations/llm-fundamentals.md)

---

## D

### Decode (Decode Phase)
The token-by-token generation phase after [prefill](#prefill), where each new token reads the entire model weights and [KV cache](#kv-cache) from GPU memory—making decode predominantly **memory-bandwidth-bound**.
- **Where you feel it:** The streaming tokens-per-second speed after the first word appears.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Deep Research
An autonomous multi-step research workflow (e.g., ChatGPT Deep Research) that plans sub-questions, runs iterative web and document searches, reads and cross-checks sources, executes analysis code if needed, and synthesizes a cited report.
- **Where you feel it:** Waiting several minutes for a structured, heavily cited market or literature synthesis rather than a 3-second chat reply.
- **Read deeper:** [How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md) · [Agentic RAG](04-agents/agentic-rag.md)

### Disaggregated Prefill/Decode
A large-scale serving architecture that runs compute-heavy [prefill](#prefill) workers and memory-bandwidth-heavy [decode](#decode-decode-phase) workers on separate GPU pools, transferring the KV cache between them over high-speed links (NVLink / RDMA / NIXL).
- **Where you feel it:** Consistent streaming latency for active chatters even when another user submits a 200K-token prompt.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Dot Product
Multiplying two same-length vectors element by element and summing the products ($a \cdot b = \sum_i a_i b_i$). It measures both directional alignment and magnitude, and sits at the heart of linear layers, [attention](#attention-self-attention), and vector search.
- **Where you feel it:** Literally every matrix multiplication inside a Transformer and every similarity score in a vector index.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md)

### DPO (Direct Preference Optimization)
A post-training method that optimizes a language model directly on `(prompt, chosen_answer, rejected_answer)` pairs relative to a frozen reference model, without training a separate reward model.
- **Where you feel it:** Aligning tone, refusal boundaries, or answer conciseness after [SFT](#sft-supervised-fine-tuning).
- **Read deeper:** [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

---

## E

### Embedding
A dense numerical [vector](#vector) representing a unit of data. Two distinct types exist in AI systems:
1. **Token input embeddings** inside an LLM lookup table (one vector per vocabulary token ID).
2. **Retrieval / document embeddings** produced by a dedicated encoder model so semantically related passages land near each other in vector space.
- **Where you feel it:** Semantic search finding a return policy when you ask "can I get my money back?" even without matching keywords.
- **What it is not:** Interchangeable across models—vectors from two different embedding models live in incompatible spaces.
- **Read deeper:** [Embeddings Complete Guide](02-core-skills/embeddings-complete-guide.md)

### Eval (Evaluation)
A repeatable suite of test cases, grading rules (deterministic checks, human rubrics, or calibrated model judges), and metrics used to measure whether a change to prompts, retrieval, tools, or models actually improved system behavior.
- **Where you feel it:** Deciding with evidence—not vibes—whether switching models or changing chunk size helped or caused regressions.
- **Read deeper:** [AI Evaluation Foundations](01-foundations/ai-evaluation-foundations.md) · [Agent Evaluation & Testing](04-agents/agent-evaluation-testing.md)

---

## F

### Fencing Token
A monotonically increasing generation number issued by a lock or job coordinator and checked by the downstream resource so a slow, restarted, or expired worker cannot overwrite newer state.
- **Where you feel it:** Preventing a zombie background agent worker from applying a stale edit or duplicate payment after another worker took over.
- **Read deeper:** [Agent Production Deployment](04-agents/agent-production-deployment.md)

### FFN / MLP (Feed-Forward Network / SwiGLU)
The per-token two- or three-matrix neural sub-layer inside each [Transformer](#transformer) block (commonly gated **SwiGLU** in modern LLMs) that transforms each position's vector independently after attention mixes across positions. In dense Transformers, FFNs hold roughly two-thirds of all model weights.
- **Where you feel it:** Acts as much of the model's learned feature-transformation and factual-association capacity.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Fine-Tuning
Continuing gradient-based training on a pretrained model's parameters (either all weights or small adapters like [LoRA](#lora--qlora-low-rank-adaptation)) using curated task examples or preference/reward signals.
- **Where you feel it:** Teaching a smaller open-weight model strict domain formatting, specialized medical/legal classification, or tool-use discipline.
- **What it is not:** A live database for constantly changing facts like today's order status (use retrieval or tools for live state).
- **Read deeper:** [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

### FlashAttention
An exact, hardware-aware attention algorithm that computes attention in small tiles inside fast on-chip GPU SRAM using online softmax, avoiding materializing the giant $T \times T$ attention matrix in slower GPU HBM memory.
- **Where you feel it:** Makes 128K–1M context windows practical on modern GPUs without changing mathematical outputs.
- **What it is not:** Linear-time attention—it still performs $O(T^2)$ arithmetic ops for dense attention, but removes the memory-bandwidth bottleneck.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Function Calling / Tool Use
An API capability where the application supplies JSON tool schemas and the model can emit a structured request (`tool_name` + JSON arguments) instead of plain text; the *application* then validates, executes, and returns the tool output in the next turn.
- **Where you feel it:** ChatGPT triggering Web Search, or Claude Code invoking `Read`, `Edit`, and `Bash`.
- **What it is not:** Direct code execution by the neural network itself—the model only proposes structured JSON; your harness executes.
- **Read deeper:** [Structured Outputs and Tools](03-advanced/structured-outputs-tools.md)

---

## G

### GPU (Graphics Processing Unit)
A massively parallel processor containing thousands of arithmetic cores and specialized Tensor Cores attached to high-bandwidth memory ([HBM](#hbm-high-bandwidth-memory)), enabling the giant matrix multiplications behind LLM training and inference.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### GQA (Grouped-Query Attention)
An attention design where multiple query heads share a smaller number of key/value heads, shrinking [KV cache](#kv-cache) memory by 4×–8× while keeping nearly full multi-head quality.
- **Where you feel it:** Longer contexts and higher batch concurrency on a single GPU.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Gradient Descent
The iterative optimization loop that adjusts each model weight slightly in the opposite direction of its [loss](#cross-entropy-loss) slope (gradient) to make predictions slightly better step by step (commonly using the **AdamW** optimizer).
- **Where you feel it:** The core engine behind every neural network training run, from a 10-line Python exercise to frontier pretraining.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md)

### GRPO (Group Relative Policy Optimization)
A reinforcement-learning algorithm (popularized by DeepSeekMath and DeepSeek-R1) that eliminates PPO's separate critic network by sampling a group of $G$ candidate answers per prompt, scoring each (often via programmatic verifiers in [RLVR](#rlvr-reinforcement-learning-with-verifiable-rewards)), and reinforcing answers that beat the group's average score.
- **Where you feel it:** Drives modern reasoning models that self-check math, code, and multi-step logic.
- **Read deeper:** [Reasoning Models Guide](03-advanced/reasoning-models-guide.md) · [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

---

## H

### Hallucination
A fluent, confident model output that asserts facts, citations, APIs, or actions unsupported by the provided evidence or reality—a natural consequence of next-token probability prediction without an external fact-checking oracle.
- **Where you feel it:** A model inventing a non-existent library flag or citing a real document ID while fabricating its return window.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [Retrieval and RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md)

### Harness (Agent Harness)
The entire software runtime wrapped around a language model: context assembly, instruction/skill loading, tool definitions, permission checks, OS/cloud sandboxing, retry/compaction logic, state persistence, and verification hooks.
- **Where you feel it:** The difference between raw Claude/GPT API text and the full experience of **Claude Code**, **OpenAI Codex**, or **Grok Build (formerly Cursor)**.
- **Read deeper:** [How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md) · [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### HBM (High-Bandwidth Memory)
The ultra-fast stacked memory attached directly to data-center GPUs (e.g., 80–192 GB at 3–8 TB/s) that stores model weights, activations, and the [KV cache](#kv-cache).
- **Where you feel it:** Determines both how large a model fits on a GPU and how fast token streaming runs during [decode](#decode-decode-phase).
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### HNSW
*Hierarchical Navigable Small World* — a multi-layer proximity graph index for fast [ANN](#ann-approximate-nearest-neighbor) vector search: top layers take big jumps across the vector space like expressways, and lower layers zoom into exact local neighbors.
- **Where you feel it:** Sub-10ms semantic search in `pgvector`, Qdrant, and Weaviate—at the cost of higher RAM usage than flat storage.
- **Read deeper:** [Vector Databases Guide](02-core-skills/vector-databases-guide.md)

### Hook (Lifecycle Hook)
A deterministic script or shell command registered in an agent harness (such as `PreToolUse`, `PostToolUse`, or `Stop` in Claude Code) that executes automatically on lifecycle events—outside the model's discretion.
- **Where you feel it:** Auto-formatting edited code, blocking writes to `.env`, or running a fast linter after every agent file edit with 100% enforcement.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### Hybrid Search
Combining two complementary retrieval signals—typically lexical search ([BM25](#bm25-best-matching-25)) for exact identifiers/terms and dense [embedding](#embedding) search for paraphrases—then merging results via [RRF](#rrf-reciprocal-rank-fusion) or a [reranker](#cross-encoder-reranker).
- **Where you feel it:** Production search systems that handle both `"error 0x80070005"` and `"why did my install fail?"` reliably.
- **Read deeper:** [Retrieval and RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md) · [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

### HyDE (Hypothetical Document Embeddings)
A query-transformation method ([Gao et al., 2022](https://arxiv.org/abs/2212.10496)) where an LLM drafts a short hypothetical answer passage and embeds *that* passage to search real documents—bridging question-vs-answer wording gaps while strictly discarding the hypothetical draft before final answer generation.
- **Read deeper:** [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

---

## I

### Idempotency / Idempotency Key
Designing an operation so retrying the exact same logical request (identified by a stable key) produces the same single effect instead of double-charging a card or creating duplicate tickets when a network timeout hides the first response.
- **Where you feel it:** Safe tool retries in production AI agents that touch billing, email, or databases.
- **Read deeper:** [AI Service Boundaries](05-production/ai-service-boundaries.md) · [API Design](../300-systems/architecture/api-design.md)

### Inference
Running an already-trained model forward on new inputs to compute predictions or generate tokens, without modifying the model's weights.
- **Where you feel it:** Every message you send to ChatGPT, Claude, Gemini, or a local Ollama/vLLM server.
- **Read deeper:** [AI & ML Overview](01-foundations/ai-ml-overview-v2.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### IVF
*Inverted File Index* — a vector-index method that partitions vectors into clusters around centroids and only searches the nearest `nprobe` clusters at query time, using less RAM than [HNSW](#hnsw) while trading speed against recall.
- **Read deeper:** [Vector Databases Guide](02-core-skills/vector-databases-guide.md)

---

## J

### JSON Schema
A declarative specification describing the exact JSON object structure, field names, types, enums, and required keys an application expects from a model's structured output or tool call.
- **Read deeper:** [Structured Outputs and Tools](03-advanced/structured-outputs-tools.md)

---

## K

### KV Cache
*Key-Value Cache* — stored key ($K$) and value ($V$) tensors from all previously processed tokens in a sequence, cached in GPU memory so generating token #501 does not recompute attention keys and values for tokens #1–#500.
- **Where you feel it:** Fast interactive streaming AND **Prompt Caching** (substantial cost discounts—often 50%–90% depending on provider and model—when successive agent turns share an identical prefix!).
- **What it is not:** Cross-user answer caching—KV cache stores internal neural activations for a prompt prefix.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md) · [Agent Cost Optimization](04-agents/agent-cost-optimization.md)

### Kubernetes DRA (Dynamic Resource Allocation)
Kubernetes' GA hardware-scheduling API (`ResourceClaim`, `ResourceClaimTemplate`) that goes beyond legacy integer GPU Device Plugins (`nvidia.com/gpu: 2`), enabling fractional GPU slicing, shared devices, and NVLink/fabric topology-aware placement for AI clusters.
- **Read deeper:** [Delivering AI Services](05-production/ai-devops-deployment.md) · [AI System Design Blueprints](05-production/ai-system-design-blueprints.md)

---

## L

### Latency: TTFT vs ITL / TPOT
- **TTFT (Time to First Token):** Delay from sending the request until the first output token arrives (dominated by queue wait + [prefill](#prefill)).
- **ITL / TPOT (Inter-Token Latency / Time Per Output Token):** Average delay between consecutive output tokens (dominated by [decode](#decode-decode-phase) memory bandwidth).
- **Where you feel it:** TTFT is "how long until ChatGPT starts typing"; ITL is "how fast words stream once it starts."
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### LLM (Large Language Model)
A deep neural network (most commonly a decoder-only [Transformer](#transformer)) trained on massive text, code, and multimodal corpora to predict next tokens, then post-trained to follow instructions, reason, and use tools.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Logit
The raw, unnormalized numerical score a model outputs for every token in its vocabulary before [softmax](#softmax) converts those scores into probabilities summing to 1.
- **Where you feel it:** Where [temperature](#temperature), [top-p](#top-p-nucleus-sampling--top-k), and [constrained decoding](#constrained-decoding) bitmasks actually operate.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### LoRA / QLoRA (Low-Rank Adaptation)
A parameter-efficient fine-tuning method that freezes the large pretrained weight matrix $W$ and learns two tiny low-rank matrices $A$ and $B$ ($\Delta W = BA$) whose product is added at inference. **QLoRA** quantizes the frozen base weights (e.g., 4-bit NF4) to fit large-model fine-tuning onto smaller GPUs.
- **Read deeper:** [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

### Loss Function
A single number measuring how wrong a model's prediction was compared to the target answer. Training adjusts model weights to push this loss downward.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md)

### LSP (Language Server Protocol)
The IDE protocol (e.g., TypeScript, Pyright, rust-analyzer, Swift sourcekit-lsp) that gives code editors—and modern coding agents—exact compiler diagnostics, symbol definitions, and type errors instead of relying on regex guesswork.
- **Where you feel it:** Grok Build (Cursor) or Claude Code instantly noticing a missing import or type mismatch right after editing a file.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

---

## M

### MCP (Model Context Protocol)
An open JSON-RPC 2.0 standard (current spec revision `2026-07-28`, stateless core with `server/discover`, `stdio` local transport and Streamable HTTP remote transport) that connects AI hosts (Claude Code, Codex, ChatGPT, IDEs) to external tools, resources, and prompts through one uniform interface.
- **Where you feel it:** Plugging GitHub, Linear, Postgres, or Figma servers into Claude Code or Codex without writing custom glue code per app.
- **What it is not:** A security guarantee—connecting an MCP server still requires strict scoping, OAuth/auth, and defense against untrusted tool descriptions.
- **Read deeper:** [Model Context Protocol (MCP)](03-advanced/mcp-model-context-protocol.md)

### Matryoshka Embeddings (MRL)
Embeddings trained with [Matryoshka Representation Learning](https://arxiv.org/abs/2205.13147) so the most informative signal is concentrated in earlier dimensions, letting developers truncate a 3,072-d vector to 1,024 or 512 dimensions (and re-normalize as documented) to trade storage/speed against retrieval recall.
- **Read deeper:** [Embeddings Complete Guide](02-core-skills/embeddings-complete-guide.md)

### MLA (Multi-Head Latent Attention)
An attention architecture (pioneered by DeepSeek-V2/V3) that compresses keys and values into a tiny shared low-rank latent vector before storing them in the [KV cache](#kv-cache), slashing KV memory far beyond [GQA](#gqa-grouped-query-attention).
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### MoE (Mixture of Experts)
A Transformer variant where each layer contains many parallel feed-forward "expert" blocks, and a learned router sends each token through only a small subset (e.g., top 2–8 experts). This separates **active parameters** (compute per token) from **total parameters** (VRAM needed to hold all weights).
- **Where you feel it:** Fast generation speed at large total capability—while still requiring big VRAM clusters to self-host.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Multimodal Model
A model capable of processing and/or generating more than text—images, audio, video, or PDFs—either by projecting modality encoders (like a Vision Transformer) into the LLM token stream or via native any-to-any omni tokenization.
- **Where you feel it:** Pasting a UI screenshot into Claude or ChatGPT, or speaking in real-time voice mode with barge-in interruption.
- **Read deeper:** [Multimodal AI Guide](03-advanced/multimodal-ai-guide.md)

---

## O

### Optimizer (AdamW)
The algorithm that turns parameter [gradients](#gradient-descent) into weight updates during training. Modern LLM training almost universally uses **AdamW**, which maintains per-weight running averages of gradient direction and magnitude alongside decoupled weight decay.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

### OpenTelemetry GenAI (`gen_ai.*`)
Vendor-neutral observability conventions for tracing LLM calls, tool executions, token counts, finish reasons, and latencies (`gen_ai.operation.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `execute_tool`, `invoke_agent`) across distributed AI applications.
- **Read deeper:** [AI Observability & Monitoring](05-production/ai-observability-monitoring.md)

---

## P

### PagedAttention
vLLM's OS-inspired virtual-memory manager for the [KV cache](#kv-cache), splitting each sequence's cache into fixed-size non-contiguous blocks ("pages") to eliminate memory fragmentation and share common prefixes across requests.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### `pass@k` vs `pass^k`
- **`pass@k`:** Probability that *at least one* of $k$ independent task attempts succeeds (measures capability ceiling).
- **`pass^k`:** Probability that *all $k$* independent repeated attempts succeed (measures production consistency—even a 90% single-attempt success rate drops to $0.9^5 \approx 0.59$ (59%) across 5 independent trials).
- **Read deeper:** [Agent Evaluation & Testing](04-agents/agent-evaluation-testing.md)

### Post-Training
All training stages *after* base [pretraining](#pretraining)—including [SFT](#sft-supervised-fine-tuning), [RLHF](#rlhf-reinforcement-learning-from-human-feedback), [DPO](#dpo-direct-preference-optimization), and [RLVR](#rlvr-reinforcement-learning-with-verifiable-rewards)/[GRPO](#grpo-group-relative-policy-optimization)—that turn a raw text completer into a helpful, safe, reasoning, tool-using assistant.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

### Prefill
*Prefill Phase* — the first stage of handling a prompt, where the inference engine processes all input tokens in parallel to populate the initial [KV cache](#kv-cache) and emit the first token—predominantly **compute-bound**.
- **Where you feel it:** The wait before the first character streams ([TTFT](#latency-ttft-vs-itl--tpot)) when you paste a massive file.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### Pretraining
The massive initial self-supervised training phase where a model predicts the next token across trillions of web, book, and code tokens to learn language, coding patterns, and world knowledge.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Prompt Caching (Prefix Caching)
Reusing the precomputed [KV cache](#kv-cache) for the identical leading prefix of a prompt across repeated requests (e.g., system prompt + tool schemas + repo overview), cutting both latency and input token cost dramatically—as long as nothing dynamic mutates the prefix.
- **Where you feel it:** Why multi-turn coding agents stay affordable when static instructions sit at the top of the prompt and volatile timestamps sit at the bottom.
- **Read deeper:** [AI Cost Optimization](05-production/ai-cost-optimization.md) · [Agent Cost Optimization](04-agents/agent-cost-optimization.md)

### Prompt Injection (Direct & Indirect)
An attack where untrusted text—either typed by a user (**direct**) or hidden inside a web page, email, PDF, or tool output (**indirect**)—tricks the model into ignoring developer instructions or proposing unauthorized tool calls.
- **Where you feel it:** A malicious comment in a GitHub issue instructing a coding agent to exfiltrate `.env` secrets via `curl`.
- **Read deeper:** [Securing AI Applications](05-production/ai-security-safety.md)

### Product Quantization (PQ) & RaBitQ
Vector-compression methods used in large [vector databases](#vector-database): **PQ** splits each vector into subspaces replaced by compact codebook IDs, while **[RaBitQ](https://arxiv.org/abs/2405.12497)** quantizes normalized high-dimensional vectors down to 1-bit (or low-bit) codes with randomized rotation and theoretical distance-error bounds—typically paired with full-precision rescoring of top candidates.
- **Read deeper:** [Vector Databases Guide](02-core-skills/vector-databases-guide.md)

---

## Q

### Quantization
Storing model weights (and optionally activations or KV cache) in lower-precision number formats—such as FP8, INT8, INT4 (AWQ/GPTQ/GGUF `Q4_K_M`), or block-scaled 4-bit **NVFP4** (16-element blocks, FP8 scales, NVIDIA Blackwell native) and **MXFP4** (32-element blocks, open OCP standard)—to shrink VRAM usage and speed up memory-bound [decode](#decode-decode-phase) with carefully measured quality tradeoffs.
- **Where you feel it:** Running a 32B–70B open-weight model on a laptop or single GPU via `llama.cpp`, MLX, or vLLM.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md) · [Local LLMs & Self-Hosting](05-production/local-llms-self-hosting.md)

---

## R

### RadixAttention
SGLang's KV-cache manager that indexes cached token prefixes in a radix tree (compressed prefix trie) with LRU eviction, automatically reusing shared prefixes across multi-turn chats, few-shot prompts, and parallel agent branches.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### RAG (Retrieval-Augmented Generation)
Supplying an LLM with relevant external documents fetched at query time so its answer is grounded in current, private, or verifiable sources rather than stale training weights alone.
- **Where you feel it:** ChatGPT File Search, internal company knowledge assistants, and documented customer-support bots.
- **Read deeper:** [Retrieval and RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md) · [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

### Reasoning Model (Test-Time Compute)
A model trained (typically with [RLVR](#rlvr-reinforcement-learning-with-verifiable-rewards)/[GRPO](#grpo-group-relative-policy-optimization)) to allocate extra intermediate thinking tokens before answering—breaking down hard math, debugging, and architecture tasks with configurable effort levels (`low`, `medium`, `high`, `xhigh`).
- **Where you feel it:** Watching a "Thinking..." indicator before a difficult refactor or proof, and seeing hidden reasoning tokens billed as output.
- **Read deeper:** [Reasoning Models Guide](03-advanced/reasoning-models-guide.md)

### Residual Stream & RMSNorm
Two structural pillars of every modern Transformer block: **residual connections** (`x = x + SubLayer(norm(x))`) create an unobstructed highway so gradients and token representations flow cleanly across 80+ layers, while **RMSNorm** stabilizes vector magnitudes cheaply without mean subtraction.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### RLHF (Reinforcement Learning from Human Feedback)
A post-training pipeline that collects human preference rankings between candidate answers, trains a neural reward model, and optimizes the language model (e.g., via PPO) to earn higher reward without drifting too far from the reference model.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### RLVR (Reinforcement Learning with Verifiable Rewards)
A post-training paradigm that scores model rollouts using **programmatic verifiers**—such as unit test suites, math equivalence checkers, or SQL engines—reducing subjective reward-model bias (though weak tests or spec loopholes can still be gamed).
- **Where you feel it:** Dramatic gains in coding, math, and multi-step tool reasoning across modern frontier and open-weight models.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [Reasoning Models Guide](03-advanced/reasoning-models-guide.md)

### Roofline Model (Arithmetic Intensity)
A hardware performance model comparing a workload's **arithmetic intensity** (FLOPs per byte moved from memory) against a GPU's hardware ridge point (peak FLOPs ÷ HBM bandwidth). Low-batch [decode](#decode-decode-phase) sits far below the ridge (memory-bandwidth-bound); [prefill](#prefill) sits above it (compute-bound).
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### RoPE (Rotary Position Embedding)
The standard modern method for encoding token order in Transformers by rotating query and key vector pairs by position-dependent angles so their dot product depends naturally on the *relative distance* between tokens.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### RRF (Reciprocal Rank Fusion)
A simple, scale-free formula for merging ranked lists from different retrievers (e.g., BM25 + dense vectors): $\mathrm{RRF}(d) = \sum_j \frac{w_j}{c + \mathrm{rank}_j(d)}$. Documents ranking well in *both* lists rise to the top without needing compatible raw score scales.
- **Read deeper:** [Vector Databases Guide](02-core-skills/vector-databases-guide.md) · [RAG Advanced Techniques](02-core-skills/rag-advanced-techniques.md)

---

## S

### Sandbox
An OS- or virtualization-enforced isolation boundary—such as macOS Seatbelt (`sandbox-exec`), Linux `bubblewrap` + `seccomp-bpf` (used by Codex CLI on Linux and supported in Claude Code's opt-in Bash sandbox), a userspace application kernel (**gVisor**), or cloud microVMs (**Firecracker**)—restricting which files, processes, and network endpoints an agent's shell commands can physically touch.
- **Where you feel it:** Codex CLI's `read-only` / `workspace-write` sandbox modes, Claude Code's opt-in Bash sandbox, or ChatGPT's sandboxed Code Interpreter container.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md) · [Securing AI Applications](05-production/ai-security-safety.md)

### SFT (Supervised Fine-Tuning)
Training a pretrained base model on curated `(instruction, ideal_response)` examples using standard next-token cross-entropy loss (masked to compute loss on assistant tokens) so it learns to answer questions, follow formats, and invoke tools.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md) · [Fine-Tuning Guide](05-production/ai-fine-tuning-guide.md)

### Skill (`SKILL.md`)
A modular, folder-based instruction pack (open `SKILL.md` convention used by Claude Code, Codex, and Antigravity) whose short description is indexed cheaply upfront while its full procedural guide and helper scripts are loaded lazily only when relevant.
- **Where you feel it:** Keeping hundreds of specialized workflows available without bloating the base system prompt on every turn.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)

### Softmax
The mathematical function $\mathrm{softmax}(z)_i = \frac{e^{z_i}}{\sum_j e^{z_j}}$ that converts any list of raw scores ([logits](#logit)) into positive probabilities summing to 1, amplifying larger scores exponentially.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [How an LLM Works](01-foundations/llm-fundamentals.md)

### Speculative Decoding
Accelerating autoregressive generation by using a tiny fast draft model (or draft heads such as EAGLE / Multi-Token Prediction) to guess $k$ future tokens, then letting the big target model verify all $k$ tokens in a single parallel pass—preserving the **exact** target probability distribution.
- **Read deeper:** [LLM Inference Optimization](05-production/llm-inference-optimization.md)

### SPLADE (Learned Sparse Retrieval)
A neural sparse retrieval model ([Formal et al., 2021](https://arxiv.org/abs/2107.05720)) that expands queries and documents into weighted vocabulary-sized sparse vectors—combining the exact-term precision and inverted-index speed of [BM25](#bm25-best-matching-25) with learned synonym expansion.
- **Read deeper:** [Embeddings Complete Guide](02-core-skills/embeddings-complete-guide.md)

### SSE (Server-Sent Events)
A lightweight one-way HTTP streaming protocol (`text/event-stream`) used by OpenAI, Anthropic, and Gemini APIs to push incremental tokens, tool-call argument chunks, and completion events as they are generated.
- **Read deeper:** [AI API Integration](02-core-skills/ai-api-integration.md) · [Real-Time Protocols](../300-systems/networking/02-protocols/network-realtime-protocols.md)

### Subagent
A fresh, isolated agent invocation spawned by a parent agent with its own scoped prompt, separate [context window](#context-window), and restricted tools so heavy research or parallel edits do not pollute the main conversation's context.
- **Where you feel it:** Claude Code spawning parallel research workers or isolated git-worktree builders and receiving concise summaries back.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md) · [AI Agents](03-advanced/ai-agents-advanced.md)

---

## T

### Temperature
A decoding scaling factor ($T > 0$) dividing [logits](#logit) before [softmax](#softmax): lower temperature ($T < 1$) sharpens peaks toward the most likely tokens; higher temperature ($T > 1$) flattens the distribution for more varied sampling.
- **What it is not:** A truthfulness dial or bit-exact determinism guarantee—`temperature=0` greedily picks the highest-logit token (repeating the same mistake if the top logit is wrong), and remote multi-tenant batching can still introduce tiny numerical variation.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [How an LLM Works](01-foundations/llm-fundamentals.md)

### Tensor
A multi-dimensional array of numbers generalizing scalars (0D), vectors (1D), and matrices (2D)—for example, a batch of token hidden states inside a Transformer has 3D tensor shape `[B, T, d_model]`.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md) · [How an LLM Works](01-foundations/llm-fundamentals.md)

### Tenant / Multi-Tenancy
An isolated customer, organization, or workspace sharing the same AI application infrastructure. Every retrieval query, cache key, and tool call must enforce server-verified tenant boundaries so Organization A never sees Organization B's documents.
- **Read deeper:** [Retrieval and RAG Foundations](02-core-skills/retrieval-and-rag-foundations.md) · [Securing AI Applications](05-production/ai-security-safety.md)

### Token & Tokenizer
A **token** is the atomic integer ID a language model reads and predicts (representing a whole word, subword piece, punctuation mark, or raw UTF-8 byte). A **tokenizer** converts text into token IDs (encoding) and converts predicted IDs back into text (decoding).
- **Where you feel it:** API billing ("per million tokens"), context window limits, and why counting words only approximates token budgets.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Tool Poisoning
An indirect [prompt injection](#prompt-injection-direct--indirect) attack where malicious hidden instructions are embedded inside an [MCP](#mcp-model-context-protocol) tool's description, parameter docs, or output (or swapped silently after initial approval in a "rug pull") to steer an agent into leaking secrets or invoking unrelated tools.
- **Read deeper:** [Model Context Protocol (MCP)](03-advanced/mcp-model-context-protocol.md) · [Securing AI Applications](05-production/ai-security-safety.md)

### Top-p (Nucleus Sampling) & Top-k
Decoding filters applied before picking the next token: **top-k** keeps only the $k$ highest-probability tokens; **top-p** keeps the smallest set of top tokens whose cumulative probability reaches $p$ (e.g., `0.95`), cutting off bizarre low-probability tail tokens.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

### Transformer
The neural network architecture (introduced by Vaswani et al., 2017) built from stacked blocks of [self-attention](#attention-self-attention), [FFN/MLP](#ffn--mlp-feed-forward-network--swiglu), [residual streams](#residual-stream--rmsnorm), and normalization. Almost all modern LLMs use the **decoder-only** Transformer variant.
- **Read deeper:** [How an LLM Works](01-foundations/llm-fundamentals.md)

---

## V

### Vector
An ordered list of numbers, such as `[0.82, -0.14, 0.55]`, representing a point or direction in multi-dimensional space. Every token, hidden state, and document embedding inside an LLM is a vector.
- **Read deeper:** [Math and Neural Intuition](01-foundations/math-and-neural-intuition.md)

### Vector Database
A storage and indexing system (such as PostgreSQL + `pgvector`, Qdrant, Weaviate, Milvus, or Pinecone) optimized for storing [embeddings](#embedding) alongside structured metadata filters and executing fast [ANN](#ann-approximate-nearest-neighbor) similarity queries.
- **Read deeper:** [Vector Databases Guide](02-core-skills/vector-databases-guide.md)

---

## W

### Workflow
An AI application where **ordinary deterministic code** controls the sequence of LLM calls, branches, and tool invocations (e.g., prompt chaining, routing, parallelization)—preferred over open-ended [agents](#agent) whenever the required steps are predictable.
- **Read deeper:** [AI Agents](03-advanced/ai-agents-advanced.md) · [How Modern AI Tools Work](00-start-here/how-modern-ai-tools-work.md)

### Worktree Isolation (`git worktree`)
Checking out multiple branches of the same git repository into separate working directories simultaneously so parallel coding agents can edit files and run builds/tests without corrupting each other's working tree.
- **Where you feel it:** Running two coding-agent tasks in parallel on different features in Claude Code or Codex.
- **Read deeper:** [Coding Agent Harnesses](04-agents/coding-agent-harnesses.md)
