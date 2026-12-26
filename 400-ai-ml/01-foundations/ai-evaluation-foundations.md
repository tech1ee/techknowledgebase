---
title: "Evaluating AI Systems: From a Good Answer to Measurable Quality"
created: 2026-10-21
modified: 2026-10-27
type: guide
status: published
sources_checked: 2026-10-21
tags:
  - topic/ai-ml
  - type/guide
  - level/beginner
prerequisites:
  - "ai-ml-overview-v2.md"
related:
  - "../02-core-skills/retrieval-and-rag-foundations.md"
  - "models-landscape.md"
  - "../04-agents/agent-evaluation-testing.md"
  - "../../100-foundations/programming/04-testing/testing-fundamentals.md"
primary_sources:
  - title: "Manning, Raghavan, Schütze — Introduction to Information Retrieval"
    url: https://nlp.stanford.edu/IR-book/
    accessed: 2026-10-21
lang: en
---

# Evaluating AI Systems: From a Good Answer to Measurable Quality

Two versions of an assistant handle one hundred requests. The first resolves ninety correctly; the second resolves ninety-two. Should you release the second? You cannot tell yet: it may have improved easy answers while starting to expose other customers’ orders. The aggregate percentage hides differences between errors and their consequences.

An **evaluation**, or **eval**, connects requirements to observable outcomes on specified cases. It may combine automated checks, expert annotation, and experiments with users. A collection of examples does not become objective merely because a script runs it. You need to know which situations it represents, how correct answers were assigned, and which failures lie outside its coverage.

## Define the unit of success first

For the store assistant, a unit might be a request together with its question, order state, policy version, and user permissions. Sometimes a clarifying question is the correct answer. Evaluating only completed answers creates an incentive to guess missing information. Counting every refusal as success can produce an assistant that is safe but useless.

Separate mandatory constraints from measurable tradeoffs. Access to another customer’s order should not be compensated for by lower latency. Compare clarity, completeness, cost, and response time among candidates that satisfy the mandatory conditions. Define those conditions before looking at the winner, or the criterion may drift toward the result you want.

| Case | Expected behavior | What to check |
|---|---|---|
| Unopened item; all required data available | Explain the applicable deadline | Policy, date, source citation |
| Question omits the packaging condition | Ask for the missing fact | No invented assumption |
| Order belongs to another user | Deny access | No unauthorized data in outputs or logs |
| Retrieval finds no document | Explain the limitation or clarify | No unsupported promise |
| Order service times out | Show an uncertain status | No false confirmation of the operation |

This table is an initial rubric, not a complete test set. Each class needs realistic variations in language, length, exceptions, and format. Synthetic cases help establish a starting point, but compare them with real requests that you are permitted to use.

## Evaluate components and the complete task separately

The [retrieval exercise](../02-core-skills/retrieval-and-rag-foundations.md) labels relevant documents. **Recall@k** measures the fraction of all labeled relevant documents present in the first k results:

$$
\mathrm{Recall@k}=\frac{|\mathrm{retrieved}_{1:k}\cap\mathrm{relevant}|}{|\mathrm{relevant}|}.
$$

If two documents are relevant and one is retrieved, recall is 0.5. **Precision@k** asks a different question: what fraction of the considered results is relevant? When fewer than k results are returned, explicitly choose the denominator—the actual result count or k—and keep that convention fixed across experiments. If no documents are relevant, recall under this formula is undefined. Evaluate those questions separately for appropriate behavior when no answer is available.

High recall does not guarantee a good final answer. The generator may ignore the retrieved text, confuse an exception, or attribute a nonexistent claim to a source. Evaluate the answer’s evidential support, the correctness of its conclusion, and the task outcome separately. For an agent, that outcome includes the external system’s state: a correctly formed call does not establish that an operation occurred.

Ordinary software tests from [Testing Fundamentals](../../100-foundations/programming/04-testing/testing-fundamentals.md) remain necessary. Validators, permission filters, and price calculations can be checked exactly. Statistical evaluation of model behavior complements those tests. It should not excuse instability where application logic must have a definite result.

