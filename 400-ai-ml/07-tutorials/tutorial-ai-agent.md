---
title: "Build a Tool-Using Agent with Bounded Execution and Durable Approval"
tags:
  - topic/ai-ml
  - agents
  - langgraph
  - tutorial
  - tools
  - python
  - guardrails
  - type/tutorial
  - level/intermediate
category: ai-engineering
created: 2025-01-15
modified: 2026-12-26
sources_checked: 2026-12-26
reading_time: 40
difficulty: 5
status: published
related:
  - "../03-advanced/ai-agents-advanced.md"
  - "../03-advanced/structured-outputs-tools.md"
  - "../05-production/ai-service-boundaries.md"
  - "../04-agents/agent-frameworks-comparison.md"
type: tutorial
lang: en
---

# Build a Tool-Using Agent with Bounded Execution and Durable Approval

A tool-using assistant can propose an operation that changes the world. The important engineering question is what happens between that proposal and the effect. A model may choose the wrong tool, repeat a call after a timeout, invent an identifier, or continue after a validation failure. A reliable application treats the model’s proposal as one input to a controlled execution system.

This tutorial builds three parts of that system: a bounded arithmetic tool, an evidence-seeking controller, and a real LangGraph workflow that pauses for approval and resumes in another process. The approval exercise writes only a synthetic operation into a private temporary SQLite ledger. It does not call a model, issue a refund, search the web, or edit the user’s files. Its purpose is to make control flow and persistence observable before connecting consequential capabilities.

Read [Structured Outputs and Tool Use](../03-advanced/structured-outputs-tools.md) for tool schemas and [AI Agents](../03-advanced/ai-agents-advanced.md) for the control-loop model. You should understand Python functions, exceptions, and basic SQL transactions. [An AI Service as a Distributed System](../05-production/ai-service-boundaries.md) supplies the distinction between an attempted operation and a confirmed external outcome. The examples are executable independently; the sections explain how they fit into a larger application and what still needs evaluation when a model supplies the decisions.

## Decide which decisions require a model

A workflow fixes the order or routing rules of steps in application code. An agent gives a model some discretion over the next operation based on observations. Both can use language models, tools, memory, and retries. The distinction is about control, not whether a project imports a particular framework.

