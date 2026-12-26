---
title: "AI Engineering: From Model Behavior to a Working Product"
created: 2025-11-24
modified: 2026-10-21
type: concept
status: published
sources_checked: 2026-10-21
review_date: 2027-01-21
difficulty: 2
tags:
  - topic/ai-ml
  - type/concept
  - level/beginner
prerequisites: []
related:
  - "ai-ml-overview-v2.md"
  - "llm-fundamentals.md"
  - "ai-evaluation-foundations.md"
  - "../ai-engineering-moc.md"
primary_sources:
  - title: "Chip Huyen — AI Engineering, supporting materials"
    url: https://github.com/chiphuyen/aie-book
    accessed: 2026-10-21
  - title: "Anthropic — Building effective agents"
    url: https://www.anthropic.com/research/building-effective-agents
    accessed: 2026-10-21
lang: en
---

# AI Engineering: From Model Behavior to a Working Product

A customer asks, “My order arrived yesterday. I opened the packaging. Can I return it?” A language model can produce a polite answer in seconds. The store needs an answer that follows its current policy for this product and this order. If the system confidently promises a return that the policy excludes, fluent language becomes a source of error.

**AI engineering** is the engineering of systems in which a trained model performs part of a task: recognizing patterns, classifying inputs, extracting information, generating answers, or choosing actions. The engineer decides where a model is useful, what data it can access, how to check its output, and what happens when it fails. The work combines software development, data, experiments, and operations. It can include training and fine-tuning; teams divide these responsibilities differently.

You do not need programming experience for this chapter. By the end, you should be able to divide a product requirement into components and explain which ones a model could reasonably handle. Continue with [the introduction to AI and machine learning](ai-ml-overview-v2.md) for the concepts behind the model itself.

## Why the model is only one part of the system

Return to the customer’s question. First, the system must establish who is asking: it must not disclose someone else’s orders, even if the model’s answer is otherwise correct. It then needs the current policy, the product category, and the delivery date. Only then can it explain the applicable conditions. If the customer asks to initiate a return, that requires a separate operation that changes the order’s state.

The **client** is the application or web page the person uses. The **backend** is the server software that checks permissions, retrieves data, and performs operations. An **API** defines how one program interacts with another. The model might be available through a provider’s API or run on infrastructure you operate. These distinctions help separate a conversation from an action that actually takes place.

```mermaid
flowchart LR
    U[Customer] --> C[Client]
    C --> B[Backend: identity and permissions]
    B --> D[Order and current policy]
    D --> M[Model: explain the conditions]
    M --> V[Check the answer]
    V --> C
    B --> A[Separate return operation]
```

The arrows show data flow, not a hierarchy of trust. A stored document can be wrong, and a model’s answer still needs checking. The return operation is separate from generating an explanation: “I initiated your return” is not evidence that anything happened. Confirmation must come from the service that changed the order.

This leads to a practical design choice: check arithmetic, identifiers, and permissions with ordinary code. A model is useful when inputs have varied linguistic forms. It may recognize that “the parcel only got here yesterday” refers to a delivery date, but the system should read the authoritative date from the order record. [Authentication and Authorization](../../300-systems/security/authentication-authorization.md) develops the access-control side; [API Design](../../300-systems/architecture/api-design.md) explains contracts between components.

## Deciding whether a model is needed

Multiplying a price by a quantity requires a formula, not training data. Finding an order by its exact number requires a database query. Recognizing dozens of ways to describe a damaged product may benefit from a model because manually enumerating the language is difficult. The choice depends on the input and the consequences of an error.

Start with a **baseline**, a simple solution against which to compare improvements. For customer support, this could be keyword search that returns the relevant policy paragraph. It need not become the final product. Its purpose is to reveal what the model improves: understanding paraphrases, completeness of answers, or the operator’s response time.

A counterexample is replacing a fixed return-deadline check with a conversation among several agents. Given the same dates and policy, the decision should follow the same rule. Extra model decisions add latency and failure opportunities without supplying a missing capability. A model-directed loop becomes more plausible when an investigation must choose its next diagnostic query from the previous result.

## Four different ways to improve an answer

A **prompt** supplies instructions and input to a model. You can clarify the format, provide an example, and specify when to ask for missing information. This changes the conditions of the request; an ordinary model call does not retrain the model’s parameters.

