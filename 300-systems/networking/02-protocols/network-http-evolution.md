---
title: "HTTP Evolution: Semantics, Multiplexing, and QUIC"
created: 2025-12-18
modified: 2026-10-28
type: concept
status: published
reviewed: 2026-10-28
verification_scope: "RFCs and current implementation docs; local HTTP/2 and HTTP/3 exercises"
tags:
  - topic/networking
  - networking/protocols
  - networking/http
  - networking/performance
  - networking/quic
  - type/concept
  - level/intermediate
related:
  - "../01-fundamentals/network-transport-layer.md"
  - "network-dns-tls.md"
  - "../01-fundamentals/networking-overview.md"
prerequisites:
  - "../01-fundamentals/network-transport-layer.md"
  - "network-dns-tls.md"
reading_time: 35
difficulty: 5
lang: en
---

# HTTP Evolution: Semantics, Multiplexing, and QUIC

A browser can download a page over HTTP/1.1, HTTP/2, or HTTP/3 and still ask for the same resource, receive the same status, and apply the same caching rules. What changes is how requests and responses are represented, scheduled, and carried across the network. Understanding that separation makes it easier to diagnose a slow application without attributing every problem to its protocol version.

Consider a page that needs an HTML document, a stylesheet, and several images. The stylesheet is small but needed for rendering. An image is large but can arrive later. A useful transport lets the small response make progress without waiting for the whole image. If a packet disappears, it should also avoid delaying unrelated responses unnecessarily. These are two different forms of waiting, and the distinction explains the transition from HTTP/1.1 to HTTP/2 and then to HTTP/3.

This chapter begins with shared HTTP semantics, then examines connection reuse, multiplexing, and QUIC. It finishes with runnable HTTP/2 and HTTP/3 exercises and an operational method for comparing deployments. Read [Network Transport Layer](../01-fundamentals/network-transport-layer.md) for TCP, UDP, reliability, and congestion control; read [Network Dns Tls](network-dns-tls.md) for name resolution and authenticated encryption. The examples do not require access to an external service.

## HTTP meaning survives a change of transport

HTTP defines requests, responses, methods, fields, representations, and status codes. An origin is identified by its scheme, host, and port. A resource is the thing addressed; a representation is data describing its state, such as an HTML page or JSON document. The same resource can have different representations selected through negotiation or other application rules.

A request method expresses the intended operation. `GET` asks for a representation. `HEAD` asks for corresponding response metadata without response content. `PUT` asks to create or replace the target resource's state with the supplied representation. `POST` asks the target to process the supplied representation according to its own semantics. These meanings do not change when the connection switches to HTTP/3. [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) is the shared semantics reference.

Safe methods have essentially read-only requested semantics; a server can still log the request or charge incidental operational costs. Idempotent methods have the same intended server effect when repeated as when performed once. `PUT` and `DELETE` are idempotent by their defined semantics but are not safe. Idempotence does not require identical response codes: a second deletion may report that the resource is already absent.

This matters after a lost response. If the client sends a request and the connection fails, it may not know whether the server processed it. A transport retry is not proof that the first attempt did nothing. A `POST` that charges a card needs an application-level operation identifier, durable deduplication, and a defined replay policy. Reliable packet delivery cannot provide business-level exactly-once execution. [Ai Service Boundaries](../../../400-ai-ml/05-production/ai-service-boundaries.md) and [Databases Transactions Acid](../../databases/databases-transactions-acid.md) explain the state-management side.

Status codes also need their intended interpretation. `200` indicates successful processing under the method's semantics; it does not mean that an AI-generated answer is factually correct. `206` carries partial content. `304` tells a cache that a selected representation has not changed under a conditional request. `412` reports a failed precondition. Transport success, HTTP success, and application success are separate observations.

## Read one HTTP/1.1 message carefully

An HTTP/1.1 message uses a start line, fields, an empty line, and an optional body. The following is a complete conceptual response with a five-byte ASCII body. On the wire, line endings are CRLF; Markdown displays ordinary line breaks.

```http
HTTP/1.1 200 OK
Content-Type: text/plain
Content-Length: 5
Cache-Control: max-age=60
ETag: "greeting-v1"

Hello
```