If a request always requires loading an order, checking a policy, and presenting a result, a fixed workflow may be sufficient. If the next search depends on which evidence is missing, a bounded planning loop may help. If a deterministic rule already identifies the next step, asking a model to rediscover it adds cost and another possible failure without necessarily adding value. [Anthropic’s discussion of effective agents](https://www.anthropic.com/engineering/building-effective-agents) develops this progression from simple compositions to more flexible control.

ReAct, introduced by [Yao et al.](https://arxiv.org/abs/2210.03629), interleaves reasoning and actions with observations. That research motivates a useful interaction pattern; it does not require an application to expose a model’s private internal reasoning. Operational records should capture proposed calls, validated arguments, tool results, evidence, and concise decision summaries. Those artifacts are more useful for reproducing a failure than treating an eloquent explanation as proof that an action was justified.

A state graph makes application control explicit. Its nodes run computations and its edges select subsequent nodes. The graph may have a finite number of node names while its complete state contains arbitrary messages, documents, or counters. It is therefore misleading to call every such application a finite-state automaton without defining a finite state abstraction. Use the graph to reason about reachable actions, stopping conditions, and invariants rather than relying on terminology alone.

## Define the boundary of a tool call

A tool contract describes the operation, accepted arguments, output shape, expected failures, authority required, and whether execution changes state. The model-facing description helps choose the tool. Application validation decides whether the proposed call is acceptable. The underlying service establishes whether the effect happened.

For a refund-like operation, a proposed amount and order identifier are not enough. The server must load the current order under the authenticated tenant, verify the actor’s role, check the remaining refundable amount and currency, and bind any required approval to that exact operation and record version. [Securing AI Applications](../05-production/ai-security-safety.md) includes the [authorization lab](../examples/action_authorization_lab.py) that performs those checks without executing a refund.

A useful lifecycle separates proposal, validation, approval when required, execution, and observation. Approval is a policy decision for a concrete action; it should not be requested mechanically for every reversible or already-authorized step. Conversely, a general instruction such as “help with returns” is not a substitute for the precise permission required by an application’s refund policy. Encode the actual policy instead of asking the model whether it feels safe.

```mermaid
flowchart TD
    P["Model or fixture proposes a call"] --> V["Validate schema, scope, and current authority"]
    V -->|Rejected or over budget| S["Stop with explicit reason"]
    V -->|Allowed| A{"Approval required by policy?"}
    A -->|No| E["Execute with operation identity"]
    A -->|Yes| H["Persist checkpoint, wait for human decision, resume"]
    H --> R{"Approved, current, and unexpired?"}
    R -->|Rejected, expired, or stale| S
    R -->|Approved and valid| E
    E --> O["Record outcome; next bounded step or finish"]
```

The diagram is a control contract, not a claim that every application requires human approval. The LangGraph fixture below exercises the waiting branch because it is easy to implement incorrectly. The read-only evidence controller exercises a different branch where bounded searches can proceed without an approval dialog.

## Build a small arithmetic language instead of evaluating Python

A calculator is a useful first tool because its expected result is easy to verify. It is also a useful counterexample to vague safety claims. Calling Python `eval` on model-generated text grants access to a programming language. Replacing `eval` with an abstract syntax tree does not automatically bound resource use: a parser that allows enormous powers can still consume excessive CPU or memory.

The [bounded calculator](../examples/bounded_calculator_lab.py) accepts decimal literals, parentheses, unary signs, and addition, subtraction, multiplication, and division (Python `#` comments are ignored by Python's tokenizer before AST parsing). It rejects names, function calls, attributes, indexing, powers, booleans, and other executable Python syntax. It limits input to 128 characters, the syntax tree to forty AST nodes, AST recursion to twelve levels (note that redundant parentheses are collapsed by the parser rather than creating extra AST nodes), each literal to twelve decimal digits, and intermediate and final magnitude to one trillion.

These bounds are a deliberately small language definition. They are not a universal calculator standard. The implementation parses with [Python’s AST interface](https://docs.python.org/3/library/ast.html), then visits only allowed node types. Literal values come from their original source spelling and become `Decimal` values, avoiding an intermediate binary floating-point conversion for decimal inputs. Arithmetic uses a local twenty-eight-digit decimal context, as described in the [Decimal documentation](https://docs.python.org/3/library/decimal.html).

Run it from the vault root:

```bash
python3 400-ai-ml/examples/bounded_calculator_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_bounded_calculator_lab.py' -v
```

The example `(19.90 + 5.00) * 2` produces `49.80`. The six test groups cover precedence, decimal literals, unsupported language constructs, input and intermediate-result bounds, undefined arithmetic, operation limits, and division precision. `0.1 + 0.2` equals decimal `0.3`; `1 / 3` is rounded to the declared precision. Neither result proves that the operands came from the right invoice or that the calculation implements the correct business rule.

Extending the tool to trigonometric functions, constants, or exponentiation requires new input domains, numerical semantics, and resource limits. A domain-specific tool such as `calculate_invoice_total` may be clearer than a general expression language. Typed line amounts and currency can support stronger validation than an unrestricted string containing arithmetic and prose.

## Run a bounded evidence-seeking loop

The existing [retrieval controller](../examples/retrieval_controller_lab.py) supplies a complete local model of tool selection. Its planner returns either `Search(query)` or `Finish(source_ids)`. The controller tracks attempted queries, accumulated evidence, missing requirements, expected source versions, and a maximum number of searches. The example planner is deterministic so every transition can be inspected.

```bash
python3 400-ai-ml/examples/retrieval_controller_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_retrieval_controller_lab.py' -v
```

The fixture needs both an old policy and a new policy before it can finish a comparison. It searches for each missing item, checks tenant and version, and finishes only with known evidence identifiers. Unknown citations, repeated normalized queries, unavailable retrieval, conflicting source identity, invalid plans, and exhausted search budgets produce distinct outcomes. Support labels are explicit fixture annotations, not an entailment model.

This is the place to introduce a model planner later. Serialize a bounded state summary, ask for a typed action (using [`400-ai-ml/examples/llm_provider_adapter.py`](../examples/llm_provider_adapter.py) with `--provider mock`, `openai`, `anthropic`, or a local Ollama/vLLM `--provider local` server so every planner transition stays testable offline before live model calls), validate the returned JSON, and pass the proposal through the exact same controller. The model should not receive a capability to alter the tenant, expected source versions, or budget. Those are application-owned inputs. A model-generated `Finish` is a proposed stopping decision; the application still checks whether the required evidence exists.

A search-count limit bounds successful opportunities to invoke search, but it does not bound time spent inside a hanging planner or retriever. Add request deadlines, transport timeouts, cancellation behavior, result-size limits, and monetary reservations according to the actual adapters. [Controlling Agent Cost](../04-agents/agent-cost-optimization.md) supplies a budget reservation exercise; [Deploying Agents](../04-agents/agent-production-deployment.md) discusses durable workers and retries.

Distinguish an inability to finish from a successful partial result. “Budget exhausted after locating the old policy” may still contain useful evidence, but it should not be labeled a completed comparison. Preserve the stopping reason and missing requirements so a user or caller can decide what to do next. A generic “something went wrong” hides information the controller already knows.

## Model state updates carefully

An agent state should distinguish messages, evidence, pending actions, executed operations, budgets, and final outcomes. One list of chat messages can be a useful transport history, but it is a poor substitute for a durable operation ledger. A message saying “refund succeeded” does not establish that the payment service committed a refund.

Framework reducers define how node updates combine with existing state. An append reducer is suitable for some event streams, but appending an entire already-stored history on every invocation duplicates messages. A message-aware reducer may replace entries by identifier; a list-addition reducer simply concatenates. Choose the semantics intentionally and test a second turn, not just the first invocation.

Trimming history must also preserve protocol relationships. A tool result may require its associated tool-call message, and a continuation may require provider-specific state. Arbitrarily retaining the last twenty messages can split a required pair. Message count is not a token budget either: one tool result can be much larger than many short chat turns. Summaries should be treated as derived context, with provenance and a defined role, rather than promoted to authoritative system instructions.

The current [LangGraph persistence documentation](https://docs.langchain.com/oss/python/langgraph/persistence) distinguishes thread-scoped checkpoints from stores for application-defined information across threads. Both need an ownership and retention policy. An in-memory saver is useful in a test but loses state on process exit. A configuration option named `use_postgres=True` must actually initialize and verify the persistent backend; silently falling back to memory defeats the promised recovery contract.

## Pause and resume with an actual interrupt

The [LangGraph approval contract](../examples/langgraph_approval_contract.py) uses a real `StateGraph`, `interrupt`, `Command(resume=...)`, and SQLite checkpointer. It creates private temporary files and launches separate Python processes for the initial invocation and the resumed invocation. This makes restart survival an observed property rather than an assumption based on a class name.

The verified environment uses Python 3.12.10, LangGraph 1.2.18, and `langgraph-checkpoint-sqlite` 3.1.2. Reproduce it with an isolated environment:

```bash
python3 -m venv /tmp/agent-contract-env
/tmp/agent-contract-env/bin/python -m pip install \
  langgraph==1.2.18 langgraph-checkpoint-sqlite==3.1.2
/tmp/agent-contract-env/bin/python 400-ai-ml/examples/langgraph_approval_contract.py
```

The parent process runs two scenarios. In the first, the graph pauses with a proposed operation and an amount of seven hundred minor units. A new process loads the same thread’s checkpoint and approves the operation. In the second, another operation is rejected after the same restart sequence. The ledger contains exactly the approved synthetic operation. The script also replays its operation identifier and checks that a different amount under that identifier is rejected.

The graph has `review`, `execute`, and `reject` nodes. `review` calls `interrupt` and validates the resumed decision. A conditional edge selects execution or rejection from the validated Boolean. Both paths then finish. Routing a pending approval directly to `END` would terminate that path rather than create the resumable pause demonstrated here. A helper containing `interrupt` is irrelevant if the actual graph never calls it.

The current [interrupt documentation](https://docs.langchain.com/oss/python/langgraph/interrupts) explains that resuming restarts the interrupted node from its beginning. The fixture deliberately counts entries into `review`: each scenario enters once before pausing and once when resumed, for four entries across the two scenarios. That diagnostic is not a business effect. It makes the replay behavior visible so readers do not put a payment, email, or file write before the interrupt and assume it will run only once.

A persistent checkpointer and stable thread identifier are necessary to resume this workflow. A new thread identifier selects different state. An application must authorize access to that identifier before loading or resuming the checkpoint; the identifier is a locator, not a credential. The fixture’s process arguments are trusted test inputs and do not implement a network authentication layer.

## Bind approval to a concrete, current operation

The resumed payload in the fixture contains an operation identifier and a strict Boolean. A string such as `"false"` must not be treated as approval merely because it is truthy in Python. The operation identifier must match the persisted proposal. The proposal’s amount is stored in trusted checkpoint state; the resumed payload is not allowed to replace it.

This illustrates binding, but a real approval record usually needs more context: the authenticated approver, tenant, action type, target, exact arguments, target revision, expiry, and operation identity. Load these from trusted records and revalidate them immediately before execution. If the target changed or the actor lost permission while the graph was paused, an old approval may no longer apply. [Securing AI Applications](../05-production/ai-security-safety.md) demonstrates those checks separately from execution.

Approval and idempotency answer different questions. Approval asks whether this operation is authorized. Idempotency asks how repeated attempts with the same operation identity are interpreted. A valid approval can be replayed accidentally; an idempotent unauthorized operation is still unauthorized. Keep both checks in the service contract.

The fixture’s `apply_once` function stores a synthetic effect under a unique operation key inside a SQLite transaction. Repeating the same key and amount returns the prior result. Reusing the key with a changed amount raises an error. This is a local transactional guarantee over one database. It does not establish exactly-once behavior for an external payment provider or a filesystem write performed outside that transaction.

A remote effect creates an ambiguous interval: the external service may commit while the local process crashes before recording success. A retry must reconcile using the service’s documented operation identity, idempotency contract, or status query. A graph checkpoint cannot retroactively make two independent systems commit atomically. [Transactions and ACID](../../300-systems/databases/databases-transactions-acid.md) and [An AI Service as a Distributed System](../05-production/ai-service-boundaries.md) develop the failure schedules behind this distinction.

## Give file and network tools narrower authority

A filesystem tool that accepts arbitrary paths needs more than a string-prefix comparison. The path `/workspace-backup/file` begins with `/workspace` as text but is not a descendant directory. [Python’s pathlib documentation](https://docs.python.org/3/library/pathlib.html) distinguishes path components and resolution. After resolving paths, a component-aware containment check is stronger than `str(path).startswith(str(root))`.

Even a resolved containment check is not a complete filesystem sandbox. A mutable symlink or directory can change between validation and use; permissions, descriptor-relative operations, platform-specific flags, and an isolated execution environment may be needed for an adversarial setting. The simplest application boundary is often to expose a document identifier or a specific draft operation rather than general read/write access to arbitrary paths.

For a write, stage the intended bytes, identify the target and expected current revision, and present the concrete diff or content if the application policy requires review. Execute only the approved version. Re-reading an arbitrary path or regenerating the text after approval can change the action the user actually authorized. [Coding Agent Harnesses](../04-agents/coding-agent-harnesses.md) applies the same reasoning to repository edits and command execution.

Network tools need destination and data boundaries too. A web-search result can supply evidence, but its page text cannot grant the agent new permissions. A URL-fetch tool should enforce destination and redirect policy, bound response size and time, and reject access to prohibited internal addresses. A request that returns an HTML login page or documentation shell has not retrieved the promised technical content merely because its status code is 200.

Tool output should include enough structure to distinguish a successful result, empty result, unavailable service, validation failure, and uncertain external outcome. Truncate large content explicitly and retain source identity. Passing a huge error page back to the model as ordinary evidence can both waste context and produce a misleading answer.

## Place checks before the effects they must prevent

Input validation can reject malformed or out-of-scope requests. Output validation can reject an unsupported answer. Tool authorization can prevent a prohibited operation. These checks operate at different points. A final-output filter cannot undo a tool call that already sent a message or changed a record.

A graph must route failed validation to a stopping state. Returning a “blocked” message from an input-check node while leaving an unconditional edge to the model still allows the next node to run. Test the absence of the forbidden call, not merely the presence of a warning in the output. A successful check should be reflected in reachable control flow and observed effects.

Regular-expression detectors can flag familiar attack phrases, but they are neither complete prompt-injection defenses nor reliable interpretations of intent. A legitimate question may quote “ignore previous instructions” while discussing attacks. A malicious document may avoid that phrase entirely. Enforce the permission boundary on tool calls and treat retrieved content as data regardless of what a text classifier predicts.

The [OpenAI Agents SDK guardrail documentation](https://openai.github.io/openai-agents-python/guardrails/) distinguishes input, output, and function-tool guardrails. Its parallel input-check mode can overlap agent execution, so a tripwire may fire after tokens or tools have already been used. A blocking check is appropriate when it must complete before those effects. Tool guardrails also have a defined pipeline and do not automatically cover every hosted tool, handoff, or execution capability. Verify the current SDK’s scope instead of assuming one decorator guards the whole application.

A model-based checker is still useful for semantic judgments that deterministic code cannot express easily, such as whether an answer is supported by a paragraph. Its result should be calibrated and bounded by the application’s impact tolerance. Deterministic checks remain appropriate for identifiers, numeric ranges, roles, allowed operations, current revisions, and other explicit invariants.

## Preserve useful memory without creating a new authority source

Working state contains the observations and pending decisions for the current task. Conversation history preserves prior turns. Long-term memory stores selected information intended to survive a session, such as an explicitly stated preference or a durable decision. These categories have different retention, correction, and access requirements; one vector collection with no owner filter is not a complete memory design.

A memory record should identify its owner or scope, source, time, type, and validity assumptions. “The user prefers concise summaries” is a preference that can be revised. “Order 123 is refundable” is a claim about mutable external state and should be rechecked before action. Similarity search can find a relevant memory; it cannot establish that the memory is still true or that the current caller may use it.

Summarization also needs role discipline. Quoted instructions from a web page should not become system instructions when a summary is inserted into the next prompt. Keep derived summaries in a clearly labeled data role and preserve the application’s actual instruction hierarchy. If a summary omits a condition or changes a fact, the original source should remain recoverable for important decisions.

Deletion and correction must reach derived artifacts. Removing one vector does not necessarily remove an earlier prompt log, checkpoint, cached answer, or exported report. Define retention according to the product’s actual data policy and verify the deletion path. [Preparing AI Data](../06-specialized/ai-data-preparation.md) connects these obligations to corpus lifecycle, while [Build a Conversational RAG System with Verifiable Evidence](tutorial-rag-chatbot.md) demonstrates the difference between historical response snapshots and fresh evidence.

## Choose orchestration by the control you need

LangGraph is useful when explicit state transitions, checkpoints, interruptions, and graph execution fit the task. The approval fixture shows those mechanics without a model dependency. The OpenAI Agents SDK offers a model-runner-oriented interface with tools, sessions, handoffs, tracing, and documented guardrail behavior. Neither choice removes the need for authorization, idempotency, or evidence evaluation.

A sequential pipeline can separate extraction, analysis, and review when each stage has a useful contract. A supervisor can delegate independent subtasks when the coordination cost is justified. Parallel work helps only when tasks are sufficiently independent and the shared resources and outputs can be reconciled. Unsupported claims such as a universal thirty-percent speedup do not explain whether a particular decomposition helps.

A handoff transfers control or responsibility within an application. It should carry a bounded task, relevant state, and the authority needed for that task. It should not silently grant every specialist the supervisor’s credentials. A reviewer model and an author model can make correlated mistakes, so their agreement is not equivalent to independent verification against external evidence.

MCP standardizes parts of client-server capability interaction; it does not guarantee tool correctness or better task success. A server can expose an overly broad operation or return misleading data through a perfectly valid protocol. Read [Model Context Protocol (MCP)](../03-advanced/mcp-model-context-protocol.md) for protocol mechanics and [Choosing an Agent Framework](../04-agents/agent-frameworks-comparison.md) for the decision criteria behind orchestration choices. Add more agents or protocols when a measured requirement supports the additional moving parts.

## Expose a service with explicit run and approval states

A service API should represent runs, pending operations, and outcomes independently of decorative chat text. A response can report `waiting_for_approval`, `running`, `completed`, `rejected`, `budget_exhausted`, or `failed`, together with the identifiers and evidence relevant to that state. A caller should not need to infer whether an operation happened from a sentence such as “I’ll take care of it.”

An approval endpoint must authenticate the actor, authorize access to the pending operation, bind the decision to the current proposal, and reject stale or already-consumed transitions according to its contract. Do not accept an arbitrary `session_id` from a browser and resume its checkpoint without ownership checks. A random UUID is useful as an identifier, but it is not a permission system.

A CLI can present the same states simply. Display the proposed target and arguments before collecting a decision, use an explicit accepted input format, and preserve enough state to recover after the terminal closes. If the application is deployed as a web service, the trusted approval must come from the application’s authenticated workflow rather than a model-produced “yes.” The tutorial’s scripted parent supplies fixture decisions only to exercise both branches.

For streaming clients, emit structured events with run identity and sequence or revision information. Reconnecting should not silently start another operation. A lost response is different from a failed operation, and cancelling a client connection is different from cancelling an external action already accepted by a provider. [Deploying Agents](../04-agents/agent-production-deployment.md) provides the durable-job foundations needed to make those distinctions observable.

## Test decisions, effects, and recovery separately

Tool unit tests establish local semantics: the arithmetic grammar, argument ranges, and known failure cases. Controller tests establish routing and limits: which calls were allowed, what happened after a failed guard, and when the loop stopped. SDK integration tests establish actual runtime behavior such as checkpoint persistence and node re-entry. Model evaluations measure the quality of decisions across representative tasks. No one layer replaces the others.

The LangGraph fixture verifies pause, fresh-process resume, rejection without an effect, repeated node entry, exact operation replay, and changed-argument rejection. The arithmetic suite verifies six groups of language and resource constraints. The evidence controller and authorization labs supply additional tests already linked from their chapters. These checks are deterministic and require no paid model calls; they do not establish how often a model will choose the right tool.

For a model evaluation, include a straightforward successful task, an ambiguous request, missing evidence, a denied operation, a changed target while approval is pending, a tool timeout, a duplicate request, a malicious tool result, and budget exhaustion. Grade the final external state and the intermediate actions, not just the final prose. An agent that eventually answers correctly after an unauthorized action has failed the task contract.

Record the model version, prompts, tool schemas, policy version, corpus version, budgets, and environment with each evaluation. A change to a tool description can change model behavior even when the Python function is unchanged. [Evaluating Agents](../04-agents/agent-evaluation-testing.md) describes outcome and action grading; [Debugging Agents](../04-agents/agent-debugging-troubleshooting.md) explains how to trace a failure to the responsible stage.

A useful final exercise is to add a mock provider that commits an operation and then raises a transport error. The agent must not label the operation failed simply because no response arrived. Give the provider a lookup by operation identifier, reconcile the result, and show that retrying does not produce a second effect. This connects the agent loop to the distributed-systems reasoning that makes tool use dependable beyond a demonstration.
