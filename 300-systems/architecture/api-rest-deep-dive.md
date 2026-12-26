---
title: "REST and HTTP Resource Contracts: State, Retries, and Evolution"
created: 2026-02-10
modified: 2026-10-28
type: deep-dive
status: published
reviewed: 2026-10-28
verification_scope: "Fielding and HTTP specifications; executable SQLite contract and schema checks"
tags:
  - topic/architecture
  - architecture/api
  - architecture/rest
  - backend/rest
  - type/deep-dive
  - level/intermediate
related:
  - "api-design.md"
  - "api-graphql-deep-dive.md"
  - "api-grpc-deep-dive.md"
  - "api-modern-patterns.md"
  - "../networking/02-protocols/network-http-evolution.md"
  - "caching-strategies.md"
  - "architecture-resilience-patterns.md"
  - "../security/security-api-protection.md"
prerequisites:
  - "api-design.md"
  - "../networking/02-protocols/network-http-evolution.md"
  - "../databases/databases-transactions-acid.md"
cs-foundations:
  - client-server
  - statelessness
  - caching
  - idempotency
  - content-negotiation
  - uniform-interface
reading_time: 30
difficulty: 6
lang: en
---

# REST and HTTP Resource Contracts: State, Retries, and Evolution

A resource-oriented API becomes useful when a client can explain what happened and what it may safely do next. Naming a route `/orders` is the easy part. The harder questions appear when two people edit the same order, a response disappears after creation, a list changes between pages, or a previously available action becomes forbidden.

This chapter follows an order through those situations. It distinguishes REST as an architectural style from the more common practice of building resource-oriented HTTP APIs. It then implements a small local contract whose effects and receipts share a database transaction. The aim is to connect protocol terms to observable behavior rather than certify a design by counting nouns in URLs.

Read [Api Design](api-design.md) for the broader choice between HTTP resources, GraphQL, and RPC. [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) provides HTTP semantics and framing. [Databases Transactions Acid](../databases/databases-transactions-acid.md) supplies the transaction concepts used in the lab. The examples are order records in a learning database; they do not send payments, contact an external service, or implement authentication.

## REST is a set of architectural constraints

Roy Fielding's [dissertation, chapter 5](https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm), derives REST by adding constraints and examining their architectural effects. The purpose is not to decree a preferred JSON format. The constraints shape how components interact and how independently they can evolve.

Client–server separation assigns different responsibilities to components. A client can present an order while the server manages its authoritative state. This does not require the server to return only raw JSON; HTML representations and browser code are compatible with the Web-oriented motivation. Changing storage behind a stable interface is an example of the separation working.

Stateless interaction requires each request to supply the information needed to understand it without relying on hidden conversational context from earlier requests. This is different from saying that the server has no state. Orders, permissions, idempotency receipts, and cached representations can all exist on the server. A request identifying an order can be understood using that resource's current state.

A server-local session that says “the next request means step three of the wizard” creates a different interaction dependency from a request explicitly naming the workflow resource and operation. A shared session store can solve a practical routing problem without automatically proving REST conformance. A JWT also does not magically remove all server dependencies: permission checks, revocation, and resource state may still require lookups. Choose session and token designs for their actual security and operational properties.

Cache constraints let a response be understood as reusable or non-reusable under defined conditions. The HTTP mapping provides explicit cache directives and also rules for implicit cacheability. There is no universal ninety-percent cache hit rate and no rule that every `GET` response is automatically reusable by every cache. Response status, fields, authorization, freshness, and cache configuration matter.

The uniform interface has four parts: identifying resources, manipulating them through representations, self-descriptive messages, and hypermedia as the engine of application state. A resource is a concept the server exposes, not necessarily a database row. `/current-exchange-rate` can identify one changing resource; `/orders/42` can expose a representation assembled from several tables.

Layering permits intermediaries with defined responsibilities. A client need not understand the origin's whole deployment topology. This is not a promise that proxies are undetectable or semantically irrelevant: a cache, gateway, or TLS terminator must preserve the contract it handles. Optional code on demand allows a server to extend a client's behavior through executable code. Its optional status is why “all six are mandatory” is an inaccurate formulation.

