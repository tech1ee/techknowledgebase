---
title: "Real-Time Communication: Streaming, WebSocket, SSE, WebRTC, and Recovery"
created: 2025-12-18
modified: 2026-10-30
technical_review: 2026-10-30
type: concept
status: published
lang: en
tags:
  - topic/networking
  - networking/protocols
  - networking/realtime
  - type/concept
  - level/intermediate
related:
  - "network-http-evolution.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../../architecture/api-grpc-deep-dive.md"
  - "../../architecture/architecture-resilience-patterns.md"
  - "../../../200-platforms/android/08-data/android-networking.md"
prerequisites:
  - "network-http-evolution.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "network-dns-tls.md"
difficulty: 6
---

# Real-Time Communication: Streaming, WebSocket, SSE, WebRTC, and Recovery

A collaboration cursor can become useless when it arrives reliably but too late. A payment instruction needs a durable outcome even if its acknowledgement is lost. A video frame, an AI token update and a database change notification therefore need different contracts, despite all being described as real-time. Choosing a persistent connection does not decide ordering, freshness, replay, authorization or recovery for them.

In interactive systems, real-time usually means meeting a useful latency and freshness objective under stated conditions. It does not mean immediate delivery, zero delay or the hard deadline guarantees of a real-time control system. Measure the population and stages that matter: event creation, queueing, transport, decoding, application handling and presentation. A protocol label alone cannot guarantee that a slow consumer or overloaded renderer keeps up.

This chapter connects polling and HTTP streaming to WebSocket, SSE, WebRTC, gRPC and Socket.IO, then follows failures across backpressure, reconnects and deployment. Current sources were checked on October 30, 2026. The [complete local fixture](../examples/realtime-lab/server.mjs) has actual browser and library checks. Its fake identities, in-memory receipts and synthetic video make boundaries visible without claiming production durability, Internet NAT traversal or a latency benchmark.

## Define the event before choosing the channel

Start with the event's meaning. Is it a command that must not be applied twice, a replaceable state snapshot, an ordered log entry, or a media sample whose value decays rapidly? Who may produce and consume it? What counts as completion? Does a reconnect need the latest state, every missing event, or only confirmation of an earlier command? Those questions determine whether dropping, coalescing, replaying or retrying is valid.

| Workload | Useful contract to establish | A misleading shortcut |
|---|---|---|
| Presence/cursor position | Latest authorized state within a freshness budget | Every old position must be delivered eventually |
| Chat or durable notification | Identity, retained history, ordering scope and reconnect offset | Reconnect automatically restores all messages |
| Payment or deployment command | Stable intent and authoritative effect/receipt | A socket acknowledgement makes it exactly once |
| AI response rendering | Request generation, ordered/cumulative updates, cancellation and final state | Every token chunk is an independent durable event |
| Audio/video | Playout deadline, jitter handling, adaptation and intelligibility | Reliable transport alone improves quality |

[Event Driven Architecture](../../architecture/event-driven-architecture.md) and [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md) develop durable logs, receipts and recovery. [Architecture Resilience Patterns](../../architecture/architecture-resilience-patterns.md) explains deadlines, cancellation and bounded retries. A real-time transport carries information between those application responsibilities; it does not silently implement them.

Polling remains reasonable when updates are infrequent and simple request semantics are valuable. Long polling holds a request until data or a timeout, then the client issues another. HTTP response bodies can also stream progressively. The problem is not that HTTP inherently cannot carry streaming data. The question is whether the chosen request, buffering, framing and deployment path meet the application's requirements. [Network Http Evolution](network-http-evolution.md) separates HTTP semantics from the transport and connection generation underneath them.

## Compare capabilities without inventing speed rankings

| Mechanism | Main communication shape | Responsibilities that remain |
|---|---|---|
| Polling/long polling | Client requests observations | Scheduling, deadlines, change detection and repeated work |
| SSE/EventSource | Server event stream over an HTTP response | Authorization, retained replay, proxy behavior and consumer progress |
| WebSocket | Bidirectional messages on an established session | Application schema, bounds, auth, heartbeat and reconnect state |
| WebRTC | Negotiated media/data paths between endpoints | Signaling identity, ICE/relay infrastructure, topology and media quality |
| Native gRPC streaming | Typed client/server/bidirectional RPC streams | Flow control, deadlines, application processing and retry semantics |
| Socket.IO | Its own event protocol, sessions and library features | Delivery configuration, persistence, adapters and application authorization |
| WebTransport | Reliable streams and unreliable datagrams to a server | Supported browser/server versions, application framing and recovery |

