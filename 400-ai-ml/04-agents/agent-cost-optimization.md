---
title: "Controlling Agent Cost: Context Growth, Delegation, and Enforced Budgets"
created: 2026-01-11
modified: 2026-10-27
sources_checked: 2026-10-27
type: guide
status: published
lang: en
tags:
  - topic/ai-ml
  - type/guide
  - level/advanced
prerequisites:
  - "../03-advanced/ai-agents-advanced.md"
  - "../05-production/ai-cost-optimization.md"
  - "agent-evaluation-testing.md"
related:
  - "agent-production-deployment.md"
  - "../02-core-skills/ai-api-integration.md"
  - "../../300-systems/architecture/caching-strategies.md"
  - "../07-tutorials/tutorial-ai-agent.md"
---

# Controlling Agent Cost: Context Growth, Delegation, and Enforced Budgets

A model call costs a fraction of a cent in a small demonstration. In production, the agent calls it repeatedly, appends long tool results, retries failed searches, asks a second agent for review, and runs an evaluator on the final answer. The unit of expenditure is now a task execution graph, not one prompt-response pair.

Agent cost control begins by making that graph visible. You need to know how many calls occur, what each receives, which tools create charges, and when the controller decides that another step is justified. The accounting foundations are in [AI Cost Engineering](../05-production/ai-cost-optimization.md). This chapter develops the mechanisms specific to loops, memory, delegation, and concurrent work.

The objective is the cost of an acceptable completed task under explicit constraints. A low average bill can conceal frequent unresolved requests or a few runaway executions. Conversely, additional reasoning or retrieval can be worthwhile when it prevents expensive mistakes. Compare complete configurations using the criteria in [Evaluating Agents](agent-evaluation-testing.md), including the cost of unsuccessful attempts and required human handling.

## Follow the complete execution graph

Associate model calls, tool calls, retries, and delegated work with one durable task ID. Keep operation IDs for actions and request IDs for individual attempts. These identifiers answer different questions: an operation can have several transport attempts, and a task can have several operations.

For a task with calls i and tools j, total direct variable cost is the sum of each model charge and tool charge, plus other metered services. Add evaluation and coordination calls rather than treating them as free infrastructure. Do not count both a logical span's aggregated usage and its child attempts if they describe the same billable work.

Separate realized cost from reserved, estimated, and unknown cost. The provider's final usage record may arrive after the caller times out. An agent that forgets the reservation immediately can spend the same remaining budget again while the first call is still billable. An operation ledger should preserve that uncertainty until reconciliation.

Track the distribution by task class. A repository migration, a single policy lookup, and a complex investigation have different acceptable resource profiles. A global average can improve merely because the traffic mix changed. Compare cost per accepted outcome and important latency quantiles within meaningful classes before attributing a change to an optimization.

## Understand why growing history becomes expensive

Suppose each of k calls resends a stable prefix of B tokens and every completed turn adds H tokens to the next request. Ignoring caching, truncation, and variable lengths, total input tokens are:

$$
T_{\text{input}}=kB+H\sum_{i=0}^{k-1}i
=kB+\frac{Hk(k-1)}{2}.
$$

With B = 1,000, H = 500, and k = 10, input totals 32,500 tokens. The last call's input is only 5,500 tokens, so measuring the final context underestimates the total work. This quadratic growth is a property of repeatedly transmitting growing history under this simple model, not a universal statement about every agent runtime.

Prompt caching can reduce the charge and computation for eligible repeated prefixes, but it does not make the growing history free. New material, cache writes, reads, output, and tools retain their own costs. Stateful APIs can hide transport details without implying free storage or inference. Read the current usage contract for the endpoint rather than inferring billing from whether the client sends the entire history explicitly.

Tool output often dominates H. A search returning twenty full documents can add far more context than the model's own answer. Return the information needed for the next decision, with stable references for expansion. A file search might return paths and relevant excerpts before the agent opens selected files. A database tool can return requested columns and a bounded result set instead of dumping an entire table.

Brevity must preserve meaning. Removing an exception, unit, version, or access condition can reduce tokens while increasing failure cost. Separate machine-readable state from optional explanation so the controller can retain critical facts without resending every narrative detail.

## Manage context according to what must survive

A useful context policy distinguishes immutable task constraints, current evidence, durable operation state, and disposable intermediate observations. Keep the user's goal and permission boundaries available where decisions require them. Store confirmed operations and pending intents in structured state. Retain source references so summarized evidence can be reopened.