The Richardson maturity model is a useful descriptive ladder: a single RPC-like endpoint, distinct resources, use of HTTP methods and statuses, then hypermedia controls. It is not a complete proof of every REST constraint or a score of business suitability. An API can have links and still mishandle caching or conversational state. Conversely, a deliberately RPC-oriented service can be appropriate without pretending to be REST.

## Model resources around the domain

An order representation might contain its identifier, items, status, and selected totals. It should expose what consumers need, not every storage column or internal workflow flag. Keeping storage details private allows the implementation to add an outbox, split tables, or change indexing without requiring every client to change.

Define identifiers with a lifecycle. Can an ID be reused after deletion? Can an order move between tenants? Is a URL stable across a change in business status? A client that stores an order reference needs answers to these questions. An ID being difficult to guess is not an authorization mechanism; the server must still verify access to the identified resource.

Use collection routes for listing and creation when they fit the domain. A path such as `/customers/7/orders` can express a customer-scoped collection, but excessive nesting can tie identity to a mutable hierarchy. A separately addressable `/orders/42` may be easier to retain even if relationships change. Plural names, casing, and path depth are consistency conventions rather than protocol laws.

Business actions deserve explicit semantics. Cancelling an order is not necessarily the same as deleting its historical record. One design creates a cancellation request under `/orders/42/cancellations`; another exposes a documented command endpoint. Explain which record is created, what status changes, whether the action is reversible, and how the client discovers completion.

## Hypermedia describes available transitions

Hypermedia lets a representation identify related resources and possible next actions. A client learns an action's target from the response rather than constructing every URL from undocumented patterns. It still needs to understand link relations, representation formats, and the domain meaning of the action.

Here is an illustrative application-specific representation. The `actions` structure is a contract defined for this example, not a claim that arbitrary JSON objects automatically follow HAL or another standardized format:

```json
{
  "id": "42",
  "status": "pending",
  "links": {
    "self": "/orders/42",
    "items": "/orders/42/items"
  },
  "actions": {
    "request-cancellation": {
      "href": "/orders/42/cancellations",
      "method": "POST",
      "contentType": "application/json"
    }
  }
}
```

If the order ships, the server can stop advertising cancellation and offer a return workflow instead. This reduces duplicated navigation knowledge, but the server must still check the state and permissions when the action is submitted. A link can become stale between reading and acting. Removing a link from a response is a user-interface hint, not access control.

