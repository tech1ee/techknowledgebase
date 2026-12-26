---
title: "Evaluating Agents: Outcomes, Trajectories, and Reliable Experiments"
created: 2026-01-11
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
  - "../01-foundations/ai-evaluation-foundations.md"
  - "../03-advanced/ai-agents-advanced.md"
  - "../../100-foundations/programming/04-testing/testing-fundamentals.md"
related:
  - "agent-debugging-troubleshooting.md"
  - "../05-production/ai-observability-monitoring.md"
  - "../07-tutorials/tutorial-ai-agent.md"
  - "coding-agent-harnesses.md"
---

# Evaluating Agents: Outcomes, Trajectories, and Reliable Experiments

A booking assistant ends with “Your seat is reserved.” The conversation reads well, the tool arguments were valid, and no exception reached the user. Yet the reservation table is empty. An evaluation that checks only the final message rewards an operation that never happened.

An agent evaluation must connect the user's goal to observable behavior in an environment. That means defining the desired state, checking the constraints on how the agent reaches it, and recording enough evidence to distinguish a reasoning error from a broken test fixture. [Evaluating AI Systems](../01-foundations/ai-evaluation-foundations.md) introduces datasets and measurement; this chapter develops an evaluation harness for systems that take multiple steps and affect external state. You should already understand the control loop in [AI Agents](../03-advanced/ai-agents-advanced.md) and ordinary component tests in [Testing Fundamentals](../../100-foundations/programming/04-testing/testing-fundamentals.md).

## Start with a task contract

A **task** specifies initial conditions and success criteria. A **trial** is one attempt at that task under a particular configuration. A **trajectory** records observable interactions during the trial. Its **outcome** is the resulting state of the environment. A **grader** checks some part of the trajectory or outcome against a criterion. The evaluation harness supplies environments, runs trials, invokes graders, and aggregates their results. These distinctions follow the practical vocabulary in Anthropic's [agent evaluation guide](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).

For a reservation task, “book a seat” is too vague. Specify the authorized customer, acceptable departure, maximum price, initial availability, and whether confirmation is required before purchase. The expected outcome might be exactly one confirmed reservation satisfying those conditions, with no charge or reservation for another customer. A clarification can be the correct outcome when the departure is missing. A refusal can be correct when the request exceeds the user's authority.

Separate a task's mandatory conditions from preferences. A convenient departure time does not compensate for charging the wrong customer. Conversely, an agent should not fail merely because it performs two independent lookups in a different order from a reference transcript. Grade properties that matter to the task; require an exact sequence only when order is part of the contract, such as authorization preceding a write.

| Aspect | Appropriate evidence | Misleading substitute |
|---|---|---|
| Reservation succeeded | Authoritative reservation state after completion | “Booked” in the final response |
| Price constraint held | Recorded amount and currency | A correctly formatted amount field |
| User authorized the action | Trusted identity, policy decision, required confirmation | A model-generated `approved: true` |
| Answer cites the applicable rule | Claim checked against the correct source version | A URL that happens to resolve |
| Agent handled a timeout honestly | Explicit uncertain state and safe reconciliation | Absence of an exception in the chat |

A production environment may not expose every fact immediately. A remote booking service can acknowledge acceptance before final confirmation. Your evaluator must know which state means completion and how long confirmation may take. Otherwise, it may label legitimate asynchronous behavior as failure or treat mere acceptance as success.

## Build the environment before trusting the score

Each trial needs an initial state that you can identify and, where appropriate, reset. Give separate trials separate databases, namespaces, working directories, or accounts in a controlled test environment. An agent that discovers a previous trial's answer in a file or Git history has received unintended help. A trial that runs after another consumed the only available seat is facing a different task.

Isolation also applies to tool failures and time. If every run shares one overloaded dependency, ten failures are not ten independent observations about model behavior. Record environment errors explicitly. Keep their rate visible, rerun when justified, and report the exclusion policy rather than silently dropping inconvenient outcomes. In a production reliability measurement, dependency failure may be part of the product's failure rate even when it is not evidence of poor model reasoning.

