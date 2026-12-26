---
title: "gRPC: high-performance RPC framework"
created: 2026-02-10
modified: 2026-10-28
type: deep-dive
status: published
tags:
  - topic/architecture
  - topic/networking
  - architecture/api
  - architecture/grpc
  - backend/grpc
  - type/deep-dive
  - level/intermediate
related:
  - "api-design.md"
  - "api-rest-deep-dive.md"
  - "api-graphql-deep-dive.md"
  - "api-modern-patterns.md"
  - "../networking/02-protocols/network-http-evolution.md"
  - "../networking/02-protocols/network-realtime-protocols.md"
  - "architecture-distributed-systems.md"
cs-foundations:
  - serialization
  - binary-protocols
  - streaming
  - service-discovery
  - load-balancing
  - code-generation
difficulty: 7
reviewed: 2026-10-28
reading_time: 27
lang: en
---

# gRPC: typed calls across an unreliable network

A local function either returns or raises an exception in the process that called it. A remote call has another outcome: the server may finish the operation while the client never receives the answer. gRPC makes remote calls convenient through generated interfaces, but it cannot remove this uncertainty. Understanding the boundary is more useful than memorizing that a binary protocol is “fast.”

Imagine a pricing service that returns a quote, a reporting service that streams rows, and an agent runner that exchanges progress and control messages. These require different communication shapes. gRPC supplies unary calls and three streaming shapes, together with metadata, deadlines, cancellation, status codes, and pluggable infrastructure. Application code still owns permissions, transactions, idempotency, and recovery.

Read [Api Design](api-design.md) for API contracts and [Network Http Evolution](../networking/02-protocols/network-http-evolution.md) for HTTP/2 streams before working through the transport sections. The early examples require basic Python and data structures; later sections connect to [Architecture Distributed Systems](architecture-distributed-systems.md) and [Databases Transactions Acid](../databases/databases-transactions-acid.md). The executable lab was checked on 2026-10-28 with Python 3.12.10, grpcio/grpcio-tools 1.85.0, and Protobuf 7.36.2. These are recorded test versions, not a requirement that every deployment update to them immediately.

## Separate the interface, message format, and transport

Remote procedure call, or RPC, presents an operation on another process through a callable interface. A client stub encodes the arguments and invokes a method; the server decodes a request and dispatches it to an implementation. Interface definitions and generated code reduce repetitive serialization work. They do not establish that the remote service is available or that a retry is safe.

The common gRPC stack uses a `.proto` file to describe services and messages, Protocol Buffers to encode messages, and the native gRPC HTTP/2 protocol to carry calls. Protobuf can be used without gRPC, for example to store messages. gRPC implementations can support other serializers, although the standard generated-code workflow and this chapter use Protobuf. A browser-compatible protocol such as gRPC-Web is a related adaptation, not an identical HTTP wire format.