Hypermedia does not mean the client knows nothing in advance. It needs an entry point and shared meanings for the media type and relations. It also needs to handle unknown controls according to a compatibility policy. [Web Linking, RFC 8288](https://www.rfc-editor.org/rfc/rfc8288.html), provides the relation model for typed links; an application should explain its additional domain relations rather than assume that a URL communicates their meaning.

Pagination links are a practical place to begin. Following a server-provided next link lets the server change cursor encoding without requiring client reconstruction. That benefit is lost if clients decode the token, alter its fields, or assemble a next URL using assumptions absent from the contract.

## Methods describe intended effects

HTTP safety and idempotence concern intended semantics. Safe methods are essentially read-only in what the client requests, although a server may log access. Idempotent methods have the same intended effect when repeated as when executed once. They need not return the same bytes, status, or timestamp on every repetition. [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) defines these properties.

| Method | Intended use | Repetition and caching considerations |
|---|---|---|
| `GET` | Retrieve a selected representation | Safe and idempotent; reuse depends on cache rules |
| `HEAD` | Retrieve corresponding response metadata without content | Safe and idempotent; useful for metadata, not proof that an application operation ran |
| `POST` | Ask the target to process supplied content | Not defined as idempotent; particular operations can provide duplicate handling; caching is possible under specified conditions |
| `PUT` | Create or replace state at the target with the supplied representation | Defined as idempotent; does not mean overwriting every internal database field |
| `PATCH` | Apply a patch document | Idempotence depends on the patch semantics and operation; the protocol does not guarantee it |
| `DELETE` | Remove the association between the target resource and its current functionality | Defined as idempotent; does not prescribe physical erasure of every related record |

The mathematical expression `f(f(x)) = f(x)` helps only if `x` represents the relevant intended state. Logs may gain another entry after a repeated deletion, while the intended resource effect remains “removed.” Treating the expression as a promise of byte-identical responses leads to incorrect client expectations.

`POST` does not necessarily create a new resource on every invocation. It can perform a search too large for a convenient query string, submit a command, or process a representation. The absence of a method-level idempotence guarantee means a generic intermediary cannot assume safe replay. The application can still define a stronger rule for a particular operation.

## Partial updates require a patch format

`PATCH` is not shorthand for “send whichever JSON fields you feel like sending.” The media type defines how the document modifies the target. [RFC 5789](https://www.rfc-editor.org/rfc/rfc5789.html) requires a patch to be applied atomically: the server must not expose a partially applied result as the successful application of that patch.

[JSON Merge Patch, RFC 7396](https://www.rfc-editor.org/rfc/rfc7396.html), treats object members as updates and uses `null` to remove an existing member. Arrays are replaced as a whole. That makes it convenient for some object-shaped resources but unsuitable when setting a member to literal JSON null must be distinguishable from removing it.

```http
PATCH /orders/42 HTTP/1.1
Host: orders.example.test
Content-Type: application/merge-patch+json
If-Match: "order-42-v3"

{"note":"Leave at reception"}
```

[JSON Patch, RFC 6902](https://www.rfc-editor.org/rfc/rfc6902.html), instead defines an ordered list of operations such as `add`, `remove`, `replace`, and `test`, using JSON Pointer paths. Its media type is `application/json-patch+json`. An operation that appends to an array may have a different effect when repeated; a `test` can detect an expected value but must be evaluated within the atomic patch operation.

```json
[
  { "op": "test", "path": "/status", "value": "pending" },
  { "op": "replace", "path": "/note", "value": "Leave at reception" }
]
```

Schema validation and field authorization still apply. A patch format that can name `/owner`, `/tenant`, or `/price` must not grant an ordinary caller authority to modify those fields. Validate both the requested operation and the resulting domain state. Do not treat a generic object merge as permission to update every property present in a request.

## Conditional updates connect HTTP to database concurrency

An ETag is an opaque validator chosen by the server. It is not required to be a hash. A strong validator must distinguish changes in the selected representation that matter for strong comparison; a weak validator permits the server's defined equivalence without byte identity. Two unrelated resources having the same tag text does not make them the same resource.

`If-None-Match` is useful for retrieval validation and can produce `304` for a matching GET or HEAD. `If-Match` uses strong comparison and is useful for preventing stale writes. A weak tag is not interchangeable with a strong precondition. A timestamp with coarse resolution may fail to distinguish two rapid updates, so it is not automatically a suitable strong validator.

```mermaid
sequenceDiagram
    participant A as Editor A
    participant B as Editor B
    participant S as Order service
    A->>S: Read order
    S-->>A: Representation and ETag v1
    B->>S: Read order
    S-->>B: Representation and ETag v1
    A->>S: Edit with If-Match v1
    S-->>A: Accepted, representation now v2
    B->>S: Edit with If-Match v1
    S-->>B: 412, original edit is stale
    B->>S: Read v2 and reconcile changes
```

The comparison and update must share an atomic boundary. Reading version 1, releasing the transaction, and later writing an update leaves a race. A database can express compare-and-swap using a version predicate in the `UPDATE`, or a suitably isolated transaction can check and mutate protected state. Choose a method that preserves the invariant under concurrent writers.

The local lab uses a short SQLite `BEGIN IMMEDIATE` transaction, reads the current row, compares a strong ETag of its fixed representation, and updates the note and revision before committing. It deliberately accepts one strong tag rather than implementing the entire HTTP `If-Match` grammar. An HTTP adapter would need complete parsing, content negotiation, and status/header mapping.

If the precondition is required but missing, the application can use `428 Precondition Required`, defined in [RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html). A supplied but stale tag produces `412`. After a conflict, the client should fetch and reconcile; automatically replacing the stale tag with the newest tag and retrying the same overwrite defeats the protection.

The lab hashes canonical JSON for one fixed representation. In a real API, serialization changes, content coding, language variants, and representation projections can affect validator design. A database revision is a strong ETag only if its use preserves the strong-validator requirements for the selected representation.

## A lost response does not erase a completed effect

Imagine that the service commits an order, starts returning `201`, and the connection closes. The client cannot distinguish this from a request that never reached the service by observing the timeout alone. Sending a fresh creation request may create another order. Giving up may leave an order the user does not know exists.

An idempotency key associates retries with one intended operation. The client must retain the same key across retries of that intent and use a new key for a genuinely new intent. The server needs a documented scope, request-comparison rule, retention period, concurrency policy, and saved outcome. A key is not a password and does not replace authentication or authorization.

As checked on October 28, 2026, the [IETF Idempotency-Key document](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) is active draft **08**, updated October 22. It is not a published RFC. The draft specifies a Structured Field string, for example a quoted value:

```http
Idempotency-Key: "operation-42"
```

Existing APIs may use their own syntax and semantics. The teaching lab and its OpenAPI document use a restricted bare token and explicitly label it an application-specific contract; they do not claim conformance to the draft. A client should follow its target API's documentation rather than silently converting header formats based on a generic example.

### Store intent, effect, and outcome consistently

The lab scopes a receipt by tenant, authenticated subject, operation, and key. It normalizes a validated request into canonical JSON. A retry with the same key and equivalent field ordering returns the original response. A retry with different input fails with a documented conflict. Two different keys mean two different intents, even if their bodies happen to be identical.

The essential transaction is:

```text
BEGIN IMMEDIATE
  look up receipt for caller + operation + key
  if found: compare request and return saved outcome
  otherwise: create order and insert its receipt
COMMIT
return the creation response
```

Both the order and its receipt live in the same SQLite database. A failure before commit rolls both back. If the response disappears after commit, reopening the store and repeating the request finds the receipt. Two concurrent callers with the same scoped key serialize through the write transaction and observe one created order.

This is stronger than a short-lived Redis lock followed by an external side effect and a later receipt write. In that design, a worker can perform the effect and crash before saving the receipt. Its lock can expire, allowing another worker to repeat the effect. An atomic lock acquisition does not make the whole workflow atomic.

The lab does not solve an external payment transaction. If the effect happens at another service, coordinate through its supported operation identifiers, a durable outbox/workflow, and reconciliation. If the remote outcome is unknown, retain that uncertainty rather than declaring failure and issuing a new operation. [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) and [Ai Service Boundaries](../../400-ai-ml/05-production/ai-service-boundaries.md) explain these cross-system boundaries.

### A status code is not enough to choose a replay policy

The old rule “never save a 500 response” was unsafe. A server error can occur after an effect, before an effect, or while its outcome is uncertain. Retrying blindly based on the status alone can duplicate an operation. Decide which outcomes are authoritative and how unresolved operations are reconciled.

[Stripe's current idempotency documentation](https://docs.stripe.com/api/idempotent_requests) makes the distinction concrete. For API v1, it describes saving the status and body after execution begins, including `500` responses, while pre-execution validation/concurrency failures are handled differently. It separately describes API v2 retry behavior that can complete failed or partially failed work. Those are provider-specific contracts, not one universal cache rule.

Retention also bounds the guarantee. If a receipt is pruned and the same key later arrives, the service may treat it as a new request according to its policy. The lab retains receipts indefinitely to keep the atomicity lesson simple. A production design must define retention, storage cost, expiry behavior, and what a client should do after the retry window has passed.

A replayed creation response is historical evidence of that operation, not necessarily the current resource representation. If the order's note later changes, replaying the creation request can still return its original body and ETag. Fetch the resource to obtain its current state. The lab tests this distinction explicitly.

## Run the order contract and its failure cases

From the vault root, use Python 3.10 or newer:

```sh
python3 300-systems/architecture/examples/api_contract_lab.py
python3 -m unittest discover -s 300-systems/architecture/examples -p 'test_*.py'
```

The [implementation](examples/api_contract_lab.py) uses only the standard library and creates its demonstration database in a temporary directory. The [tests](examples/test_api_contract_lab.py) use independent temporary databases and controlled clocks. No account credentials or external effects are involved.

Expected demonstration output is:

```text
Replay returned the original order: 1
Stale update: 412 stale_representation
Current note: Gift
```

The eighteen tests cover concurrent duplicates, changed payloads, new intent keys, caller scope, invalid inputs, pre-commit failure, reopening storage, stale edits, weak/missing preconditions, tenant isolation, historical receipts, and cursor behavior. These tests check domain invariants. They do not constitute a load test, a distributed-database failover test, or a complete HTTP implementation.

`Scope` represents an already authenticated caller. The fixture enforces tenant filtering, but it does not implement login, token verification, role policy, or field-level authorization. Supplying `Scope` from an untrusted request body would destroy the intended boundary. The example keeps that assumption visible so that readers do not mistake a test fixture for a deployable authorization system.

## Pagination needs ordering, scope, and a consistency promise

The lab orders results by `created_at DESC, id DESC`. The second field breaks ties between orders created at the same timestamp. Without a deterministic total order, a cursor that remembers only a timestamp can skip or repeat records at the boundary.

Its keyset condition is:

```sql
SELECT * FROM orders
WHERE tenant = ? AND status = ? AND id <= ?
  AND (created_at, id) < (?, ?)
ORDER BY created_at DESC, id DESC
LIMIT ?;
```

All values are bound parameters. The `id <= ?` condition is an insertion watermark captured at the beginning of the traversal. The final two comparison values come from the previous page's last item. Fetching `limit + 1` rows determines whether there is another page without calculating an expensive exact total.

The supporting index begins with tenant and the sort fields. A highly selective status filter might justify a different composite index; that is a query-planning decision to measure. Keyset pagination avoids offset skipping but does not make every query constant-time or guarantee a specific microsecond latency.

The cursor contains the sort boundary, tenant, status filter, watermark, format version, and expiry. It is encoded and authenticated with HMAC. The signature protects integrity; the contents are still readable, so the token must not contain secrets merely because it looks opaque. The code compares the signature before accepting the decoded values and checks scope and expiry before querying.

Changing the tenant or filter while reusing the cursor is rejected. Changing the page size within the supported bounds is allowed. The server still applies the current tenant filter on every query; possession of a signed cursor does not grant access to another tenant. A production authorization policy must be re-evaluated as appropriate even if the cursor was issued while the caller had greater access.

The insertion watermark excludes rows with later generated IDs, including a later insert carrying an older timestamp. It does **not** freeze updates or deletions. A note edited between pages appears with its new value, and a row whose status changes may leave the selected set. The fixture tests this counterexample instead of calling its pagination a snapshot.

If an export requires a consistent point-in-time view, use a snapshot or another explicitly defined export mechanism with a bounded lifetime and recovery policy. Holding a database snapshot across a long client interaction can consume resources and delay cleanup. For some workloads, an asynchronous export resource is clearer than pretending ordinary interactive pagination supplies snapshot isolation.

## Representations, negotiation, and caching

`Accept` describes response formats a client can use; `Content-Type` describes the representation actually sent. An unsupported request media type can lead to `415`. A server unable or unwilling to provide an acceptable response representation can use `406` under its negotiation policy. These are different failures.

If a response varies based on `Accept`, relevant cache entries need to distinguish that selection, commonly through `Vary: Accept`. Other dimensions such as language or encoding also require correct handling. Avoid a shared cache key that merges representations intended for different callers or tenants.

For personalized responses, choose cache policy explicitly. `private` restricts shared caching but still allows a private cache under the rules. `no-cache` requires validation before reuse; it does not prohibit storage. `no-store` directs caches not to store the message, but it is not a general-purpose erasure or data-loss-prevention mechanism. [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html) is the authoritative reference.

Sparse fields and expansion are resource-API options for reducing over-fetching and under-fetching. A request could select a compact order projection or include a customer summary. These options need limits, authorization, and cache-key treatment. Expanding a collection can reproduce the same N+1 or unbounded-work problem often associated with GraphQL.

Exact filters and full-text search also have different meanings. A filter such as `status=draft` constrains membership; a search query can rank matches according to tokenization and relevance. Both can be implemented by a database or a dedicated search system. It is inaccurate to claim that filtering always uses an index while search necessarily requires Elasticsearch or another external engine.

## Describe the contract without confusing documentation with enforcement

The [OpenAPI document](examples/orders.openapi.json) describes the lab's creation and listing behavior as a proposed HTTP surface. It includes required inputs, bounds, nullable continuation, response types, and the application-specific idempotency header. There is no deployed HTTP server behind its `.example.test` URL.

Its companion [schema checker](examples/check_orders_schema.py) uses the official OpenAPI 3.2 document schema and separately validates the component schemas and concrete outputs with JSON Schema. This separation matters because the official document schema explicitly excludes Schema Object validation. Merely reporting that the outer OpenAPI structure is valid would leave an important gap.

Run in an isolated Python environment with `jsonschema==4.26.0`:

```sh
python3 -m venv /tmp/encyclopedia-api-schema
/tmp/encyclopedia-api-schema/bin/pip install jsonschema==4.26.0
/tmp/encyclopedia-api-schema/bin/python 300-systems/architecture/examples/check_orders_schema.py
```

The checker accepts actual order and page outputs, rejects a Boolean quantity and an extra input property, and distinguishes a missing `next_cursor` from a present `null` cursor. Its stored [official schema](../../900-system/_audits/openapi-3.2-schema-2025-09-17.json) retains the source identifier. This verifies description structure and selected value contracts, not runtime authentication, HTTP content negotiation, or full format validation.

A deployment needs tests through its actual adapter: malformed JSON, authentication challenges, content types, response headers, body-size limits, timeouts, and client-disconnect behavior. Keep those responsibilities explicit rather than calling a validated schema a production-ready service.

## Evolution is about behavior as well as field names

A compatible change preserves the documented expectations of existing consumers. Removing a field or changing a type is an obvious risk. More subtle changes include ordering, pagination consistency, error categories, defaults, token lifetime, and the interpretation of an omitted value. A new enum member can break a client that exhaustively handles the old set.

An API version can be selected through a path, header, media type, or query parameter. None is inherently “pure REST” or automatically best. The choice affects discovery, tooling, cache variation, and migration. A versioned path does not excuse breaking behavior within that version; a clean unversioned path does not make incompatible changes disappear.

For a migration, publish a before-and-after example, keep old behavior available according to the agreed policy, observe consumer usage, and provide a way to test the new contract. A deprecation warning is not proof that clients have migrated. Redirecting a write endpoint can also change credential or method behavior in some clients, so test the actual migration path.

Provider examples are useful when their scope is retained. Stripe's version and idempotency behavior should be read from its current documentation for the relevant API family. A historical header value or an old statement that every endpoint uses one pagination style is not a durable universal rule. Avoid copying a vendor's complete design when your consumers, failure model, and operations differ.

## Exercises that expose the boundaries

First, run two concurrent creations with the same caller, key, and payload. Explain why the lab produces one order. Then change only the key: two orders are correct because the contract now represents two intents. The server cannot infer that a user accidentally pressed a button twice unless the client preserves the intended operation identity.

Next, read an order twice and submit two different edits with the same original ETag. The first succeeds and the second fails. Explain why silently reading a fresh ETag and repeating the stale overwrite would reintroduce lost updates. Connect that behavior to a conditional SQL update or the lab's transaction.

For pagination, create several orders at one timestamp and walk with a page size of two. Then insert a backdated order after page one and observe that the watermark excludes it. Finally, edit an existing row before the next page and observe its new value. These three cases distinguish deterministic ordering, insertion stability, and snapshot consistency.

For hypermedia, imagine that a cancellation link was issued while an order was pending but the order shipped before the client used it. The server must reject or reinterpret the request under its current rules. The link communicates an available transition at observation time; it does not reserve that transition or override authorization.

Continue with [Database Design Optimization](../databases/database-design-optimization.md) for query planning and [Database Internals Complete](../databases/database-internals-complete.md) for the structures behind indexes. [Architecture Resilience Patterns](architecture-resilience-patterns.md) develops bounded retries and overload behavior, [Distributed Transactions 2Pc Saga](distributed-transactions-2pc-saga.md) addresses effects outside one database, and [Api Modern Patterns](api-modern-patterns.md) connects these contracts to webhooks and gateways. The next API chapters examine GraphQL execution and gRPC lifecycle in detail without assigning universal performance winners.
