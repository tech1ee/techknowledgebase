---
title: "OS Networking: Socket Ownership, Readiness, Packet Paths, and Linux Policy"
created: 2025-12-18
modified: 2026-10-30
technical_review: 2026-10-30
type: concept
status: published
lang: en
tags:
  - topic/networking
  - networking/os
  - linux/kernel
  - networking/sockets
  - type/concept
  - level/intermediate
related:
  - "../01-fundamentals/networking-overview.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../01-fundamentals/network-ip-routing.md"
  - "network-docker-deep-dive.md"
  - "network-cloud-modern.md"
prerequisites:
  - "../01-fundamentals/network-fundamentals-for-developers.md"
  - "../01-fundamentals/network-transport-layer.md"
  - "../01-fundamentals/network-ip-routing.md"
difficulty: 7
---

# OS Networking: Socket Ownership, Readiness, Packet Paths, and Linux Policy

A backend can stop accepting requests while its machine still answers ping. The listener may exist, the TCP handshake may complete, and a firewall may permit the packets, yet the process can have no descriptors left for `accept()`. A different service may accept connections normally but lose progress because its event loop reads only part of an edge-triggered socket buffer. These failures live between protocol behavior and application design. Understanding that boundary makes diagnosis more precise than increasing every queue and buffer.

This chapter follows one request from a process's socket through the Linux stack and policy hooks, then returns to ownership, event loops, isolation and observation. [Network Transport Layer](../01-fundamentals/network-transport-layer.md) explains the transport contract; [Network Ip Routing](../01-fundamentals/network-ip-routing.md) explains next-hop selection. Here the question is how the operating system exposes and implements those contracts. Linux-specific details are labeled because BSD, macOS and Windows have different event and packet-processing interfaces. Knowing the names of Linux structures does not imply that the same implementation exists on every platform.

By the end, you should be able to explain why a duplicated descriptor survives another descriptor's closure, why readiness can announce an error or EOF, why one nftables `accept` can be followed by a drop, and why a namespace is useful without being a separate kernel. The [owned Linux exercise](../examples/linux_os_runtime.py) makes these distinctions observable. It uses synthetic local traffic; it does not apply host firewall changes or claim a throughput benchmark.

## A socket is an object; a descriptor refers to it