**Retrieval-augmented generation, or RAG**, retrieves relevant material before generating an answer. For the store, that material is the current return policy. Retrieval can use lexical search, vector search, or both; a separate vector database is not mandatory. Retrieving an outdated paragraph gives the model a bad basis for its answer. That is why the learning path starts with [retrieval you can test](../02-core-skills/retrieval-and-rag-foundations.md), before choosing a framework.

A **tool** lets the application obtain current data or perform an action. With function calling, the model usually proposes an operation name and arguments; the application validates them and invokes the function. Here, an **agent** means a system in which the model chooses subsequent steps based on earlier results. In a workflow, the program determines the main transitions. This is a useful architectural distinction, although industry terminology varies. [Anthropic describes the distinction and its tradeoffs](https://www.anthropic.com/research/building-effective-agents).

**Fine-tuning** changes model parameters using prepared data. It can improve specialized behavior, but it does not replace a reliable source of today’s orders. These approaches can work together: a fine-tuned model can also retrieve documents and use tools. There is no universal percentage of tasks that prompts solve, nor a mandatory progression from prompting to multiple agents.

## Demonstrating that the product improved

One polished answer demonstrates a possibility, not a success rate. Evaluation requires cases covering an ordinary return, a product-category exception, an unknown order number, an outdated policy, and an attempt to read another customer’s data. Define acceptable behavior for each case before judging the output. Sometimes the correct result is a clarifying question or a handoff to an operator.

An **evaluation**, often called an **eval**, measures behavior on those cases. Some checks are exact: did the identifier match, did the action happen, and is the cited passage available? Others require expert judgment: does the conclusion follow from the policy, and is the refusal understandable? A model judge can help, but its judgments also need comparison with human labels. [Evaluating AI Systems](ai-evaluation-foundations.md) explains how to build these checks.

Quality interacts with cost and waiting time. A cheap call that often requires retries or human intervention may be an expensive way to resolve a request. A useful comparison is the cost per successfully completed task at the required quality level. Availability and failures to deliver a response also affect the product’s result.

## Learning through one project

Begin with an assistant that explains return rules using no real personal data. Write a few questions and identify the evidence needed for correct answers. Build retrieval over a small corpus, add a model to phrase the response, and check separately whether the retrieved text supports it. Then introduce order lookup and operations that change state.

Each transition creates a reason to learn a foundation. Retrieval leads to data structures and [SQL](../../300-systems/databases/databases-sql-fundamentals.md). Repeated network requests lead to [HTTP](../../300-systems/networking/02-protocols/network-http-evolution.md) and idempotency. Persisting an operation’s outcome leads to [transactions](../../300-systems/databases/databases-transactions-acid.md). Serving concurrent requests introduces queues, concurrency limits, and [Observability](../../300-systems/devops/observability.md). [AI Engineering](../ai-engineering-moc.md) connects these steps to observable learning outcomes.

## Check your understanding

<details>
<summary>The model explains the return policy correctly and says, “Your money has been sent.” What must you check?</summary>

Whether the payment or order service was actually called, whether the user was authorized, and what result the service returned. Model text does not prove a state change. Even a successfully submitted request may require a separate check of the operation’s final status.

</details>

<details>
<summary>A new model paraphrases more naturally but more often misses the opened-packaging exception. Is the system better?</summary>

One dimension is insufficient. Establish criteria for policy correctness, acceptable error frequency, clarity, latency, and cost. If applying the exception is mandatory, a more pleasant style does not compensate for violating it.

</details>

<details>
<summary>An FAQ contains only twenty short answers. Should you immediately add a vector database and an agent?</summary>

There is no basis for choosing them before comparing simple search or supplying the relevant FAQ directly in context. Measure the cases that the baseline cannot handle. Corpus size alone does not choose the architecture.

</details>

## Sources and further reading

Chip Huyen’s *AI Engineering* (2025) connects application development with evaluation, data, and operations. The [author’s repository](https://github.com/chiphuyen/aie-book) provides supporting material. Use it as a broader source after completing the introductory path.

[Anthropic’s *Building effective agents* (2024)](https://www.anthropic.com/research/building-effective-agents) helps distinguish workflows from agent loops. The page warns that tooling has changed since publication: the architectural distinction remains useful, while specific tool choices need separate verification.
