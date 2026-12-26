---
title: "API Design: Contracts, Boundaries, and Communication Styles"
created: 2025-11-24
modified: 2026-10-28
type: concept
status: published
reviewed: 2026-10-28
verification_scope: "Primary specifications; local order-contract, GraphQL, and OpenAPI checks"
tags:
  - topic/architecture
  - architecture/api
  - backend/rest
  - backend/graphql
  - backend/grpc
  - type/concept
  - level/intermediate
related:
  - "microservices-vs-monolith.md"
  - "technical-debt.md"
  - "../networking/02-protocols/network-http-evolution.md"
  - "../security/auth-oauth2-oidc.md"
  - "../security/auth-api-service-patterns.md"
prerequisites:
  - "../networking/02-protocols/network-http-evolution.md"
  - "../databases/databases-transactions-acid.md"
reading_time: 27
difficulty: 5
lang: en
---

# API Design: Contracts, Boundaries, and Communication Styles

An API lets one program depend on another without depending on all of its implementation. The contract includes more than field names. It includes what an operation means, who may perform it, which effects can occur, what a timeout leaves uncertain, and which behaviors remain compatible as the service changes.

Suppose a client submits an order and loses the response. A document that only describes the request JSON cannot tell the client whether to retry. The API needs a rule for recognizing the same intended operation, a way to discover its outcome, and a limit on how long that rule holds. Those decisions matter whether the interface uses HTTP resources, GraphQL, or gRPC.

This chapter develops those shared decisions before comparing communication styles. Read [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) for methods, status codes, caching, and transport. [Databases Transactions Acid](../databases/databases-transactions-acid.md) explains why an API promise often depends on a database transaction. The technology-specific chapters are follow-up material, not prerequisites for this introduction.

## Design the boundary before choosing the notation

Start with a user-visible operation. “Create an order for these items” is a useful operation; “insert a row into the orders table” exposes a storage implementation. The first leaves room to change tables, validate inventory, or produce an asynchronous result without making the client imitate internal database logic.

Write down the operation's invariant. For example, an accepted order has a valid customer, positive quantities, and an identifier that remains stable. Then define what the client can observe: a successful creation response, a validation failure, an authorization failure, or an outcome that is still pending. A timeout is an observation about communication, not another business state such as “order rejected.”

The boundary also determines ownership. The client owns the user's intent and the decision to submit it. The service owns validation, authorization, and the durable outcome. A gateway may authenticate a request, but the service still needs resource-level authorization. A schema can validate that `quantity` is an integer; it cannot establish that the caller may order on behalf of this customer.

```mermaid
flowchart LR
    C[Client intent] --> V[Identity, validation and authorization]
    V --> T[Atomic effect and receipt]
    T --> R[Representation or typed problem]
    R --> N[Client continues or retries]
```

The order in a real implementation can vary: cheap size limits should often precede parsing, and authentication may happen before detailed validation. The diagram identifies responsibilities. It does not require exposing which validation or authorization condition failed when that would leak information about a protected resource.

A contract should survive implementation changes that do not alter its meaning. That is the practical role of information hiding. If clients depend on database column names, internal exception text, or incidental ordering, those implementation details have become part of the effective boundary even if the documentation omits them.

## Compare the communication models on actual requirements

REST is an architectural style, GraphQL is a query language and execution specification, and gRPC is an RPC framework with a defined protocol and tooling ecosystem. They are not three interchangeable wire encodings. Comparing them by a universal latency table hides the work performed by the application and the configuration used in the experiment.

| Requirement | Resource-oriented HTTP | GraphQL | gRPC |
|---|---|---|---|
| Stable operations for diverse clients | Familiar HTTP methods, status codes, and tooling can help | A shared schema supports different client selections | Generated clients suit consumers able to adopt the protocol and toolchain |
| Several clients need different related fields | Sparse fields, expansion, or client-specific aggregation are options | Client-selected nested fields are central to the model | Define response messages and operations suited to consumers |
| Streaming between services | Choose and define a suitable streaming protocol | Subscription behavior also needs a transport and lifecycle design | Unary, server-streaming, client-streaming, and bidirectional RPCs are defined patterns |
| Intermediary caching | HTTP semantics provide established mechanisms | Persisted operations, GET usage, and application caches need deliberate design | Usually handled through service/application design rather than generic HTTP response caching |
| Controlled multi-language service clients | OpenAPI-generated clients are possible | Schema-based client tooling is available | Protobuf and generated stubs are a common fit |

