---
title: "API Modern Patterns: tRPC, Webhooks, API Gateway, BFF"
created: 2026-02-10
modified: 2026-10-28
type: deep-dive
status: published
tags:
  - topic/architecture
  - architecture/api
  - architecture/patterns
  - backend/trpc
  - backend/webhooks
  - type/deep-dive
  - level/intermediate
related:
  - "api-design.md"
  - "api-rest-deep-dive.md"
  - "api-graphql-deep-dive.md"
  - "api-grpc-deep-dive.md"
  - "event-driven-architecture.md"
  - "microservices-vs-monolith.md"
  - "../networking/02-protocols/network-realtime-protocols.md"
cs-foundations:
  - type-safety
  - event-driven
  - gateway-pattern
  - client-server
  - message-signing
  - idempotency
difficulty: 5
reviewed: 2026-10-28
reading_time: 29
lang: en
---

# API patterns: typed clients, webhooks, gateways, and frontends

An online shop needs several kinds of communication. Its administrative interface calls a backend and benefits from accurate TypeScript types. A payment provider notifies the shop after a payment changes state. Mobile screens combine order and delivery information. An edge service routes public traffic and applies shared policies. These are different problems, so a single choice between REST, GraphQL, and gRPC cannot answer all of them.

This chapter follows the boundaries where those systems meet. tRPC connects a TypeScript client to typed procedures; a webhook delivers an event to a recipient's HTTP endpoint; a gateway controls access and routing; a backend for frontend, or BFF, assembles capabilities for a particular user experience. SOAP and JSON:API address message and representation contracts. The patterns can coexist, but each additional boundary needs an owner, a failure model, and a reason to exist.

Start with [Api Design](api-design.md) and [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) for contracts and HTTP behavior. [Api Rest Deep Dive](api-rest-deep-dive.md), [Api Graphql Deep Dive](api-graphql-deep-dive.md), and [Api Grpc Deep Dive](api-grpc-deep-dive.md) provide the protocol comparisons. Basic TypeScript helps with the first laboratory; Python and SQL help with the durable-webhook laboratory. Both examples are local and runnable. The current library and provider-documentation checks are dated 2026-10-28.

## Identify which responsibility is changing

| Pattern | Responsibility it adds | Guarantee it does not supply |
|---|---|---|
| tRPC | Inferred procedure input/output types across a TypeScript client/server boundary | Runtime correctness, authorization, or compatibility with every deployed client |
| Webhook | Event delivery through an HTTP callback | Immediate, ordered, or exactly-once business processing |
| API gateway | Routing and selected shared edge policies | Automatic request aggregation or permission checks for every domain object |
| BFF | An API shaped around a frontend's workflow and ownership | A replacement for shared business invariants |
| JSON:API | A defined JSON representation and processing contract | A database schema or universal pagination strategy |
| SOAP | An extensible XML messaging framework | Automatic distributed transactions or security simply from using XML |

A diagram with three clients and four services has twelve possible direct connections. Adding a gateway can reduce the addresses clients need to know, but it does not erase the underlying dependencies. If a screen needs four services, the gateway or BFF still depends on four services. Moving those calls changes where coordination happens, not whether it is necessary.

Likewise, “push” needs a precise meaning. A webhook provider initiates an HTTP request to the recipient. An SSE client opens a connection first; the server then streams events over that connection. A GraphQL or tRPC subscription can use such a transport. These mechanisms all deliver updates, yet their connection ownership, reachability, and recovery requirements differ.

## What tRPC shares across the boundary

A TypeScript function's return type can guide its caller within one program. Across an HTTP boundary, a plain `fetch()` response does not carry that static relationship by itself. tRPC derives a router type from server procedures and lets a client import that type. The compiler can then reject an invalid procedure name, argument type, or use of a field that the declared output does not expose.