`Content-Length` counts octets, not characters. Five ASCII letters occupy five bytes, but five Unicode characters may occupy more bytes in UTF-8. A mismatched length can make a persistent connection ambiguous: the receiver might interpret the next response as part of this body. That is why framing is a protocol correctness issue rather than cosmetic metadata.

When the sender does not know the length in advance, HTTP/1.1 can use chunked transfer coding. Each chunk starts with a hexadecimal byte count. The zero-length chunk ends the content, followed by any trailers and the final empty line. This byte-string example makes the framing visible:

```python
wire = b"5\r\nHello\r\n6\r\n World\r\n0\r\n\r\n"
assert len(b"Hello") == 5
assert len(b" World") == 6
```

A corresponding response uses `Transfer-Encoding: chunked` instead of inventing a content length. Implementations must follow the framing rules and reject dangerous ambiguity; applications should let a maintained HTTP library produce the wire format. Inconsistent interpretation by a proxy and origin is one root of request smuggling. [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.html) specifies HTTP/1.1 parsing and message framing.

HTTP/2 and HTTP/3 carry content in their own frames and do not use HTTP/1.1 chunked transfer coding. Application streaming still exists: a server can send content incrementally. The fact that an SDK calls an application event a “chunk” does not mean that the wire uses HTTP/1.1 chunks. This distinction is particularly useful when debugging streamed model responses or server-sent events.

## Reuse a connection, then ask what still has to wait

HTTP/1.0 commonly used a separate connection for each exchange, though persistent-connection extensions existed. HTTP/1.1 made persistence the default when framing and connection state permit it. A client does not need to add `Connection: keep-alive` to every HTTP/1.1 request. `Connection: close` signals closure after the exchange.

Reusing a connection can avoid repeated setup and let a transport retain useful congestion-control state. It does not guarantee that the connection remains open indefinitely. Servers, clients, proxies, and networks can impose idle timeouts or close it. A connection pool must tolerate a socket that looked reusable but has since become unusable.

HTTP/1.1 pipelining allows a client to send several requests before receiving all the responses, but responses must be sent in request order. A server may process work concurrently; it still cannot place the second complete response ahead of the first on that connection. A slow first response therefore delays later responses even when their content is ready. This is HTTP-level head-of-line blocking.

Multiple connections can provide parallelism, at the cost of additional setup, state, and independently competing congestion control. Browser connection limits are implementation policies, not a universal protocol constant of six or eight. Domain sharding historically worked around such limits by distributing resources across hostnames, but extra hostnames can create DNS, TLS, and connection overhead. Do not carry that optimization into a different deployment without measurement.

A useful counterexample to “HTTP/1.1 is always sequential” is a reverse proxy with a pool of ten upstream connections. It can forward ten requests concurrently even if each connection carries one active exchange. The absence of multiplexing within one connection is not the absence of concurrency throughout the system.

## HTTP/2: independent HTTP streams over an ordered byte stream

HTTP/2 separates an exchange into binary frames associated with a stream identifier. Frames from different streams can be interleaved on one connection. A small stylesheet response can complete while a large image response remains open. This removes the response-order constraint of HTTP/1.1 pipelining for those independent streams.