These are starting points for an experiment. Public GraphQL APIs can be appropriate when partners need flexible traversal. Internal HTTP APIs can be entirely suitable when their contract and operational behavior meet requirements. A mixed architecture can be useful, but it adds translation boundaries and additional contracts to maintain.

A benchmark should compare equivalent work. Keep the data returned, authentication, database operations, connection reuse, compression, deadlines, and concurrency comparable. Protobuf may reduce serialization cost or payload size for a workload; a cached HTTP response may avoid origin work altogether. Neither observation establishes that “gRPC is five to seven times faster than REST.” HTTP APIs can also use HTTP/2 or binary representations.

## Resource-oriented HTTP: stable nouns, meaningful operations

In a resource-oriented design, an order has an identifier such as `/orders/42`, and its representation describes selected state. `GET` retrieves a representation; `POST` asks a target to process supplied content; `PUT` requests creation or replacement at the target; `PATCH` applies a patch document according to its media type. HTTP methods are semantic promises, not just routing labels.

Plural nouns and consistent naming are useful conventions. They are not sufficient to establish REST, and verbs in a path do not by themselves diagnose an architectural failure. A cancellation could be represented as a cancellation resource created under an order. A deliberately command-oriented endpoint can also be honest about its semantics. Prefer a clear domain contract over forcing every business action into CRUD vocabulary.

Fielding's [REST derivation](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm) combines client–server separation, stateless interaction, caching, a uniform interface, layering, and optional code on demand. The uniform interface includes resource identification, manipulation through representations, self-descriptive messages, and hypermedia-driven application state. JSON over HTTP is not a complete definition of that style.

REST statelessness does not prohibit a database or durable order state. It concerns the interaction context required to interpret a request. Similarly, returning HTML with links and executable JavaScript is not inherently a violation of client–server separation; the Web is central to the style's motivation. [Api Rest Deep Dive](api-rest-deep-dive.md) develops these constraints and their tradeoffs.

## GraphQL: field selection does not bound the work automatically

A GraphQL schema defines types and fields. A client selects fields and supplies arguments; the execution engine validates the operation and resolves the requested data. Aliases, fragments, lists, interfaces, directives, nullability, and errors affect the result. Calling the result simply “an isomorphic subgraph of the schema” obscures those execution rules.

For example:

```graphql
query OrderSummary($id: ID!) {
  order(id: $id) {
    id
    total
    customer { displayName }
  }
}
```

This selects the visible shape. It does not say whether the server performs one join, several remote calls, or many database queries. A nested list can produce substantial backend work even when the returned JSON is small. Authorization must apply wherever protected data is resolved, including nested and indirectly reachable resources.

The N+1 problem arises when a parent list is fetched once and each child triggers another lookup. Batching can collect child keys and fetch them together. The batch function must return results in the same order and cardinality as its input keys, accounting for missing records. In PostgreSQL, passing an array to a single `IN ($1)` placeholder is not equivalent to expanding a list of SQL parameters; use a correctly typed array comparison such as `= ANY($1::bigint[])` or an appropriate query builder.

