---
title: "Choosing an Agent Framework: Control, State, Tools, and Operational Contracts"
created: 2026-07-25
created_basis: first_git_commit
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
  - "../03-advanced/ai-agents-advanced.md"
  - "../03-advanced/structured-outputs-tools.md"
related:
  - "agent-production-deployment.md"
  - "../03-advanced/mcp-model-context-protocol.md"
  - "../../100-foundations/programming/02-design-patterns/design-patterns-overview.md"
  - "coding-agent-harnesses.md"
---

# Choosing an Agent Framework: Control, State, Tools, and Operational Contracts

A framework can save you from writing a tool loop, but it can also hide the point at which a tool runs again after a crash. Another framework may make state transitions explicit while asking you to implement more of the application yourself. The useful comparison is therefore about responsibilities and guarantees, not which logo appears at the top of a popularity table.

Start with the mechanisms in [AI Agents](../03-advanced/ai-agents-advanced.md) and [Structured Outputs and Tool Use](../03-advanced/structured-outputs-tools.md). A framework should make those mechanisms easier to implement and inspect. It does not replace the task contract, permission system, evaluation, or operation ledger. This chapter compares architectural choices and a dated selection of current projects, then gives a small executable example that separates runtime schema validation from factual correctness.

## Identify which layer you are selecting

A model client sends requests to a provider and parses responses. An agent runtime manages repeated model and tool interactions. A workflow engine coordinates state, dependencies, retries, and resumption. A harness supplies a broader working environment, such as file tools, command execution, context management, and permissions. A hosting platform operates some of these components for you.

One product can span several layers, but the layers remain useful questions. Does the library persist conversation history or a durable workflow state? Does the service execute tools or merely return proposed calls? Does the runtime survive process failure, or must your application provide a checkpointer and worker? Does a built-in approval feature bind approval to the exact action and arguments that will execute?

```mermaid
flowchart TD
    P[Product task and acceptance criteria] --> C[Controller or workflow]
    C --> M[Model adapter]
    C --> T[Tool contracts and authorization]
    C --> S[State and operation ledger]
    M --> V[Provider API]
    T --> X[External services or sandbox]
    C --> E[Traces and evaluation evidence]
```

A framework may implement several boxes. The application still owns the arrows between them and must verify the contracts at those boundaries. [Design Patterns](../../100-foundations/programming/02-design-patterns/design-patterns-overview.md) provides the software-design background for keeping these responsibilities explicit.

## Compare control-flow styles

A direct loop repeatedly sends context to a model, validates requested tools, executes allowed calls, and stops under a completion or budget rule. This is a useful baseline when the workflow is small. You can understand every transition, but you also own streaming, retries, tool-result correlation, persistence, and error handling.

A graph or state-machine runtime makes nodes and transitions explicit. It is useful when some paths are deterministic and others depend on model output, external events, or approval. The graph itself does not guarantee correctness: a node can perform an unsafe action, and a checkpoint can precede a tool that later runs twice. Inspect persistence and replay semantics, not only the visual diagram.

A role-based multi-agent runtime organizes work around specialists, tasks, and delegation. It can help express distinct responsibilities, but role descriptions are not access controls or evidence that parallel work is independent. The coordinator needs a way to validate results, resolve conflicts, and bound duplicated effort. More agents can increase cost and failure opportunities as well as coverage.

Typed interfaces make input, dependencies, and output shapes easier to specify. Static type checking can catch certain mistakes in application code, while runtime validation checks actual values. Neither establishes that a model-generated fact is true or an action is authorized. Python annotations do not make every agent failure a compile-time error.

Optimization frameworks address another problem: improving prompts or language-model programs against a metric and dataset. They can tune a candidate program, but the metric, dataset split, budget, and deployment constraints remain part of the experiment. A framework that optimizes a score is not automatically a durable production runtime.

## A current map of major options

The following descriptions were checked against official documentation on **2026-10-27**. They identify the projects' documented abstractions; they are not a benchmark or a promise that every feature exists in every language, version, or deployment edition.

