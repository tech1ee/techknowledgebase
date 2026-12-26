---
title: "Debugging Agents: Reproduce the Failure, Find the Boundary, Test the Cause"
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
  - "agent-evaluation-testing.md"
  - "../05-production/ai-observability-monitoring.md"
related:
  - "../../300-systems/devops/observability.md"
  - "../02-core-skills/prompt-engineering-masterclass.md"
  - "../03-advanced/structured-outputs-tools.md"
  - "../07-tutorials/tutorial-ai-agent.md"
---

# Debugging Agents: Reproduce the Failure, Find the Boundary, Test the Cause

An assistant promises a thirty-day return window for an opened product whose current policy allows seven days. Several explanations fit the symptom: the index may contain an old policy, retrieval may have missed the exception, context packing may have removed it, the model may have ignored it, or the final formatter may have displayed an earlier answer. Replacing the prompt before examining those boundaries changes the system without establishing what failed.

Debugging is a sequence of falsifiable hypotheses about an observed discrepancy. Agent systems need this discipline because one final response can depend on many calls, mutable state, and external services. Their stochastic components make repeated experiments useful; they do not make every failure mysterious or eliminate ordinary software defects.

This chapter builds on the evidence collection in [AI Observability & Monitoring](../05-production/ai-observability-monitoring.md) and the outcome criteria in [Evaluating Agents](agent-evaluation-testing.md). You will learn to distinguish a symptom from a cause, construct a safe replay, isolate a failing stage, and turn the finding into a regression case. The approach follows the hypothesis-driven troubleshooting described in the [Google SRE book](https://sre.google/sre-book/effective-troubleshooting/).

## Write the discrepancy precisely

A useful report states the expected behavior, actual behavior, task identity, configuration, and environmental conditions. “The agent hallucinated” is a label for a broad symptom. “For policy revision 8, the answer stated thirty days for an opened item while the authoritative rule says seven” identifies a checkable discrepancy.

Record what the system actually saw. Preserve the assembled request sent to the model when permitted, or a controlled evidence reference sufficient to reconstruct it. A prompt template in source control is not the same as the rendered prompt after variables, retrieval, truncation, and tool messages are inserted. Record model and SDK identifiers, code release, tool schemas, source revisions, and relevant budgets. A model alias may not identify an immutable deployment; note that uncertainty instead of claiming exact replay.

Separate application failure from environment failure. If the model never received a tool result because serialization crashed, changing reasoning instructions addresses the wrong boundary. If a service returned an empty list, establish whether that means no matching records, an access restriction, a swallowed timeout, or a parsing failure. Each meaning requires different application behavior.

Keep the report's sensitive evidence under appropriate access and retention controls. A public bug report should not contain a real customer's retrieved documents or credentials. Redacted reproductions should preserve the properties that caused the failure; replacing a problematic Unicode identifier with `abc` may accidentally remove the bug.

## Locate the first observable divergence

A final outcome is often far from the first incorrect transition. Walk through the actual execution in order and compare each stage with its contract. Start with trusted task inputs and identity, then source selection, tool requests, tool responses, state updates, context construction, and final output.

| Boundary | Question | Example of a discriminating check |
|---|---|---|
| Input and identity | Did the system interpret the intended task and scope? | Compare trusted tenant with the tool's effective query scope |
| Source selection | Was the applicable evidence available? | Inspect source IDs, revisions, effective dates, and rejected candidates |
| Context construction | Did required evidence reach the model? | Compare selected passages with the final serialized request |
| Tool interface | Did arguments and results preserve meaning? | Check units, IDs, null handling, and call/result correlation |
| State transition | Did the controller store and use the right state? | Inspect checkpoint version and expected-state conditions |
| Outcome presentation | Does the response describe confirmed reality? | Read the authoritative operation state independently |

The first divergence is a good investigation boundary, not automatically the ultimate cause. A missing document may result from an earlier permission update or a parser regression. Follow the evidence backward until the explanation accounts for the observations and predicts what an intervention will change.

A trace is a record of observable events, not privileged access to a model's internal reasoning. An explanation generated by the model may be useful as another output to inspect, but it is not proof of why the error occurred. Asking for a longer chain of thought can change cost and behavior without resolving the actual defect. Prefer observable checks and controlled substitutions.

## Separate replay from re-execution

A replay can mean several different things. You may inspect a stored trace, feed recorded tool responses into the controller, rerun a model call with the same visible request, or resume a workflow from a checkpoint. Those operations have different side effects and reproducibility properties.

A pure fixture replay replaces external dependencies with recorded or deliberately constructed results. It is useful for reproducing parsing, state, and control errors. It does not test current network behavior or the real service. A live replay exercises those dependencies but may see different data and may repeat actions. Use a test environment or a tool layer that prevents real writes when the purpose is diagnosis.

Current [LangGraph time-travel documentation](https://docs.langchain.com/oss/python/langgraph/use-time-travel) explicitly says that nodes after the selected checkpoint re-execute, including model calls, API requests, and interrupts. Therefore, resuming a checkpoint is not necessarily a passive recording playback. Inspect the semantics of the framework version in use, especially around activities that create external effects.

Retain operation keys for intentional retries of the same action. Do not invent a fresh key during diagnosis and then claim the replay tested idempotency. Conversely, reusing a production operation key in a different environment or with changed parameters can test an unrelated condition. [Deploying Agents](agent-production-deployment.md) explains ownership, uncertain outcomes, and action boundaries.

Temperature zero does not guarantee bit-for-bit reproducibility across provider deployments, serving conditions, tools, or changing data. A seed, where supported, may help under a stated contract but does not freeze the surrounding system. Record repeated outcomes when a single model response is not stable enough to support the conclusion.

## Use interventions to distinguish hypotheses

Suppose the wrong answer could come from stale evidence or faulty interpretation. Replace the retrieved evidence with a known applicable passage while keeping the rest of the configuration fixed. If the answer improves consistently, that supports a retrieval or context hypothesis. If it remains wrong, inspect interpretation and downstream processing. The intervention narrows the explanation; it does not prove every retrieval component is correct.

The following complete Python example makes the logic explicit without using a model. Its generator functions are fixtures, so the outputs are exactly reproducible:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Evidence:
    revision: int
    opened_days: int

def faithful_fixture(evidence):
    return evidence.opened_days

def broken_fixture(evidence):
    return 99  # Deliberately wrong; represents an independent downstream defect.

for evidence in (Evidence(7, 30), Evidence(8, 7)):
    for generator in (faithful_fixture, broken_fixture):
        answer = generator(evidence)
        print(evidence.revision, generator.__name__, answer, answer == 7)
```

The old evidence produces 30 even with the faithful fixture. Correcting the evidence produces 7 with that fixture, but the broken fixture still returns 99. This demonstrates why one repair may expose another defect. It does not simulate language understanding or establish a model's success rate; it illustrates the experimental comparison you would perform with real observations.

Change one factor at a time when that makes attribution clearer. If you simultaneously replace the model, expand retrieval, rewrite the prompt, and increase the budget, an improved outcome does not identify which change helped. Some defects involve interactions, so a small factorial comparison can be more informative than isolated changes. Compare old and new retrieval with old and new generation settings, then inspect the task-level outcomes and cost.

Minimize the failing case while preserving the failure. Remove unrelated history, tools, documents, or fields and rerun the criterion. Keep the original evidence as well as the reduced reproduction. A minimal case may lose the scheduling or distribution conditions of a production incident, so document which properties were preserved and which were simplified.

## Diagnose retrieval and context failures

First establish whether the authoritative evidence exists in the searchable corpus. If it is missing, ranking changes cannot retrieve it. Check ingestion status, extraction errors, source revisions, and deletion or permission updates. The [corpus lifecycle lab](../examples/corpus_lifecycle_lab.py) demonstrates how stale workers and incomplete publication can affect visible evidence; [Preparing AI Data](../06-specialized/ai-data-preparation.md) develops the pipeline.

If the evidence exists, inspect candidate generation separately from ranking and filtering. A vector search can find close neighbors while missing the relevant policy exception. Filtering after a small approximate-neighbor search can leave too few permitted results. Reranking cannot recover an item that never became a candidate. [Vector Databases](../02-core-skills/vector-databases-guide.md) distinguishes these failure modes and their metrics.

If the correct passage was selected, inspect the actual context after deduplication, truncation, summarization, and serialization. A token budget may remove the final exception or a source label. A summary may turn an uncertain observation into a confirmed fact. A tool response may contain the needed field, while the adapter passes only a display string to the model.

Test the repair against counterexamples. Increasing chunk size may fix one missing exception while introducing distracting old policies. Adding overlap may improve boundary coverage while flooding the result set with duplicates. Preserve the incident as a regression case, but evaluate broader retrieval and answer quality before treating the change as an improvement. [Prompt & Context Engineering](../02-core-skills/prompt-engineering-masterclass.md) explains how to structure the remaining evidence and task instructions once the data path is correct.

## Diagnose tool failures at the contract boundary

For wrong tool selection, compare descriptions, arguments, and available information. Two tools named `search` with overlapping descriptions may be difficult to distinguish. Clearer names and schemas can help, but a task may also require a routing rule outside the model. The controller should reject unknown tools rather than dynamically executing a name generated in text.

For invalid arguments, separate syntax, schema, domain constraints, and authorization. A valid integer amount may use the wrong unit; a valid customer ID may belong to another tenant. Log a bounded validation category and preserve a safe reference to the offending request. Do not repair an identifier heuristically when the ambiguity could target the wrong resource. [Structured Outputs and Tool Use](../03-advanced/structured-outputs-tools.md) explains these separate guarantees.

For tool-result failures, check correlation IDs, duplicate delivery, out-of-order completion, pagination, and serialization. Parallel calls can finish in a different order from submission. Pairing results by list position instead of call ID can feed one customer's response into another operation. Empty collections, `null`, omitted fields, and explicit errors should retain their distinct meanings through the adapter.

Timeouts require particular care. A local timeout says that a caller did not obtain a result within its policy; it does not prove that a remote action stopped or never happened. Python's [asyncio documentation](https://docs.python.org/3/library/asyncio-task.html) also notes that `wait_for` cancels the awaited task and waits for cancellation, so elapsed time can exceed the nominal timeout. Suppressing cancellation indiscriminately can break higher-level control flow. Inspect the actual client and coroutine behavior rather than assuming all timeout exceptions have identical semantics.

## Diagnose state, memory, and orchestration

Keep task state, conversation history, durable business state, and retrieved memory conceptually separate. A memory entry that says “customer approved” should not replace an approval record bound to the current operation. A compacted conversation summary can omit a condition or retain an obsolete assumption. Store critical invariants and operation state in structured, trusted fields rather than relying on a prose summary to preserve them.

For apparent memory corruption, check tenant and session keys, checkpoint versions, concurrent writers, and read-after-write expectations. A global mutable list can mix requests in one process; a cache key missing user scope can mix them across processes. A larger context window will not repair either defect.

For loops, identify what state changes between iterations. Repeatedly issuing the same search with the same arguments and receiving the same result suggests no progress, but repetition alone is not always an error: polling an asynchronous operation may be legitimate. Define progress in terms of new evidence, a changed operation state, or a reduced set of unresolved requirements. Bound steps, wall time, calls, and expenditure regardless.

For handoff failures, inspect the receiving agent's actual task, evidence, permissions, and completion criterion. A friendly natural-language summary may omit the exact artifact path or unresolved uncertainty. A handoff needs an explicit owner and a result that the coordinator can verify. Multiple agents agreeing on the same unsupported assumption are not independent corroboration.

Use the [job lifecycle lab](../examples/job_lifecycle_lab.py) to reproduce stale ownership and the [tool contract lab](../examples/tool_contract_lab.py) to inspect control boundaries. These deterministic exercises make useful regression patterns before adding a model. A stalled live system may contain both an orchestration bug and a model behavior issue; isolate them rather than assigning everything to “agent unpredictability.”

## Investigate production incidents without amplifying them

Contain serious effects before experimenting. Disable an unsafe write tool, reduce affected traffic, or roll back a release when the evidence warrants it. Preserve enough state for diagnosis and reconciliation. A rollback does not reverse completed external actions, so track affected operation IDs and confirmed outcomes separately from deployment status.

Compare affected and unaffected populations. A problem may occur only with one source revision, language, account tier, document size, worker version, or provider region. Check recent changes, but avoid assuming the newest deployment caused every incident. A dependency outage or data update can coincide with a release.

Use representative counters for rates and selected traces for investigation. Error-biased trace sampling makes retained examples useful but does not give an unweighted production failure rate. Check queue time, dependency latency, retries, and user-visible completion rather than only model-call duration. [Observability](../../300-systems/devops/observability.md) supplies the general operational background.

Current [OpenAI Agents SDK tracing documentation](https://openai.github.io/openai-agents-python/tracing/) describes tracing controls and sensitive-data capture settings, including `trace_include_sensitive_data`. Verify defaults and exporters in the installed version before collecting production content. Framework tracing is not permission to send private prompts to an external backend. A local reproduction can often use a redacted fixture and an in-memory exporter, as in the existing telemetry lab.

## Close the loop with a regression and an explanation

A repair is stronger when it predicts an observable change, passes the minimized reproduction, and preserves behavior on neighboring cases. Record the root cause at the right level: “the result adapter matched parallel responses by position” is more useful than “the agent used the wrong tool result.” Include the trigger, violated invariant, correction, and evidence.

Add the case to the appropriate layer. A deterministic adapter defect belongs in a component test. A source-version failure belongs in ingestion or retrieval checks. A model's repeated misuse of valid evidence belongs in a task evaluation with suitable repeated trials. Not every incident needs a costly full-system model run forever.

Retain the uncertainty that remains. If the failure stopped after a provider update but no controlled experiment isolated the cause, record it as an observed mitigation rather than a proven mechanism. This precision improves future diagnosis because the next investigator knows which parts of the explanation are established.

<details>
<summary>The model says it ignored a tool result because the result was too long. Is that the root cause?</summary>

It is a hypothesis expressed by the model. Inspect the actual context and test a controlled representation change while holding relevant factors fixed. The statement alone is not causal evidence.

</details>

<details>
<summary>Replaying from a checkpoint reproduced the successful refund. Is that a safe debugging method?</summary>

Only if the replay's action contract prevents unintended real effects. Check whether downstream nodes execute again, whether the same operation key is used, and whether the remote service supports safe retries.

</details>

<details>
<summary>A prompt rewrite fixes the incident case. What should happen next?</summary>

Check the proposed mechanism, neighboring counterexamples, and broader evaluation slices. A case-specific workaround may hide an adapter or data defect and regress other tasks.

</details>

Use [Build a Tool-Using Agent with Bounded Execution and Durable Approval](../07-tutorials/tutorial-ai-agent.md) as an implementation context for these checks. Then return to [AI Engineering](../ai-engineering-moc.md) and connect each observed failure to the chapter that explains its mechanism. Debugging becomes easier when the learning graph mirrors the actual boundaries of the system.
