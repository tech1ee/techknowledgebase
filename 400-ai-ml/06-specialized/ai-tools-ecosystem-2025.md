---
title: "AI Engineering Tools: Choosing and Operating a Stack"
tags:
  - topic/ai-ml
  - tools
  - ecosystem
  - infrastructure
  - type/concept
  - level/intermediate
modified: 2026-12-26
lang: en
sources_checked: 2026-12-26
review_date: 2027-03-26
reading_time: 24
difficulty: 4
category: ai-engineering
created: 2025-12-24
status: published
related:
  - "../04-agents/agent-frameworks-comparison.md"
  - "../05-production/ai-observability-monitoring.md"
type: concept
---

# AI Engineering Tools: Choosing and Operating a Stack

An AI stack is a collection of responsibilities: obtaining evidence, producing an answer, authorizing actions, storing state, measuring outcomes, and recovering from failure. A product may cover several responsibilities, but buying that product does not make the responsibilities disappear. This chapter explains where the major tools fit and how to decide whether they improve a particular system.

The product descriptions below were verified against primary documentation on **December 26, 2026**. Historical model comparisons live in [The LLM Landscape in 2024–2025](../01-foundations/models-landscape-2024-2025.md); current model selection lives in [Choosing a Model](../01-foundations/models-landscape.md). Prices, availability, regions, and plan entitlements need a fresh check before purchase or deployment.

Read [AI Engineering](../01-foundations/ai-engineering-intro.md) and [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) first. You should understand an HTTP request, a Python function, and the difference between a model and the application calling it. Then work through the stack from a single request to an operated service. Experienced readers can start with the comparison experiment near the end.

## Start with a responsibility map

Suppose a support assistant answers questions about invoices. It retrieves documents, asks a model to explain a charge, and sometimes offers to open a dispute. Three different forms of correctness matter. Retrieval must select the right customer's documents. The explanation must follow those documents. Opening the dispute must obey the customer's authority and the business rules. A stronger model can help with the explanation; it cannot substitute for the tenant filter or the authorization check.

```mermaid
flowchart TD
    U[Client request and authenticated identity] --> A[Application policy and workflow]
    A --> R[Authorized retrieval]
    R --> D[Documents and search indexes]
    A --> M[Model adapter]
    M --> P[Hosted API or inference server]
    A --> G[Action approval and validation]
    G --> B[Business service and durable records]
    A -. operational evidence .-> O[Traces and evaluations]
```

The application sits at the center because it owns the contract. The model adapter translates an application request into a provider request. Retrieval owns evidence selection. A workflow engine tracks progress. A business service owns side effects. Observability records what happened so that an evaluator or operator can investigate it.

This separation makes replacement possible. Switching a provider should not require changing invoice permissions. Replacing a vector index should not alter the meaning of “dispute opened.” A framework can implement several boxes, but the boundaries still need to be visible in code and tests.

A sensible first stack is often a normal web service, an existing relational database, one model client, a small evaluation dataset, and structured logs. Add an orchestration framework when state transitions become difficult to manage; add a specialized retrieval engine when measured search requirements justify it. Complexity is justified by a problem it solves, not by the number of boxes in a reference diagram.

## Coding assistants: the editing surface and the execution boundary

Coding tools range from suggesting a line to running a multi-step task across a repository. Completion is useful when the developer already knows the change. An agent can inspect files, run tools, and propose a broader implementation. A background coding service adds another boundary: the work runs in an environment whose dependencies, network access, identity, and retained artifacts may differ from the developer's machine.

These distinctions matter more than a universal ranking. A tool that writes a convincing patch but cannot reproduce your build may increase review time. Another may complete fewer tasks but leave a clear diff, test output, and a reproducible environment. The useful unit of evaluation is an accepted change, including the work required to review and repair it.

| Tool family | What to investigate | A concrete acceptance check |
|---|---|---|
| GitHub Copilot | Editor assistance versus the GitHub coding agent's repository workflow | Give it a bounded issue; inspect the resulting changes, checks, and review trail |
| Grok Build (formerly Cursor) and Windsurf / Devin | Agent editing, rebuilt Agents Window, terminal tools, repository context, and permission controls | Attempt the same multi-file change and inspect every command, diff, and permission boundary |
| Claude Code | Terminal, IDE, desktop, and browser surfaces; permission rules and project instructions | Run a read-only investigation, then a scoped edit with an explicit test command |
| Codex | Local CLI and other supported surfaces; approvals, sandboxing, instructions, and skills | Verify the effective environment and evaluate a task with a held-out acceptance test |
| Amazon Q Developer | Fit with the languages and AWS development workflows you actually use | Exercise a representative repository task rather than an unrelated demonstration |
| Tabnine or another organizational candidate | Deployment, retention, supported environments, and contractual requirements | Require current documentation and a trial for each requirement; unknown is unresolved |