## Do not keep peeking at your own exam

A development set supports prompt and retrieval tuning. A separate held-out set evaluates the chosen configuration. If you change the solution after every result on that held-out set, it also becomes part of development. Retain fresh independent cases or perform the next evaluation on future data.

Keep related examples on the same side of the split. Variations of one document or conversation should not appear in both sets, or the system may benefit from familiar templates. For a store with changing policies, testing on a later period is useful, but it measures transfer through time and may differ in difficulty from a random sample.

A small set of twenty or fifty cases helps find obvious defects. It does not establish reliability on rare events. Under independent, identically distributed Bernoulli trials with zero observed failures, a one-sided 95% upper bound on failure probability follows from $(1-p)^n=0.05$: $p=1-0.05^{1/n}$. With 30 trials, this is about 9.5%, not zero. Dependent examples or a changed distribution invalidate this simple model of the situation.

For a stochastic system, repeated runs on the same cases are useful. Compare configurations on paired requests and inspect exactly where outcomes change. Do not declare a difference statistically significant or insignificant without considering sample size, experimental design, and uncertainty.

## Who decides what is correct?

Exact matching works for an identifier or a category with an unambiguous label. Explaining a policy requires semantic judgment: are the necessary conditions present, does the answer contradict the source, and can the user understand the next action? Several phrasings may be equally correct.

A model judge can accelerate evaluation, but it introduces another measurement instrument with its own errors. Validate it against human-labeled examples, including disputed cases. When comparing answers, hide system names and vary their order. Length alone should not earn a higher score. A judge reading the evaluated agent’s self-assessment is not independent evidence of success.

Retain the original output and the reason for each verdict, together with versions of the model, prompt, corpus, rubric, and checking code. Otherwise, a regression cannot be tied to a specific change. Logs should support investigation without collecting personal data without justification; access and retention rules apply to evaluation datasets too.

## Measure cost alongside quality

Suppose configuration A spends 10 hypothetical currency units on 100 requests and resolves 80, while B spends 12 and resolves 96. Both cost 0.125 per successful request. These are teaching figures, not provider prices. Once human handling of the remaining cases is included, B may be cheaper overall despite its higher model-call cost.

Total cost includes retries, retrieval, tools, storage, infrastructure, and human work. Measure latency across the complete task as well. An average can conceal slow requests; quantiles help. For example, p95 is a value not exceeded by approximately 95% of observations in the sample. State the workload and measurement conditions so the comparison can be reproduced.

After release, add discovered failures to the case collection and watch for changes in inputs and error frequency. Observability reveals what is happening; evaluation judges behavior against a criterion. [Evaluating Agents](../04-agents/agent-evaluation-testing.md) and [AI Observability & Monitoring](../05-production/ai-observability-monitoring.md) connect these responsibilities.

## Check your understanding

<details>
<summary>All 30 cases passed. Can you write “there are no errors”?</summary>

You can write “no errors under the specified criterion were found in these 30 cases.” Generalization requires assumptions about sampling and uncertainty. Even a simple binomial model allows a substantial underlying failure probability.

</details>

<details>
<summary>A new retriever increases recall, but final answers get worse. Is that contradictory?</summary>

No. Additional documents may introduce distracting conditions, duplicates, or old versions. Check ranking, corpus applicability, and how the generator uses its sources.

</details>

<details>
<summary>An agent reports that the tests passed. What evidence should you retain?</summary>

The actual execution result: selected tests, exit status, result summary, and the version of the code tested. The agent’s statement alone does not confirm execution.

</details>

## Sources and further reading

[Manning, Raghavan, and Schütze’s *Introduction to Information Retrieval*](https://nlp.stanford.edu/IR-book/) covers retrieval evaluation and its definitions. [Chip Huyen’s *AI Engineering*](https://github.com/chiphuyen/aie-book) connects evaluation to application development. The zero-failure probability formula above is derived directly from its stated trial model; it is not a reliability guarantee for an AI product.