The important distinction is between sharing a type and shipping server code. `import type { AppRouter }` is erased when TypeScript emits JavaScript. It does not import the database connection into the browser. The client still contains a runtime library that builds requests, serializes data, handles responses, and reports errors. The server still routes requests, parses inputs, executes middleware, and invokes procedures. “No API code generation” does not mean “no runtime overhead,” “no compiler,” or “no validation.” The [tRPC quickstart](https://trpc.io/docs/quickstart) and [client setup guide](https://trpc.io/docs/client/vanilla/setup) show this separation.

The executable example defines an authenticated procedure and then adds input and output parsers:

```typescript
export const appRouter = t.router({
  account: authenticated
    .input(z.object({ id: z.number().int().positive() }))
    .output(z.object({ id: z.number().int(), name: z.string() }))
    .query(({ input, ctx }) => {
      const row = accounts.find(
        x => x.id === input.id && x.tenant === ctx.tenant
      );
      if (!row) throw new TRPCError({ code: 'NOT_FOUND' });
      return row;
    }),
});
export type AppRouter = typeof appRouter;
```

This excerpt depends on the definitions in the complete [router](examples/trpc-lab/router.ts). Its input parser rejects invalid HTTP input even when the caller bypasses TypeScript. The tenant predicate protects the lookup even when an authenticated user knows another account's identifier. The output parser exposes only the declared public fields; the fixture's internal note never reaches the client. These are three different checks, and none can stand in for the others.

Input and output parsers are explicit choices in the router. Type inference alone does not validate arbitrary runtime output. The lab includes a deliberately broken procedure whose dynamic value escapes static checking through `any`; an output parser rejects it when the call actually runs. The [validator documentation](https://trpc.io/docs/server/validators) describes these parsing boundaries. For real application code, prefer a deliberate public return object as well as a schema, so a later change to parser configuration cannot casually expose a database row.

The context must come from trusted server-side authentication. A client-provided `tenant` header is not a verified identity merely because its TypeScript type is `string`. The lab maps fixed local fixture credentials to tenants; a production adapter must validate its session or token and establish the corresponding identity before procedure execution. Object-level permissions still belong in the operation or domain access layer.

## Type safety has a deployment boundary

Suppose the frontend compiles against router version A, which returns `name`, but the server deploys version B and renames it to `displayName`. The old JavaScript already running in a browser does not get recompiled when the server deploys. It can still fail at runtime. A monorepo makes coordinated changes easier to see, but users with cached assets or long-running sessions remain part of the compatibility problem.

Use additive changes, staged migrations, compatibility checks, and a supported-client policy. Shared types are development feedback, not a substitute for release engineering. Type assertions, `any`, untyped consumers, serialization changes, and database values can also cross the static boundary. A type-safe call can return a permission error, exceed a deadline, or lose its connection just like another HTTP request.

tRPC is useful when the consumer and server can share TypeScript contracts and their owners can coordinate evolution. They need not be one team or one repository; a versioned contract package is another option. If independent consumers use several languages, a language-neutral contract and generated clients may be easier to distribute and support. A public endpoint is not intrinsically incompatible with tRPC, but its consumer tooling and compatibility obligations deserve an explicit design rather than a claim that every public API must use one protocol.

Queries, mutations, and subscriptions describe procedure roles. Batching can reduce transport round trips, but several procedures in one HTTP request do not become one database transaction. Current tRPC subscription guidance uses asynchronous iterators and supports WebSocket or SSE transport through appropriate links. Authentication, cancellation, replay, and bounded queues remain necessary; the [subscription guide](https://trpc.io/docs/server/subscriptions) explains cancellation signals and tracked event identifiers. The local lab exercises unary HTTP calls, not subscription delivery.

## Run a typed client against a real local server

The [tRPC lab directory](examples/trpc-lab/package.json) contains a router, a client, an HTTP check, a compiler configuration, and a dependency lock. It pins tRPC 11.19.0, Zod 4.6.7, TypeScript 7.0.2, and Node type declarations 25.9.9. Verification used Node 25.4.0. Run it in a disposable directory to keep generated files out of the vault:

```bash
mkdir -p /tmp/tech-trpc-learning
cp 300-systems/architecture/examples/trpc-lab/* /tmp/tech-trpc-learning/
cd /tmp/tech-trpc-learning
npm ci --ignore-scripts
npm run check
```

The compiler checks two deliberately invalid operations using `@ts-expect-error`: passing a string where the procedure requires a number, and reading the private note from the public result. That directive itself causes an error if the expected type error disappears, so accidentally weakening the contract does not silently make the check pass. The invalid operations are compiled but never invoked.

Seven runtime checks then use an actual loopback HTTP server. They cover the public output, missing authentication, cross-tenant access, an untyped malformed HTTP request, a missing procedure, invalid dynamic output, and the absence of a runtime router import in emitted client JavaScript. The fixture closes its server afterward. It does not establish production session security, TLS, browser bundling behavior, database performance, or compatibility with an older deployed application.

Try changing the input schema to accept strings and predict which compiler check fails. Then remove the tenant predicate and observe which HTTP check fails. The first experiment concerns the declared contract; the second concerns authorization that a well-typed caller must still obey.

## A webhook transfers responsibility in stages

A webhook is an event notification delivered to a configured HTTP endpoint. It can avoid repeated polling when changes are infrequent, but it does not promise zero latency or eliminate reconciliation. A delayed or missing notification may require the recipient to query an authoritative API, fetch retained events, or compare state periodically.

Separate four moments: the provider creates an event, a delivery attempt reaches the receiver, the receiver durably accepts responsibility, and a worker applies the business effect. An HTTP success response normally acknowledges the delivery attempt. It does not necessarily mean the invoice, entitlement, or internal projection has already been updated.

This creates a critical ordering rule: **persist a recoverable receipt before acknowledging delivery**. If the handler sends `200` and only afterward tries to enqueue work, a process crash between those steps loses the event while the provider believes it was accepted. Waiting for all expensive business processing before replying creates the opposite problem: slow work can exceed the provider's timeout and provoke duplicate deliveries.

```mermaid
sequenceDiagram
  participant P as Provider
  participant H as HTTP receiver
  participant D as Durable inbox
  participant W as Worker
  P->>H: Event bytes and delivery signature
  H->>H: Verify envelope and raw body
  H->>D: Commit receipt with scoped event ID
  D-->>H: Durable receipt
  H-->>P: Successful acknowledgement
  W->>D: Read pending event
  W->>D: Commit local effect and completion together
  Note over P,D: A lost acknowledgement may cause a duplicate delivery
```

The durable inbox can be a database table polled by workers. If the architecture also needs a message broker, an inbox or transactional outbox can bridge the database-to-broker handoff without an unsafe dual write. The sender has a similar problem: committing a business change and then crashing before sending its webhook. An outbox row committed with the sender's change allows a separate delivery worker to retry. [Databases Transactions Acid](../databases/databases-transactions-acid.md) and [Event Driven Architecture](event-driven-architecture.md) explain the transaction boundaries behind these patterns.

## Verify bytes, identity, and freshness separately

TLS protects transport, while a webhook signature authenticates the signed message according to the provider's scheme. HMAC uses a shared secret; it proves possession of that secret, not public authorship or non-repudiation. Both parties holding the secret can compute the same MAC. A signature also does not encrypt the payload, so avoid sending unnecessary sensitive data and protect stored receipts.

Verify the exact raw body bytes before middleware normalizes JSON or changes encoding. The JSON documents `{"amount":1}` and `{"amount": 1}` have the same parsed value but different bytes. A signature over one should not validate the other. Use the provider's maintained verification library when available; header syntax, signing input, algorithm, timestamps, and key rotation are provider-specific.

The [Standard Webhooks specification](https://github.com/standard-webhooks/standard-webhooks/blob/main/spec/standard-webhooks.md) defines a shared envelope with an identifier, delivery timestamp, and signature list. Its symmetric scheme signs the identifier, timestamp, and payload together. Stripe and GitHub have their own documented schemes. A generic function named `verifyStripeWebhook` is misleading unless it correctly implements Stripe's current format, key handling, and error cases.

For a signed timestamp, check a bounded age and permitted clock skew. The lab permits a delivery up to five minutes old or thirty seconds in the future; those are explicit teaching policies, not universal provider defaults. Reject malformed timestamps, invalid encodings, unsupported signature versions, and wrong-length MACs. Compare MAC bytes with a constant-time comparison primitive. A malformed signature should produce a controlled rejection, not an unhandled buffer-length exception.

Freshness and deduplication solve different problems. A captured valid request replayed within the accepted time window still has a valid signature. A legitimate retry can arrive later with a new delivery timestamp but the same event identifier. Keep the event receipt for the provider's possible retry/redelivery horizon and the business operation's recovery needs; deleting it after five minutes simply because the signature tolerance is five minutes is unsafe reasoning.

Bind verification keys to the configured endpoint or account. Never accept a public key or tenant identifier supplied only by the untrusted request as proof of authority. During secret rotation, accept the intended overlap of old and new keys and then retire the old key on a defined schedule. The lab tests overlap with trusted configured keys and rejects a valid signature made with another endpoint's key.

## Make duplicate handling atomic

A naive worker first asks whether an event was processed and then applies the change. Two workers can both observe “not processed” before either writes a marker, producing duplicate effects. Another worker can apply the effect and crash before recording completion, causing the retry to apply it again. A marker and an effect in separate transactions do not prevent either failure.

For local database effects, put the effect and completion marker in one transaction. A uniqueness constraint on the scoped receipt prevents duplicate acceptance; a worker's transaction controls application. Scope matters because independent provider accounts or endpoints may use overlapping identifiers. The lab's primary key is `(endpoint, event_id)`, and its trusted endpoint configuration supplies the tenant. An arbitrary `tenant` field in JSON cannot redirect the effect.

A repeated identifier with different authenticated content is a conflict, not an ordinary duplicate. Retaining a digest allows the receiver to distinguish them. Conversely, two different event identifiers can describe the same business transition, so event-ID deduplication alone may be insufficient. An operation identifier, unique business key, or resource revision can provide the second boundary when the provider's contract supports it.

External effects remain outside the local transaction. Sending email, charging a provider, or calling a remote agent tool and then setting a database marker can still leave an uncertain outcome after a crash. Use the external system's idempotency contract and a recoverable workflow. The local inbox example does not establish exactly-once execution across systems; [Api Design](api-design.md) and [Api Grpc Deep Dive](api-grpc-deep-dive.md) show why a lost reply can coexist with a completed effect.

## Ordering requires a domain model

A delivery timestamp is not necessarily the resource's version. It can reflect a retry rather than the original change, and different clocks or pipelines can make timestamps difficult to compare. Sorting received events by time cannot recover an event that has not arrived yet, nor can it infer which state supersedes which.

The inbox lab uses **full snapshots with monotonic per-order revisions**. Revision 3 replaces revision 1 even if revision 1 arrives later. A gap is acceptable because revision 3 contains the complete state needed by this projection. Two events with the same revision and the same state are harmless; different states at the same revision are quarantined as a conflict. This is an explicit invented provider contract for learning, not a claim that all webhook providers supply such revisions.

A delta event is different. If event 3 means “add another item,” skipping event 2 can corrupt the result. A delta consumer may need sequence-gap detection, retained replay, or a fresh authoritative snapshot. A thin notification that carries only a resource identifier can prompt a fetch of current state, but that fetch observes the resource at fetch time, not necessarily the historical state when the event was created.

Providers vary in payload and retry policy. [Stripe's webhook documentation](https://docs.stripe.com/webhooks) distinguishes snapshot and thin events, warns about ordering and duplicates, and describes live-mode retries over up to three days with exponential backoff. It does not support a universal fixed count of eight attempts. [GitHub's delivery documentation](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries) states that failed deliveries are not automatically redelivered; recovery can require manual or scheduled redelivery. Its current documentation treats a response taking longer than ten seconds as a delivery failure. These are provider-specific dated facts, not a portable webhook protocol.

## Run the durable-inbox laboratory

[webhook_inbox_lab.py](examples/webhook_inbox_lab.py) implements receipt acceptance and worker processing with SQLite. Its HMAC envelope is a bounded teaching contract inspired by Standard Webhooks; it is not a Stripe/GitHub adapter or complete protocol-conformance implementation. Its durable inbox and order projection use local transactions, and the connection is closed after each operation.

The essential sequence is visible in the two functions:

```python
# Complete implementations are in webhook_inbox_lab.py.
accept(database, trusted_endpoint, event_id, timestamp, signatures, raw_body, now)
# Only after accept returns may the HTTP adapter acknowledge the delivery.

process_one(database)
# Applies a local effect and records completion in the same transaction.
```

The [twenty tests](examples/test_webhook_inbox_lab.py) use temporary databases, signed fixtures, and two concurrent callers where races matter. They verify receipt persistence across connection reopening, failure before acceptance commits, duplicate and changed-content delivery, raw-byte tampering, stale/future timestamps, malformed signatures, key rotation, endpoint isolation, trusted tenant scope, concurrent acceptance and processing, rollback between effect and completion, reordered revisions, and quarantine of unsupported or conflicting events.

Run from the vault root:

```bash
python3 -m unittest discover \
  -s 300-systems/architecture/examples \
  -p 'test_webhook_inbox_lab.py' -v
```

A simulated failure after changing an order rolls back both that change and its completion marker; another worker can then apply the pending event. An unsupported event is retained with a failed state instead of blocking every valid event behind it. A production receiver needs an authenticated operational path for inspecting, correcting, and replaying quarantined events, with an audit trail and a clear retention policy. The lab deliberately performs no external business effect.

SQLite serializes writers in this design. That makes the concurrency rule easy to inspect, but it is not a throughput claim for a large deployment. A production queue worker may use row locking, leases, partitioning, or broker delivery controls. Those mechanisms must preserve the same invariant while allowing parallelism: a failed attempt must not leave an unrecorded partial local effect or silently lose the receipt.

## Monitor accepted work, not just HTTP success

A webhook endpoint returning `2xx` can look healthy while its queue stops draining. Monitor acceptance failures separately from processing failures, and track the age of the oldest pending event, delivery lag, processing duration, retry pressure, and quarantined-event count. A queue of five thousand tiny events may be normal for one workload and catastrophic for another; alert against an agreed completion objective and drain capacity instead of a universal threshold.

Measure reconciliation as well. If a provider stops delivering events entirely, an empty queue is not evidence that the system is current. Compare expected changes or periodic authoritative state, and record whether a recovered event came from normal delivery, replay, or reconciliation. Retain enough event identity and correlation information to investigate without logging secrets or unrestricted payloads.

For systems that send webhooks to customer-configured URLs, destination validation is a separate security boundary. Such a URL can otherwise become a route to private network services. Scheme restrictions, redirect handling, DNS resolution/revalidation, and enforced egress policy must agree; checking a hostname string once is insufficient. The [OWASP SSRF prevention guidance](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) explains why address validation and network restrictions need to work together.

## Give the gateway a limited, explicit job

A gateway can terminate TLS, route by host or path, authenticate callers, impose request limits, and attach observability context. Some products also provide transformations, caching, API management, and developer-facing tooling. A reverse proxy can implement many of these same capabilities; the labels describe responsibilities and product packaging, not a universal sharp boundary between two mutually exclusive architectures.

Routing does not aggregate by itself. Four frontend calls routed through one address are still four calls unless an aggregation operation explicitly combines them. Likewise, a gateway authenticating a token does not prove that the caller may read order 123. The service that knows the order's tenant and access rules must enforce that policy, or consume an equivalently trustworthy authorization decision with the required scope.

Define the trust boundary for forwarded identity. Strip or replace client-supplied identity headers, protect the gateway-to-service connection, and ensure clients cannot bypass the gateway's policy through a second route. Propagate deadlines and correlation identifiers deliberately. CORS controls browser access behavior; it is not authentication and does not stop non-browser clients from sending requests.

Central policy has operational costs. A gateway can become a bottleneck or common failure point, so deployment, capacity, rollback, and configuration validation matter. Retries at the gateway can multiply retries already present in clients and services. Cache keys must preserve identity and representation distinctions. Test path rewriting, body limits, headers, streaming, and errors through the actual configured data plane rather than relying on a diagram or successful health check.

Kubernetes Gateway API is a configuration API with resources such as `GatewayClass`, `Gateway`, `HTTPRoute`, and `GRPCRoute`; it is not a proxy process that starts handling traffic simply because YAML exists. A selected implementation reconciles those resources and supplies supported behavior. The [project introduction](https://gateway-api.sigs.k8s.io/docs/introduction/) also covers both ingress and service-mesh routing, so a rigid “gateway always north–south, mesh always east–west” rule oversimplifies current capabilities. Check implementation conformance and the features your route actually needs.

Choose a gateway by the boundary you must operate: supported protocols and streaming, identity integration, route policy, observability, configuration ownership, failover, and total operational cost. Benchmark it with the intended request mix. Unqualified rankings or a list of vendor names cannot establish which product meets those requirements.

## Build a BFF around a user experience

A BFF owns a frontend-oriented API. A delivery screen may need the customer's address, the order summary, and a shipment estimate in one response. An administrative table may need searchable rows and pagination instead. A BFF can translate and aggregate those capabilities while allowing the frontend team to evolve its presentation independently.

The boundary is the user experience and ownership, not automatically one process for every operating system. Web and mobile clients with nearly identical needs may share a backend successfully. Different experiences on the same platform may benefit from separate boundaries. Sam Newman's [original BFF article, published in 2015](https://samnewman.io/patterns/architectural/bff/), discusses how many backends to create, downstream aggregation, duplication, and team autonomy. The pattern does not require microservices; a BFF can also adapt a modular backend.

Presentation logic belongs naturally in this layer: selecting fields, combining calls, mapping domain errors into screen states, and choosing pagination appropriate to an interaction. Shared invariants such as inventory reservation or payment authorization should have a clear domain owner. Duplicating those rules in mobile and web BFFs makes inconsistent outcomes likely. Some duplicated presentation code may be less costly than a shared abstraction that forces every frontend release to coordinate with every other team.

GraphQL and BFF are not competing categories. GraphQL can be the API exposed by a BFF, or its flexible selections can reduce the need for separate frontend-specific endpoints. It does not automatically solve differences in authorization, ownership, workflow orchestration, or release cadence. tRPC can similarly connect a TypeScript frontend to its BFF. Decide which responsibility is needed before choosing the protocol used to expose it.

## Aggregation must define partial failure

```mermaid
flowchart LR
  A[Screen request] --> B[Authenticated BFF]
  B --> C[Required order]
  B --> D[Optional recommendations]
  C --> E[Assemble screen]
  D -. explicit availability .-> E
  C -. failure .-> F[Fail the screen request]
```

Assume a screen depends on profile data taking 80 ms, orders taking 120 ms, and recommendations taking 200 ms. Under a simplified model, sequential calls take `80 + 120 + 200 = 400 ms`; independent parallel calls take approximately `max(80, 120, 200) = 200 ms`, plus overhead. Parallelism reduces the critical path, but still performs all three calls and can increase simultaneous load on dependencies. These are illustrative calculations, not measured service benchmarks.

If every dependency must succeed, adding dependencies can reduce overall availability. Under the deliberately strong assumption that three services fail independently and each succeeds with probability 0.999, all three succeed with probability `0.999³ = 0.997002999`. Real dependencies often share infrastructure and correlated failures, so that multiplication is an explanation of fan-out sensitivity, not an availability forecast.

Define which data is required and which is optional. The delivery screen may be unusable without its order, while recommendations can be omitted. An optional section should report whether it is empty, unavailable, or stale; these states have different meanings. For example, `"recommendations": {"state":"unavailable"}` must not be disguised as an empty list that tells the user no recommendations exist. Required-data failure should produce an appropriate failed response, not a plausible-looking screen assembled from unrelated stale fragments.

Carry one request budget through downstream calls, reserve time for response work, and cancel optional work when it no longer helps the caller. Bound concurrent fan-out so a popular screen does not become an unbounded load multiplier. If using cached fallback, preserve the identity scope and expose freshness where the user needs it. The [gateway aggregation guidance](https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-aggregation) discusses partial responses, timeouts, cached fallback, and tracing; these decisions apply whether aggregation sits in a dedicated BFF or another service.

Test the response when each dependency is slow, fails, returns unauthorized data, or changes its representation. Also test cancellation through the real adapter. A unit test of a formatting function cannot establish that the deployed gateway propagates deadlines or terminates downstream work.

## Recognize SOAP without reducing it to a stereotype

SOAP defines an XML messaging framework with envelopes, headers, body content, and fault processing. SOAP 1.2 supports protocol bindings; it is not defined as “exactly one POST endpoint.” WSDL describes service contracts in many SOAP systems, while WS-* specifications add particular capabilities. These are related standards, not guarantees automatically obtained by wrapping XML in an envelope. The [W3C SOAP 1.2 specification](https://www.w3.org/TR/soap12-part1/) is the reference for the messaging model.

A minimal SOAP 1.2 envelope is well-formed XML with declared namespaces:

```xml
<env:Envelope xmlns:env="http://www.w3.org/2003/05/soap-envelope"
              xmlns:usr="https://example.test/users">
  <env:Body>
    <usr:GetUser>
      <usr:UserId>123</usr:UserId>
    </usr:GetUser>
  </env:Body>
</env:Envelope>
```

This illustrates names and structure only. It is not a complete authenticated service call: a real integration needs the correct binding, contract, content type, action semantics, and credentials. The XML parser check confirms well-formedness, not WSDL conformance or interoperability. SOAP 1.1 and 1.2 envelope namespaces are different, so substituting one without checking the service contract can fail.

Existing partner and enterprise integrations can make SOAP the required interface. Use a maintained client implementation and the actual contract rather than hand-building security headers or parsing arbitrary XML without resource controls. Avoid claiming that SOAP is universally dead, that REST implies JSON, or that HTTP authentication replaces every WS-* capability. Also distinguish a domain's message standards from its transport: HL7 v2 is not a synonym for SOAP.

## Use JSON:API as a representation contract

JSON:API standardizes resource objects, relationships, errors, links, inclusion, and other processing rules under the `application/vnd.api+json` media type. It is one choice for a resource API; an arbitrary JSON document does not become JSON:API merely because the endpoint is called REST. The [JSON:API 1.1 specification](https://jsonapi.org/format/1.1/) defines the exact contract.

This compound document connects an article to its author:

```json
{
  "data": {
    "type": "articles",
    "id": "1",
    "attributes": {"title": "API boundaries"},
    "relationships": {
      "author": {"data": {"type": "people", "id": "42"}}
    }
  },
  "included": [
    {
      "type": "people",
      "id": "42",
      "attributes": {"name": "Ada"}
    }
  ]
}
```

`type` and `id` identify resources, while relationship linkage connects the primary data to an included resource. Compound documents require linkage according to the specification, with a defined exception involving sparse fieldsets. Including arbitrary unrelated objects is not simply a convenient optimization permitted by the format.

A request can use sparse fieldsets to limit attributes and `include` to request related resources according to the server's supported contract. These features do not remove authorization or backend N+1 queries. The representation describes which information the client receives; an efficient query plan and a safe data-access layer still need implementation.

JSON:API reserves conventions for pagination, including the `page` query-parameter family, but does not choose offset versus cursor pagination for every server. The consistency and ordering questions from [Api Rest Deep Dive](api-rest-deep-dive.md) remain. Its standardized representation can reduce custom client conventions when the ecosystem supports it; for a small API, that machinery may cost more than it saves. Compare the total client/server work rather than labeling extra JSON fields either inherently good or inherently bad.

## Work through the decision as a system

For the shop, a coherent design might expose a resource API to partners, use tRPC for an internally owned TypeScript administration interface, accept provider webhooks through a durable inbox, and serve a delivery screen through a BFF. A gateway could manage the shared public entry point. That is an example of responsibilities fitting together, not a checklist requiring every application to deploy five technologies.

Begin with one workflow and write its failure cases. Ask what happens when the response is lost, a client is old, an event arrives twice, a dependency is slow, or a caller changes an identifier. Choose the smallest arrangement that makes those outcomes explicit and observable. [Microservices Vs Monolith](microservices-vs-monolith.md) helps decide when another deployed service is justified; [Event Driven Architecture](event-driven-architecture.md) develops outboxes, brokers, replay, and projections beyond the HTTP callback boundary.

<details>
<summary>A webhook has a valid signature and a recent timestamp. Can processing it still duplicate a charge?</summary>

Yes. The same signed request can be replayed within the window, a provider can retry it, or separate events can describe the same business action. Durable scoped receipts and the business operation's idempotency contract address those different cases.

</details>

<details>
<summary>The receiver saved an event but its acknowledgement was lost. What should a retry do?</summary>

Find the existing receipt, confirm that its scope and content match, and acknowledge without creating a second processing obligation. The worker must also protect its effect/completion transaction.

</details>

<details>
<summary>Why is revision-based snapshot processing unsuitable for every event stream?</summary>

A newer complete snapshot can supersede an older one. A delta may depend on every preceding change, so skipping a revision can lose information. The provider's event contract determines the recovery strategy.

</details>

<details>
<summary>Does a successful tRPC compilation prove that a deployed client can read another tenant's data safely?</summary>

Compilation checks declared shapes, not permissions. The server must establish trusted identity and enforce object-level access. The lab demonstrates this with a well-typed but unauthorized account lookup.

</details>

<details>
<summary>A gateway is present, but the mobile screen still makes four requests. Is that inconsistent?</summary>

No. Routing and aggregation are separate responsibilities. Introduce an aggregate operation only when its latency, failure behavior, ownership, and maintenance costs justify it.

</details>

## Sources and verified scope

Primary references are linked with the explanations they support: tRPC's maintained documentation, provider webhook contracts, Standard Webhooks, Sam Newman's original BFF article, Kubernetes Gateway API, W3C SOAP, and JSON:API. The two laboratories verify their stated local contracts; XML and JSON examples receive format checks separately. No provider account, paid model, deployed gateway, remote business effect, or universal performance benchmark was used. Follow [Databases Transactions Acid](../databases/databases-transactions-acid.md) for the local atomicity foundations and [Event Driven Architecture](event-driven-architecture.md) for the next distributed-delivery layer.
