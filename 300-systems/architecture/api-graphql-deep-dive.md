---
title: "GraphQL: schema-first API design"
created: 2026-02-10
modified: 2026-10-28
type: deep-dive
status: published
tags:
  - topic/architecture
  - architecture/api
  - architecture/graphql
  - backend/graphql
  - type/deep-dive
  - level/intermediate
related:
  - "api-design.md"
  - "api-rest-deep-dive.md"
  - "api-grpc-deep-dive.md"
  - "api-modern-patterns.md"
  - "../networking/02-protocols/network-http-evolution.md"
  - "../networking/02-protocols/network-realtime-protocols.md"
  - "caching-strategies.md"
cs-foundations:
  - type-system
  - graph-theory
  - query-optimization
  - caching
  - compiler-theory
  - schema-validation
difficulty: 6
reviewed: 2026-10-28
reading_time: 24
lang: en
---

# GraphQL: from a typed query to a running system

A product page needs a title, a price, three reviews, and each reviewer's display name. A mobile card needs only the title and price. GraphQL lets both clients describe those selections against one typed API. The server decides how to obtain the selected data: a database join, several service calls, a cache, or a combination. The client chooses the shape of its result; it does not receive direct control over SQL or permission to read every field.

This distinction explains both the attraction and the engineering cost. A query can reduce client round trips, yet cause hundreds of backend calls. A schema can reject an unknown field before execution, yet a valid field can fail while reading a database. To operate GraphQL well, follow a request all the way from its document to its data sources and back to the client's cache.