[DataLoader](https://github.com/graphql/dataloader) supplies batching and memoization, but its cache is normally scoped to a request. Reusing a loader across users can reuse data loaded under another user's permissions. Authorization scope belongs in the lookup, not in a hope that clients choose only permitted IDs. Long-lived subscription sessions also require deliberate cache lifetime and invalidation.

The [GraphQL boundary fixture](examples/graphql_boundary_contract.cjs) runs a real GraphQL execution engine with an in-memory backend. It deliberately returns backend records out of order, repeats a lookup, changes tenant, throws a nullable field error, and submits an invalid field selection. It verifies that one batch preserves key order, tenant-specific loaders remain separate, partial data can coexist with errors, and validation failures do not produce normal result data.

```sh
npm install --prefix /tmp/encyclopedia-graphql --ignore-scripts graphql@17.0.2 dataloader@2.2.3
NODE_PATH=/tmp/encyclopedia-graphql/node_modules node 300-systems/architecture/examples/graphql_boundary_contract.cjs
```

The fixture was checked with Node.js 25.4.0. It performs no model, database, or external service calls. It does not claim that DataLoader always turns any query into exactly two database requests. Scheduling, dependencies, batch limits, cache hits, and the resolver design determine the actual work.

GraphQL errors are part of the execution model. A nullable field can become `null` while sibling fields remain available; a non-null failure propagates to the nearest nullable boundary. Clients must inspect both `data` and `errors`. The [September 2025 specification](https://spec.graphql.org/September2025/) defines this behavior. The separate [GraphQL-over-HTTP draft](https://graphql.github.io/graphql-over-http/draft/) addresses HTTP mapping; not every failed field implies an HTTP `500`, and not every GraphQL response should be treated as success merely because HTTP returned `200`.

Limit work as well as bytes: pagination bounds, argument validation, breadth/depth controls, cost estimates, deadlines, and concurrency limits can all contribute. A shallow query with thousands of aliases can be expensive. A fixed depth limit alone is therefore not an adequate resource policy. Persisted operations can help controlled clients constrain the operation set, but they do not replace resource authorization.

## gRPC: explicit RPCs still cross a failure boundary

A typical gRPC service uses Protocol Buffers to define messages and operations, then generates client and server interfaces. The [core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/) describe unary calls and the three streaming forms. A generated method can look local in code while still failing because of deadlines, partial communication, server restarts, or unavailable dependencies.

```proto
syntax = "proto3";
package orders.v1;

service OrderService {
  rpc GetOrder(GetOrderRequest) returns (Order);
}
message GetOrderRequest { string id = 1; }
message Order {
  string id = 1;
  string status = 2;
}
```

This is a schema illustration, not a complete running server. Field numbers are wire identifiers, not line numbers. Do not reuse a deleted field's number for a different meaning; reserve removed numbers and relevant names. Compatibility also depends on encoding and language behavior, so an apparently safe binary change may affect JSON mapping or generated application code. The [Protocol Buffers guide](https://protobuf.dev/programming-guides/proto3/) explains those rules.

Set deadlines based on the caller's budget. If an operation has 500 milliseconds remaining, each downstream call should not receive a fresh, unrelated 500-millisecond allowance. Propagate the remaining budget using supported library mechanisms and account for local work and response delivery. [gRPC deadlines](https://grpc.io/docs/guides/deadlines/) need explicit attention; an RPC should not be allowed to wait indefinitely merely because a generated stub makes the call easy.

Cancellation is a request to stop unnecessary work, not proof that an external effect was undone. [Retry policies](https://grpc.io/docs/guides/retry/) can replay calls under specified conditions. Design state-changing methods so that the caller can reconcile uncertainty, and make configured retries part of the contract review. Streaming introduces additional questions: ordering within a stream, flow control, reconnect behavior, resumption positions, and what counts as acknowledgement.

Browser support also needs a precise product choice. Native gRPC and gRPC-Web are distinct protocols/interfaces with different supported behaviors; a compatible server or proxy is commonly part of a gRPC-Web deployment. Check the [gRPC-Web implementation documentation](https://github.com/grpc/grpc-web) for the selected mode and streaming support. A service using gRPC internally does not automatically expose every native streaming pattern to a browser.

## Responses should tell a client what it can do next

Use success responses that match the operation. A newly created resource commonly returns `201` and a `Location` identifying it. An accepted asynchronous request can return `202` with an operation resource to poll; acceptance is not completion. `204` has no response content, so clients must not require a JSON body from it.

For errors, distinguish malformed input, unavailable credentials, denied access, missing resources, conflicting state, failed preconditions, and transient service failure. `401` requires an appropriate authentication challenge. `403` means the server refuses the request and is not restricted to situations where it has positively identified the caller. A service may use `404` to avoid disclosing the existence of a forbidden resource. [HTTP semantics](https://www.rfc-editor.org/rfc/rfc9110.html) defines the status codes; the API specifies how they apply to its domain.

[Problem Details, RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html), provides a standard error representation. A fictional problem response might be:

```json
{
  "type": "https://orders.example.test/problems/stale-order",
  "title": "The order has changed",
  "status": 412,
  "detail": "Read the current order before submitting another edit.",
  "instance": "/problems/occurrence-7"
}
```

Send it with `Content-Type: application/problem+json` and the corresponding HTTP status. Clients should branch on documented problem types or stable extension codes, not parse human-readable sentences. The `type` URI identifies the problem category; `instance` identifies an occurrence. Do not expose stack traces, secrets, or entire rejected payloads just because an error format has a `detail` field.

An error representation should support recovery. A client encountering `412` can fetch the current representation and let the user reconcile a stale edit. A client encountering an ambiguous timeout after a submission needs the operation identifier and documented retry policy. An indiscriminate retry of every `5xx` can amplify load or duplicate effects.

## Pagination is a consistency contract

Offset pagination is easy to explain and can be appropriate for a small or stable result set, especially when page-number navigation is required. Its cost depends on the query plan and offset; an index does not make skipping arbitrarily many entries free. Concurrent insertion or deletion before the current offset can duplicate or omit results across pages.

Keyset pagination continues after a sort key. If the ordering is `created_at DESC, id DESC`, the continuation needs both values so that equal timestamps remain deterministic. The supporting index and filter selectivity determine performance. “Cursor pagination is always constant-time” is not a valid complexity claim.

A cursor is an opaque continuation token from the client's perspective. Base64 encoding does not encrypt it or prevent modification. Bind it to the relevant filter, ordering, scope, and version; validate it on every request. Signing can protect integrity, while encryption or server-side storage may be appropriate when the token contains sensitive state. A valid token is not an authorization grant.

Define the consistency guarantee explicitly. Does traversal see new inserts? Can updates change membership or ordering? Does the server preserve a database snapshot, use a watermark, or simply continue over current data? A frozen snapshot has operational costs and may need a bounded lifetime. [Google AIP-158](https://google.aip.dev/158) is a useful example of a documented pagination contract, not a universal requirement for every API.

## Authentication, authorization, and token format are different choices

OAuth is an authorization framework; OpenID Connect adds an authentication layer and identity assertions. An access token is not necessarily a JWT, and an ID token intended for a client should not automatically be accepted as an access token by an API. [OAuth security best current practice, RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html), and [OpenID Connect Core](https://openid.net/specs/openid-connect-core-1_0.html) define the relevant boundaries.

For an authorization-code flow, PKCE binds code redemption to a verifier held by the initiating client. Public clients cannot keep an embedded client secret confidential. PKCE is also relevant beyond public clients under current security guidance. Redirect validation, issuer checks, state/transaction binding, and the distinction between the browser-facing and token endpoints all matter. Token lifetimes are policy decisions, not universal one-hour and thirty-day constants.

A signed JWT commonly uses the compact JWS form; its payload is encoded, not encrypted. JWTs can also be encrypted, so “JWT always means three visible parts” is not a complete definition. Validate the expected token type, issuer, audience, time claims, keys, and allowed algorithm according to the deployment. Never let an untrusted token choose an arbitrary verification strategy. [RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html) explains these verification requirements.

Asymmetric signatures separate signing authority from verification capability. A service with only the public key cannot mint tokens. HMAC uses a shared secret, so every verifier holding that secret can also create signatures. That is a trust-distribution tradeoff, not proof that HS256 is intrinsically insecure or that RS256 is the only acceptable choice.

JWT-based access can be revoked through additional state and checks, such as deny lists, session state, introspection, or key-management policy. A purely offline verifier that checks only signature and expiry will not learn about a user being disabled immediately. Short lifetimes limit some exposure but do not replace a revocation design. Authorization must also evaluate the current resource and tenant, not merely trust a role string forever.

Rate limiting is another boundary. Count requests or estimated work against an authenticated identity or a carefully defined anonymous scope. Taking an arbitrary `x-api-key` string as the limit key before verifying it lets a caller manufacture new buckets. IP-based rules must account for trusted proxy configuration and shared networks. `429` and `Retry-After` can communicate backoff; RFC 6585 does not define every vendor's `RateLimit-*` header format. See [Architecture Rate Limiting](architecture-rate-limiting.md) for algorithm choices.

## Write a machine-readable description and test its meaning

The reviewed [OpenAPI specification](https://spec.openapis.org/oas/v3.2.1.html) is **3.2.1**, published September 10, 2026. The specification version and your API's `info.version` are separate identifiers. Tooling support can lag a specification, so verify the validator, generator, gateway, and documentation renderer you actually use.

The accompanying [orders contract](examples/orders.openapi.json) describes creation and pagination. It uses JSON Schema types for nullable values:

```json
{
  "type": "object",
  "required": ["next_cursor"],
  "properties": {
    "next_cursor": { "type": ["string", "null"] }
  }
}
```

Here the property must exist, and its value may be a string or `null`. Making a property nullable is different from allowing it to be omitted. The older `nullable: true` convention from OpenAPI 3.0 should not be presented as the way to express nullability in a 3.2 schema. JSON Schema `format` handling also depends on the validator and vocabulary; merely writing `format: email` is not evidence of runtime enforcement.

The [local contract lab](examples/api_contract_lab.py) implements the domain behavior underneath that design: atomic creation with a durable receipt, conditional editing, tenant filtering, and signed continuation tokens. It does not provide a deployed HTTP adapter or real authentication. The OpenAPI description documents that boundary rather than pretending a security declaration enforces itself.

```sh
python3 300-systems/architecture/examples/api_contract_lab.py
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_*.py'
```

The tests include concurrent duplicate calls, rollback before commit, replay after reopening storage, changed-payload rejection, stale updates, cursor tampering, and equal-timestamp pagination. The deeper REST chapter explains the transaction and cursor code. The separate [schema check](examples/check_orders_schema.py) validates the OpenAPI document structure and exercises its component schemas against actual lab outputs and negative examples.

A schema check is one layer of verification. Add consumer contract tests, authorization cases, race/failure cases, and operational checks at the real HTTP or RPC boundary. A generated client proves that a generator accepted a description; it does not prove that the server honors the described behavior.

## Evolve the contract without hiding the migration cost

Compatibility includes syntax and behavior. Removing a field, narrowing accepted inputs, changing nullability, changing ordering, or changing the meaning of an error can break clients. Adding a response field is often safe for tolerant readers but may break a strict decoder. Adding an enum value can break exhaustive switches. Record your compatibility policy and test representative consumers. [Google AIP-180](https://google.aip.dev/180) illustrates how detailed such a policy needs to be.

[Hyrum's Law](https://www.hyrumslaw.com/) observes that consumers eventually depend on observable behaviors beyond the documented contract. It is a reason to measure dependencies and migrate carefully, not an instruction to preserve every accident forever. Explain the old and new behavior, provide a transition path, and observe actual usage before removal.

Path, header, media-type, and query-parameter versioning each have tradeoffs. Query parameters do not inherently defeat caching; cache-key configuration determines whether they are distinguished. Header-selected representations need appropriate cache variation. Redirects are not a universal migration mechanism for state-changing requests because method, credential, and client behavior can differ.

A deprecation notice means a feature is discouraged or scheduled for change; it is not the same as a shutdown date. [RFC 9745](https://www.rfc-editor.org/rfc/rfc9745.html) defines the Deprecation header, while [RFC 8594](https://www.rfc-editor.org/rfc/rfc8594.html) defines Sunset. Pair machine-readable signals with a concrete migration guide and a policy suited to your consumers. There is no universally correct six- or twelve-month period.

To finish the design, explain a complete operation to another engineer: what the user intended, how the caller is identified, which state changes atomically, how uncertainty is reconciled, and what a client can safely depend on. Then run the failure examples. Continue with [Api Rest Deep Dive](api-rest-deep-dive.md) for the executable HTTP-resource contract, [Api Graphql Deep Dive](api-graphql-deep-dive.md) and [Api Grpc Deep Dive](api-grpc-deep-dive.md) for their execution models, and [Api Modern Patterns](api-modern-patterns.md) for webhooks, gateways, and client-specific interfaces.
