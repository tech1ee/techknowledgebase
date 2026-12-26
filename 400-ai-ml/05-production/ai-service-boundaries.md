---
title: "An AI Service as a Distributed System: Clients, Backends, and Data"
created: 2026-10-21
modified: 2026-10-27
type: guide
status: published
sources_checked: 2026-10-21
tags:
  - topic/ai-ml
  - topic/architecture
  - type/guide
  - level/intermediate
prerequisites:
  - "../02-core-skills/ai-api-integration.md"
  - "../../300-systems/databases/databases-transactions-acid.md"
related:
  - "../../300-systems/architecture/distributed-transactions-2pc-saga.md"
  - "../../300-systems/security/authentication-authorization.md"
  - "../../300-systems/devops/observability.md"
  - "../../300-systems/devops/ci-cd-pipelines.md"
primary_sources:
  - title: "PostgreSQL — Row Security Policies"
    url: https://www.postgresql.org/docs/18/ddl-rowsecurity.html
    accessed: 2026-10-21
lang: en
---

# An AI Service as a Distributed System: Clients, Backends, and Data

The assistant understands a question, selects the correct policy, and submits a return request. The network breaks at that moment. The user presses the button again. Even a perfect language model cannot settle whether the first action happened and whether the second can be repeated safely. That requires state, transactions, and a protocol between components.

This chapter connects [model API calls](../02-core-skills/ai-api-integration.md) to ordinary backend engineering. The operation examples assume an understanding of a [transaction](../../300-systems/databases/databases-transactions-acid.md): a group of changes the database commits together under its guarantees. The model remains one participant in the computation; the application owns the authoritative order state and permission decisions.

## Where responsibilities begin and end

The client displays progress and sends the user’s intent. The backend checks identity, permissions, and input structure. Storage retains order and operation state. The model interprets language or proposes a next step. An external service performs an action such as refunding a payment. Each component may respond slowly, fail, or become unavailable.

Do not normally ship the model provider’s secret key to a browser or mobile application: it can be extracted and used outside your interface. The backend controls access and expenditure. If a service supports temporary, restricted client credentials, that is a separately documented mechanism, not an exception to assume for any API.

```mermaid
sequenceDiagram
    participant C as Client
    participant B as Backend
    participant D as Operation database
    participant P as Returns service
    C->>B: Return order, operation key K
    B->>B: Check identity, permissions, parameters
    B->>D: Create K with parameters if absent
    B->>P: Execute operation K
    P--xB: Response lost
    B-->>C: Status currently unknown
    C->>B: Retry the same K
    B->>D: Read the existing operation
    B->>P: Check K under the service contract
    P-->>B: Confirmed result
    B->>D: Persist the result
    B-->>C: Return confirmed status
```

This diagram assumes the external service can associate an action with K and report its status. Without that capability, a backend cannot make retries safe by wishing them so; reconciliation or manual resolution may be necessary. Bind the key to the user, operation type, and parameters. A retry of K with a different amount must not silently be treated as the original request.

## Why one SQL transaction is not enough

A unique constraint on an operation key protects a local table from duplicate records. A transaction can record both the operation and an event for later delivery. But an ordinary local SQL transaction does not include a call to a remote payment service. A failure between remote success and local recording of the result leaves uncertainty.

A **transactional outbox** stores an outgoing event beside the business change in one local transaction. A separate worker reads the event and sends it onward. This helps avoid losing the event between a database and a queue, but delivery may repeat. The recipient therefore also needs an appropriate idempotency contract. A unique outbox record is not a guarantee of exactly one external effect.

For multiple related actions, study [Distributed Transactions](../../300-systems/architecture/distributed-transactions-2pc-saga.md). Compensation, such as releasing a reservation, may be a new action with its own constraints rather than a literal reversal of time. These conditions determine which tools an agent may safely use and what counts as evidence of completion.

## Retrieval must enforce permissions too

In a RAG service, permissions constrain documents, chunks, caches, search results, and logs. Filtering only before displaying an answer is too late if the model has already received another customer’s text. Derive the tenant ID from verified identity, not from an arbitrary field in the client’s request.

PostgreSQL supports row-level policies, but the connection role matters. The [PostgreSQL 18 documentation](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) states that superusers and roles with `BYPASSRLS` bypass row-level security; table owners also normally have special treatment, which `FORCE ROW LEVEL SECURITY` changes for the owner. A test under a privileged role does not establish isolation for the application. Database policy complements contract checks rather than automatically replacing them.

Caches need the same boundaries. A key containing only the question text might return to user B an answer computed from user A’s order. Include the necessary access scope, data version, and configuration in the cache key. The exact fields depend on what the cached result contains. Otherwise, a cost optimization becomes a data leak.

## Choose a stack for the work it performs

A small initial service often needs only an application, a relational database, a background worker when necessary, and observability. This is a starting architectural hypothesis, not a universal minimum. A queue becomes useful when work must outlive one HTTP request; a separate vector engine becomes useful when search requirements justify operating it.

Python is convenient when much of the work involves experimentation and Python libraries. TypeScript may reduce the gap between a web client and its backend. The JVM, Go, or another familiar stack may better suit a team’s existing infrastructure. Calling a model over HTTP does not itself require Python. Compare maintainability, libraries, typing, workload, and team skills; a language name does not establish reliability.

The same reasoning applies to hosting. A managed runtime reduces some operational work but imposes limits on time, networking, memory, and lifecycle. A container captures part of the environment, not the entire infrastructure. Kubernetes is useful when coordination and operations requirements justify it; adding AI does not create that need automatically. [Docker for Developers](../../300-systems/devops/docker-for-developers.md) and [CI/CD Pipelines](../../300-systems/devops/ci-cd-pipelines.md) explain reproducible builds and delivery independently of model logic.

## Align budgets, queues, and the interface

A token limit on one call does not limit the number of calls an agent makes. Bound the entire request: steps, tools, duration, concurrency, and expenditure. Under overload, an unbounded queue turns requests into stale work. You may reject new requests, cancel unnecessary ones, or process some asynchronously, but the interface must represent that mode accurately.

Cancellation in the browser does not guarantee cancellation of a worker or a remote call. The backend must associate the request with execution state and determine which operations can still be cancelled. Closing a tab cannot undo a completed refund. This is another reason not to infer business status from the presence of chat text.

[Observability](../../300-systems/devops/observability.md) connects events through a request identifier: queue waiting, retrieval, model calls, tool execution, and result persistence. Diagnosis needs to distinguish service latency from waiting for an execution slot. [Evaluating AI Systems](../01-foundations/ai-evaluation-foundations.md) evaluates decision quality; here, the concern is whether the promised action occurred and under which conditions.

## Check your understanding

<details>
<summary>A test calls an endpoint twice sequentially and gets one operation. Does that establish idempotency?</summary>

It checks one scenario. Also examine concurrent requests, retries after a lost response, the same key with different parameters, and a failure between an external action and its local record. The contract of the entire chain matters.

</details>

<details>
<summary>The RLS policy is correct, but the application connects as the table owner. What should you check?</summary>

Whether the policy applies to that role and whether the necessary mode is enabled. The existence of a policy in the schema does not establish protection; test the actual connection role.

</details>

<details>
<summary>Why is a shared cache for “Where is my order?” dangerous?</summary>

The same text means different things for different users. The answer depends on identity and order data. The cache must preserve those boundaries or be disabled for that result.

</details>