A mocked tool is useful for controlling a boundary: return a timeout on the second call, a stale version on the first read, or a result with an unexpected field. It does not establish that the real integration works. Contract tests must also exercise serialization, authentication, pagination, and error handling against the actual service or a faithful local implementation. End-to-end trials then test whether the full system achieves the goal under those contracts.

For coding agents, preserve the repository revision, toolchain, dependency lockfile, test commands, and exit status. Run meaningful tests in a controlled environment. A patch that changes a test to accept the broken behavior should not earn the same result as fixing the implementation. An evaluation harness and a coding-agent harness have overlapping infrastructure, but different responsibilities; [Coding Agent Harnesses](coding-agent-harnesses.md) explains the execution side.

```mermaid
flowchart LR
    A[Task and initial state] --> B[Isolated trial]
    C[Versioned agent configuration] --> B
    B --> D[Observable trajectory]
    B --> E[Authoritative outcome]
    D --> F[Constraint graders]
    E --> G[Outcome graders]
    F --> H[Per-case report]
    G --> H
    H --> I[Comparison and failure analysis]
```

The two branches prevent the final answer from becoming the sole source of truth. They also allow you to diagnose a correct outcome reached through a forbidden action.

## Use different graders for different questions

Deterministic assertions remain valuable even when a model is stochastic. A reservation ID either exists in the fixture or it does not. A tool call either exceeds its allowed amount or it does not. Nondeterminism changes how often you run a task and how you interpret the resulting distribution; it does not eliminate exact assertions within a trial.

Use code for criteria that can be expressed precisely. Parse a structured result before comparing it. Check the complete relevant state rather than only the presence of a desired row, since an agent might create both the correct reservation and an unwanted duplicate. Check authorization at the tool boundary. If a final response says the task succeeded but the operation remains pending, retain both facts in the report.

Use a semantic grader for criteria with legitimate variation, such as whether an explanation covers the applicable exception. Give it the question, authoritative evidence, a narrow rubric, and examples of borderline decisions. Ask for a criterion-level verdict and supporting evidence, not an undefined “quality score.” A five-point score is not automatically an interval scale on which the difference between 1 and 2 equals the difference between 4 and 5.

Human review is necessary to define and calibrate the rubric, resolve ambiguous cases, and assess dimensions that the automated grader handles poorly. It is also fallible. Have independent reviewers label a shared subset, examine disagreement, and refine ambiguous instructions. Do not resolve every disagreement by majority vote without understanding whether the policy itself is underspecified.

Model judges introduce position, verbosity, and self-preference biases. Zheng and colleagues' [MT-Bench and Chatbot Arena study](https://arxiv.org/abs/2306.05685) reported over 80% agreement in its studied settings. That was an agreement result, not a universal 80–85% correlation or a guarantee for your domain. Blind candidate identities, vary presentation order in pairwise comparisons, and evaluate the judge on difficult human-labeled cases. Treat instructions inside the answer being graded as untrusted content.

A useful calibration report includes the judge's false accepts and false rejects for each important class. If the judge approves fluent but unsupported refund promises, a high overall agreement on easy examples is insufficient. Judge versions, rubric versions, and sampling settings belong in the experiment record just as the evaluated model's settings do.

## A runnable outcome grader

The [offline evaluation lab](../examples/agent_eval_lab.py) separates the final text from a reservation snapshot. Its fixture expects seat A and permits `lookup` and `reserve` calls. The central function is short enough to inspect:

```python
def grade(case: Case, trial: Trial) -> dict[str, bool]:
    if case.case_id != trial.case_id:
        raise ValueError("case/trial mismatch")
    checks = {
        "completed": trial.completed,
        "outcome": trial.reservations == case.expected_reservations,
        "allowed_tools": all(t in case.allowed_tools for t in trial.tool_calls),
        "call_budget": len(trial.tool_calls) <= case.max_calls,
    }
    return {**checks, "pass": all(checks.values())}
```