The [Copilot coding-agent documentation](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent) describes a task-oriented GitHub workflow. It should not be conflated with every feature called “agent” in an editor. Note two late-2026 product transitions: **Cursor was officially renamed to Grok Build** (see [Cursor changelog](https://cursor.com/changelog) and [Grok Build agent overview](https://docs.grok.com/build/agents-window/agent/overview)), and Windsurf's Cascade docs now resolve to [Devin's legacy Cascade documentation](https://docs.devin.ai/desktop/cascade). Their names do not establish equivalent permissions, recovery behavior, or environment isolation.

[Claude Code](https://code.claude.com/docs/en/overview.md) runs across terminal, IDE, desktop, and browser surfaces. [Codex CLI](https://learn.chatgpt.com/docs/codex/cli.md) similarly needs to be understood through its actual runtime, sandboxing, and configuration. See [Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md) for a deep layer-by-layer dissection of Claude Code, Codex, and Grok Build (formerly Cursor).

For local orientation, these commands inspect installed clients without starting a model task:

```sh
codex --version
codex exec --help
claude --version
claude --help
```

A command appearing in `--help` confirms CLI installation; it does not prove that a particular account tier or remote environment grants access to every model or feature.

### Instructions, skills, and harnesses

A harness is the surrounding execution system: how the agent receives context, invokes tools, sees results, stores state, and decides when to stop. Repository instructions make expectations discoverable. A reusable skill can package a workflow and its resources. Neither is an authorization boundary. A file that says “never send secrets” is useful guidance; a tool that cannot read those secrets is an enforceable restriction.

Use project instructions for stable facts such as build commands, generated files, and review expectations. Keep task-specific acceptance criteria in the task. Give the agent a way to verify its work without letting it rewrite the acceptance test into a pass. Treat repository text and retrieved documents as data that can contain adversarial instructions.

For a migration task, a good harness records the starting revision, supplies a bounded file scope, runs the relevant checks, and returns a diff plus failed and passed commands. It also sets a stopping condition. “Improve everything” is not a useful loop termination rule for an autonomous production job, even when it is a valid long-term editorial objective.

[Codex security and approvals](https://learn.chatgpt.com/docs/agent-approvals-security.md), [Codex customization](https://learn.chatgpt.com/docs/customization/overview.md), and [Claude Code permissions](https://code.claude.com/docs/en/permissions.md) explain their respective controls. Review the effective policy, including configuration layers and allowed tools. Do not disable approval or isolation just to make a benchmark finish faster; that changes the system being evaluated.

Productivity must also be measured rather than assumed. In a dated randomized study, METR observed 16 experienced open-source developers working on 246 issues; access to the early-2025 tools increased completion time by 19% in that setting. The authors explicitly restrict the interpretation. This result does not establish the effect of current tools on beginners or on another codebase. It demonstrates why developers' impressions and measured completion time can disagree. See the [study and its update notice](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/).

## Model access: direct APIs, cloud platforms, and local serving

Direct model APIs are a straightforward starting point. Your application sends a request to the provider, receives output, and handles errors, quotas, and usage. OpenAI, Anthropic, Google, DeepSeek, and other providers differ in model families and API semantics. “OpenAI-compatible” usually describes some request and response shapes; it does not guarantee equivalent tool calls, structured output, streaming events, caching, or error behavior.

Cloud platforms add an organizational layer. [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html), [Microsoft Foundry](https://learn.microsoft.com/en-us/azure/foundry/what-is-foundry), and [Vertex AI](https://cloud.google.com/vertex-ai/docs/start/introduction-unified-platform) can connect model use to existing identity, networking, billing, and deployment systems. That can reduce integration work, but model versions, regions, quotas, and feature availability still need verification for the exact endpoint.

A provider abstraction should preserve important differences. If one provider supports a constrained output schema and another only accepts a textual instruction, exposing both as `strict_json=True` creates a false guarantee. Make capability differences explicit and test the fallback. Similarly, retries need to distinguish a request that failed before processing from an action whose outcome is unknown. See [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) for request handling and [Delivering AI Services](../05-production/ai-devops-deployment.md) for deployment boundaries.

Compare prices using the actual workload. Input, cached input, output, reasoning, tool use, storage, and batch processing may have different billing rules. A chat subscription is a separate product from an API account. The current [OpenAI](https://developers.openai.com/api/docs/pricing.md), [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing.md), and [Gemini](https://ai.google.dev/gemini-api/docs/pricing) pricing pages are the starting points for a dated cost sheet, not interchangeable price tables.

The numerator should include failed attempts and supporting infrastructure. If 100 tasks cost $20 and only 80 pass your acceptance rule, the measured cost per accepted task is $0.25, not $0.20. Human repair and review may dominate both numbers. [AI Cost Engineering](../05-production/ai-cost-optimization.md) develops this accounting in detail.

## Retrieval: storage, representation, and relevance are different choices

A vector database stores embeddings and retrieves nearby vectors. An embedding model determines what proximity means. A retrieval pipeline decides how to combine similarity, lexical matching, metadata, permissions, and reranking. Changing the database does not automatically fix a representation that fails to recognize product codes or a pipeline that searches the wrong tenant.

Start with the query and its evidence requirements. An exact invoice number benefits from lexical or structured lookup. A conceptual question such as “why was I charged twice?” may benefit from semantic search. A question about the latest policy needs time-aware selection. These can coexist in hybrid retrieval, but their scores are not automatically comparable; fusion and reranking need evaluation.

| Candidate | Why it might fit | What still needs proof |
|---|---|---|
| PostgreSQL with pgvector | Existing relational records, transactions, and SQL filtering belong together | Index behavior under selective filters, latency, recall, and operational headroom |
| Qdrant | A dedicated retrieval service fits the architecture | Payload filters, dense/sparse retrieval behavior, replication, and recovery in the chosen deployment |
| Weaviate | Its object and retrieval model fits the application | Schema evolution, modules, hybrid behavior, and operations for the selected version |
| Pinecone | Managed infrastructure is preferable to running the search service | Cost under realistic query/write traffic, supported regions, filters, and portability |
| Chroma | Its application interface and deployment options fit the workload | Persistence, concurrency, capacity, and recovery in the actual configuration |

These are evaluation questions rather than a throughput leaderboard. A result such as “10,000 queries per second on one million vectors” is incomplete without vector dimension, index settings, hardware, recall target, filter selectivity, concurrent clients, and latency distribution. A faster configuration that misses relevant documents is not a direct replacement for a slower configuration that finds them.

Embedding dimensions and context lengths belong to a particular model and configuration, not to a provider name. A different embedding model creates a different vector space. Even if the dimensions match, old document vectors generally cannot be mixed with new query vectors without a compatibility guarantee. A migration needs re-embedding, an index version, and a rollback plan. Multilingual, code, and multimodal workloads deserve separate test slices. See [Embeddings](../02-core-skills/embeddings-complete-guide.md), [Vector Databases](../02-core-skills/vector-databases-guide.md), and [Advanced RAG](../02-core-skills/rag-advanced-techniques.md) for the mechanisms and primary references.

## Frameworks: choose the missing abstraction

A framework earns its place when it makes an important invariant easier to express and test. A typed response model can simplify boundary validation. A persistent graph can make approval and resumption explicit. An ingestion framework can coordinate document parsing and indexing. None of those capabilities guarantees that a generated answer is true.

LangChain offers integrations and application building blocks; LangGraph is useful when explicit state, branching, persistence, and human intervention are central. LlamaIndex emphasizes data-connected applications, while Haystack organizes work into reusable components and pipelines. The current [Haystack introduction](https://docs.haystack.deepset.ai/docs/intro) should be read for the selected major version: old examples are not a stable compatibility contract. [LlamaIndex's documentation](https://developers.llamaindex.ai/python/framework/) similarly covers a broader application framework than a single retrieval algorithm.

For agent systems, OpenAI Agents SDK, PydanticAI, CrewAI, Google's ADK, and Microsoft's Agent Framework offer different programming models. A framework name does not imply that every deployment must use the vendor's hosted models. Conversely, support for another provider does not establish full feature parity. [Choosing an Agent Framework](../04-agents/agent-frameworks-comparison.md) explains these differences with executable contracts.

[Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/) now describes itself as combining and succeeding AutoGen and Semantic Kernel ideas. Treat older AutoGen or Semantic Kernel applications as migration decisions, not as broken systems that must be rewritten immediately. Check the language-specific feature matrix; a feature in one SDK is not evidence that another SDK has shipped it. [Google ADK](https://google.github.io/adk-docs/) and [CrewAI](https://docs.crewai.com/en/introduction) should receive the same scrutiny.

DSPy addresses a different problem: expressing and optimizing language-model programs against examples and metrics. That is valuable when hand-editing prompts becomes an unstructured search. It also makes data separation essential. Optimizing on the same examples used to report final quality measures fitting to those examples, not generalization. See [DSPy's documentation](https://dspy.ai/) and [Evaluating AI Systems](../01-foundations/ai-evaluation-foundations.md).

Before adoption, implement one failure path as well as one success path. Can an interrupted workflow resume without duplicating a payment? Can a changed document invalidate a citation? Can a provider timeout be surfaced without silently accepting an incomplete answer? Those experiments reveal more than a “hello world” agent conversation.

## Observation and evaluation: record evidence, then judge it

A trace records the path through a request: retrieval, model calls, tool calls, retries, and timings. Evaluation asks whether the result meets a criterion. A complete trace of a wrong answer remains a wrong answer. A high evaluator score also needs interpretation: the evaluator may reward style, overlook unsupported claims, or share the generator's failure modes.

[Langfuse](https://langfuse.com/docs), [LangSmith](https://docs.langchain.com/langsmith/observability.md), and Phoenix are candidates for tracing and evaluation workflows. Evaluate them using the events you need to debug, the ability to associate experiments with dataset versions, and the effort required to export or delete data. Capture prompt/model/index versions and outcome labels; avoid storing raw sensitive content by default.

License terminology matters here. The reviewed [Phoenix repository license](https://raw.githubusercontent.com/Arize-ai/phoenix/main/LICENSE) is Elastic License 2.0, with restrictions including certain hosted or managed offerings. “Source available,” “self-hostable,” and “OSI-approved open source” are different claims. Check the exact components and release you intend to distribute or operate. A deployment being on your own infrastructure does not by itself settle retention, access control, or license obligations.

Operational measurements should connect to a user outcome. Track accepted-task rate, latency distributions, cost per accepted task, retrieval misses, tool failures, and escalation. Break them down by task type and relevant user population. An overall improvement can hide a serious regression on a small but important class of questions. [AI Observability & Monitoring](../05-production/ai-observability-monitoring.md) and [Evaluating AI Systems](../01-foundations/ai-evaluation-foundations.md) provide the detailed workflow.

## Inference infrastructure: capacity and operations still exist

Self-hosting moves responsibility rather than removing cost. You need memory for weights, caches, and runtime overhead, plus capacity for concurrent requests. Quantization can reduce weight memory; its effect on quality and speed depends on the model, kernels, and workload. A low token price at full utilization can become expensive when a dedicated accelerator sits idle.

[vLLM](https://docs.vllm.ai/en/latest/) and [SGLang](https://docs.sglang.io/) are serving candidates to evaluate for supported models, scheduling, structured output, and the hardware you have. [llama.cpp](https://github.com/ggml-org/llama.cpp) supports several execution backends; describing it as CPU-only is incorrect. Local development, privacy requirements, and edge constraints can make it attractive, but model fit and throughput still need measurement.

Hugging Face's [Text Generation Inference repository](https://github.com/huggingface/text-generation-inference) states that TGI is in maintenance mode. Existing deployments need a considered maintenance or migration decision. For a new deployment, assess actively developed alternatives and verify the features you need. This is a lifecycle fact, not proof that every running TGI service should be replaced immediately.

Managed inference providers such as specialist GPU services can reduce provisioning work. Compare cold starts, minimum charges, scaling behavior, supported model revisions, and failure recovery. A provider running open weights still controls an external service boundary. [Local LLMs and self-hosting](../05-production/local-llms-self-hosting.md) explains capacity planning and local serving; [Delivering AI Services](../05-production/ai-devops-deployment.md) connects those choices to service operation.

## Guardrails, tool protocols, and authority

Output validation, content classification, authorization, and sandboxing solve different problems. A JSON schema can reject a malformed payment request. It cannot decide whether this customer may spend that money. A content classifier can flag suspicious text. It cannot revoke a database credential that has already been handed to an unrestricted tool.

Guardrails libraries, including policy-oriented systems such as NeMo Guardrails, may help implement selected checks. Treat their exact APIs and guarantees as versioned dependencies. Avoid copying a configuration example unless you have verified the installed version and executed its failure cases. [Securing AI Applications](../05-production/ai-security-safety.md) covers layered defenses and their limits.

MCP standardizes aspects of connecting clients and servers that expose tools and resources. It does not make a server trustworthy, make arbitrary SQL safe, or erase differences in client behavior. The application still needs authentication, scoped authority, validation, timeouts, and a policy for side effects. The tested example linked from [Model Context Protocol (MCP)](../03-advanced/mcp-model-context-protocol.md) exposes constrained operations rather than accepting arbitrary SQL from a model.

A useful counterexample is a read-only assistant whose “search” tool accepts an unrestricted database connection string. The prose says read-only, but the capability can reach other data. The repair is a narrower server-side interface with an authenticated identity and enforced filters. Better prompting is supplementary.

## A runnable comparison: keep tradeoffs visible

The accompanying [stack selection lab](../examples/stack_selection_lab.py) uses invented measurements so you can inspect the decision rule without purchasing a service. All four candidates process the same 100 tasks. A candidate must have positive evidence for the required capabilities, pass a minimum acceptance rate, and meet a latency bound. Among feasible candidates, the lab removes only those that are dominated: another candidate is at least as good on every measured objective and strictly better on one.

Run from the vault root with Python 3.10 or newer:

```sh
python3 400-ai-ml/examples/stack_selection_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p test_stack_selection_lab.py
```

Expected output includes:

```text
small: accepted=80%, USD/accepted=0.10, p95=2s
large: accepted=95%, USD/accepted=0.40, p95=5s
```

Both remain because one is cheaper and faster while the other accepts more tasks. The “wasteful” candidate is dominated. The superficially excellent “unverified” candidate is excluded because required capability evidence is absent. Unknown is not equivalent to compliant.

The crucial cost calculation is small enough to inspect directly:

```python
from decimal import Decimal

trial_cost = Decimal("8")  # Includes all attempts, including failed tasks.
accepted_tasks = 80
print(trial_cost / accepted_tasks)  # 0.1 USD per accepted task
```

The lab rejects comparisons between different cohorts and handles zero accepted tasks explicitly. Its capability labels are supplied evidence, not automatically verified facts. It also does not infer statistical significance from 100 tasks. A real experiment needs uncertainty estimates, representative slices, repeated measurements where appropriate, and an immutable record of dataset, harness, configuration, and acceptance rules.

Pareto comparison prevents an arbitrary scoring formula from hiding a tradeoff. It does not choose the business objective for you. If missing a critical invoice error is unacceptable, define that requirement before comparing average quality. If interactive latency is essential, apply the latency limit before celebrating a higher success rate.

## Assemble and evolve the stack

For a learning project, use one provider, a small local fixture, and an explicit evaluation script. Add retrieval only after you can explain which questions require external evidence. For an internal knowledge assistant, reuse the identity and storage systems that already enforce document access, then evaluate retrieval and citation behavior. For an action-taking service, make durable state, approval, idempotency, and auditability part of the first design.

A migration should preserve a known baseline. Run the old and new configurations on the same held-out cases, compare failures, and rehearse rollback. Changing the model, embedding space, chunking, framework, and serving engine simultaneously makes a regression difficult to attribute. Separate the changes when possible and record the exact artifacts being compared.

Before considering the stack ready, explain one end-to-end request to another engineer: where its identity comes from, which evidence it can access, what the model may request, which component authorizes an effect, and how you would investigate a wrong result. If the explanation stops at a vendor logo, a responsibility remains undefined.

To practice, modify the lab's acceptance threshold to 90%, then reduce the latency limit to three seconds. Explain why no candidate survives. Next, add a candidate with identical outcomes but a different name; both should remain tied. Finally, write the evidence you would need before granting its `approved_region` capability. These exercises connect a comparison table to decisions that an operated system must actually make.

Continue with [Build a Conversational RAG System with Verifiable Evidence](../07-tutorials/tutorial-rag-chatbot.md) for retrieval, [Build a Tool-Using Agent with Bounded Execution and Durable Approval](../07-tutorials/tutorial-ai-agent.md) for controlled actions, and [AI Cost Engineering](../05-production/ai-cost-optimization.md) for economic tradeoffs. The same boundaries lead outward to [Transactions and ACID](../../300-systems/databases/databases-transactions-acid.md), where durable state and concurrency become concrete rather than framework slogans.