[The current HTTP/2 specification, RFC 9113](https://www.rfc-editor.org/rfc/rfc9113.html), supersedes RFC 7540. Client-initiated streams use odd identifiers; server-initiated streams use even identifiers under the defined rules. Stream identifiers are not application request IDs and should not be treated as globally unique across connections.

| Frame | Role | What it does not establish |
|---|---|---|
| `HEADERS` and `CONTINUATION` | Carry a compressed field section | Truth or authorization of the represented request |
| `DATA` | Carry content for a stream | The boundaries of application messages inside that content |
| `SETTINGS` | Exchange connection settings | Unlimited concurrency or memory |
| `WINDOW_UPDATE` | Increase flow-control credit | Network capacity or a latency guarantee |
| `RST_STREAM` | Terminate a stream | Rollback of an operation already performed |
| `PING` | Check connection responsiveness | Health of a database or application dependency |
| `GOAWAY` | Signal connection shutdown and processing boundaries | Permission to blindly replay every outstanding operation |

The older priority-tree mechanism and `PRIORITY` frame are deprecated in RFC 9113. [RFC 9218](https://www.rfc-editor.org/rfc/rfc9218.html) defines an extensible priority scheme. A priority is a scheduling signal, not a promise that a resource will arrive first. Browser scheduling, server behavior, available data, congestion, and flow control all affect the outcome.

HTTP/2 request fields include pseudo-fields such as `:method`, `:scheme`, `:authority`, and `:path`. A response has `:status`. A tool may display them as a readable request or status line, but an HTTP/2 packet does not contain a textual `GET / HTTP/2` start line. Connection-specific HTTP/1.1 fields must not simply be copied into HTTP/2 messages.

### Flow control is different from congestion control

Flow control protects a receiver from more data than it is ready to accept. HTTP/2 applies flow-control windows to both streams and the connection. If the receiver does not consume data and replenish credit, a sender can stall even on a fast, lossless network. This is often relevant to streaming APIs whose clients stop reading while leaving the request open.

Congestion control protects the network from excessive offered traffic. It reacts to the transport's view of path capacity and loss. Increasing an HTTP/2 stream window does not increase the available network bandwidth. Increasing concurrency can improve utilization until it instead produces queues, memory pressure, or worse tail latency.

### Why TCP still creates a shared waiting point

TCP delivers an ordered byte stream. If bytes are missing, later received bytes cannot be delivered past that gap to the application until the gap is repaired. HTTP/2 frames for several streams share this byte stream. Consequently, loss affecting one region can delay delivery of later bytes belonging to other streams.

This does not mean that every loss freezes every stream from the beginning. Data already delivered stays delivered; a response that is already complete does not become incomplete. The blocked material is later data behind the missing range. Nor did HTTP/2 create TCP's ordering rule: multiplexing exposed more independent application work to the same ordered transport.

Whether HTTP/2 outperforms several HTTP/1.1 connections depends on workload, connection warmth, network conditions, and implementation. There is no universal threshold at which one percent packet loss makes HTTP/2 a fixed percentage slower. A useful experiment holds the workload and server behavior constant while changing the transport and recording latency distributions and failure rates.

### HPACK compresses fields, not response content

[HPACK, RFC 7541](https://www.rfc-editor.org/rfc/rfc7541.html), uses a static table, a connection-scoped dynamic table, and optional Huffman coding for strings. Repeated fields can be represented more compactly than sending their full text each time. Compression depends on actual field values, table state, and encoding choices; a fixed “30–50% saving” is not a protocol guarantee.

Dynamic table indices change as entries are inserted and evicted. A diagram that gives a header a permanent dynamic index is misleading. Sensitive values also deserve careful handling, including whether indexing is appropriate. Field compression is separate from compressing a response body with a content encoding such as gzip or Brotli.

## HTTP/3: HTTP on QUIC, not unreliable HTTP on UDP

HTTP/3 maps HTTP semantics onto QUIC streams. QUIC uses UDP as its packet substrate but supplies its own reliable stream delivery, flow control, congestion control, and cryptographic integration. UDP's lack of those properties is not inherited unchanged by an HTTP/3 application. [RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html) defines QUIC transport; [RFC 9114](https://www.rfc-editor.org/rfc/rfc9114.html) defines the HTTP mapping.

Using UDP made it possible to deploy a new transport through existing operating-system interfaces and reduce dependence on changes to TCP implementations and middleboxes. It does not mean UDP passes through every firewall. Some paths block or impair UDP, and an HTTPS service needs a suitable TCP-based alternative when serving those clients.

QUIC provides ordering within a stream without requiring all application streams to share one ordered delivery sequence. Missing data on one stream need not prevent delivery of already received data on another. That is the transport-level head-of-line benefit. It is narrower than “HTTP/3 eliminates all blocking.”

```mermaid
flowchart TD
    A[Several HTTP responses] --> B[HTTP/2 frames on one TCP byte stream]
    A --> C[HTTP/3 on separate QUIC streams]
    B --> D[Missing bytes delay later TCP delivery]
    C --> E[Missing bytes delay their affected streams]
    E --> F[Other received stream data can be delivered]
    C --> G[Congestion and connection resources remain shared]
```

A lost QUIC packet can contain data from more than one stream, so more than one stream can be affected. Loss recovery and congestion control also have connection-wide consequences. Streams can share a flow-control limit, a CPU, an application dependency, or a saturated link. If the server waits for one database query before generating all responses, the transport cannot create independence that the application does not have.

HTTP/3 request streams are client-initiated bidirectional QUIC streams. Control and compression instructions use designated unidirectional streams. HTTP/3 stream numbering and frame formats are not HTTP/2's numbering and formats carried unchanged over UDP. Use a protocol-aware implementation and diagnostic tool rather than interpreting a UDP capture as a sequence of HTTP/2 frames.

### QPACK manages compression dependencies

HPACK relies on ordered processing of its compression context. QUIC allows independent streams to arrive out of order, so HTTP/3 uses [QPACK, RFC 9204](https://www.rfc-editor.org/rfc/rfc9204.html). QPACK separates encoder and decoder instructions and tracks which dynamic entries a field section requires.

A field section can still block if it references a dynamic-table entry that has not arrived. The peer's blocked-stream setting limits this exposure. An encoder can avoid risky references and send literals or acknowledged entries, potentially using more bytes. This is an explicit compression-versus-blocking tradeoff, not a claim that QPACK makes dependency waiting impossible or always rare.

### TLS, handshakes, and the meaning of 0-RTT

QUIC integrates the TLS 1.3 handshake as specified in [RFC 9001](https://www.rfc-editor.org/rfc/rfc9001.html). It does not send application traffic as an ordinary TCP TLS record stream. Application data receives authenticated encryption, while some information needed for packet routing and protocol operation remains observable. Initial protection also has different confidentiality properties from established application traffic, so “every header is secret” is too broad.

For a new TCP connection followed by a full TLS 1.3 handshake, a simplified no-loss model accounts for approximately one round trip for TCP and another for TLS before an ordinary protected application request. Older TLS versions, resumption, TCP Fast Open, address resolution, and connection reuse can change the sequence. A full QUIC handshake integrates transport and cryptographic establishment and can permit application sending after roughly one round trip in the simple case. Retry and path conditions can add work.

These counts describe setup before sending particular data, not time until the complete response appears on screen. A request still travels to the server, the server performs work, and the response travels back. DNS, queues, transfer size, and rendering can dominate the observed time. Never label 0-RTT as zero request latency.

With suitable retained state, a client can send early data before waiting for the new handshake to finish. The server may reject early data. More importantly, early data can be replayed. [RFC 8470](https://www.rfc-editor.org/rfc/rfc8470.html) defines HTTP handling, including `Early-Data: 1` and `425 Too Early`.

The method alone is insufficient to declare a request harmless. A badly designed `GET /charge-card` remains dangerous despite its name; a read endpoint might also expose replay-sensitive information or consume a limited resource. `PUT` and `DELETE` are idempotent but unsafe, so “idempotent means safe for early data” is the wrong rule. Decide which operations are replay-tolerant and keep the default conservative.

A `425` response means the server is unwilling to risk processing a possibly replayed request. A retry following that response must not itself be sent in early data. This is not a general retry code for any transient error. A trusted TLS terminator must communicate early-data state correctly; an arbitrary client-supplied header must not become evidence that a request passed a security check.

### Connection migration and address validation

A conventional TCP connection is tied to its endpoint addresses and ports. QUIC connection IDs can let a connection survive a change of network path, such as NAT rebinding or a client moving between Wi-Fi and cellular connectivity. Connection IDs are not universally fixed 64-bit values, and implementations can issue and rotate them.

Migration still requires path validation and usable connectivity. `PATH_CHALLENGE` and `PATH_RESPONSE` help validate a new path. A network transition can cause delay or loss, and endpoint policy can restrict active migration. QUIC does not promise a seamless handoff on every device and network. Changing client path also does not automatically move server connection state to a different backend.

Before validating an address, QUIC limits amplification: an endpoint must not send more than three times the bytes received from that unvalidated address under the specified accounting rules. Client datagrams containing Initial packets must have UDP payloads of at least 1,200 bytes, padded when necessary. A teaching example based on a valid 200-byte client Initial datagram would therefore be misleading.

Retry is one address-validation mechanism; it is not the only one and can add latency. Load balancers must route packets to the endpoint holding the relevant QUIC state or use a coordinated design. Simply changing the destination backend behind a connection ID is not a complete migration strategy.

## Caching and conditions often matter more than the transport

A cache can eliminate a network transfer or reduce it to validation. Those savings can exceed the benefit of changing HTTP versions. [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html) explains freshness, validation, and shared-cache behavior. A protocol upgrade does not repair an incorrectly cacheable private response.

`Cache-Control: max-age=60` allows freshness for the specified lifetime under the cache rules. `no-cache` means the stored response requires validation before reuse; it does not mean “never store.” `no-store` instructs caches not to store the message. `private` restricts shared-cache storage. `Vary` identifies request fields that affect representation selection, so a cache does not reuse the wrong negotiated variant.

Suppose a client has a stored representation with `ETag: "policy-v3"`. Once validation is needed, it can send:

```http
GET /policy HTTP/1.1
Host: example.test
If-None-Match: "policy-v3"
```

If the selected representation still matches, the server can return `304 Not Modified` with relevant metadata and no response content. The cache then reuses its stored content under the updated rules. `If-None-Match` takes precedence over `If-Modified-Since` when both are present; the fields are not two independent votes on whether to send a body.

For concurrent editing, `If-Match` has a different purpose. A client reads a strong validator, changes a document, and submits the update only if that version still matches. If someone else changed it first, the server can return `412 Precondition Failed`. The server must enforce the comparison and update atomically; checking the ETag in application code and then issuing an unprotected later write can still lose an update. This connects HTTP conditions to database concurrency control.

Range requests can resume or selectively retrieve content. Byte positions are inclusive: `bytes=0-999` requests 1,000 bytes, not 999. A satisfied response may look like this, with the actual body omitted from the display:

```http
HTTP/1.1 206 Partial Content
Content-Range: bytes 0-999/5000
Content-Length: 1000
Content-Type: application/octet-stream
```

A server can ignore a range and send a full response; an unsatisfiable range can result in `416`. When resuming a download, use an appropriate `If-Range` validator so that a changed representation does not get spliced onto bytes from an old version. A range applies to the selected representation, including its content coding; compression and range handling need deliberate implementation.

## Server push, preload, and early hints are different mechanisms

HTTP/2 and HTTP/3 specifications include server push, but specification support does not imply support in a target browser. Chrome disabled HTTP/2 server push starting with Chrome 106, as documented in its [removal announcement](https://developer.chrome.com/blog/removing-push). A new browser-oriented tutorial should not present push as a generally available optimization.

Push could waste bandwidth when the server guessed that the client needed a resource already in its cache. It could also compete with more important transfers. A versioned resource URL helps cache correctness but does not restore a browser feature that has been removed.

A preload instruction lets the client initiate a fetch earlier. [103 Early Hints, RFC 8297](https://www.rfc-editor.org/rfc/rfc8297.html), lets a server send useful fields before the final response, for example a `Link` hint for a stylesheet. The client remains responsible for deciding whether and how to fetch it. Support and benefit must be verified through the complete client–proxy–origin path.

Neither mechanism fixes a poor resource dependency graph. If the HTML references a script that discovers another script that finally discovers a stylesheet, reducing unnecessary discovery steps may matter more than protocol tuning. [Network Latency Optimization](../04-operations/network-latency-optimization.md) connects this to application-level performance.

## Negotiate and observe the protocol actually used

HTTPS clients commonly negotiate HTTP/2 through TLS ALPN using `h2`. HTTP/2 also supports cleartext prior knowledge in suitable controlled deployments. The older HTTP/1.1 Upgrade mechanism involving `h2c` is deprecated by RFC 9113. Cleartext prior knowledge is useful for a local teaching fixture; it is not a general repair for a broken authenticated HTTPS path.

HTTP/3 discovery can use an [Alt-Svc advertisement](https://www.rfc-editor.org/rfc/rfc7838.html), such as:

```http
Alt-Svc: h3=":443"; ma=86400
```

This advertises an alternative service for the origin with a maximum advertised lifetime. It does not prove that the client successfully reached that service or used it for the current response. [HTTPS/SVCB DNS records, RFC 9460](https://www.rfc-editor.org/rfc/rfc9460.html), provide another mechanism for conveying service information. Certificate validation and origin authority still matter.

Inspect your client before testing. These commands report features and request a protocol from an endpoint you operate or are authorized to test:

```sh
curl --version
curl --http2 -sS -o /dev/null -w '%{http_version}\n' https://your-test-origin.example/
curl --http3 -sS -o /dev/null -w '%{http_version}\n' https://your-test-origin.example/
curl --http3-only -sS -o /dev/null -w '%{http_version}\n' https://your-test-origin.example/
```

The URLs are placeholders. `--http3` permits fallback; `--http3-only` is useful when the purpose is specifically to test HTTP/3. An HTTP/3-capable curl build is required. The review machine's system curl advertised HTTP/2 but not HTTP/3, so the HTTP/3 exercise below uses a dedicated Go client. The [curl HTTP/3 guide](https://curl.se/docs/http3.html) explains build requirements and its connection-racing behavior.

In browser developer tools, inspect the negotiated protocol for each request and compare it with edge and origin logs. A browser-to-CDN request may use HTTP/3 while the CDN-to-origin connection uses HTTP/1.1. That is a valid layered deployment, not contradictory evidence. Keep handshake failures, fallback, and application errors separate in telemetry.

## Run a real HTTP/2 multiplexing experiment

The [Node.js fixture](../examples/http2_multiplexing.cjs) uses the built-in `node:http2` module and a loopback server on an automatically allocated port. It deliberately uses cleartext prior knowledge to isolate HTTP/2 behavior without certificate setup. Do not expose that teaching listener to a network. The public [Node HTTP/2 API documentation](https://nodejs.org/api/http2.html) describes the secure-server variant for TLS deployments.

Run from the vault root:

```sh
node 300-systems/networking/examples/http2_multiplexing.cjs
```

The fixture starts `/slow`, leaves its stream open, and then requests `/fast` on the same session. It asserts that the fast response completes before the slow response's headers are sent. Only then does it release the slow response. This uses an explicit gate rather than a fragile assumption that two timers will fire in a particular order.

The central server behavior is:

```javascript
if (headers[':path'] === '/slow') {
  slowStream = stream;
  signalSlow();
  return; // The test releases this response after /fast completes.
}
stream.respond({ ':status': 200, 'content-type': 'text/plain' });
stream.end('fast response');
```

The full file also handles unknown paths, checks distinct stream IDs and a single session, closes resources, and has a timeout. It was executed with Node.js 25.4.0. Its output confirms one specific property: HTTP-level response independence. It does not inject TCP packet loss or measure a production latency improvement.

One subtle implementation error in the previous example was registering two stream handlers that could both respond to the same request. A response should have one owner. If several modules contribute behavior, route or compose them explicitly rather than allowing competing handlers to send headers twice.

## Run a real HTTP/3 exchange with certificate verification

The [Go HTTP/3 fixture](../examples/http3-lab/http3_test.go) runs a server and client over an owned loopback UDP socket. It uses `github.com/quic-go/quic-go` pinned to `v0.64.1`; the [module file](../examples/http3-lab/go.mod) and [checksums](../examples/http3-lab/go.sum) record the dependency boundary. This version requires Go 1.26, which a suitably configured Go installation can obtain through its normal toolchain mechanism.

```sh
cd 300-systems/networking/examples/http3-lab
go test -v ./...
```

The test generates an ephemeral certificate with a loopback IP subject alternative name. The client trusts that certificate explicitly. A second client with an empty trust pool must reject it. No `InsecureSkipVerify` flag is used, and no long-lived private key is written into the vault.

The relevant client construction uses the current API:

```go
transport := &http3.Transport{
    TLSClientConfig: &tls.Config{RootCAs: roots, MinVersion: tls.VersionTLS13},
}
defer transport.Close()
client := &http.Client{Transport: transport, Timeout: 5 * time.Second}
```

Here `roots` is the certificate pool created by the fixture. The full test imports the necessary packages, starts the server, and checks the response protocol and body. `http3.Transport` implements Go's `http.RoundTripper` interface; that does not mean the current concrete type is named `http3.RoundTripper`. See the [quic-go client](https://quic-go.net/docs/http3/client/) and [server](https://quic-go.net/docs/http3/server/) guides.

As in the HTTP/2 experiment, one handler waits while another completes. The test then releases the waiting handler and checks cleanup. It passed using Go 1.26.0 and quic-go 0.64.1. It verifies a real HTTP/3 exchange and certificate trust behavior, not early data, network migration, packet-loss recovery, or Internet deployment performance.

To study those additional properties, design separate experiments with an owned network emulator and explicit assertions. A successful loopback request is a useful integration check, but the absence of loss and path changes means it cannot validate claims about either.

## Reverse proxies: configure each hop deliberately

A proxy terminates one HTTP connection and creates or reuses another. Client-side protocol, upstream protocol, upstream pool size, buffering, and application concurrency are separate settings. A single incoming HTTP/2 connection can feed several HTTP/1.1 upstream connections. The system becomes serial only if its actual resource limits or behavior make it serial.

The current [Nginx proxy-module documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_http_version) supports `proxy_http_version 2` from version 1.29.4, requiring the HTTP/2 module. It documents a default of HTTP/1.1 from 1.29.7; earlier versions defaulted to HTTP/1.0. Therefore both “Nginx can never proxy ordinary HTTP/2 upstream” and “every Nginx accepts `proxy_http_version 2.0`” are incorrect. The documented value is `2`, and installed version/build support matters.

For an HTTP/1.1 upstream pool, an illustrative configuration is:

```nginx
upstream application {
    server 127.0.0.1:8080;
    keepalive 32;
}

server {
    listen 443 ssl;
    http2 on;
    server_name app.example;
    ssl_certificate /configured/path/fullchain.pem;
    ssl_certificate_key /configured/path/key.pem;

    location / {
        proxy_pass http://application;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
    }
}
```

This is a template for an existing Nginx deployment, not a self-contained lab configuration. The certificate paths, hostname, backend, and resource limits must be supplied. `keepalive 32` configures cached idle upstream connections per worker; it is not a universal cap on concurrent upstream work. The example deliberately demonstrates that HTTP/2 at the edge can coexist with HTTP/1.1 upstream.

The current [HTTP/2 module documentation](https://nginx.org/en/docs/http/ngx_http_v2_module.html) uses `http2 on`. Several older `http2_max_*` directives and push-related directives are obsolete. Do not paste an old tuning block into a new deployment and assume all values remain meaningful.

For HTTP/3, the [Nginx HTTP/3 module](https://nginx.org/en/docs/http/ngx_http_v3_module.html) needs an appropriate build and TLS library and remains documented as experimental. Its configuration can include both a QUIC UDP listener and a TLS TCP listener, with an Alt-Svc advertisement. Early-data support depends on Nginx and TLS-library versions; setting `ssl_early_data on` is not sufficient on every build. The examples here were checked against documentation, but no Nginx binary was available for a configuration test on the review machine.

Before enabling a feature in a real service, run its configuration validator, verify the negotiated protocol on each hop, and test the intended fallback. Buffering deserves special attention for streaming APIs: a proxy can accumulate small writes and delay visible tokens even when the underlying transport supports streaming. Switching from HTTP/2 to HTTP/3 does not automatically change that buffering policy.

## Measure a workload, not a protocol slogan

A useful comparison holds the response content, cache state, backend work, connection policy, and offered load constant. Separate cold connection establishment from requests on a warm connection. Include realistic resource sizes and concurrency, because a single tiny request does not exercise multiplexing in the same way as a page with many dependencies.

Record latency distributions, completed and failed requests, bytes transferred, CPU, memory, and connection reuse. For a user-facing page, measure the rendering outcome as well as transport timing. Time to first byte includes server work and queueing; it is not a direct measurement of handshake cost. A lower mean can coexist with a worse high-percentile experience.

A synthetic example makes the denominator problem clear. If one benchmark opens ten connections and another opens one connection with ten streams, it changes more than HTTP syntax. If one reuses a TLS session and the other creates a new session for each request, it changes setup cost. Comparing the resulting requests-per-second figures without these details attributes all differences to the wrong variable.

For HTTP/3, include clients and paths where UDP works and where fallback is needed. Adoption rate alone is not a success criterion: the proportion using HTTP/3 depends on client capabilities, discovery, network paths, and connection history. An arbitrary alarm such as “below 80% means broken” has no general basis. Establish a baseline for your population and investigate changes alongside failure and latency evidence.

Do not copy generic kernel buffer settings or enable every transport optimization before observing a bottleneck. QUIC CPU cost depends on implementation, packet processing, cryptography, batching, offloads, and workload. There is no universal “TCP does 10 Gbit/s per core and QUIC does 5–7” ratio. A tuning change should have a hypothesis, a controlled measurement, and a rollback.

At a load balancer, distinguish connection-level routing from request-level routing. One long-lived connection can carry much more traffic than another, so counting connections alone can hide imbalance. An L7 proxy can make per-request decisions; a QUIC-aware L4 design needs consistent routing of connection state. HTTP/3 connection migration is not automatic server-side load redistribution.

## Diagnose the layer that is actually failing

If a response starts late, first separate client queueing, name resolution, connection establishment, server queueing, application work, and response buffering. A waterfall label such as “stalled” is not proof of TCP head-of-line blocking. If an agent's streamed answer pauses, inspect the model service, proxy buffering, and client consumption before blaming QUIC.

If unrelated requests stall together, inspect shared resources: the transport connection, connection-level flow control, upstream pool, event loop, database pool, and downstream dependency. Multiplexing lets work coexist; it does not create infinite backend capacity. Bound concurrency to keep queues and cancellation behavior understandable.

If HTTP/3 fails but HTTP/2 succeeds, inspect UDP reachability, certificate validation, discovery, endpoint configuration, and client support. Do not “fix” certificate failures by disabling verification. If a mobile path change fails, examine migration support and validation rather than assuming a connection ID guarantees uninterrupted service.

For packet-level investigation, remember that HTTPS protects HTTP/1.1 as well as newer versions. Text framing does not make encrypted HTTP/1.1 readable in a packet capture. TLS key logging and protocol traces can help in a controlled debugging environment, but those artifacts may expose sensitive traffic and need limited access and retention. Application logs should record useful request and timing identifiers without indiscriminately copying authorization fields, cookies, or full bodies.

## Practice and further study

Run both local fixtures and explain what each proves. Then describe a scenario in which both pass but the production application is slow: for example, all handlers wait for a saturated database pool. This separates protocol correctness from service capacity.

Next, reason through a lost response to `POST /orders`. Identify which component can determine whether the order exists and how a retry can refer to the same intended operation. Explain why neither TCP reliability nor QUIC stream independence answers that business question. Continue to [Api Design](../../architecture/api-design.md) and [Distributed Transactions 2Pc Saga](../../architecture/distributed-transactions-2pc-saga.md) for the contract and distributed-state implications.

For caching, calculate the length of `bytes=1000-1999`, explain the difference between `no-cache` and `no-store`, and describe why a resumed download needs a validator. For security, explain why `PUT` can be idempotent yet unsuitable for unqualified early-data execution. For transport, identify a dependency that can still block an HTTP/3 stream despite independent delivery.

Use the RFCs in a deliberate order: RFC 9110 for shared meaning, RFC 9111 for caching, RFC 9112 for HTTP/1.1 framing, RFC 9113 for HTTP/2, then RFC 9000/9001 and RFC 9114 for QUIC and HTTP/3. Read HPACK and QPACK after you can explain why ordered compression state becomes a problem across independent streams.

Ilya Grigorik's freely available [High Performance Browser Networking](https://hpbn.co/http2/) develops the performance intuition behind latency, connection reuse, and browser networking. Treat historical implementation details in the book as historical and use current RFCs and implementation manuals for today's configuration. [Network Realtime Protocols](network-realtime-protocols.md) extends the story to SSE, WebSocket, and RPC; [Networking Overview](../01-fundamentals/networking-overview.md) places these application protocols in the wider network stack.