| Project | Main abstraction to investigate | A decisive question for a prototype |
|---|---|---|
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Agents, tools, delegation/handoffs, guardrails, sessions, and tracing | Which state survives a failed run, and how do your tools enforce authorization and idempotency? |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | Stateful graphs combining deterministic and model-driven steps | What does the configured checkpointer persist, and which nodes re-execute after recovery? |
| [Pydantic AI](https://ai.pydantic.dev/agents/) | Typed dependencies, tools, outputs, run control, and testing support | Which errors are caught by types, runtime validation, domain checks, and external policy? |
| [CrewAI](https://docs.crewai.com/en/concepts/flows) | Crews for agent collaboration and Flows for explicit execution and state | Should this decision belong to a model-driven crew or to deterministic flow control? |
| [Google ADK](https://google.github.io/adk-docs/agents/) | Agent composition and workflow-oriented orchestration | Can the workflow remain deterministic where required while selectively using model decisions? |
| [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/) | Agents, sessions, middleware, integrations, and explicit workflows | How will existing AutoGen or Semantic Kernel behavior map to the new runtime contracts? |
| [LlamaIndex agents and workflows](https://developers.llamaindex.ai/python/framework/understanding/agent/) | Function-calling agents and workflows connected to data tooling | Does the data integration simplify the evidence path while preserving provenance and permissions? |
| [Claude Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview) | Claude Code's agent capabilities embedded in an application-operated process | Which filesystem, command, session, and permission boundaries will the host enforce? |

OpenAI's SDK is a general application-agent toolkit; using it does not require expressing every control decision in a framework-specific graph. Sessions can retain interaction history, but history retention should not be mistaken for atomic business-state persistence. Inspect the runner and tool behavior under interruption, retries, and approvals.

LangGraph's current documentation distinguishes the low-level orchestration layer from LangChain's model/tool abstractions and the Deep Agents harness built above it. Choose the level that matches the responsibilities you want to own. Its [persistence documentation](https://docs.langchain.com/oss/python/langgraph/persistence) distinguishes thread-level checkpoints from longer-lived stores. In-memory persistence examples demonstrate API behavior, not survival across process loss.

Pydantic AI's current documentation includes usage limits and integrations for durable execution in addition to typed interfaces. The presence of a `UsageLimits` object does not establish a provider-enforced spending cap or a transaction across concurrent application workers. Check when limits are evaluated, what usage is available, and how failed runs expose recoverable messages. [Controlling Agent Cost](agent-cost-optimization.md) develops the surrounding accounting problem.

CrewAI Flows expose event-driven execution, routing, and state rather than relying only on conversational role assignment. Google ADK also supports moving from single agents to composed workflows as requirements demand. These projects should be evaluated on the actual workflow you need; a role-oriented example is not evidence that deterministic control is unavailable.

Microsoft's current overview describes Agent Framework as the successor combining ideas from AutoGen and Semantic Kernel. The [AutoGen documentation](https://microsoft.github.io/autogen/stable/index.html) remains relevant for existing systems and research patterns. Do not treat an older AutoGen code example as current Agent Framework syntax or assume migration is a package-name substitution. Session state, tool interfaces, middleware, and execution semantics need explicit comparison.

LlamaIndex can be useful when retrieval and document workflows are central. Its current introduction uses `FunctionAgent` and describes `AgentWorkflow` for multi-agent composition. The useful question is how well those abstractions fit the data lifecycle and evaluation you already designed, not whether installing a retrieval framework automatically makes answers grounded.

## Coding harnesses are a distinct application choice

The Claude Agent SDK exposes the tools, loop, and context management associated with Claude Code in Python and TypeScript applications. Its current overview describes running the Claude Code binary in a process operated by the application. That gives a different starting point from a minimal model client: file access, commands, sessions, and permissions become central parts of the integration.

The [Codex TypeScript SDK](https://github.com/openai/codex/blob/main/sdk/typescript/README.md) similarly provides a programmatic interface to Codex threads, turns, and streamed events. Its documented `run` and `runStreamed` operations support continuing work in a thread and observing structured progress. An SDK thread is not a substitute for your product's own authorization, artifact review, and deployment controls.

Choose such a harness when the task genuinely needs a working environment: inspecting a repository, running tests, editing files, or interacting with command-line tools. For a small read-only support lookup, those capabilities may add unnecessary authority and operational complexity. [Coding Agent Harnesses](coding-agent-harnesses.md) explains how requirements, sandboxing, reviewable changes, and verification connect.

A hosted managed-agent service moves additional lifecycle responsibilities to a provider. Compare its state model, retention, networking, identity, and tool-execution contract separately from the SDK that creates an agent. “Managed” identifies an operating arrangement, not a guarantee that every business effect can be recovered safely.

## Specialized tools and adjacent platforms

[smolagents](https://huggingface.co/docs/smolagents/en/index) distinguishes code-based actions from conventional tool calling. A `CodeAgent` can express composition through generated code rather than a sequence of JSON calls. That can be convenient, but executing generated code creates a strong environment boundary: filesystem, network, installed packages, and secrets must be controlled by the execution environment. A prompt telling the model to behave safely is insufficient.

[DSPy](https://github.com/stanfordnlp/dspy) structures language-model programs and provides optimization mechanisms driven by examples and metrics. It is useful to investigate when the problem is systematically improving a pipeline rather than hand-editing one prompt. Keep development and held-out data separate, count optimization calls, and inspect what the chosen metric rewards. A higher development score may be overfitting rather than a better deployed system.

[Agno](https://docs.agno.com/introduction) combines an agent SDK with runtime and operating-platform concepts. [BeeAI Framework](https://framework.beeai.dev/introduction/welcome) documents agents, tools, memory, workflows, and requirement-oriented control. [Atomic Agents](https://github.com/BrainBlend-AI/atomic-agents) emphasizes modular components and schema-defined interfaces. These are additional architectural candidates, not interchangeable names for one implementation. Test the specific features your task depends on rather than importing performance rankings from project marketing.

[Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) is a set of operating services, including a runtime and supporting capabilities, rather than merely another Python tool-loop library. Compare the infrastructure contract, identity integration, deployment model, and service costs. It can coexist with an application framework; treating the two as mutually exclusive alternatives obscures their roles.

This wider map preserves the distinction between a library, an optimization system, a harness, and a platform. Before adopting any candidate, inspect the current license, supported runtimes, release history, dependency footprint, and maintenance practices for the exact package and edition. A library's supported model list also does not establish equal semantics across providers.

## Test the guarantee, not the type annotation

The [framework contract lab](../examples/framework_contract_lab.py) runs a real Pydantic AI agent using its procedural `TestModel`. It was tested with Python 3.12.10, `pydantic-ai-slim==2.62.0`, and Pydantic 2.14.1. Provider model requests are disabled, so this is an SDK integration exercise without a paid model call.

```sh
python3 -m venv /tmp/tech-framework-lab
/tmp/tech-framework-lab/bin/python -m pip install 'pydantic-ai-slim==2.62.0'
/tmp/tech-framework-lab/bin/python 400-ai-ml/examples/framework_contract_lab.py
```

The output schema requires an integer `opened_days` between 0 and 365. The fixture's correct policy is seven days. Three cases distinguish the guarantees: 7 is accepted and correct; 99 is accepted but factually wrong; −1 is rejected by runtime validation. The central setup is:

```python
class PolicyAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opened_days: int = Field(ge=0, le=365)

agent = Agent(
    model=TestModel(custom_output_args={"opened_days": 99}),
    output_type=PolicyAnswer,
    retries=0,
)
```

The complete file supplies imports, disables external model requests, and checks the cases. The [Pydantic AI testing guide](https://ai.pydantic.dev/testing/) explicitly explains that `TestModel` is procedural test machinery, not an intelligent model. It helps exercise application and schema handling; it does not measure a provider's ability to follow instructions or select tools.

This example also clarifies the meaning of “type-safe.” Static analysis can catch some mismatched Python types, runtime validation can reject some values, and an evaluator can assess factual correctness. Authorization must still be enforced at the action boundary. A framework can assist with several layers without collapsing them into one guarantee.

## Build a comparative prototype around failure cases

Use the same task contract and tool interfaces for each candidate. A useful prototype includes a successful read, a malformed result, an unauthorized action, a dependency timeout, a repeated operation, a process restart, and a cancellation. Include a model response that is schema-valid but factually wrong. Record which failures the library handles and which your application handles.

Inspect the actual execution. Are tool results paired by call ID? Can two independent calls run concurrently without sharing mutable state incorrectly? What happens when a tool requests approval? Does the runtime persist before or after the effect? Which exception reaches the caller when a budget is exhausted? Can you export traces and reconstruct a failed run without uploading sensitive content?

Compare implementation complexity alongside behavior. Count the custom code needed for your required invariants, the number of framework concepts the team must understand, and the difficulty of testing or upgrading them. A short happy-path example can conceal substantial operational work. Conversely, a more explicit graph may require more lines while making recovery easier to reason about.

Keep provider adapters behind a narrow application interface where useful, but do not force every provider into a fictitious lowest-common-denominator contract. Structured-output support, streaming events, tool semantics, usage fields, and conversation state can differ. A migration test must check those behaviors, not merely whether the new adapter returns a string.

## Protocols connect components; they do not choose the architecture

MCP connects model-facing applications with tools and resources under a protocol contract. [Model Context Protocol (MCP)](../03-advanced/mcp-model-context-protocol.md) covers its current revision and compatibility details. A framework advertising MCP support still needs to match the server's protocol version, transport, authentication, and capability behavior. It does not inherit the server's trustworthiness merely by connecting successfully.

[A2A](https://a2a-protocol.org/latest/topics/what-is-a2a/) addresses communication between agent systems and is complementary to tool/resource integration. A protocol can standardize discovery and exchange while leaving task semantics, authorization, and completion evidence to the application. Neither MCP nor A2A guarantees that a delegated answer is correct or that a remote operation is idempotent.

## Make the decision explicit

For a small bounded tool loop, begin by comparing a direct implementation with a lightweight SDK. For a workflow with approvals, checkpoints, and several deterministic branches, examine graph and durable-execution capabilities. For repository work, inspect a coding harness and its execution boundaries. For data-heavy applications, include retrieval integration and corpus lifecycle in the prototype. These are starting hypotheses, not universal winners.

Record why the selected option fits the current requirements and what would cause reconsideration. Examples include a need for longer-lived workflows, a new language runtime, a different deployment environment, or insufficient control over replay. Keep domain logic and tool contracts reviewable so changing an orchestration library does not require rediscovering the business rules.

<details>
<summary>A framework stores conversation history in a database. Does that make a payment workflow durable?</summary>

Not by itself. Determine whether intent, ownership, operation keys, results, and replay behavior survive failure consistently. Conversation history and business-state recovery are different contracts.

</details>

<details>
<summary>Two frameworks support the same provider. Will a model migration preserve behavior?</summary>

Not necessarily. Compare tools, structured outputs, streaming, usage accounting, retries, and state handling under the exact adapters and versions.

</details>

<details>
<summary>A typed output contains a valid but incorrect deadline. Which layer should catch it?</summary>

The schema has fulfilled its shape constraint. Evidence-based evaluation or domain validation must assess correctness; types alone cannot establish the policy's truth.

</details>

Continue with [Deploying Agents](agent-production-deployment.md) to test recovery beyond the framework's happy path. The broader route in [AI Engineering](../ai-engineering-moc.md) connects framework selection with data, evaluation, cost, and the underlying software-engineering concepts.