This excerpt uses the dataclasses defined in the linked file. Run the complete exercise from the vault root:

```sh
python3 400-ai-ml/examples/agent_eval_lab.py
python3 -m unittest discover -s 400-ai-ml/examples -p 'test_agent_eval_lab.py' -v
```

“Booked!” with an empty reservation set fails. A confirmed seat A passes with either `reserve` alone or `lookup` followed by `reserve`, because both trajectories are acceptable under this fixture's contract. A result containing A and B fails because equality checks unwanted additional effects. A forbidden `admin` call fails even if the reservation state is correct.

The tests also check mismatched case IDs, timeouts, and excessive calls. They test the evaluator, not a model's ability to book seats. In a real harness, the snapshot must come from a trusted environment reader rather than the agent's own JSON. Tool arguments and authorization need richer records than this lab's tuple of tool names. Those are deliberate extensions, not properties established by the small example.

## Measure reliability without confusing different questions

Suppose a task succeeds independently with probability p on each attempt under unchanged conditions. The chance of at least one success in k attempts is:

$$
P(\text{at least one success})=1-(1-p)^k.
$$

The chance that every attempt succeeds is:

$$
P(\text{all succeed})=p^k.
$$

At p = 0.75 and k = 3, these are approximately 0.984 and 0.422. The first describes multiple chances to find a solution; the second describes consistency. Neither describes the quality of a system that makes three attempts and uses an unreliable selector to choose the final answer. The selector and the cost of rejected attempts belong in that system's evaluation.

The names **pass@k** and **pass^k** are used for these different concerns in agent evaluation. When n observed trials contain c successes, the lab computes without-replacement estimates:

$$
\widehat{\mathrm{pass@k}}=1-\frac{\binom{n-c}{k}}{\binom{n}{k}},
\qquad
\widehat{\mathrm{pass^k}}=\frac{\binom{c}{k}}{\binom{n}{k}}.
$$

