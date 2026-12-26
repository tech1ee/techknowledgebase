---
title: "AI and Machine Learning: How Data Shapes Behavior"
created: 2025-12-24
modified: 2026-10-21
type: overview
status: published
sources_checked: 2026-10-21
tags:
  - topic/ai-ml
  - type/overview
  - level/beginner
prerequisites:
  - "ai-engineering-intro.md"
related:
  - "llm-fundamentals.md"
  - "ai-evaluation-foundations.md"
  - "../ai-engineering-moc.md"
primary_sources:
  - title: "Jurafsky and Martin — Speech and Language Processing"
    url: https://web.stanford.edu/~jurafsky/slp3/
    accessed: 2026-10-21
lang: en
---

# AI and Machine Learning: How Data Shapes Behavior

A support team could write a rule that routes every message containing “return” to the returns department. The rule is easy to understand and test. Yet “the item doesn’t fit; I want my money back” would miss it, while “when will you return my repaired item?” would reach the wrong department. Language creates the difficulty: one intention has many expressions, and one word can occur in several intentions.

**Artificial intelligence, or AI**, is the broad field of building systems for tasks such as recognition, problem solving, and decision making. It includes explicitly programmed rules and methods that learn from data. **Machine learning, or ML**, derives behavior from examples: instead of specifying every rule, a developer chooses a model, data, and a way to measure error. **Deep learning** uses multilayer neural networks. It is part of ML, rather than a synonym for the entire field.

## What actually learns?

Suppose messages have labels such as “return,” “delivery,” and “other.” A model takes a numerical representation of a message and computes a score for each category. Its **parameters** are the numbers that determine this transformation. **Training** changes those parameters to reduce error on examples. **Inference** computes an output using the selected parameters.

For an initial picture, consider a model with one feature: the number of days a delivery is late. It computes `z = w × days + b`, then maps that score to a number between zero and one. The parameter `w` controls sensitivity to delay; `b` supplies an offset. Training adjusts these two numbers using labeled cases. Real language models use much more complex representations, but the distinction between adjusting parameters and applying them remains.

A **loss function** converts a discrepancy between an output and its target into a numerical training signal. That is not the same as product value. The same number of mistakes can conceal different consequences: an unnecessary operator handoff delays a response, whereas an incorrect return promise creates a commitment to a customer. Engineering decisions about data and evaluation must account for that difference.

```mermaid
flowchart LR
    D[Examples and labels] --> T[Training: change parameters]
    T --> M[Saved model]
    X[New message] --> I[Inference]
    M --> I
    I --> Y[Prediction]
    Y --> E[Evaluate on new cases]
```

The upper branch creates the parameters; the lower branch applies them. Evaluation on the right must not quietly feed test answers back into development. If every change is selected against the same test set, that set gradually becomes part of tuning, even if its rows are never explicitly added to the training data.

## Why memorizing examples is insufficient

A model can classify every message it has already seen correctly and still perform poorly on new messages. **Generalization** is the ability to retain useful behavior beyond the training examples. **Overfitting** occurs when a solution adapts too closely to peculiarities of those examples and loses that ability.

Data is commonly divided into a training set, a validation set for choosing settings, and a test set for separately evaluating the chosen solution. The split must reflect the real task. If one customer’s conversation is scattered across all three sets, the model may benefit from repeated phrases and names. The test looks convincing but does not measure performance on genuinely new requests. This is **data leakage**.

Conditions can also change after deployment. The return policy changes, the product range shifts, or customers start using another language. This is **distribution shift**: future inputs differ from those on which performance was measured. The test remains an honest account of the earlier conditions, but it no longer provides enough evidence for today’s decision. Evaluation therefore continues after release; [Evaluating AI Systems](ai-evaluation-foundations.md) explains how to organize it.

## Different tasks need different formulations

**Classification** chooses a category, such as the appropriate support department. **Regression** predicts a numerical quantity, such as delivery time. **Retrieval** ranks existing documents against a query. **Generation** creates a new sequence, such as an answer. A system often combines several of these tasks, each requiring an appropriate criterion.

Consider the mistake of evaluating retrieval only through the quality of the final answer. A generator might answer correctly from its parameters even though retrieval failed to find the relevant policy. That test hides a retrieval defect. The reverse is also possible: retrieval finds the right document, but generation distorts its conditions. Separate checks reveal which component needs attention.

Training methods also differ. **Supervised learning** uses target answers or labels. **Self-supervised learning** derives its target signal from the data itself, for example by hiding part of a sequence or predicting its next element. **Reinforcement learning** optimizes behavior using a reward signal associated with actions or outcomes. These are ways to formulate a learning problem; none automatically determines the quality of the resulting product.

## Where foundation models and LLMs fit

A **foundation model** is trained on broad data and can be adapted to different downstream tasks. A **large language model, or LLM**, works with language sequences; many current systems also accept images, audio, or other modalities. Specific capabilities depend on the model and its interface, not on the label “AI.”

An ordinary LLM request supplies instructions, a question, and possibly examples. These can change the answer without updating parameters. Using examples within the input is called **in-context learning**. It differs from fine-tuning, which changes parameters. Stored conversation history is another distinct mechanism: an application can include it in the next request, but this does not mean the model trained on the conversation as it happened.

[How an LLM Works](llm-fundamentals.md) develops the mechanism from tokens through attention to generation costs. For now, the essential distinction is that a model computes an output from its parameters and current input; checking that output requires an external criterion.

## Check your understanding

<details>
<summary>A classifier has 99% accuracy, but 99% of messages are labeled “other.” What should you check first?</summary>

Compare it with the rule “always predict other,” then inspect errors separately for returns and delivery. Aggregate accuracy can hide a failure to recognize the categories that matter.

</details>

<details>
<summary>You add three examples of correct answers to a prompt. What changed?</summary>

The model’s input. During ordinary inference, its parameters remain unchanged. If the examples exist only in this request, the next request without them need not produce the same behavior.

</details>

<details>
<summary>Why can randomly splitting support messages produce an overly optimistic test?</summary>

Messages from the same customer, copies of templates, or parts of one conversation may enter different sets. Choose a splitting unit that reflects future use, such as customer, document, or time period.

</details>

## Sources and further reading

[Daniel Jurafsky and James H. Martin’s *Speech and Language Processing*, online manuscript dated August 19, 2026](https://web.stanford.edu/~jurafsky/slp3/), introduces language models, classification, neural networks, and evaluation. Start with the introduction, then use the classification and neural-network chapters to understand training in greater depth. This manuscript changes over time, so retain the version date when citing chapter numbers.

[AI Engineering](../ai-engineering-moc.md) shows how to apply these concepts to a product. This overview explains data and learning; the map organizes the sequence of practice.