Compaction summarizes or otherwise reduces accumulated context. It can lower repeated-input cost and reduce distraction, but it is a lossy transformation unless the representation is explicitly proven sufficient for the task. Test whether it preserves unresolved questions, constraints, source versions, failed attempts, and commitments. A summary that turns “refund status unknown” into “refund failed” can cause an unsafe retry.

Anthropic's [context-engineering discussion](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) describes compaction, structured notes, and specialized agents as techniques for long tasks. Treat these as design options with tradeoffs. Persistent notes can become stale, compaction can omit important distinctions, and delegation adds communication and verification work. More memory is not automatically more useful memory.

Retrieve long-term knowledge by relevance and scope instead of appending everything to every call. A memory store needs provenance, freshness, access control, and an update policy. Do not use embedding similarity to recover an approval decision that should be bound to an exact operation. [Caching](../../300-systems/architecture/caching-strategies.md) provides general reuse principles, while [Preparing AI Data](../06-specialized/ai-data-preparation.md) explains versioned evidence.

## Make another step justify its cost

A controller should know what remains unresolved. The next action may gather missing evidence, validate a hypothesis, complete a required operation, or ask the user for information. Repeating a tool call with unchanged arguments and unchanged results may indicate no progress. Yet legitimate polling can also repeat calls, so a stopping rule needs the operation's semantics.

Use explicit terminal conditions: task completed with evidence, required clarification, confirmed inability to proceed, uncertain external outcome awaiting reconciliation, or an exhausted resource limit. “The model produced a final message” is only one control signal; it does not establish that the task succeeded.

Limit retries by failure category. A transient rate limit may justify backoff. Invalid credentials usually require a configuration correction. A model repeatedly misreading the same source may need a different evidence representation or escalation, not another identical call. Record attempted remedies so the agent does not cycle through the same failed approach indefinitely.

A value-of-information view can help: another search is useful if the expected benefit of reducing uncertainty outweighs its cost and delay. In practice, those expectations are difficult to estimate, so start with task-specific rules and evaluate them. Do not turn an uncalibrated model confidence score into a precise economic calculation.

## Route and delegate without hiding coordination cost

A cheaper model can handle a well-defined extraction or classification stage while a more capable model handles complex synthesis. Evaluate each route on the task distribution, including the mechanism that detects when escalation is needed. A valid schema is not sufficient evidence that the cheaper model's interpretation is correct.

In a sequential cascade, every escalated request pays for the earlier attempt too. If the first stage costs c₁ and a fraction q also uses a second stage costing c₂, expected model cost is `c₁ + q c₂`, before other work. The route is worthwhile only if final quality and latency meet the task requirements at a useful total cost.

Delegating to multiple agents adds task descriptions, duplicated source reading, handoffs, and coordinator synthesis. Parallelism can reduce wall-clock time while increasing total work. Two agents independently inspecting the same files may be a deliberate verification strategy, but it should be evaluated as such. Giving each agent the entire parent history defeats much of the context-isolation benefit.

Assign bounded responsibilities and evidence requirements. A specialist should return an answer or artifact with the relevant sources, assumptions, and unresolved issues. The coordinator needs enough information to verify the result, without receiving every intermediate token. The right boundary resembles a well-designed software interface: sufficient information to use the result, explicit conditions, and a clear owner.

Speculative parallel calls create another tradeoff. Starting several alternatives and keeping the first satisfactory result may reduce latency, but cancelled requests can still incur charges or complete effects. Use it only where the task and provider contracts support the behavior. Cancellation is not a refund guarantee.

## Enforce several budgets, not one token limit

A per-call output limit does not bound the number of calls. A step limit does not bound a single tool that launches expensive work. A wall-clock timeout does not establish that remote operations stopped. Define task-level bounds for model calls, tool calls, input and output usage where controllable, elapsed time, concurrency, and monetary or internal cost units.

Place enforcement in the controller and resource boundary. A prompt saying “spend no more than ten cents” is an instruction the model may fail to follow; it is not an accounting control. Concurrent workers must coordinate admission against shared remaining capacity. Reading a balance and later decrementing it in separate operations allows several workers to spend the same balance.

Reserve a defensible upper bound before admitting work, then settle against actual usage and release the unused portion. If the amount is merely an estimate rather than a true upper bound, call it an estimate and define an overrun policy. Pricing tiers, output limits, tool charges, retries, and delayed billing can make a reliable bound more complicated than a single token multiplication.