There is no universal table of “WebSocket is 50 ms, WebRTC is faster, gRPC is three times smaller.” Payloads, congestion, loss, batching, connection reuse, codecs, encryption, servers and clients determine observed behavior. Compare representative completed work under equivalent semantics. A lossy state channel and a durable command channel do not become equivalent just because a benchmark reports one number for each.

Direction also belongs to a protocol layer. SSE is server-to-client within the event stream, but the application can send commands over separate HTTP requests. WebSocket is bidirectional, but an application may use it only for notifications. Native gRPC defines streaming call shapes; a browser-facing compatibility layer may support only some. Media topology can include servers even when WebRTC connects the endpoints. State the actual shape rather than assigning one permanent architecture to each name.

## WebSocket establishes a message channel

[RFC 6455](https://www.rfc-editor.org/rfc/rfc6455.html) defines WebSocket framing and the familiar HTTP/1.1 opening handshake. Messages can contain text or binary data and can be split across frames. Frame boundaries, message boundaries and application records need not be identical. A transport send does not prove the application parsed, authorized or committed the message. Bound both individual message size and aggregate queued work.

WebSocket is not intrinsically limited to an HTTP/1.1 Upgrade path. [RFC 8441](https://www.rfc-editor.org/rfc/rfc8441.html) defines bootstrapping over HTTP/2 and [RFC 9220](https://www.rfc-editor.org/rfc/rfc9220.html) over HTTP/3, with implementation support to verify separately. Browser, reverse proxy and server need a compatible path; the presence of an HTTP/2 page does not prove its WebSocket uses that mechanism. The lesson fixture explicitly tests the HTTP/1.1 route on owned loopback.

The [browser API](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket) exposes a connection, negotiated subprotocol, messages, buffered outbound bytes and closure. A subprotocol such as `lesson.v1` identifies an agreed application protocol; it does not authenticate a user. The native fixture requires that subprotocol, exchanges text and exact binary bytes, performs an orderly close with code/reason, and refuses a message beyond its configured 64-byte payload limit. These are protocol and application-boundary checks, not a durable messaging system.

```mermaid
flowchart LR
    B[Transport bytes] --> F[WebSocket frame parser]
    F --> M[Reassembled text or binary message]
    M --> V[Application schema authorization and bounds]
    V --> W[Owned application work]
    F --> C[Ping pong and close control handling]
    C --> S[Session health and lifecycle]
```

The classic browser WebSocket API does not supply incoming-stream backpressure to the application. A server can overwhelm a client that accepts events faster than it processes them. `bufferedAmount` describes bytes queued for outgoing transmission; a low value is not a receipt from the remote application. Put limits on admission, outstanding work, output bytes and message sizes. For replaceable state, coalesce older updates; for a retained log, pause, persist or disconnect with a defined resume contract. Silent arbitrary dropping can corrupt a command stream.

Protocol ping/pong detects particular session liveness conditions. Browsers answer WebSocket pings without exposing an application ping method; the fixture observes that actual pong. A live pong does not prove a database dependency or UI consumer is healthy. Application heartbeats can additionally report progress, but their interval and failure threshold should follow idle timeouts, battery/network behavior and the required detection budget. A universal “ping every 30 seconds” rule is not a deployment analysis.

WebSocket authorization also differs from browser CORS assumptions. Validate the intended Origin for browser clients, authenticate the session, authorize subscriptions and messages, and define expiry/revocation. Cookies may be sent automatically, so a permissive handshake can enable cross-site WebSocket abuse. A non-browser client can fabricate an Origin header; it is not identity proof. The fixture's [ws server](https://raw.githubusercontent.com/websockets/ws/master/README.md) refuses a foreign Origin on its raw endpoint, while using only public fake identity on the separate Socket.IO endpoint.

## SSE provides parsing and reconnect behavior, not a retained log

[Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html) use a UTF-8 `text/event-stream` response with line-based fields and blank-line event termination. Repeated `data` lines form one event value separated by newlines. `event` selects an event type, `id` influences the event/reconnect identifier, `retry` supplies reconnect timing under the specified rules, and colon-prefixed comments do not dispatch ordinary message events. This framing belongs to the event stream, not individual TCP reads or HTTP body writes.

The fixture sends the following first event, including a comment and a UTF-8 character whose bytes are split across two server writes. The browser reconstructs the text correctly and dispatches one named event with data `café\nsecond line`. The split tests incremental parsing; it makes no claim about a fixed TCP packet boundary.

```text
: keepalive
event: lesson
data: café
data: second line
id: 1
retry: 30

```

An [EventSource](https://developer.mozilla.org/en-US/docs/Web/API/EventSource) dispatches named events to the corresponding listener and unnamed events to `message`. It can reconnect automatically. In the native test, the first connection ends after ID 1, the next request carries `Last-Event-ID: 1`, the server sends ID 2, and the following request carries ID 2. An HTTP 204 response stops automatic reconnection. The browser test checks all of those observations rather than merely inspecting a well-formed event string.

The server must decide what that ID means. It may identify a durable event in an authorized retained log, a snapshot version, or nothing useful after process restart. EventSource does not create storage, promise unlimited history, or persist the application's processing checkpoint. A browser receiving an event and the application durably applying it are different steps. Reconnect logic needs a retention window, cursor validation, gap detection and a resynchronization outcome when history is gone.

For example, a client can reconnect with an older offset and receive an already handled event. Applying a stable event ID idempotently may be correct for a notification projection. A state dashboard may instead request the latest snapshot plus a new cursor. A command result stream must still be tied to the request/operation identity and authorization. Do not treat `Last-Event-ID` as an authentication token or a proof that the user's task completed.

Native EventSource is convenient but its constructor does not expose arbitrary request headers in the same way as `fetch()`. Cookies/credential modes, CORS and server session handling need appropriate configuration; a fetch-based streaming client can use different auth and cancellation APIs but must implement the desired parsing/reconnect contract. SSE itself is text framing. Base64 can represent binary content, while a different HTTP streaming format may be a better fit; “HTTP cannot stream binary” is not the limitation.

Proxy buffering, compression buffers, idle timeouts, response flushing and client connection limits affect delivery. SSE over HTTP/1.1 and multiplexed HTTP/2 deployments have different connection-sharing constraints. A CDN accepting the response does not mean it forwards every update promptly, and an uncacheable stream still needs the product's streaming/timeout settings checked. [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md) connects those edge/origin boundaries to current cache and proxy behavior.

## WebRTC negotiates connectivity, media and data separately

The [WebRTC API](https://www.w3.org/TR/webrtc/) coordinates peer connection state, session descriptions, ICE candidates, media tracks and data channels. An application provides signaling to exchange descriptions and candidates, usually through its existing authenticated service. WebRTC does not specify that application's user login, room authorization or signaling transport. An offer/answer exchange also needs state handling for simultaneous negotiation, errors, track changes and reconnection; it is not just copying two strings once in a happy-path demo.

[ICE](https://www.rfc-editor.org/rfc/rfc8445.html) gathers candidate paths and performs connectivity checks under its procedures. [STUN](https://www.rfc-editor.org/rfc/rfc8489.html) can help discover a server-reflexive mapping and participates in connectivity mechanisms; it does not reliably classify every NAT into a permanent type or guarantee a direct usable route. [TURN](https://www.rfc-editor.org/rfc/rfc8656.html) supplies relayed connectivity when the selected deployment needs it. Required relay fraction, relay transport, firewall compatibility and cost depend on the actual clients and networks.

A server-free story is therefore misleading. Even a successful direct path can depend on signaling, authentication and discovery infrastructure. A selected relay path carries traffic through TURN; a conferencing topology may deliberately use a media server. The [WebRTC project guide](https://webrtc.org/getting-started/turn-server) explains why relay infrastructure matters. There is no universal 10–20% TURN share that substitutes for testing mobile networks, enterprise firewalls and the intended regions.

The native fixture uses two browser peer connections in one owned page, in-memory signaling and `iceServers: []`. It records a selected host/host candidate pair, sends text and binary data, and receives synthetic canvas video. It obtains no camera or microphone permission. These results establish local negotiation, data and media behavior. They say nothing about public STUN, a TURN deployment, Internet loss or whether two users on unrelated networks can connect.

```mermaid
flowchart LR
    A[Endpoint A] <-->|authenticated application signaling| S[Signaling service]
    S <-->|descriptions and candidates| B[Endpoint B]
    A <-->|selected direct path when available| B
    A <-->|relayed path when selected| T[TURN relay]
    T <--> B
    A <-->|separate multiparty topology| F[Media forwarding server]
    F <--> B
```

Media commonly uses RTP/RTCP and secured media transport, with jitter buffers, playout deadlines, congestion adaptation and codec behavior. [RTP](https://www.rfc-editor.org/rfc/rfc3550.html) is not a promise to retransmit every old media sample until it arrives. Sending late video reliably can worsen freshness. The [WebRTC security architecture](https://www.rfc-editor.org/rfc/rfc8827.html) also separates transport security from authenticated application identity and signaling assumptions. “Encrypted” must name the endpoints holding the keys.

A media forwarding server can terminate transport protection and forward streams under its topology. End-to-end media protection beyond that server requires an additional design and key lifecycle; [SFrame](https://www.rfc-editor.org/rfc/rfc9605.html) is one relevant standardized mechanism. A TURN relay, a media server and the application signaling server have different roles and trust boundaries. Do not label every server in the diagram as an interchangeable relay or assume every WebRTC topology protects content from every intermediary.

Multiparty topology changes capacity. A full peer mesh needs one pairwise relationship for each pair of participants; four participants produce six pairs, with each potentially sending to three peers. A selective forwarding architecture changes upload and forwarding patterns without eliminating bandwidth, subscription, identity or server cost. Mixing, forwarding, simulcast/layer selection, recording and end-to-end encryption requirements lead to different designs. A local two-peer test cannot rank their production performance.

[RTCDataChannel](https://www.rfc-editor.org/rfc/rfc8831.html) uses SCTP over the secured WebRTC transport and supports message delivery options. Ordered/reliable delivery and unordered or partially reliable state updates have different semantics. The fixture verifies configured `ordered: false` and `maxRetransmits: 0`, and the browser refuses simultaneous lifetime and retransmission-limit options. It does not inject loss or demonstrate a guaranteed deadline. Datagram-like application behavior should not be confused with an unconstrained raw UDP socket.

The [bufferedAmount interface](https://developer.mozilla.org/en-US/docs/Web/API/RTCDataChannel/bufferedAmount) and its low-buffer threshold/event help an application bound outgoing queues. The peer's negotiated message-size limit, shared congestion and SCTP association behavior still matter. Large messages can affect other work; chunk application data deliberately and preserve its identity, size and reassembly bounds. A successful data-channel `send()` does not prove the peer stored the file.

Use [WebRTC statistics](https://www.w3.org/TR/webrtc-stats/) to observe selected paths, traffic, loss, jitter and decoding at named boundaries. RTT is not end-to-end audio/video presentation delay, packets lost do not directly equal user-visible freezes, and one candidate pair's success does not certify relay fallback. The fixture checks connected SCTP/DTLS state and decoded synthetic video frames while recording its selected candidate types, then closes both peers and tracks.

## gRPC streaming and browser adapters have different capabilities

Native gRPC defines unary, server-streaming, client-streaming and bidirectional-streaming calls. [Core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/) explain independent directions and ordering within a call. A server-streaming RPC is not HTTP/2 server push: it carries messages in the response of the client's RPC. Serialization, compression and schema choices affect size and CPU; binary encoding is not universally a fixed multiple smaller or faster than JSON.

[Flow control](https://grpc.io/docs/guides/flow-control/) helps prevent a receiver from being overwhelmed at the transport/runtime boundary, but buffering and application processing still need budgets. A runtime accepting a write is not necessarily the remote handler applying it. Both directions can wait on each other if the application writes without allowing reads. Bound message sizes, outstanding work and stored state, and define when to acknowledge useful processing.

[Deadlines](https://grpc.io/docs/guides/deadlines/) and [cancellation](https://grpc.io/docs/guides/cancellation/) also do not undo completed effects. Propagate remaining budgets, stop owned work when appropriate, and recover ambiguous operations through authoritative state. [Api Grpc Deep Dive](../../architecture/api-grpc-deep-dive.md) contains the already tested Protobuf/TLS and call-shape exercises, including effects surviving cancellation. Those integrations retain their recorded scope and are not counted again as new tests in this chapter.

The official [gRPC-Web implementation](https://raw.githubusercontent.com/grpc/grpc-web/master/README.md) documents a browser-facing proxy and supported call modes. Its current README supports unary and particular server streaming, while client and bidirectional streaming are not supported by that implementation. Do not infer that every native gRPC example runs unchanged in a browser, or that every other RPC library called “gRPC-compatible” has identical capabilities. Verify the exact client, adapter, wire mode and deployment path.

## Socket.IO is a protocol stack with optional recovery features

[Socket.IO](https://socket.io/docs/v4/) supplies event-oriented application behavior over [Engine.IO](https://socket.io/docs/v4/engine-io-protocol/) sessions and transports, with its own [packet protocol](https://socket.io/docs/v4/socket-io-protocol/). It is not just an unmodified WebSocket wrapper and is not interchangeable with a plain browser WebSocket endpoint. Default negotiation/fallback choices and explicitly forced WebSocket transport are different configurations. The fixture uses WebSocket-only sessions and makes no polling-upgrade claim.

Rooms and namespaces organize connection/event routing. The [room documentation](https://socket.io/docs/v4/rooms/) defines membership and broadcasts; joining a room must follow application authorization rather than trusting an arbitrary room name from a caller. A namespace is not a complete tenant boundary by itself. The native fixture allows two named demonstration rooms, verifies a room broadcast reaches its member and not the other room during that controlled exchange, and rejects an unknown room. Its public fake token illustrates a middleware decision, not a production identity provider.

Socket.IO documents [ordering and arrival guarantees](https://socket.io/docs/v4/delivery-guarantees/) separately. Ordered messages that arrive do not imply every event survives a disconnection. Default delivery is at most once; client retry/ack configuration and server replay require additional behavior. A server's missed broadcasts are not automatically an infinite retained history. The documented server-to-client pattern uses stable event IDs, persistence and client offsets when stronger recovery is required.

An [acknowledgement callback](https://socket.io/docs/v4/emitting-events/) is an application message with a deadline, not an atomic transaction protocol. In the fixture, the server applies one fake in-memory effect immediately and delays its acknowledgement. The client's short acknowledgement deadline expires, yet the effect count is already one. Repeating the same intent ID returns the retained receipt; changing the payload under that ID is refused. This is an actual ambiguity/idempotency contrast, explicitly without durable storage or multi-worker coordination.

```mermaid
flowchart LR
    I[Stable intent ID and immutable command] --> E[Server effect and receipt boundary]
    E --> A[Acknowledgement]
    A --> C[Caller observes success]
    E --> L[Reply lost or deadline expires]
    L --> Q[Query or retry same intent under bounded policy]
    Q --> R[Authoritative receipt or explicit unresolved state]
```

[Connection-state recovery](https://socket.io/docs/v4/connection-state-recovery) is an opt-in feature with retention and adapter constraints, not a universal replacement for application persistence. A recovery attempt can fail, and an application must handle an unrecovered session. The standard [Redis Pub/Sub adapter](https://socket.io/docs/v4/redis-adapter/) has different recovery/storage behavior from adapters designed around retained streams. Adding Redis therefore does not automatically create durable replay or remove every transport's affinity requirement. Check the chosen adapter and deployment together.

Multiple workers add fanout, subscription ownership, presence expiry, recovery offsets, authorization and reconnect-routing decisions. A load balancer can direct a new connection to a different worker while the original worker's in-memory state disappears. For strong application effects, put intent/receipt handling at an appropriate durable boundary rather than relying on room membership or process memory. [Event Driven Architecture](../../architecture/event-driven-architecture.md), [Caching Strategies](../../architecture/caching-strategies.md) and [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md) supply the corresponding state and recovery models.

## WebTransport is a separate evolving client/server option

[WebTransport's W3C document](https://www.w3.org/TR/webtransport/) is a **Candidate Recommendation Snapshot dated July 30, 2026** in the checked publication. The checked [HTTP/3 mapping](https://datatracker.ietf.org/doc/draft-ietf-webtrans-http3/) is `draft-ietf-webtrans-http3-16`, not presented here as a final RFC. Specification maturity, a browser exposing an API and server/proxy support are three different facts to verify. A 2022-era label of “new experimental protocol” is not an adequate current capability description either.

Its client/server model offers reliable streams and unreliable datagrams under the supported transport mapping. [QUIC datagrams](https://www.rfc-editor.org/rfc/rfc9221.html) do not acquire reliable delivery or unlimited message size merely by sharing a connection with streams. Congestion and resource limits still couple work. WebTransport can be useful for application designs needing that combination, but it does not supply WebRTC's complete media/signaling ecosystem or a durable command log. The local fixture does not run a WebTransport server or claim native support/performance certification.

## Recovery is an application state machine

Model a connection's lifecycle separately from a request or subscription. Opening, authenticating, subscribing, receiving, resynchronizing, closing and failing need explicit outcomes. Cancel obsolete attempts and fence callbacks from a superseded connection or request generation. A late update from the previous AI answer should not append to the current answer merely because both callbacks share a text widget.

Reconnect with a bounded backoff and jitter, a meaningful reset condition, and a policy for background/offline clients. Immediate infinite retries from many clients can overload a recovering service. Reopening a transport is only the first step; reauthenticate, reauthorize subscriptions and determine whether retained replay or a fresh snapshot is required. Cursor gaps should produce an explicit resynchronization path rather than silently pretending nothing was missed.

Specify the ordering scope. A TCP connection preserves an ordered byte stream, WebSocket preserves its message semantics, and an application may still merge multiple workers, rooms or partitions without one global order. A sequence number needs a stream identity and generation; an ID needs uniqueness and an application interpretation. Reconnect can introduce duplicates, omissions or a new epoch even when each individual connection behaves correctly.

Backpressure should match event meaning. Replaceable progress can be coalesced to a bounded latest value. A retained history needs storage/admission/replay bounds. Commands need a bounded queue and explicit refusal or recovery when capacity is exhausted. Audio/video needs adaptation to freshness and playout budgets. “Buffer everything until the user reconnects” is an unbounded memory and correctness policy, not an implementation detail.

Deployment extends the state machine across proxy idle timeouts, rolling updates, health/readiness changes, connection draining and credentials. [Network Kubernetes Deep Dive](../03-infrastructure/network-kubernetes-deep-dive.md) shows an existing connection surviving a readiness change; stopping new endpoint selection does not automatically close every old stream. [Network Cloud Modern](../03-infrastructure/network-cloud-modern.md) covers product-specific load-balancer/cache behavior. Test retained sessions and fresh connection admission separately, including dependency failure and credential revocation.

## Run the owned fixture and inspect the actual observations

The [lesson directory](../examples/realtime-lab/package.json) pins ws **8.22.0** and Socket.IO/client **4.8.4** through its package manifest and lock. The Node server listens only on a newly allocated `127.0.0.1` port and prints the URL. Start it in an owned copy of the directory; the following commands install from that lock without lifecycle scripts and start the fixture.

```bash
npm ci --ignore-scripts --no-audit --no-fund
node server.mjs
```

The [Socket.IO checks](../examples/realtime-lab/socketio_checks.mjs) accept that printed URL as their argument and run against a fresh fixture server. Open the same URL in a supported Chromium browser and invoke `await window.runRealtimeLesson()` in its developer console. The [browser checks](../examples/realtime-lab/browser_checks.js) use EventSource, native WebSocket, two local peer connections and synthetic canvas capture. They do not request a camera/microphone or configure external ICE servers. Stop the server and close the owned browser when finished.

The [execution record](../../../900-system/_audits/realtime-network-checks-2026-10-30.json) records **21 browser checks and 11 Node/library checks**, runtime/package identities and cleanup. Synthetic video and host ICE candidates establish the stated local behavior. Intent receipts live only in the fixture process; its Origin and fake-token checks are not a complete production security model. No Internet packet loss, TURN/SFU, WebTransport, adapter recovery or latency benchmark is inferred. The earlier gRPC integrations remain independently recorded rather than duplicated in the new count.

<details>
<summary>A Socket.IO acknowledgement timed out. Can the client safely assume the command was not applied?</summary>

No. The native fixture applies a fake effect before the acknowledgement arrives. Recover through stable intent and authoritative state; a timeout establishes missing observation, not rollback.

</details>

<details>
<summary>EventSource sends Last-Event-ID after reconnect. Does that prove the server has replayed all missed business events?</summary>

No. The server must define retention, authorization, cursor interpretation, gaps and replay. Browser transport/parser state is not a durable application checkpoint.

</details>

<details>
<summary>The WebSocket client has no queued outgoing bytes. Is the remote consumer finished?</summary>

No. bufferedAmount describes a local outgoing queue. Remote parsing, application work and durable effects require separate evidence.

</details>

<details>
<summary>Two local WebRTC peers selected host candidates and decoded synthetic video. What remains untested?</summary>

Real network/NAT/firewall combinations, external signaling identity, STUN/TURN and media-server paths, production capture/permissions, loss/adaptation and user-perceived latency. Local success is useful evidence for the API path, not those deployments.

</details>

Continue with [Network Observability](../04-operations/network-observability.md) and the diagnostic routes in [Networking Overview](../01-fundamentals/networking-overview.md), then the relevant client implementation such as [Android Networking](../../../200-platforms/android/08-data/android-networking.md). Apply the same event identity, lifetime and evidence discipline to mobile backgrounding, reconnect, AI streaming and collaborative interfaces. Their review status remains independent; a link is a prerequisite connection rather than a claim that every surrounding chapter is complete.