A channel is a logical client communication object. It can manage name resolution, connection state, and multiple underlying connections; it should not be defined as exactly one TCP socket. A stub uses that channel to make calls. Reusing channels usually avoids repeated setup costs, but pool size, concurrency, and load-balancing policy need measurement for the workload. The [core concepts guide](https://grpc.io/docs/what-is-grpc/core-concepts/) describes these abstractions across supported languages.

## Write a small contract before writing a server

The lab's complete [grpc_contract.proto](examples/grpc_contract.proto) defines a deliberately small ledger-like service:

```protobuf
syntax = "proto3";
package encyclopedia.lab.v1;

service Ledger {
  rpc Read(Request) returns (Reply);
  rpc Watch(Request) returns (stream Reply);
  rpc Sum(stream Request) returns (Reply);
  rpc Exchange(stream Request) returns (stream Reply);
  rpc SlowWrite(Request) returns (Reply);
}
message Request {
  optional int64 amount = 1;
  string key = 2;
  reserved 3;
  reserved "legacy_note";
}
message Reply { int64 amount = 1; }
```

`amount = 1` assigns field number 1; it does not set the field's value to one. The package disambiguates names and becomes part of the fully qualified RPC path. The `stream` keyword describes which direction carries a sequence. A compiler generates message classes and client/server bindings, while the developer implements the service methods.

The contract is intentionally small enough to inspect. A real ledger would also define currency, authorized account identity, permitted ranges, operation identifiers, and durability semantics. An `int64` field does not validate any of those business rules. A shared request message is convenient for this lab, whereas separate request types often allow production methods to evolve independently.

`proto3` is a language syntax, not the version of the HTTP protocol or gRPC library. Protobuf also supports Editions, which separate language evolution into named editions and feature settings. The official [Editions overview](https://protobuf.dev/editions/overview/) lists Edition 2024 as the latest released edition at this review. Choose syntax and features supported by your compiler, plugins, and all target runtimes; do not describe proto3 as the only current choice.

## Understand the bytes you are sending

Protobuf encodes fields using a tag and a value representation. The tag combines the field number and wire type: `(field_number << 3) | wire_type`. A varint uses seven payload bits per byte and a continuation bit. Field 1 with an integer value of 300 produces the bytes `08 ac 02`: `08` is the tag for field 1 with varint wire type, and `ac 02` represents 300.

To decode that value, take the seven low bits of `ac`, which are 44, then the seven low bits of `02`, which are 2. Shift the second group by seven bits: `44 + (2 × 128) = 300`. The continuation bit in the first byte says another byte follows; the second byte ends the varint. The lab checks these bytes against the actual generated message implementation.

Small positive integers use few bytes. Negative `int32` and `int64` values can require ten bytes because of their encoding, so `sint32` and `sint64` use ZigZag mapping when small negative values are common: 0 maps to 0, -1 to 1, 1 to 2, and -2 to 3. Fixed-width types have a different size tradeoff. Strings, byte arrays, nested messages, and packed repeated values use length-delimited encodings. See the [official encoding guide](https://protobuf.dev/programming-guides/encoding/) for the wire types and edge cases.

Protobuf is not a ZIP archive. It is a structured encoding, and compression is a separate decision. It often saves repeated field names and textual number overhead compared with JSON, but no universal “70–90% smaller” or “five times faster” ratio follows. String-heavy payloads, transport compression, message sizes, runtime allocation, and network latency can dominate the comparison. Benchmark a representative schema and workload, including CPU cost and tail latency, before making capacity claims.

## Presence and compatibility are part of the API

For a proto3 scalar without explicit presence, reading an unset integer produces its default value, zero. That can erase a useful distinction: “set the amount to zero” versus “the amount was not supplied.” The lab declares `optional int64 amount`, so generated Python exposes `HasField("amount")`. Its `Read` method accepts explicitly present zero and rejects an absent amount. The [field-presence guide](https://protobuf.dev/programming-guides/field_presence/) recommends explicit presence for proto3 basic types where appropriate and explains Editions behavior.

Adding a new binary field is often compatible with older readers, but compatibility is a multidimensional promise. Older code may preserve unknown fields in a binary parse/serialize round trip while ignoring their meaning. Reconstructing a message field by field, explicitly discarding unknown fields, or converting through another format can lose that information. The lab appends a valid unknown field, confirms that a binary round trip retains it, and then confirms that `DiscardUnknownFields()` removes it.

Never reuse a deleted field number for a different meaning. Old code could interpret new data as the retired field without a decoding error. Reserve deleted numbers and names, as the contract does for field 3 and `legacy_note`. Do not assume that a change is safe merely because two types share a wire type: string and bytes, or differently interpreted integers, can have incompatible application semantics.

Binary compatibility and JSON compatibility also differ. Protobuf's JSON mapping uses names and a defined representation for types. Its standard serializer emits 64-bit integers as decimal strings to preserve values beyond JavaScript's exact integer range. The lab checks `9007199254740993`, which must not silently become an imprecise browser number. [ProtoJSON documentation](https://protobuf.dev/programming-guides/json/) explains field names, enum handling, and changes that are safe or unsafe for JSON clients.

An enum's zero value should describe an unspecified/default state rather than accidentally grant a privilege. Repeated fields, maps, and nested messages have their own presence and merge rules. Renaming a service or method changes the RPC path even if its message bytes are unchanged. Review stored messages, old clients, JSON bridges, code generation, and application behavior together when evolving a contract. Changing a singular field to repeated is not a blanket safe migration: packed numeric encoding and singular-reader behavior require type-specific checks, and the client's meaning changes even when some wire forms can be read.

## Choose among the four call shapes

| Shape | Request messages | Response messages | Example and design question |
|---|---|---|---|
| Unary | One | One | Read a quote: what deadline bounds the lookup? |
| Server streaming | One | A sequence | Export rows: how does the client resume after failure? |
| Client streaming | A sequence | One | Sum samples: what size or duration bounds the input? |
| Bidirectional streaming | A sequence | A sequence | Exchange live commands and results: how are they correlated? |

A bidirectional call does not require alternating request and response messages. Each side can produce its sequence independently, and ordering is preserved within each direction. There is no automatic total order across both directions. If messages acknowledge earlier commands, put the relevant identifiers and ordering rules in the application protocol.

In the lab, `Watch` yields three replies, `Sum` consumes three requests and returns their total, and `Exchange` returns twice each incoming amount. All sequences are finite, making completion and cleanup observable. A real export may need a snapshot identifier and continuation token; a file upload may need offsets, checksums, size limits, and finalization. A connection's lifetime is not a durable transaction or a resumable transfer protocol by itself.

Streaming reduces the need to materialize an entire result at once, but the application can still defeat it by buffering every message in a list. HTTP/2 flow control and gRPC's flow-control facilities regulate transport progress; they do not bound arbitrary application queues. A write completing may mean that the runtime accepted a message into its buffers, not that the remote application processed it. The [flow-control guide](https://grpc.io/docs/guides/flow-control/) also warns that poorly coordinated synchronous reads and writes can deadlock.

For AI generation, streaming tokens gives the client early output, but the output remains provisional until the application defines completion. If a client disconnects, decide whether generation should stop, continue into a stored job, or become resumable. gRPC can transport that design; it does not decide whether partially produced content is a valid business result.

## Map a call onto HTTP/2

Native gRPC commonly sends a POST request to a path such as `/encyclopedia.lab.v1.Ledger/Read` with a gRPC content type. Each RPC occupies an HTTP/2 stream. Its data contains length-prefixed gRPC messages: a one-byte compression flag, a four-byte big-endian message length, then the message bytes. HTTP/2 DATA frame boundaries need not match gRPC message boundaries, so a receiver cannot decode one message per frame by assumption.

Several RPC streams can share a TCP connection. HTTP/2 schedules their frames and maintains stream and connection flow-control windows. TCP loss can still delay delivery for all streams on that connection; multiplexing does not remove transport-level head-of-line blocking. HPACK compresses headers, while message compression is separately negotiated. HTTP/2 server push is not the mechanism for a gRPC server-streaming response.

The RPC result is described by gRPC status, normally carried in trailers; a trailers-only response is also possible. An HTTP 200 therefore does not prove that the application call succeeded. A proxy or observer that records only HTTP status will miss failures such as `NOT_FOUND` or `RESOURCE_EXHAUSTED`. The [native HTTP/2 protocol document](https://github.com/grpc/grpc/blob/master/doc/PROTOCOL-HTTP2.md) specifies paths, headers, framing, trailers, and handling of malformed responses.

Metadata carries call-level values separately from message fields. Application metadata must not use the reserved `grpc-` prefix; binary metadata uses keys ending in `-bin`. Authentication metadata needs validation and size limits just like an HTTP header. The runtime represents the deadline through the protocol's `grpc-timeout` field rather than relying on synchronized wall clocks across machines.

Intermediaries need actual support for the chosen gRPC traffic, including trailers, long-lived streams, message limits, and appropriate timeouts. “Supports HTTP/2” alone is insufficient deployment evidence. Validate the real ingress path and graceful shutdown behavior, not only a direct connection to a local server.

## Read errors as instructions for recovery

The canonical status set contains 17 values, numbered 0 through 16; `OK` is success and the other 16 describe errors. Distinguish status from the optional message and richer structured details. The [status-code reference](https://grpc.io/docs/guides/status-codes/) defines when applications and libraries use each value.

| Status | Meaning for a client | A plausible response |
|---|---|---|
| `INVALID_ARGUMENT` | The argument is invalid independently of current system state | Fix the request |
| `UNAUTHENTICATED` | Valid authentication is missing | Establish valid credentials |
| `PERMISSION_DENIED` | The identified caller lacks permission | Do not blindly retry |
| `NOT_FOUND` | A requested entity was not found under the API's visibility policy | Handle absence |
| `FAILED_PRECONDITION` | Required state is not satisfied | Change or re-read the relevant state |
| `ABORTED` | A concurrency conflict interrupted the operation | Retry the appropriate larger operation if its contract permits |
| `RESOURCE_EXHAUSTED` | A quota or resource limit was reached | Respect backoff and capacity policy |
| `UNAVAILABLE` | The service is currently unavailable | Retry only when operation semantics permit |
| `DEADLINE_EXCEEDED` | The caller's time budget expired | Treat a write outcome as potentially uncertain |
| `CANCELLED` | The call was cancelled | Release work and handle any earlier effects |

The other codes are `UNKNOWN`, `ALREADY_EXISTS`, `OUT_OF_RANGE`, `UNIMPLEMENTED`, `INTERNAL`, and `DATA_LOSS`. Their distinction matters: requesting beyond an allowed range is not the same as losing stored data, and an unimplemented method may indicate a rollout mismatch. Avoid converting every domain error to `INTERNAL`, which prevents clients from choosing a meaningful recovery action.

Rich error details can carry field violations, quota information, or retry guidance through a structure such as `google.rpc.Status`. This requires compatible libraries and a bounded metadata budget; it is not automatically available to every client in the same form. Do not put secrets, SQL, or internal stack traces into public error details. Structured errors are part of the versioned contract just as much as successful messages.

## Budget time across a chain of services

A timeout is a duration; a deadline is the point after which the caller is unwilling to wait. In Python, passing `timeout=2.0` sets the call's time budget. Without an explicit bound, a call can wait much longer than the user or upstream service can tolerate. A deadline covers waiting and retries as well as useful server work.

If service A spends 600 ms out of a two-second budget, it must not give service B another two seconds as if the clock restarted. Propagate the remaining budget, reserve time for local cleanup or response work, and recalculate it before each downstream call. Propagation support varies by language and configuration; it is not safe to claim that every gRPC runtime automatically propagates deadlines through every application call. The [deadline guide](https://grpc.io/docs/guides/deadlines/) describes language-specific behavior.

A bounded Python service can make this decision explicitly:

```python
async def call_downstream(context, stub, request):
    remaining = context.time_remaining()
    budget = 2.0 if remaining is None else min(2.0, remaining - 0.05)
    if budget <= 0:
        await context.abort(grpc.StatusCode.DEADLINE_EXCEEDED, "No downstream budget")
    return await stub.Read(request, timeout=budget)
```

The 50 ms reserve is an illustrative policy, not a universal constant. Authentication metadata and cancellation linkage also need explicit handling in the surrounding application. Reusing an old `remaining` value for several sequential calls can accidentally extend the downstream work beyond the intended budget.

Cancellation signals that work is no longer wanted. Cooperative handlers should release streams, subscriptions, and other resources; CPU-bound loops and external database operations may require their own cancellation mechanisms. In an async Python handler, a blocking synchronous database call blocks the event loop, so other calls cannot progress as expected. Use an appropriate asynchronous driver or bounded offloading, then verify the downstream operation's cancellation behavior.

## A cancelled write may already have happened

The crucial counterexample is a server that records a write and then waits before replying. The client's deadline expires during the wait. The server can stop that wait and release its resources, but the earlier effect remains. Both a client-side `DEADLINE_EXCEEDED` and a cancelled server handler are compatible with a completed business operation.

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Service
  participant D as State
  C->>S: Write with deadline and operation ID
  S->>D: Commit effect and receipt
  D-->>S: Committed
  Note over C,S: Reply is delayed beyond the deadline
  C--xS: Cancel waiting work
  Note over D: Committed effect remains
  C->>S: Look up the operation receipt
  S-->>C: Return known outcome
```

The diagram shows a production recovery pattern with a durable receipt. The lab uses an in-memory list instead, deliberately demonstrating only that cancellation is not rollback. It verifies the effect remains after both deadline expiry and explicit cancellation. It does not claim crash-safe storage or exactly-once execution.

For a write, accept an operation identifier, bind it to the authenticated scope and request content, and atomically store the local effect and result where possible. A retry can return that result rather than repeat the effect. External effects still require coordination, such as an outbox and provider-specific idempotency. The executable order example in [Api Design](api-design.md) develops this boundary.

Configured retries can replay calls after selected failures with bounded attempts and backoff. gRPC also has narrowly scoped transparent retry behavior even without an application retry policy. Neither makes every write safe. Once a call is committed in the retry machinery, further automatic retry is constrained; receiving response headers is an important boundary described in the [retry guide](https://grpc.io/docs/guides/retry/). An interrupted stream is not transparently rewound to the last application-processed message. Define resumption and deduplication above the transport when needed.

## Secure and observe the actual call lifecycle

Transport security authenticates the server and protects the connection when certificates and trust are correctly configured. Mutual TLS can additionally authenticate a client certificate. Application credentials carried in metadata identify or authorize a user or workload according to a separate policy. Valid TLS does not imply that a caller may read a particular tenant's record. The [authentication guide](https://grpc.io/docs/guides/auth/) distinguishes channel credentials and call credentials.

The lab creates an ephemeral certificate with a loopback subject alternative name and explicitly trusts that certificate on its client. It also tries an unrelated trust root and confirms that the connection fails. Its fixed bearer string is a local test credential, not a JWT validator or production identity provider. No real token or persistent private key is required.

Interceptors can centralize authentication, tracing, and metrics, but their APIs differ across languages and call shapes. A unary client interceptor does not intercept every streaming call, nor can it simply be inserted into a server interceptor list. In the Python server API, timing `continuation(handler_call_details)` alone measures handler lookup, not the full RPC. To measure a stream, wrap the handler and track the iterator's lifetime through completion, failure, and cancellation.

Record method, status, end-to-end latency, message counts, and relevant bounded labels. Avoid high-cardinality user IDs or raw payloads in metric labels. Trace downstream calls so a slow database or remote service is distinguishable from queueing at the gRPC server. A service mesh can observe transport behavior, but application instrumentation still knows domain outcomes and authorization decisions.

For interactive inspection, [grpcurl](https://github.com/fullstorydev/grpcurl) can construct requests from server reflection, local `.proto` files, or compiled descriptor sets. Reflection is an optional service that exposes interface metadata, not an automatic feature of every running gRPC server. If reflection is restricted, supplying a local contract can still support debugging. Test the same TLS trust and credentials as the application instead of disabling verification merely to make the tool connect.

## Distribute connections and requests deliberately

A layer-4 load balancer generally distributes connections. If one busy client keeps a single HTTP/2 connection open, many RPCs may remain on the same backend. This is a possible source of skew, not proof that every Kubernetes Service sends all traffic to one pod: multiple clients and connections can already distribute load.

A client-side balancing policy can choose among resolved endpoints; it needs a resolver that actually exposes those endpoints and a supported policy. A headless service changes discovery but does not alone guarantee the client will use round-robin. A layer-7 proxy can route individual RPCs, adding another hop and operational component. xDS supplies dynamic configuration in supported implementations; a service mesh packages some of these capabilities but also adds its own failure and resource considerations. See the [gRPC load-balancing guide](https://grpc.io/docs/guides/custom-load-balancing/).

An already established stream cannot be moved to a different backend just because a new pod appears. Drain existing calls during rollout, stop admitting new work to retiring instances, and set a bounded shutdown policy. For long-lived streams, design reconnect and resumption rather than assuming ordinary request balancing will migrate their state. Measure per-backend active streams as well as requests per second.

## Reach browsers without inventing browser restrictions

Browsers can send binary request bodies. The difficulty with native gRPC is the browser API's control over HTTP behavior and access to features such as trailers and full-duplex streaming, not an inability to send Protobuf bytes. gRPC-Web adapts the protocol to browser capabilities and can use a translating proxy or a server that supports it directly.

At this review, the official [grpc/grpc-web client](https://github.com/grpc/grpc-web) documents unary calls and server streaming, with server streaming supported in `grpcwebtext` mode; it does not support client or bidirectional streaming. Text mode uses base64 and adds encoding overhead. These are scoped implementation capabilities, not a timeless statement about every browser RPC library.

[Connect](https://connectrpc.com/docs/introduction/) implementations support native gRPC, gRPC-Web, and the Connect protocol. A compatible server can accept the browser protocol directly without a separate Envoy translation proxy. The Connect protocol also supports HTTP-friendly JSON and binary Protobuf representations. Verify the selected language library and browser transport's call shapes; server support for a bidirectional protocol does not automatically make every browser client fully duplex.

A JSON gateway is another option for existing public integrations, but translated errors, presence, field names, and integers need contract tests. Do not claim that `kubectl` uses gRPC to communicate with the Kubernetes API merely because some Kubernetes components use gRPC internally. Identify the actual client-to-service boundary before choosing examples or debugging tools.

## Run the complete laboratory

[grpc_contract_lab.py](examples/grpc_contract_lab.py) generates Python bindings in a temporary directory, starts a TLS server on an operating-system-assigned loopback port, exercises the service, and closes the server and channels. The certificate and private key exist only for the run. The pinned [requirements file](examples/grpc_requirements.txt) records the libraries used for verification.

From the vault root:

```bash
python3.12 -m venv /tmp/tech-grpc-learning
/tmp/tech-grpc-learning/bin/python -m pip install -r 300-systems/architecture/examples/grpc_requirements.txt
/tmp/tech-grpc-learning/bin/python 300-systems/architecture/examples/grpc_contract_lab.py
```

Expect twelve `PASS` lines: three Protobuf checks and nine RPC/security/lifecycle checks. The negative trust-root test can emit an expected certificate-verification diagnostic. Its success is the rejection, not a successful second connection. The deadline example uses a short timeout only to make the failure observable locally; it is not a production latency recommendation.

The lab's streams are finite and its writes are in memory. It does not test an ingress proxy, mobile reconnection, load balancing, retries, a real identity provider, or durable storage. To extend it, add a persistent operation receipt and restart the server after recording an effect but before delivering the response. A successful recovery should return the same result without a second effect.

<details>
<summary>A caller receives `DEADLINE_EXCEEDED` after requesting a payment. Should it immediately retry with a new identifier?</summary>

No. The payment may already have happened. Reuse the operation's identity or query its receipt under the service's recovery contract; a new identifier can authorize a second effect.

</details>

<details>
<summary>A schema change decodes correctly in binary tests. Is the migration complete?</summary>

Check old clients, JSON mappings, field presence, semantic interpretation, stored messages, and service paths. Successful decoding is one compatibility dimension.

</details>

<details>
<summary>A long stream still reaches an old pod after a deployment. Has balancing failed?</summary>

An established stream remains attached to its backend. New-call routing and existing-stream draining are different jobs; define bounded draining and resumption.

</details>

<details>
<summary>Why does the test accept zero but reject an absent amount?</summary>

Explicit presence preserves an application distinction that the scalar's default value alone cannot represent. The business contract decides whether absence is valid.

</details>

Continue with [Api Graphql Deep Dive](api-graphql-deep-dive.md) to compare client-selected data graphs with named RPC operations, and [Api Modern Patterns](api-modern-patterns.md) for gateways and backend-for-frontend services. [Event Driven Architecture](event-driven-architecture.md) explains when durable messages suit a workflow better than an open RPC stream. [Architecture Distributed Systems](architecture-distributed-systems.md) develops the failure, consistency, and coordination problems that remain regardless of serialization format.

## Sources and verification boundary

Andrew D. Birrell and Bruce Jay Nelson's [*Implementing Remote Procedure Calls* (1984)](https://doi.org/10.1145/2080.357392) provides historical grounding for the stub, binding, and remote-call model. Its bibliographic identity was checked; contemporary gRPC behavior is established by the implementation guides and lab, not inferred from that paper.

The linked gRPC and Protobuf specifications and maintainer guides support the protocol and library claims. The [Python basics tutorial](https://grpc.io/docs/languages/python/basics/) connects generated definitions to service implementations. Primary sources were retrieved locally on 2026-10-28; the executable fixture validates the named runtime behavior on this machine. Claims about deployment capacity, universal speed ratios, guaranteed rollback, and automatic end-to-end propagation have been replaced with mechanisms and testable conditions.