A socket is a communication endpoint with a family, type, protocol, options and evolving state. An IPv4 TCP connection has local and remote endpoint information, but the socket is not simply the string `IP:port`. A newly created socket may have neither a bound address nor a peer. A listening socket and the connected socket returned by `accept()` are distinct objects. UDP and Unix-domain sockets further show why a TCP tuple is an incomplete definition. The [Linux socket interface](https://man7.org/linux/man-pages/man7/socket.7.html) organizes these families, types and options.

A process uses a file descriptor, a small integer in its descriptor table, to refer to an open resource. The integer is local to that process and can be reused after closure. Descriptor 7 in a log is therefore insufficient to identify one connection across time. Useful connection identity also includes process instance, lifetime and application context. Passing a descriptor to another component transfers or shares ownership according to the component's contract; merely copying the integer does not create an independent resource.

[Duplicating a descriptor](https://man7.org/linux/man-pages/man2/dup.2.html) creates another reference to the same open file description. File status flags such as `O_NONBLOCK` belong to that shared description, while close-on-exec is a descriptor flag. Changing nonblocking mode through one duplicate can affect another owner using the same underlying socket. In the exercise, `fcntl()` through the duplicate changes the original descriptor's observed flags. Closing the original then leaves the duplicate able to receive a byte. The socket's lifetime has not ended just because one reference disappeared.

```mermaid
flowchart LR
    A[Process descriptor 7] --> O[Shared open file description]
    B[Duplicated descriptor 11] --> O
    O --> S[Socket state and buffers]
    C[Close descriptor 7] --> D[Descriptor 11 still holds a reference]
    D --> O
```

This shared ownership matters for cleanup and concurrency. A library that changes blocking flags behind another owner's back can alter unrelated code paths. A leaked duplicate can keep a connection alive after the component thought it had closed it. Conversely, a stale event record can refer to an integer that now identifies another object. Event-driven servers need a connection object or generation discipline, explicit deregistration, and one clear owner for closure.

[Closing a descriptor](https://man7.org/linux/man-pages/man2/close.2.html) releases that reference. `shutdown()` changes communication directions on the underlying socket. Closing one duplicate and shutting down the socket are different actions: the first can leave other references usable, while the second changes the communication state those references share. The exact interaction between an in-flight syscall, another thread's close, descriptor reuse and errors requires platform-specific care. Blindly retrying a failed `close()` can target a reused descriptor on Linux; design cleanup around documented semantics rather than a generic retry loop.

Unix's common descriptor interface is valuable, but “everything is a file” is an organizing analogy. Sockets, regular files, pipes, timer descriptors and notification descriptors do not support every operation identically. In particular, an ordinary regular file is not an epoll event source on Linux. Monitoring a directory for changes requires a suitable notification interface such as inotify, not registering the regular file and expecting disk I/O completion events.

## From creation to an accepted connection

The familiar socket calls expose separate transitions. The following signatures are conceptual C/POSIX shapes, not a complete server listing; consult each platform's headers for the exact declarations and error handling.

| Operation | What it establishes | What it does not establish |
|---|---|---|
| `socket(family, type, protocol)` | A new endpoint and descriptor | An address, peer or working route |
| `bind(fd, address, length)` | A local address association subject to policy | A listening service or remote reachability |
| `listen(fd, backlog)` | A passive connection-oriented endpoint | Application processing of queued connections |
| `accept(fd, ...)` | A new connected socket | Authentication or a completed request |
| `connect(fd, ...)` | A peer association or connection attempt | A successful application transaction |
| `send()` / `write()` | Bytes accepted under the call's result | Peer parsing, durable commit or message boundaries |
| `recv()` / `read()` | Available bytes, EOF, or an error | A complete application message unless the protocol says so |
| `shutdown()` / `close()` | Directional shutdown or reference release | Remote cancellation or rollback |

`bind()` is not restricted to servers. A client can bind to a selected local address or port before connecting. A server may listen on a wildcard address, making its scope broader than loopback. `0.0.0.0` is an IPv4 wildcard binding, not a concrete address to advertise to every client. IPv6 wildcard and dual-stack behavior depend on options and platform policy. Inspect the actual listener rather than inferring address families from a configuration's friendly hostname.

On Linux, [listen's backlog](https://man7.org/linux/man-pages/man2/listen.2.html) concerns completely established connections waiting to be accepted and is capped by `somaxconn`. Incomplete handshake state has other controls. The backlog is neither the number of requests the server can execute nor an unlimited way to absorb overload. A backlog can reduce immediate refusals during a short burst while increasing waiting time beyond client deadlines. Sustainable admission still depends on available descriptors, workers, memory and downstream capacity.

`accept()` returns a new descriptor without transforming the listener into that connection. Closing the listener prevents future acceptance through that reference; accepted sockets have their own lifetimes. The [Linux accept documentation](https://man7.org/linux/man-pages/man2/accept.2.html) also states that the new socket does not inherit file status flags such as `O_NONBLOCK`. An event-driven C server should use `accept4()` with the desired supported flags or set them explicitly and check errors. Language runtimes may impose additional behavior; do not infer raw syscall flags solely from a high-level object's cached mode.

For nonblocking connection establishment, `EINPROGRESS` means the attempt continues. Writable readiness later is a reason to inspect the result, not proof of success. [The connect contract](https://man7.org/linux/man-pages/man2/connect.2.html) calls for checking `SO_ERROR`. The local exercise observes both outcomes: a successful listener connection returns zero error, while a connection to a bound but non-listening endpoint becomes writable with `ECONNREFUSED`. Reading `SO_ERROR` consumes the pending error, so record it before another diagnostic action changes what a later read sees.

A refused connection, timeout, TLS failure and application rejection describe different stages. A refusal can arise from a reset generated by a closed endpoint or a rejecting intermediary. A timeout establishes that the caller's observation budget expired; it does not identify the exact drop point. An HTTP response proves the exchange progressed further, yet its status and body still need application interpretation. [Network Dns Tls](../02-protocols/network-dns-tls.md) adds resolver and authenticated-service boundaries to this sequence.

## Readiness, progress and event-loop ownership

A readiness API asks whether an operation can make progress under its current conditions. It does not reserve bytes for the notified thread, parse a request, guarantee successful connection establishment, or report that a durable write has completed. Another consumer may read first. EOF and errors can also make an operation ready. Nonblocking I/O remains necessary so that stale readiness cannot unexpectedly block the whole event loop.

`select()` exposes descriptor sets; the common glibc `fd_set` representation has a fixed `FD_SETSIZE`, documented in [select(2)](https://man7.org/linux/man-pages/man2/select.2.html). `poll()` accepts an array rather than that fixed bitmap. Neither difference removes process resource limits. Linux [epoll](https://man7.org/linux/man-pages/man7/epoll.7.html) maintains an interest list and ready list across calls, avoiding the need to resubmit and scan a full userspace descriptor set in the same manner. Registration, event delivery, wakeups, contention and application processing still have costs. “epoll is O(1), therefore millions of connections are cheap” is not an adequate capacity argument.

Level-triggered delivery repeats readiness while the condition persists. If three stream bytes are available and the application reads one, another wait can report that the remaining two bytes are readable. Edge-triggered delivery reports changes in readiness and requires a careful progress loop. If the application reads just one byte and waits for a fresh edge, the remaining bytes may sit unread indefinitely without a new transition. The exercise makes both behaviors observable on actual Linux sockets using the same payload.

A small drain helper illustrates the relevant distinction. This is exactly the function used by the full runnable fixture. The caller must own an already nonblocking stream socket; this function accumulates a bounded fixture's bytes and is not a production unbounded buffering policy.

```python
def drain(sock):
    """Drain a nonblocking stream until EAGAIN or EOF; return bytes and EOF flag."""
    chunks = []
    while True:
        try:
            data = sock.recv(4096)
        except BlockingIOError:
            return b''.join(chunks), False
        if not data:
            return b''.join(chunks), True
        chunks.append(data)
```

`False` means the operation stopped because it would block, not because the peer finished. `True` means orderly EOF was observed after any collected bytes. Connection reset and other errors propagate for the connection owner to classify and clean up. A production protocol parser would consume chunks incrementally, enforce frame and memory limits, and maintain state between readiness notifications. It should not collect an arbitrary peer's entire lifetime output in a list.

```mermaid
flowchart LR
    W[Wait for readiness] --> R[Try nonblocking operation]
    R -->|bytes| P[Parse within memory and work budget]
    P --> R
    R -->|would block| W
    R -->|EOF| E[Finish or reject incomplete protocol state]
    R -->|error| C[Classify and clean up owned connection]
```

Draining to `EAGAIN` does not justify starving other connections. A high-volume connection can dominate an event loop. If a work budget interrupts processing while bytes remain, an edge-triggered implementation must keep its own ready queue or use an appropriate rearm strategy; simply waiting for a new edge recreates the original bug. `EPOLLONESHOT` can help hand work to one worker until explicit rearming, but requires correct ownership, error and wakeup handling. The [epoll manual](https://man7.org/linux/man-pages/man7/epoll.7.html) discusses starvation and ready-list patterns.

Write readiness is similarly limited. A successful `send()` can accept only a prefix, and a subsequent call can return `EAGAIN`. Keep the unsent suffix, bound queued bytes, and subscribe to writable events when work actually remains. Permanently requesting writable events on an otherwise idle level-triggered socket can create a busy loop. CPU-heavy parsing, synchronous filesystem calls or an unbounded handler can also stall an event loop even when socket I/O is nonblocking. [Performance Optimization](../../architecture/performance-optimization.md) connects these mechanisms to scheduling, backpressure and measurement.

Epoll's supported-object boundary is explicit. [epoll_ctl(2)](https://man7.org/linux/man-pages/man2/epoll_ctl.2.html) describes `EPERM` for a target that does not support epoll, such as a regular file. The fixture actually attempts that registration and checks the error. Regular-file notifications and asynchronous disk completion need their own interfaces; a shared integer-descriptor representation is not a promise of interchangeable behavior.

## The kernel packet path is a model with branches

A typical physical receive path includes NIC queues and DMA, driver processing, NAPI polling, protocol handling, routing, policy hooks and socket delivery. Locally generated packets start elsewhere. Loopback traffic has no physical NIC DMA path; bridged, tunneled, redirected or accelerated traffic can traverse different branches. A diagram is useful when it states the case it represents instead of pretending to be an exact call graph for every kernel and device.

[NAPI](https://docs.kernel.org/networking/napi.html) coordinates event notification and polling in networking drivers. Under typical operation a driver schedules processing and polls batches with a budget, rather than requiring one fresh interrupt for each received packet. NAPI can also interact with threaded processing and busy polling. It is not merely a synonym for interrupt coalescing: hardware coalescing and software polling are related mechanisms with different controls and latency consequences.

Queues determine where work can accumulate. RSS distributes receive traffic across hardware queues, commonly keeping a flow's order through consistent selection. RPS can steer receive processing in software; RFS aims at application locality; XPS influences transmit queue selection. The kernel's [scaling guide](https://docs.kernel.org/networking/scaling.html) explains these separate facilities. Adding queues or spreading all interrupts across all CPUs can increase cross-core traffic rather than improve a workload. Measure flow distribution, per-queue drops, CPU saturation and NUMA locality before changing affinity.

Three structures help organize Linux internals. `net_device` represents a network interface, including virtual interfaces. `struct sock` holds protocol/socket state and related queues and timers. [`struct sk_buff`](https://docs.kernel.org/networking/skbuff.html) is metadata describing packet data and processing context; the data need not be one contiguous allocation. Shared data references and cloned SKBs mean a metadata object is not always the sole owner of all bytes it describes.

Headroom allows a header to be prepended when sufficient writable space exists. Tailroom permits extension under corresponding capacity constraints. Operations such as `skb_push()` and `skb_pull()` adjust the visible data region; they do not magically create unlimited space or make every transform copy-free. Shared or non-linear data can require unsharing, copying or linearization for an operation. Kernel code must respect those preconditions, header offsets and ownership lifetimes.

An SKB also need not correspond one-to-one with an on-wire Ethernet frame. [Segmentation and aggregation offloads](https://docs.kernel.org/networking/segmentation-offloads.html) can represent work before hardware segmentation or after receive aggregation. A capture above the device can consequently show large apparent packets or checksum fields awaiting offload. Those observations are not automatically evidence that a giant Ethernet frame or bad checksum crossed the physical network. Capture location, device features and direction belong in the explanation.

These distinctions connect packet inspection to [Network Tcpdump Wireshark](../04-operations/network-tcpdump-wireshark.md) and [Network Observability](../04-operations/network-observability.md). A count at XDP, one at a Netfilter hook, one at an interface and one in the application may refer to different units and stages. Counter disagreement can reflect aggregation, encapsulation, drops, retransmissions, or scope rather than a broken tool. Establish the accounting boundary before dividing one counter by another.

## Routing and Netfilter decide different things

A route selects how the kernel should reach a destination under its lookup policy. A firewall decides whether traffic is permitted at a policy point. Forwarding between interfaces also requires the relevant forwarding configuration. NAT rewrites selected addresses or ports and relies on mapping state. A valid route does not override a drop; a NAT rule does not enable forwarding; an `accept` does not create a listener. The earlier [Network Ip Routing](../01-fundamentals/network-ip-routing.md) exercise separately demonstrates forwarding and address translation with owned virtual links.

For a simplified routed IPv4/IPv6 packet arriving from an interface, the useful Netfilter model is PREROUTING before the routing decision, then INPUT for locally delivered traffic or FORWARD for transit traffic, followed by POSTROUTING on the forwarded egress path. Locally generated traffic uses OUTPUT and POSTROUTING, subject to rerouting and other implementation details. This is a conceptual IP path; bridge/netdev families, loopback, flow offload, tunnels and redirects require their corresponding paths. The primary [hook documentation](https://wiki.nftables.org/wiki-nftables/index.php/Netfilter_hooks) names those distinctions.

```mermaid
flowchart LR
    I[Arriving IP traffic] --> PRE[PREROUTING]
    PRE --> R[Routing decision]
    R -->|local| IN[INPUT]
    IN --> APP[Local application]
    R -->|transit| F[FORWARD]
    F --> POST[POSTROUTING]
    APP -->|local output| OUT[OUTPUT]
    OUT --> POST
    POST --> E[Egress path]
```

Netfilter is kernel infrastructure. `iptables` and `nft` are userspace configuration interfaces with different rule models; an installed iptables command can use the nftables compatibility backend rather than the older legacy backend. Inspect actual versions and ownership before assuming two tools manage independent firewalls. In nftables, tables group objects within a family. A base chain attaches to a hook and priority; a regular chain sees traffic only when referenced. Priorities order work at the same hook, including interactions with internal facilities such as connection tracking.

The [nftables chain guide](https://wiki.nftables.org/wiki-nftables/index.php/Configuring_chains) makes an important asymmetry explicit. A drop takes effect immediately. An accept ends evaluation in that chain, but a later base chain at the same hook may still drop the packet. Equal priorities do not provide a guaranteed chain order. “The first matching rule wins” is therefore too crude: a matching counter or log statement may continue, jumps and returns change control flow, and even a terminal accept in one base chain need not be the final policy outcome.

The full fixture installs two owned INPUT chains in one private namespace. The first accepts the test port at priority 0; the second drops it at priority 10. Connection attempts time out and both rule counters increase. Removing only the later owned chain allows the same listener to be reached. This gives a concrete explanation for a common production symptom: an application's allow rule can be correct within its chain while another controller's later policy still denies traffic. Inspect the whole relevant hook and its owners.

## Stateful policy, NAT and transactional configuration

[Connection tracking](https://wiki.nftables.org/wiki-nftables/index.php/Matching_connection_tracking_stateful_metainformation) classifies packets relative to tracked flow state. `new`, `established`, `related`, `invalid` and untracked conditions are not application authentication states. An established flow can carry a malicious request, and a TCP handshake's completion does not authenticate a user. A UDP flow can be tracked without TCP-style establishment. State expiration, asymmetric paths and deliberately untracked traffic affect what a rule can match.

Stateful NAT typically establishes a binding from the first packet of a flow and applies that association to subsequent packets. The [NAT documentation](https://wiki.nftables.org/wiki-nftables/index.php/Performing_Network_Address_Translation_(NAT)) explains this distinction from evaluating every data packet against NAT rules as though it were a new flow. Rule changes need not immediately rebind existing flows. DNAT changes a destination; SNAT changes a source; masquerading chooses an appropriate source dynamically. Port publishing, route reachability and permission remain separate questions. NAT is not an authentication system.

Policy installation has its own lifecycle. [Atomic nftables batch loading](https://wiki.nftables.org/wiki-nftables/index.php/Atomic_rule_replacement) can avoid the intermediate state created by many separate successful commands. In the fixture, a batch first proposes a table and then contains an invalid rule; the operation fails and the prior ruleset remains identical. `nft -c` checks a candidate without installing it, demonstrated by the checked-only table remaining absent. These checks establish local configuration behavior, not that the policy meets a production access requirement.

An atomic but wrong policy can still disconnect every administrator at once. Production management requires explicit ownership, a reviewed candidate, environment-specific validation, working recovery access and a tested rollback procedure. Blind `flush ruleset`, changing a shared INPUT policy, or scheduling an unconditional later flush can remove unrelated owners' policy and create an exposure. This chapter's exercise changes only named namespaces inside its disposable VM. Treat controller-owned cloud, Docker and Kubernetes rules as managed resources with their own reconciliation behavior.

The [nft manual](https://netfilter.org/projects/nftables/manpage.html) is the reference for families, sets, maps, expressions, counters and verdicts. Sets can express a collection of addresses or ports without duplicating a long sequence of near-identical rules. A set still needs lifecycle ownership, correct address-family handling and an update policy. Rule structure and kernel support matter more than translating iptables syntax line by line and assuming the resulting policy has identical behavior.

## Namespaces isolate a network view, not a kernel

A [network namespace](https://man7.org/linux/man-pages/man7/network_namespaces.7.html) gives processes a distinct view of interfaces, routes, protocol stacks, socket port space and firewall rules, among other resources. Two namespaces can both bind `127.0.0.1` to the same TCP port because these are different loopback stacks. The fixture creates exactly that situation, then confirms that neither listener appears on the parent namespace's loopback. “Localhost” always needs the context of the network stack in which the operation runs.

A [`veth` pair](https://man7.org/linux/man-pages/man4/veth.4.html) provides linked virtual interfaces, often with ends in different namespaces. It supplies connectivity, not an address plan, route, bridge, DNS policy or authorization rule. Bringing up a pair without the required addresses and routes does not create Internet access. Conversely, assigning a route does not guarantee permission through the host's forwarding policy. The bridge, VLAN and next-hop lab in [Network Physical Layer](../01-fundamentals/network-physical-layer.md) and [Network Ip Routing](../01-fundamentals/network-ip-routing.md) supplies the lower-level experiment; it is not counted again here.

Namespace references also have lifetimes. Processes, open namespace handles and named namespace mounts can keep a namespace alive. Removing a name is not the same as proving all processes and references are gone. A fixture must stop the processes it started before removing its own names, and must not clean up other sessions' namespaces merely because they have similar-looking interfaces. The executable runner has explicit names inside a fresh container and cleans them in `finally` blocks; the outer owner removes the whole disposable VM afterward.

A network namespace does not supply PID, mount, user, IPC, UTS, cgroup or time namespace behavior. Those are separate mechanisms. A filesystem path to a Unix socket also depends on filesystem visibility; the abstract Unix socket namespace has its own network-namespace semantics. A container runtime assembles multiple mechanisms and policy choices. Host-network containers can deliberately share a network stack, and Kubernetes containers in one Pod commonly share one. Never derive a complete isolation boundary from the word “container.”

Containers on a Linux host share that kernel. On macOS, Docker's Linux networking usually exists inside a Linux VM rather than inside the Darwin host stack. Rootless networking, userspace forwarding and platform port exposure can introduce additional paths. A successful host loopback connection to a published port consequently does not prove that the same binding or NAT rule exists on a native Linux host. [Network Docker Deep Dive](network-docker-deep-dive.md) and [Network Kubernetes Deep Dive](network-kubernetes-deep-dive.md) continue those implementation-specific routes.

## eBPF and XDP: attachment context before performance claims

[eBPF](https://docs.kernel.org/bpf/index.html) is a family of kernel facilities for running verified programs at supported attachment points, with program types, maps, helpers and lifecycle interfaces. Networking is one application; tracing and other kernel instrumentation are others. “A plugin without recompiling the kernel” is a useful first intuition but leaves out permissions, verifier restrictions, kernel configuration, BTF/CO-RE portability, JIT behavior and the specific attachment contract. These decide which program can load and what it can observe or change.

The [verifier](https://docs.kernel.org/bpf/verifier.html) analyzes program behavior and permitted memory access for its program type. It is neither a proof of business-policy correctness nor a promise that every program written in C can execute. A program can pass verification and drop the wrong tenant's traffic. Observability code can collect sensitive data or impose overhead even when memory access is constrained. Map lifetime and pinned objects need explicit ownership, just like sockets and firewall tables.

Native XDP commonly executes in a driver's receive path before creation of a conventional SKB for the packet. Generic/SKB mode provides a different attachment path after SKB creation; hardware offload has device-specific constraints. Native support cannot be inferred from the interface's name alone. A local loopback test does not certify a physical driver's native mode, and a successful program load does not measure packet rate or latency. Record device, driver, mode, program, traffic shape and CPU resources for a meaningful experiment.

Actions such as PASS, DROP, TX and REDIRECT select different outcomes at that hook. PASS hands work onward; it does not mean application acceptance. Redirect can send traffic to another device, CPU or an appropriate map-backed target under the supported program model. [AF_XDP](https://docs.kernel.org/networking/af_xdp.html) connects suitable XDP steering to userspace packet I/O, with queue, UMEM and copy/zero-copy mode constraints. It is not a free replacement for TCP parsing, congestion control or every kernel service a normal application relies on.

TC attachment, socket-related BPF hooks, XDP and application processing see different context and have different powers. An early drop can avoid later work, which is useful for some packet filters; an early hook may lack authenticated application identity or a reassembled encrypted request. Traffic shaping also requires a suitable queueing and scheduling design. There is no universal table in which XDP always processes a fixed multiple of iptables packets per second. Benchmark the actual program, packet sizes, flows, queues, hardware and required semantics.

Cilium is an example of a larger system built with these facilities. Its [kube-proxy replacement documentation](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/) describes required configuration, supported environments and operation. Installing a CNI is not equivalent to enabling every replacement, policy or L7 feature. Cluster identity, agents, controllers, routing, proxies where applicable and kernel support form part of the system. This chapter reviews that architectural connection through primary docs; it does not install Cilium or validate its production throughput.

## Tuning begins with an exhausted resource

A service can be limited by descriptors, CPU, packet queues, accepted-connection queues, socket memory, connection-tracking state, ephemeral port space or downstream work. These limits have different owners and scopes. Increasing the wrong one may defer failure, multiply memory use or let clients wait longer without completing useful requests. Start with workload, symptom, measurement interval and the exact counter or error that identifies pressure.

| Observation | Candidate mechanism | Next evidence to collect |
|---|---|---|
| `EMFILE` during accept/open | Process descriptor limit or descriptor leak | `/proc/<pid>/fd`, process limits, connection lifetimes |
| `ENFILE` | System-wide open-file pressure | System limit and system-wide ownership |
| Many waiting established connections | Accept loop stalled or admission mismatch | Listener queue, event-loop/worker progress, CPU and downstream waits |
| Send repeatedly would block | Peer/window/congestion or local buffering pressure | Socket queue and TCP information, application output budget |
| Per-queue device drops | Receive path or queue pressure | Queue/driver counters, CPU/IRQ distribution and workload |
| New translated flows fail | Mapping/state/tuple resource pressure | Conntrack usage, NAT path and destination distribution |

The fixture lowers `RLIMIT_NOFILE` only in a child process, opens descriptors until it observes `EMFILE`, and closes them. It does not change the parent or a real service's limits. [getrlimit(2)](https://man7.org/linux/man-pages/man2/getrlimit.2.html) defines resource-limit behavior. Increasing `nofile` does not fix a leaked connection, and a running systemd service does not automatically inherit an interactive shell's later `ulimit` change. [systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html) documents service resource controls and their configuration scope.

Buffer sizes require similar precision. Linux `SO_SNDBUF` and `SO_RCVBUF` have documented bookkeeping behavior; getsockopt can report a doubled value. The fixture requests a 65,536-byte send buffer and observes 131,072 on its tested kernel. This is not a promised useful payload queue for every application or a universal memory consumption per connection. Autotuning, global pressure, per-socket limits, queued data structures and application buffers influence the actual footprint. Multiplying one nominal number by every connection is only a declared estimate.

[The current IP sysctl reference](https://docs.kernel.org/networking/ip-sysctl.html) describes controls such as forwarding, TCP memory and keepalive behavior, reverse-path filtering and TIME-WAIT reuse. Their scope, valid values and interactions matter. Reverse-path filtering can interact with asymmetric routing; keepalive detects a particular kind of idle failure rather than an application health check; changing TIME-WAIT policy is not a generic server-restart repair. Diagnose `EADDRINUSE` by actual bindings, socket state, wildcard/family scope and reuse requirements first.

`SO_REUSEADDR` does not let an arbitrary process steal a live listener's address; the fixture checks the conflicting bind. `SO_REUSEPORT` is a separate, supported-platform mechanism with group and identity constraints. `TCP_NODELAY` changes small-write behavior rather than guaranteeing faster service. Backlog and SYN-cookie controls affect different handshake/admission stages. The [socket manual](https://man7.org/linux/man-pages/man7/socket.7.html), kernel reference and [Network Transport Layer](../01-fundamentals/network-transport-layer.md) provide the mechanisms; none justify a pasteable “high-performance sysctl” block for every machine.

## A diagnostic narrative you can reproduce

Suppose a local client cannot reach a service expected on port 8443. First establish where the client and server run: host, VM, container or Pod; network namespace; address family; and intended destination. Inspect listeners with [ss](https://man7.org/linux/man-pages/man8/ss.8.html) in the correct namespace. A process listening on its private loopback is not reachable through a different stack's loopback, even if both print `127.0.0.1:8443`.

If the listener exists, distinguish resolution, connection establishment, TLS and application stages. Inspect the selected route and source address, then relevant policy hooks and counters. A packet arriving at an interface does not prove it reached INPUT, a socket buffer or the process. An allow counter in an early chain does not exclude a later drop. A successful connect followed by an application timeout directs attention toward accept/worker progress, protocol framing, dependencies and deadlines rather than repeating route changes.

Use read-only observations where possible. Capture a narrow, owned test flow with a stated interface and packet boundary; remember offloads and encryption before interpreting bytes. Conntrack entries, socket queues, application request IDs, event-loop profiles and kernel counters answer different questions. Record a hypothesis and a discriminating observation. “Networking is slow” becomes useful when it is narrowed to, for example, a process that remains writable/readable but does no application work for a measured interval.

The [full Linux fixture](../examples/os-network-lab/linux_os_contract.py) implements the controlled contrasts in this chapter. Its wrapper requires an explicitly owned `colima-tech-os-*` context and a dedicated mounted `tech-os-owned-*` directory. The container is privileged because it creates namespaces and nftables objects, but runs with no external network inside a separately disposable Linux VM. This is a resource scope requirement, not a claim that privileged containers isolate hostile code.

```bash
# Prerequisites: an explicitly owned disposable Linux VM/context and mounted workspace.
# Build the os-network-lab Dockerfile in that VM; pass its resulting image name.
python3 300-systems/networking/examples/linux_os_runtime.py \
  --context "$LESSON_DOCKER_CONTEXT" \
  --image "$LESSON_IMAGE" \
  --shared-workspace "$LESSON_SHARED_WORKSPACE"
```

The runner returns named checks and observed versions. It closes its sockets and epoll objects, isolates the descriptor-limit experiment in a child, stops its namespace servers and removes only its owned namespaces. The recorded [execution evidence](../../../900-system/_audits/os-network-checks-2026-10-30.json) also describes VM cleanup and the difference between native checks and primary-source-only explanations. No XDP/eBPF program, physical NIC performance, public firewall, cloud account or host sysctl modification is inferred from this fixture.

## Practice the boundaries, then continue

<details>
<summary>An edge-triggered socket contains three bytes; the handler reads one and waits. Why can it stall?</summary>

Readability has not necessarily transitioned again. Drain nonblocking reads to `EAGAIN`, or retain application-ready work with a correct fairness/rearm strategy. A fresh wait alone does not promise another edge for the two bytes left behind.

</details>

<details>
<summary>An INPUT rule accepts the connection, but a later-priority base chain drops it. Which rule is broken?</summary>

Neither fact alone identifies an incorrect rule. An accept in one base chain is not a global override. Review all relevant chains, priorities and owners against the intended policy; the fixture demonstrates both counters increasing before the drop takes effect.

</details>

<details>
<summary>Why does closing descriptor 7 fail to close the socket when descriptor 11 is its duplicate?</summary>

Both reference the same underlying open file description. Releasing one reference does not release the other. Shared status flags and directional shutdown also need to be understood before handing a socket to another owner.

</details>

<details>
<summary>The process has `EMFILE`. Should the operator first raise every network buffer and backlog?</summary>

No. Establish descriptor ownership, current limits and leaked/stuck lifetimes. Buffers and backlog solve different constraints; they can increase resource consumption without creating a descriptor for accept.

</details>

For an extension, introduce a bounded parser and output queue into an event loop, then test partial input, partial writes, EOF in the middle of a frame, stale event identity and cancellation. Explain which state belongs to the connection and which belongs to a request. Do not call the extension production-ready merely because an echo exchange passes.

Brian “Beej” Hall's [*Guide to Network Programming*](https://beej.us/guide/bgnet/html/split/) is a useful practical route into C socket interfaces. Larry Peterson and Bruce Davie's [*Computer Networks: A Systems Approach*](https://book.systemsapproach.org/) connects network design with the systems underneath it. Use books to develop the model, then the cited Linux manuals and kernel/project docs for current implementation behavior. Historical BSD traces or API ancestry do not substitute for a tested current Linux path; a chronology is unnecessary when it introduces inaccurate release dates.

Continue to [Network Docker Deep Dive](network-docker-deep-dive.md) for namespace, bridge and port-publishing composition, then [Network Kubernetes Deep Dive](network-kubernetes-deep-dive.md) and [Network Cloud Modern](network-cloud-modern.md) for distributed ownership and provider paths. [Os Processes Threads](../../../100-foundations/operating-systems/os-processes-threads.md) deepens process and execution context; [Network Performance Optimization](../04-operations/network-performance-optimization.md), [Network Troubleshooting Advanced](../04-operations/network-troubleshooting-advanced.md) and [Network Observability](../04-operations/network-observability.md) connect these contracts to operational diagnosis. Their individual review status remains recorded in [Networking Overview](../01-fundamentals/networking-overview.md) and the vault inventory.