```mermaid
flowchart LR
    A[Proposed call] --> B{Atomic reservation fits?}
    B -->|No| C[Stop, defer, or escalate]
    B -->|Yes| D[Execute one admitted intent]
    D --> E{Usage known?}
    E -->|Yes| F[Settle actual and release remainder]
    E -->|No| G[Keep reservation and reconcile]
    G --> F
```

Preserve capacity for necessary reconciliation and cleanup. If a task uses its entire budget generating prose, it may still need to determine whether a remote operation succeeded. The product should define how that work is funded and prioritized rather than abandoning an uncertain action.

## A runnable reservation ledger

The [agent budget lab](../examples/agent_budget_lab.py) uses integer cost units and SQLite transactions. It models a single task budget with operation-keyed reservations. The units are fictional; no provider price or model call is embedded in the exercise.

Run it from the vault root:

```sh
python3 400-ai-ml/examples/agent_budget_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_agent_budget_lab.py' -v
```

A task has 100 units. The first call reserves 60; another 60-unit call is rejected. The first call times out, so its reservation remains held. Reconciliation later establishes actual usage of 35, releasing 25 units. The second call can then reserve 60, leaving spent-plus-held usage at 95.

The admission check occurs inside `BEGIN IMMEDIATE`, so the read of used capacity and the reservation insert are protected by the same SQLite write transaction. Tests use two connections to the same temporary file to demonstrate that the second connection sees the first reservation. These controlled schedules are correctness examples, not a throughput or distributed load benchmark.

Repeating an existing operation key does not admit another execution. Settlement is idempotent for the same actual amount and rejects a conflicting amount. Unknown usage remains reserved. If actual usage exceeds the promised upper bound, the lab raises an error and requires explicit reconciliation rather than silently pretending the cap held. A production system must record the overrun and prevent further spending according to its policy; this small ledger is not an invoice processor.

The exercise assumes trusted internal callers and one transactional database. It does not authenticate users, enforce provider-side spending, or make remote calls exactly once. Combine it with the ownership and operation contracts in [Deploying Agents](agent-production-deployment.md). A ledger admission and a remote execution still need a recoverable relationship when a worker crashes between them.

## Optimize with an experiment, then retain the evidence

Choose a specific hypothesis: tool results are too large, a router escalates too often, compaction loses constraints, or retries repeat permanent failures. Measure a baseline on representative tasks, change the relevant mechanism, and compare accepted outcomes, latency, and total cost. Keep difficult slices and mandatory constraints visible.

Useful agent-specific measurements include calls per completed task, repeated identical tool calls, tool-result tokens, context growth by turn, escalation frequency, delegated work, unknown usage, and spent-plus-reserved capacity. Join them to release, model, prompt, and corpus versions. A lower bill after a release may reflect fewer users, more early failures, or missing usage records rather than better engineering.

Treat cached answers and summaries as derived data. Version their validity contract and invalidate them when relevant policy or permissions change. A cache hit that returns a stale answer is not a successful optimization. [Integrating LLM APIs](../02-core-skills/ai-api-integration.md) explains the provider boundary; [AI Cost Engineering](../05-production/ai-cost-optimization.md) supplies the detailed usage categories and dated price contracts.

<details>
<summary>Four agents finish in half the time of one. Did the task become cheaper?</summary>

Not necessarily. Compare total model and tool usage, coordination, verification, and accepted outcomes. Wall time and total resource consumption are different quantities.

</details>

<details>
<summary>A timed-out request has no usage record. Can the controller return its reservation to the budget?</summary>

Only when the execution and billing contract justify that conclusion. Otherwise retain unknown usage and reconcile it; absence of a response is not evidence of zero cost.

</details>

<details>
<summary>A summary preserves every sentence about the result but omits an unresolved approval condition. Is it adequate?</summary>

No. The critical property is preservation of task constraints and state, not superficial coverage of result prose. Test compaction against conditions that govern future actions.

</details>

Extend the ledger with a separate call-count limit and an explicit reconciliation record. Then compare a full-history loop with a bounded-context loop on the same tasks, including cases that require remembering an exception. Use [Build a Tool-Using Agent with Bounded Execution and Durable Approval](../07-tutorials/tutorial-ai-agent.md) as an implementation context and [AI Engineering](../ai-engineering-moc.md) to connect resource control with evaluation and deployment.