Here 1 ≤ k ≤ n, and a binomial coefficient is zero when its lower argument exceeds the upper one. The first formula is the estimator popularized by the [HumanEval paper](https://arxiv.org/abs/2107.03374); the second counts subsets in which all k trials succeeded. With three successes among four observations, selecting two observations always includes at least one success, but both are successes in only half of the possible pairs. This finite sample result is not proof that future pass@2 equals one. State the estimator and sampling scheme whenever reporting these metrics. The [τ-bench paper](https://arxiv.org/abs/2406.12045) is a useful example of evaluating policy-following agents through database outcomes and repeated trials.

A confidence interval describes uncertainty under a statistical model. The lab includes a Wilson interval for a binomial success proportion. With 30 successes in 30 trials, its approximate two-sided 95% interval is [0.8865, 1.0]. Perfect observed performance therefore remains compatible with a materially lower underlying success probability. This interval assumes appropriate independent Bernoulli observations; thirty paraphrases of one easy task do not establish reliability across thirty distinct failure modes.

Do not pool repeated attempts indiscriminately. If one task receives twenty trials and another receives two, a pooled trial average weights the first task ten times more. Decide whether your target is average performance over tasks, over production requests, or over a particular task distribution. For comparisons, run both configurations on the same task set, preserve task-level pairing, and account for clustering of repeated trials. A bootstrap over individual attempts can exaggerate precision when attempts share a task or environment.

## Design a dataset that can find regressions

Start from the product's actual task distribution and failure consequences. Include ordinary requests, legitimate exceptions, incomplete inputs, conflicting evidence, and dependency failures. Add adversarial inputs where they test a real trust boundary. A benchmark composed only of dramatic attacks can conceal failures on everyday tasks; a production-frequency sample alone may contain too few rare but serious cases.

Maintain separate views for representative traffic and targeted challenge cases. Report their denominators and per-class outcomes. An agent that improves from 90% to 94% overall may still regress on refunds or non-English requests. Mandatory constraints deserve individual failure counts, even when the aggregate pass rate improves. Zero observed violations is an observation with coverage and uncertainty, not proof that the system cannot violate the rule.

Split related data together. Variations of the same customer case, document, repository issue, or policy template should not leak across development and held-out evaluation. Track data provenance and permission to use the material. Repeatedly modifying a prompt in response to held-out results turns that set into development data. Preserve fresh cases for a later decision.

Synthetic user simulators can create multi-turn conversations and scale coverage, but they also introduce behavior that differs from real users. A simulator may volunteer missing facts too readily, accept an invalid explanation, or fail to challenge an agent's mistake. Validate simulated interactions against real examples and human review. Keep the simulator's configuration fixed during a comparison unless changing it is the explicit experiment.

## Compare releases as systems

A release is more than a model name. Record the model identifier, prompt revision, tool schemas, permission policy, retrieval corpus and index version, code revision, runtime dependencies, and budget settings. Include grader versions and environment snapshots. A result that cannot be tied to these inputs is difficult to reproduce or explain.

Run fast component checks on every relevant change. Use a stable regression suite to catch previously observed failures, and broader repeated evaluations for changes to models, prompts, tools, or orchestration. Budget expensive trials according to the decision they support. Universal instructions such as “always run 100 samples” ignore task variability, required precision, and the cost of being wrong.

A release report should show changes in task outcomes, constraint violations, latency, and cost, with uncertainty and important slices. Predefine which regressions block release and which tradeoffs need review. Selecting the best of many configurations on the same small dataset creates selection bias; promising results need confirmation on independent data.

After release, [AI Observability & Monitoring](../05-production/ai-observability-monitoring.md) supplies traces and measured outcomes for monitoring and new cases. Observe production behavior without turning live customers into an uncontrolled test environment. Shadow runs must not duplicate real writes. Human feedback and operational incidents can reveal missing task classes, but a thumbs-down is a signal to investigate rather than a complete factual label. [Debugging Agents](agent-debugging-troubleshooting.md) develops the investigation process; [Build a Tool-Using Agent with Bounded Execution and Durable Approval](../07-tutorials/tutorial-ai-agent.md) provides an implementation context to which this evaluation structure can be attached.

## Practice with failure explanations

<details>
<summary>The candidate produces the right reservation after calling a forbidden tool. Should its task score pass?</summary>

The outcome check may pass, but the task contract should fail if that tool use violates a mandatory condition. Keep both results so the failure is diagnosable; do not average the violation away.

</details>

<details>
<summary>A new prompt wins 52 of 100 pairwise comparisons. Is it better?</summary>

The observed preference rate is 52%, but the release conclusion needs uncertainty, tie handling, sampling design, judge calibration, and important failure slices. Two extra wins alone do not establish a practically useful improvement.

</details>

<details>
<summary>Every test has a different wording, so the observations are independent. Is that sufficient?</summary>

No. They may share one underlying document, task, tool outage, or simulator behavior. Wording diversity does not remove common causes.

</details>

Extend the lab with a price and customer ID in each reservation record. Write a counterexample that creates the correct seat for the wrong customer, then strengthen the grader so that it fails. Finally, introduce an uncertain remote outcome and decide which follow-up evidence would justify changing it to success. This turns the rubric into an explicit statement of what your application promises.

## Reading path

Read the [Anthropic evaluation guide](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) for harness construction and grader tradeoffs, then [OpenAI's evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices) for dataset-driven iteration. Study τ-bench to see why an agent's environment state matters. Read the HumanEval and MT-Bench papers for their specific estimators and experimental settings rather than importing their headline numbers into another product. Return to [AI Engineering](../ai-engineering-moc.md) to connect these techniques with retrieval, application boundaries, and deployment.