Start with [Api Design](api-design.md) for contracts, authorization, pagination, and protocol selection. [Api Rest Deep Dive](api-rest-deep-dive.md) supplies the HTTP comparison. You need basic functions, JSON, and asynchronous programming for the first half; database access and service boundaries become useful in the sections on batching and federation. The running examples use GraphQL.js 17.0.2 and DataLoader 2.2.3, checked on 2026-10-28. The language reference is the [September 2025 GraphQL specification](https://spec.graphql.org/September2025/); HTTP mapping and streaming protocols have separate specifications.

## Design a graph people can use

GraphQL is a language, type system, and execution model. It is not a database, storage model, or particular server product. A schema models capabilities that clients may request. Exposing every database column makes migrations and permissions part of the public contract; a domain-oriented schema can keep a stable `Product` while the server changes its tables.

Here is a complete small schema in the Schema Definition Language, or SDL:

```graphql
schema { query: Query, mutation: Mutation }

enum ReviewState { PENDING PUBLISHED REJECTED }
interface Node { id: ID! }

type Product implements Node {
  id: ID!
  title: String!
  priceMinor: Int!
  reviews(first: Int! = 3): [Review!]!
}
type Review implements Node {
  id: ID!
  text: String!
  state: ReviewState!
  author: User!
}
type User implements Node { id: ID!, displayName: String! }
union SearchResult = Product | User

input RenameProductInput { id: ID!, title: String! }
type Query {
  product(id: ID!): Product
  search(text: String!, first: Int! = 10): [SearchResult!]!
}
type Mutation { renameProduct(input: RenameProductInput!): Product }
```

`Query` exposes reads, while `Mutation` names operations with effects. Objects group fields; an interface specifies fields shared by implementing types. A union permits several object types without requiring common fields. Input objects describe argument structure and cannot be substituted with output object types. Enums limit the vocabulary without relying on arbitrary strings.

The built-in scalars are `Int`, `Float`, `String`, `Boolean`, and `ID`. `Int` is a signed 32-bit integer, so an amount in minor currency units needs a documented currency and range; large financial values may require a custom representation. `ID` communicates identity and serializes as a string. It does not make an identifier secret or authorize access. A declaration such as `scalar DateTime` adds a name, but its parser and serializer still need a specified format and implementation.

A query names fields and arguments:

```graphql
query ProductCard($id: ID!) {
  card: product(id: $id) {
    id
    title
    priceMinor
    reviews(first: 3) {
      text
      author { displayName }
    }
  }
}
```

The variables might be `{"id":"p-17"}`. The alias `card` becomes the response key instead of `product`. Reusable fragments express selections; inline fragments select fields for a particular member of a union. For example, a search result can request `__typename` and use `... on Product { title }` or `... on User { displayName }`. Fragments organize a document; they do not create a new authorization boundary.

SDL-first development is one way to define the schema. Code-first libraries construct the same kind of schema from program definitions. The choice affects the development workflow, not the requirement to validate and execute against a coherent type system. Generated client types improve tooling, but they do not remove the possibility of network failures, stale clients, or partial results.

## Follow the execution boundary

A server parses the document into an abstract syntax tree, validates it against the schema, chooses the requested operation, and coerces variables. Validation rejects an unknown field, incompatible selection, or invalid fragment relationship. Variable coercion separately rejects a missing required variable or incompatible value. Only then should execution call resolvers. A parser accepting a document says nothing about whether that document is valid for this schema.

```mermaid
flowchart LR
  A[Document and variables] --> B[Parse and validate]
  B --> C[Coerce variables]
  C --> D[Execute authorized resolvers]
  D --> E[Complete typed values]
  E --> F[Data and errors]
  B --> G[Request errors]
  C --> G
  D -. failure .-> E
```

Each field resolver receives the parent value, field arguments, request context, and execution information in the usual GraphQL.js resolver API. The context commonly carries authenticated identity, database access, and request-scoped loaders. A default resolver can read a property from the parent; GraphQL.js also supports function-valued properties. Libraries differ in how explicit resolver maps are attached, so examples must match the chosen server's actual API.

A resolver for `Product.reviews` can load reviews using the product's identifier. Each resulting `Review.author` field can then resolve its user. This is dependency-driven execution: child fields need their parent's value, and independent query fields may proceed concurrently. Describing every request as a strictly sequential depth-first traversal gives the wrong model for both latency and batching. The [execution guide](https://graphql.org/learn/execution/) explains the distinction between field selection and data fetching.

Authorization belongs in the data-access and domain operations that these paths reach. Securing `Query.user(id:)` while leaving `Review.author` unrestricted exposes a second route to the same user. Collection filters, direct lookups, loaders, nested relationships, and subscriptions must all respect the relevant tenant and permission. Authentication supplies a verified identity; clients must not be allowed to invent the context's tenant identifier.

## Nullability determines the boundary of a failure

Fields are nullable unless wrapped in `!`. Null can be a normal domain result, such as an absent optional biography, or the result of a field error. These cases are distinguishable because an execution error also appears in `errors`, normally with a response path. An alias appears in that path, so a failure under `card` is reported using `card`, not the schema field name `product`.

| Declared type | Can the list itself be null? | Can an item be null? | An item violates its non-null contract |
|---|---|---|---|
| `[String]` | Yes | Yes | No item non-null contract exists |
| `[String!]` | Yes | No | The list becomes null |
| `[String]!` | No | Yes | A null item is permitted |
| `[String!]!` | No | No | The error propagates to the nearest nullable ancestor |

Suppose `User.email` is nullable and its resolver rejects the caller's permission. A response may contain the user's name, `email: null`, and an error whose path ends in `email`. If `email` were non-null, the failure would null the enclosing user; if every enclosing boundary were non-null, `data` could become null for the entire operation. Non-null is therefore a promise with consequences for availability, not simply a stronger documentation style. The [GraphQL.js nullability guide](https://www.graphql-js.org/docs/nullability/) illustrates this propagation.

Nullability also matters for inputs. An omitted optional patch field can mean “leave unchanged,” while an explicit null can mean “clear the value.” GraphQL preserves that distinction when no default replaces the omission. Your resolver must check presence, not just truthiness: an empty string, zero, and false are values. A required field with no suitable default rejects omission before the domain operation runs.

A REST service can also design partial responses; partial success is not exclusive to GraphQL. Conversely, GraphQL does not guarantee useful partial data when its schema makes all ancestors non-null. The appropriate schema depends on whether the client can use the surviving information and whether the business operation remains meaningful.

## Mutations have ordering, not automatic transactions

The top-level fields of a mutation execute serially. This permits the next top-level mutation field to observe the effects of the previous one. Nested fields resolving the returned payload do not inherit a general license to mutate state, and query resolvers should not hide business writes behind read-shaped fields.

Serial execution is weaker than atomic execution. Consider `mutation { first fail last }`, where `first` records a change and `fail` throws for a nullable field. The first change remains, `fail` becomes null with an error, and `last` may still execute. If the failed field is non-null, propagation can terminate the operation's useful result, but that still does not roll back the first change.

For an operation that must succeed or fail as a unit, expose a domain mutation such as `placeOrder(input:)` and implement its database transaction inside the service. A request identifier can support retry deduplication, but coordinating a payment provider and a local database still requires an explicit recovery design. [Databases Transactions Acid](../databases/databases-transactions-acid.md) and the order-receipt lab in [Api Design](api-design.md) develop these mechanisms. GraphQL chooses how to invoke the operation; it does not implement distributed transactions.

## Turn N+1 into a measured data-access problem

If one query fetches 100 reviews and every author resolver independently reads a user, the backend may perform 101 reads. The count is about data-access calls, not HTTP requests visible to the client. Repeated authors waste additional work. A join or a bulk fetch may solve the problem directly; DataLoader is useful when independent resolvers need a shared batching boundary.

DataLoader combines nearby `.load(key)` calls and memoizes results within the loader instance. Its batch function must return one result for every input key, in the same order. A SQL query does not guarantee that order merely because it uses `IN` or `ANY`. Build a lookup and reconstruct the requested sequence:

```javascript
const DataLoader = require('dataloader');

function makeUserLoader(db, authenticatedTenant) {
  return new DataLoader(async ids => {
    const result = await db.query(
      'SELECT id, display_name FROM users WHERE tenant_id = $1 AND id = ANY($2)',
      [authenticatedTenant, ids]
    );
    const byId = new Map(result.rows.map(row => [String(row.id), row]));
    return ids.map(id => byId.get(String(id)) ?? null);
  });
}
```

This is a PostgreSQL adapter sketch, not the executable fixture's database. The tenant predicate is as important as the batching. Create loaders per authenticated request or another deliberately bounded authorization scope. A global loader keyed only by user ID can reuse another caller's data, accumulate stale entries, and grow indefinitely. If a mutation changes a previously loaded object, clear or replace its cached entry before reading it again in the same operation.

Batching does not turn arbitrary graph traversal into constant work. A deep dependency chain creates multiple dispatch waves, separate fields may use separate loaders, and maximum batch sizes can split a group. Fetching a million rows in one call is still expensive. Measure database calls, returned rows, batch sizes, and resolver latency together. The executable [boundary lab](examples/graphql_boundary_contract.cjs) checks key ordering, deduplication, tenant isolation, and partial errors using real DataLoader and GraphQL.js with an in-memory backend. The [DataLoader maintainers' documentation](https://github.com/graphql/dataloader) defines its scheduling and cache contract.

## Put a budget around client-selected work

A finite query can request excessive work without being deeply nested. A thousand aliases of a costly root field can overwhelm a service at depth one. A shallow list with a huge page size can allocate more memory than a deeply nested query with tightly bounded lists. Reused fragments and repeated field selections must be analyzed according to execution semantics, rather than by counting lines of query text.

Use bounded pagination arguments and enforce their bounds in resolvers. A default such as `first: 10` does not stop a caller requesting ten million. Combine input-size and parser limits with depth, breadth, operation batching, estimated complexity, and concurrent-work limits. Database timeouts and cancellation constrain actual execution when an estimate is wrong. Per-principal quotas need a defined behavior for expensive but legitimate operations. These controls are complementary in the [official security guide](https://graphql.org/learn/security/).

A simple illustrative cost model is `10 × (1 + 3 × 2) = 70`: ten products, one unit of base work per product, and three reviews at two units each. The number is a planning score, not milliseconds or a universal GraphQL formula. Calibrate weights against measured work, account for argument multipliers, and cap the variables even for a known document. Two operations with the same shape can differ sharply because of cache hits, authorization filters, or downstream latency.

Persisted operations move document text into a registry and identify it by a hash or assigned identifier. An enforced allowlist accepts only registered operations, which is useful when you control all clients. Automatic Persisted Queries, or APQ, can register a document on a cache miss; that optimizes transfer and caching but does not by itself restrict which documents may execute. Public exploratory APIs may intentionally accept arbitrary valid queries. Their safety depends on demand control and authorization rather than a rule that every production API must use an allowlist.

Disabling introspection can limit schema discovery, but cannot protect an exposed operation from an unauthorized caller. Developer tooling and public integrations may need introspection. Choose a policy based on the audience, restrict sensitive metadata and error details, and test actual field permissions. A hidden schema with a broken tenant predicate is still a broken API.

## Distinguish the caches

A request loader, an HTTP response cache, and a client entity cache store different things. The loader reuses a backend result within one operation. An HTTP cache reuses a representation under a cache key and freshness policy. A normalized client cache merges objects from multiple responses under an entity identity, often derived from `__typename` and an identifier.

Suppose a product appears in a search result and a detail page. If both responses identify the same product, a normalized cache can let an update to its title appear in both views. This does not automatically insert a newly created product into every search result, remove it from every filtered list, or infer that an aggregate count changed. Pagination merge policies, mutation updates, and refetch decisions remain application work. Tenant-local IDs also require a cache identity that cannot collide across tenants, or a safely reset cache when identity changes.

HTTP caching is possible for suitable GraphQL reads, including GET operations with a stable query or persisted-operation identifier. The cache key must include all representation-affecting variables and relevant authorization context. A personalized response must never become publicly reusable merely because the URL is stable. Mutations must not execute through GET. The [GraphQL-over-HTTP draft](https://graphql.github.io/graphql-over-http/draft/) specifies HTTP behavior; it should not be confused with the core language specification or with a particular server's defaults.

Apollo Client, Relay, and urql offer different client workflows. Compare the cache model, framework integration, pagination conventions, offline persistence requirements, and debugging behavior against your application. A bundle-size table without pinned versions and a build configuration is not useful evidence. Nor does choosing Apollo on the client require Apollo Federation on the server.

## Split ownership without hiding distributed costs

A federation architecture lets teams contribute subgraphs to one composed schema. A router plans a client operation across those subgraphs. For example, the catalog owns product titles and the reviews service owns product reviews. Entity keys identify the same product when the router moves between those ownership boundaries. A key is a join contract; it does not grant permission to see the entity.

A simplified plan is: fetch the product and its key from the catalog, then use that key to fetch reviews. The second step depends on the first, so its latency adds to the critical path. Other independent fetches may run in parallel. The [Apollo query-plan documentation](https://www.apollographql.com/docs/graphos/reference/federation/query-plans) exposes these fetch, sequence, parallel, and flatten operations. This is a useful analogy to query planning, but the router cannot make remote services behave like one transactional database.

Federation uses additional schema conventions and directives, including entity keys; a standalone GraphQL server does not understand those extensions automatically. A real subgraph needs the federation version/import declarations and supporting entity resolution expected by its tooling. Composition checks whether the subgraph contracts fit together. It cannot prove that a deployed resolver is authorized, fast, or available. Treat composition, operation compatibility, runtime tests, and rollout order as distinct checks.

Start with federation when independent ownership and deployment justify its cost. A large schema alone does not require multiple services: a modular monolith can have separate resolver modules behind one process. Once split, monitor per-subgraph latency, partial failures, and fan-out. Propagate identity through a trusted mechanism, constrain what clients can supply, and prevent a subgraph from becoming a route around gateway policy. [Microservices Vs Monolith](microservices-vs-monolith.md) supplies the organizational and operational tradeoffs.

## Subscriptions are event execution, not durable delivery

A subscription establishes a source event stream. For each event, GraphQL executes the subscribed selection to produce a result. The core model does not require WebSocket. Implementations use transports such as the `graphql-transport-ws` WebSocket subprotocol, SSE-based protocols, or supported HTTP streaming formats. Choose one that your client, server, and intermediaries implement; similarly named legacy WebSocket protocols are not interchangeable. The [graphql-ws protocol](https://github.com/enisdenjo/graphql-ws/blob/master/PROTOCOL.md) defines connection acknowledgement, operation identifiers, results, and completion.

Transport choice does not solve fan-out. With several application instances, an in-process event emitter reaches only subscribers attached to that process. A shared broker can distribute events, but different broker topologies have different semantics: a competing-consumer group is not automatically a broadcast to every instance. A volatile pub/sub system also does not provide replay to a disconnected client. Define event identifiers, ordering scope, retention, replay cursors, and snapshot reconciliation if missed updates matter.

A slow consumer needs a bounded queue and a policy: disconnect it, coalesce replaceable state, or apply backpressure where the source permits. Keeping every event forever in connection memory is an eventual failure. Cancellation must release the subscription iterator and its broker resources. Authorization may change during a long-lived connection, so authenticate establishment and define when permissions are rechecked or a stream is revoked.

For an occasional status update, polling may be easier. For a stream of generated model tokens, a simple streaming endpoint may fit better than a graph subscription. For updates that must survive disconnects, combine the transport with durable event storage. [Network Realtime Protocols](../networking/02-protocols/network-realtime-protocols.md) and [Event Driven Architecture](event-driven-architecture.md) develop these separate concerns.

## Run the execution laboratory

[graphql_execution_lab.cjs](examples/graphql_execution_lab.cjs) builds a schema and executes real GraphQL operations. It checks ten scenarios: pre-execution validation, variable coercion, omitted versus null inputs, alias-aware error paths, authorization through two entry points, all four list/null combinations, serial mutations without rollback, and subscription cleanup. The fixture's authenticated context is supplied directly; it does not implement HTTP authentication or WebSocket transport.

From the vault root, use a disposable dependency directory:

```bash
mkdir -p /tmp/tech-graphql-learning
npm install --prefix /tmp/tech-graphql-learning graphql@17.0.2 dataloader@2.2.3
NODE_PATH=/tmp/tech-graphql-learning/node_modules node 300-systems/architecture/examples/graphql_execution_lab.cjs
NODE_PATH=/tmp/tech-graphql-learning/node_modules node 300-systems/architecture/examples/graphql_boundary_contract.cjs
```

The new execution lab prints ten `PASS` lines. Read the nullable `fail` mutation carefully: the recorded effects remain `first`, `failed`, and `last`, while the returned `fail` field is null. Change its type to non-null and predict the result before running again. Then change an input from omitted to explicitly null and explain why a truthiness check would erase the distinction.

To investigate performance, instrument the boundary lab's batch function and compare a list containing repeated authors with a list of unique authors. The exercise is to count backend calls and inspect key order, not to infer production speed from an in-memory fixture. For a deployment, add HTTP conformance, authentication, real database behavior, load testing, and cancellation tests through the actual proxy chain.

## Choose an API and continue learning

GraphQL is attractive when clients need different selections over related data and a maintained schema can coordinate those needs. A cacheable public resource API can remain simpler over HTTP. Generated RPC clients can suit tightly controlled service-to-service contracts. File bytes often belong in an object-storage upload flow, with GraphQL managing the metadata and authorization around it. None of these choices implies a universal speed ranking.

<details>
<summary>A query validates successfully but returns `data: null`. What can explain it?</summary>

A resolver or value-completion failure can propagate through non-null fields to the root. Validation checked the operation against the schema; it did not prove that every resolver would fulfill its runtime contract. Inspect the error path and the schema's nullable boundaries.

</details>

<details>
<summary>An allowlisted query takes `first` as a variable. Is its cost bounded?</summary>

Only if the server bounds that argument and the work it controls. Registering the document does not constrain an arbitrary page-size variable or fix an expensive backend plan.

</details>

<details>
<summary>A product title updates everywhere, but a filtered product list stays stale. Is normalized caching broken?</summary>

Entity merging updates known records. Membership in a filtered or paginated collection requires additional logic or a refetch; the cache cannot infer every server-side query predicate.

</details>

<details>
<summary>Can switching a subscription from WebSocket to SSE recover missed events?</summary>

A transport change alone provides no durable event history. Recovery needs identifiers, retained events or snapshots, and an application-level resumption contract.

</details>

For the theoretical connection, query validation resembles compiler type checking, while execution schedules dependencies across data sources. Cost analysis asks how a compact operation expands over a data graph. Olaf Hartig and Jorge Pérez's [*Semantics and Complexity of GraphQL*](https://doi.org/10.1145/3178876.3186014) is a further reading on the formal perspective. Its bibliographic identity was checked; the lab does not reproduce the paper's proofs.

Continue to [Api Grpc Deep Dive](api-grpc-deep-dive.md) for generated messages, streaming, deadlines, and uncertain remote outcomes. [Caching Strategies](caching-strategies.md) extends the cache discussion; [Databases Sql Fundamentals](../databases/databases-sql-fundamentals.md) helps turn resolver traffic into efficient queries. [Api Modern Patterns](api-modern-patterns.md) connects these APIs to gateways, backend-for-frontend services, and webhooks.

## Sources and verification boundary

The specification and guides linked beside the explanations are the primary references. Additional implementation references are [Apollo Federation](https://www.apollographql.com/docs/graphos/schema-design/federated-schemas/federation), [Apollo normalized caching](https://www.apollographql.com/docs/react/caching/overview), and [Automatic Persisted Queries](https://www.apollographql.com/docs/apollo-server/performance/apq). Library versions and execution behavior were checked locally on 2026-10-28. The labs exercise GraphQL.js and DataLoader; no federated router, production cache, broker, or Internet performance measurement is implied.
