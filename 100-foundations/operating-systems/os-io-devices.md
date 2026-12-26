---
title: "I/O and devices: readiness, completion and ownership"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - io
  - interrupts
  - dma
  - devices
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-processes-threads]]"
  - "[[os-file-systems]]"
  - "[[os-memory-management]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[os-memory-management]]"
reading_time: 30
difficulty: 7
---

# I/O and devices: readiness, completion and ownership

A socket is readable, but the application still lacks a complete message. A file write completes, but its contents are not yet established as durable. A task is cancelled, but a worker still uses its buffer. These are different completion boundaries, and a correct I/O design names each one.

The OS connects application operations to filesystems, protocol stacks, drivers and devices. It coordinates waiting, data transfer, scheduling and resource ownership across those layers. Read [[os-processes-threads]] and [[os-memory-management]] first; [[os-file-systems]] explains pathname and persistence behavior. This chapter develops the I/O path from a bounded stream example to device mechanisms and completion queues.

## Separate the API, the execution mechanism and the result

A blocking call may suspend its calling thread until it can return an operation result. A nonblocking call instead reports that it cannot currently make progress; the caller can arrange another attempt. Both can return partial progress or an error. “Synchronous” and “asynchronous” also have API-specific meanings: an asynchronous interface returns control before the requested operation's final result is delivered, but its implementation may use readiness, kernel operations or worker threads.

These distinctions are independent of whether the data passes through the page cache, whether a device uses DMA, and whether the result is durable. An `async` function can still execute blocking code before it suspends. A buffered read can complete from memory. A successful send can mean bytes were accepted locally without proving remote application processing. The [POSIX read contract](https://pubs.opengroup.org/onlinepubs/9799919799/functions/read.html) is a useful starting point for byte counts, EOF and nonblocking behavior.

| Boundary | What it establishes | What still needs a separate contract |
|---|---|---|
| Read readiness | A corresponding operation can report data, EOF or another immediate condition | Ownership of the data, full message framing and later readiness |
| Byte-operation completion | A particular count or error was reported | The rest of a partial transfer, remote processing or durable recovery |
| Buffer-release notification | The relevant subsystem no longer needs that buffer under its API | Whether the peer consumed the data or the storage is durable |
| Application acknowledgement | A defined application event occurred | Any stronger business or persistence guarantee not included in that event |

Descriptors provide a common interface, not identical semantics. Pipes, regular files, terminals, device nodes and sockets differ in seeking, readiness, record boundaries and supported control operations. Many socket operations support `read` and `write`; `send` and `recv` add socket-specific options. Character devices are not universally simple nonseekable streams, and a network interface is not the same object as an application socket.

## Readiness is an invitation to attempt bounded progress

A readiness API lets one thread wait for activity on multiple descriptors. Linux `select`, `poll` and `epoll` return information about conditions rather than performing the application's complete protocol. The operation after notification should still use nonblocking mode: another participant may consume the data first, or the requested transfer may exceed what is currently available. [POSIX poll](https://pubs.opengroup.org/onlinepubs/9799919799/functions/poll.html) describes readiness separately from application data handling.

`select` uses descriptor sets with interface-specific limits. Linux's usual `fd_set` limit is `FD_SETSIZE`, 1,024; setting arbitrary descriptors for a ten-thousand-connection example can exceed that representation. `poll` avoids that bit-set limit but still receives a list to examine. `epoll` keeps registered interests and a ready list, which can reduce repeated large-set handling. This is not a proof that an entire server performs O(1) work per event: registration, returned events, actual I/O, protocol parsing and scheduling remain. Compare [select](https://man7.org/linux/man-pages/man2/select.2.html), [poll](https://man7.org/linux/man-pages/man2/poll.2.html) and [epoll](https://man7.org/linux/man-pages/man7/epoll.7.html).

Level-triggered handling keeps reporting a relevant condition while it holds. If five bytes are buffered and the application reads two, three remain; the local lab observes another readiness event. Edge-triggered handling instead requires careful management of transitions and outstanding work. With Linux `EPOLLET`, use nonblocking operations and do not return to waiting for a new event while known work remains undrained. Read until `EAGAIN`, or preserve an explicit ready-work item if a fairness budget stops the handler early.

```mermaid
flowchart LR
    A["Readiness event"] --> B["Attempt nonblocking read within budget"]
    B -->|positive bytes| C["Feed bounded parser; retain incomplete frame"]
    C -->|budget remains| B
    C -->|budget exhausted| D["Schedule retained ready work fairly"]
    D --> B
    B -->|would block| E["Wait for relevant readiness"]
    B -->|zero bytes for positive request| F["EOF: retire read interest; finish parser"]
    B -->|other error| G["Apply error and ownership policy"]
```

EOF is not `EAGAIN`. A positive-length stream read returning zero indicates end of that stream direction, whereas would-block means more data may arrive later. EOF can remain readable; continuing to register the same condition without retiring it can create a busy event loop. A half-close also does not necessarily close the reverse direction. The native lab checks all three behaviors rather than treating every zero or failure as the same result.

On output, retain any unsent suffix after a partial write and register write interest only for pending output that needs it. A socket that is usually writable can otherwise wake the loop repeatedly with nothing to send. Limit per-connection and total queued bytes; a nonblocking API does not bound the application queue for you. Python stream writers expose a separate [`drain` flow-control operation](https://docs.python.org/3/library/asyncio-stream.html), whose contract should not be confused with remote acknowledgement.

## Bytes are not messages

A stream can split one application message across several reads or combine several messages in one read. A framing protocol defines how to reconstruct records. The teaching decoder uses a four-byte big-endian length followed by that many payload bytes, including a valid empty payload. It rejects lengths over its configured frame bound and refuses an incoming chunk that exceeds its retained-buffer admission budget.

```python
from io_contract_models import FrameDecoder, frame

wire = frame(b"hello") + frame(b"world")
decoder = FrameDecoder(max_frame=32, max_buffer=64)
assert decoder.feed(wire[:2]) == []         # Readable bytes, incomplete length.
assert decoder.feed(wire[2:7]) == []        # Complete length, incomplete payload.
assert decoder.feed(wire[7:]) == [b"hello", b"world"]
decoder.eof()                              # Clean EOF only at a frame boundary.
```

EOF with a partial header or body is a truncated protocol message, not a successful shorter message. Oversized input leaves the decoder failed, so later bytes cannot quietly resume a different interpretation. The decoder is a framing exercise, not authentication, a full transport, or a promise of constant total application memory: callers still own returned messages and must bound their downstream queues.

The [native readiness program](examples/io_readiness_lab.py) uses owned socket pairs and Python's actual `KqueueSelector` backend on this Mac. It deliberately fragments a header and then delivers the rest of two frames, reading in three-byte pieces. It also stops the receiver, fills the sender until would-block, drains exactly the accepted byte count, and verifies that writing can resume. The observed pressure threshold is 4,096 accepted bytes for this fixture; it is not a recommended socket size or a TCP benchmark. [Python selectors](https://docs.python.org/3/library/selectors.html) chooses an available backend rather than promising Linux epoll everywhere.

## Submission and completion require stable ownership

A completion interface accepts an operation and later returns its result. Linux `io_uring` exposes submission and completion rings that support batching and shared-ring access. Requests and completions need stable correlation, commonly through `user_data`; completion order must not be assumed to equal submission order. An SQE slot becoming reusable is not the same event as the operation's data buffer becoming reusable. The [io_uring overview](https://man7.org/linux/man-pages/man7/io_uring.7.html) explains these mechanics and ordering constraints.

For an ordinary one-shot operation, interpret the completion's result as the operation's byte count or encoded error. A successful short read or write still requires application handling. Multiple outstanding operations on one ordered stream need explicit sequencing; queueing two sends does not by itself prove that their execution preserves the intended application order. Linked operations express documented dependencies, but they do not invent a dataflow rule that substitutes an earlier read's actual byte count into a later prepared send.

```mermaid
flowchart LR
    A["Admit operation; retain request identity and buffer"] --> B["Submit accepted work"]
    B --> C["Operation owns resources while in flight"]
    C --> D["Observe original terminal completion"]
    D --> E["Interpret count or error; release lease"]
    C -->|request cancellation| F["Track cancellation result separately"]
    F --> D
```

Cancellation races with completion. A cancellation request can find nothing because the operation already finished, or find work too far along to cancel immediately. The cancellation request's own result must not be mistaken for every possible target operation's terminal event. The [liburing cancellation contract](https://man7.org/linux/man-pages/man3/io_uring_prep_cancel.3.html) describes these outcomes and when the target's completion must still be awaited. Do not free an in-flight buffer merely because the caller stopped waiting.

The one-shot lease model makes that application rule visible without claiming to run a kernel ring:

```python
from io_contract_models import CompletionLeases

leases = CompletionLeases(capacity=1, max_payload=32)
old = leases.submit(b"request A")
assert leases.request_cancel(old)
assert leases.submit(b"request B") is None  # Cancellation request retains ownership.
result = leases.complete(old, 9)            # Original success can win the race.
assert result["cancel_requested"] and result["payload"] == b"request A"
new = leases.submit(b"request B")
assert new != old                           # Reused slot gets a fresh generation.
leases.complete(new, -125)                  # Supplied negative error: model input.
```

Tokens include the pool identity, slot and generation so stale completions cannot release a new operation or another pool's slot. This is cooperative application bookkeeping, not an unforgeable security capability. The model handles only one-shot terminal completions; multishot requests, provided-buffer rings and zero-copy notifications require their own documented resource states. [Registered-buffer APIs](https://man7.org/linux/man-pages/man2/io_uring_register.2.html) and [fixed-buffer reads](https://man7.org/linux/man-pages/man3/io_uring_prep_read_fixed.3.html) have additional mapping and lifetime requirements.

`IORING_SETUP_SQPOLL` polls submissions using a kernel thread; `IORING_SETUP_IOPOLL` polls supported I/O completions and has device, filesystem and operation constraints. They are different mechanisms, with CPU and compatibility costs. Even submission polling can require a syscall to wake a sleeping poller. Kernel configuration, restrictions and available opcodes also matter; setup can fail when the facility is disabled or unavailable. Read the [setup flags](https://man7.org/linux/man-pages/man2/io_uring_setup.2.html) and [enter/wakeup behavior](https://man7.org/linux/man-pages/man2/io_uring_enter.2.html) rather than assuming “async means no syscalls.”

Ordinary regular files are not made asynchronous merely by registering them in epoll; unsupported targets can be rejected with `EPERM`, as [epoll_ctl](https://man7.org/linux/man-pages/man2/epoll_ctl.2.html) documents. A runtime may use a worker pool instead. The native lab cancels an `asyncio.to_thread` awaiter after its worker starts, verifies that the worker is still running, then releases and waits for that worker cooperatively. [Python task and thread guidance](https://docs.python.org/3/library/asyncio-task.html) provides the API context. Task cancellation alone is not forced thread termination.

## Devices transfer data and signal progress through different mechanisms

Programmed I/O uses CPU instructions to interact with device registers or memory-mapped device regions. Busy polling spends execution time repeatedly checking a condition; periodic polling with waits has a different latency/CPU tradeoff. A syscall named `poll` can sleep while waiting for descriptors and is not automatically a busy-poll loop. Choose the mechanism's behavior rather than inferring it from a shared word.

An interrupt notifies the CPU of a device-related event. Hardware routing, interrupt vectors, handler context and deferred work depend on the architecture and OS; the old PC keyboard-port sequence is not a universal driver template. An interrupt can occur without switching to a different application thread, and one interrupt need not correspond to one byte, packet or request. Coalescing and budgets deliberately change that relationship.

Linux networking's NAPI combines interrupt notification with budgeted polling. Drivers arrange polling work and manage interrupt masking around that protocol; optional busy-poll paths add further choices. It is more precise than a universal rule that every packet interrupts at low load and every high-load device behaves identically. The [NAPI documentation](https://docs.kernel.org/networking/napi.html) specifies the polling and completion responsibilities.

DMA lets a device transfer data to or from mapped memory without the CPU copying every payload byte through a programmed loop. The CPU still prepares descriptors, manages mappings and ownership, processes results and runs the application. DMA can be paired with interrupts or polling; these are complementary dimensions rather than three mutually exclusive generations of I/O.

```mermaid
flowchart LR
    A["CPU virtual address"] --> B["CPU mapping"] --> C["Backing memory"]
    D["Device-visible DMA address"] --> E["DMA mapping / possible IOMMU translation"] --> C
    F["Driver ownership, direction and ordering"] --> E
    F --> C
```

A CPU virtual address, CPU physical address and device-visible DMA address need not be numerically equal. An IOMMU can translate and constrain device-visible addresses; its presence does not by itself establish cache coherence. Coherent DMA memory can still require memory barriers so a device sees a descriptor's fields before its valid bit. Streaming mappings require the documented direction, synchronization and lifetime protocol. Linux's [DMA HOWTO](https://docs.kernel.org/core-api/dma-api-howto.html) and [DMA API](https://docs.kernel.org/core-api/dma-api.html) explain these distinctions.

DMA also does not universally require one physically contiguous application allocation. Scatter/gather mappings and IOMMU mappings can represent several backing ranges under supported device constraints. Drivers must use their platform's mapping APIs, check mapping failures and release mappings only after device access ends. Casting a pointer to an integer or assuming `dma_map_single` returns a CPU physical address is not a portable substitute.

## Buffers, batching and zero-copy move costs and lifetimes

Buffers absorb bursts, join small operations into useful batches and retain data while a consumer catches up. They also consume memory and can increase waiting time. Set explicit admission limits for active operations, per-operation bytes, queued output and completed-but-unprocessed results. A finite ring depth alone does not bound every payload or upstream queue.

For a stable workload, average in-flight work follows the relation between arrival/completion rate and time spent in the measured system. For example, 4,000 completed operations per second with a 2 ms mean residence time correspond to eight operations in flight on average. This is a population relationship, not evidence that setting queue depth to eight produces that throughput. Bursts, service-time variation and the chosen measurement boundary still matter. At 16 KiB per operation, that measured rate represents 62.5 MiB/s of payload, before protocol and storage amplification.

Batching can amortize submission, notification and bookkeeping costs, while waiting to form a batch adds latency. Benchmark an actual workload and count the boundary being optimized. A larger batch that hides queueing or makes cancellation retain more memory can lose at the application level even when it reduces calls per operation.

`sendfile` can avoid moving file contents through an application-managed read/write buffer, but it can still transfer only part of the requested range and has file/socket/platform restrictions. Its Linux API is not identical to every other platform's signature. See [sendfile](https://man7.org/linux/man-pages/man2/sendfile.2.html). “Zero-copy” should name the copy boundary avoided, not promise that no component ever copies data.

Linux `MSG_ZEROCOPY` retains references to application pages and reports when they can be reused. It can fall back to copying, and its buffer-release notification is not a guarantee of wire transmission or remote receipt. Page accounting and notification processing have costs, so small writes can lose rather than gain. The [kernel zero-copy documentation](https://docs.kernel.org/networking/msg_zerocopy.html) explains both the fallback and lifetime contract. Fixed CPU savings or exact copy counts require a measured path, not a feature name.

## Queue scheduling and device behavior remain workload dependent

Rotating disks pay mechanical positioning costs, so ordering requests can reduce head movement. Flash devices remove mechanical seeking but retain variable latency from queueing, mapping, garbage collection, wear management, thermal limits and workload shape. Neither device class has one universal latency or throughput figure. The OSTEP disk and SSD chapters below explain the mechanisms before performance comparisons.

Linux's [multi-queue block layer](https://docs.kernel.org/block/blk-mq.html) separates software staging and hardware dispatch queues. An I/O scheduler can influence dispatch, merging, fairness and latency; a scheduler called `none` does not eliminate queues throughout the stack. Deadline-style request aging is not a hard end-to-end completion deadline. [Deadline documentation](https://docs.kernel.org/block/deadline-iosched.html) describes its tunables, while [BFQ documentation](https://docs.kernel.org/block/bfq-iosched.html) explains bandwidth allocation and latency tradeoffs.

NVMe does not imply one universally correct scheduler setting. Check the schedulers actually available for the device, the deployment's latency and fairness goals, cgroup policy and measured load. CPU scheduling, block scheduling and controller scheduling are separate layers. Changing a live system's scheduler is an operational action, not a prerequisite for understanding the mechanism.

When diagnosing storage, choose an interval and distinguish operations, merged requests, bytes, in-flight requests, queueing and time-accounting fields. A high utilization value on a parallel device is not a universal saturation threshold. The [Linux I/O statistics definitions](https://docs.kernel.org/admin-guide/iostats.html) and [cgroup I/O controls](https://docs.kernel.org/admin-guide/cgroup-v2.html) establish what particular counters and limits mean; they do not replace application latency measurements.

## Reproduce the observations and follow the result boundary

From this chapter's directory:

```bash
python3 -m unittest discover -s examples -p 'test_io_contract_models.py' -v
python3 examples/io_readiness_lab.py
```

The 33 model tests cover fragmentation and coalescing, truncated EOF, input budgets, one-shot capacity, cancellation races, generation reuse and cross-pool identity. Thirty native checks exercise actual owned socket readiness, partial consumption, framing, EOF, half-close, backpressure and cooperative worker lifetime. They run on Python 3.14.4/macOS ARM64 with `KqueueSelector`; they do not execute Linux epoll, io_uring, hardware DMA or a device benchmark. The [execution record](../../900-system/_audits/io-device-checks-2026-10-30.json) retains precise source and runtime evidence.

The program closes its selectors and both socket pairs, observes cancellation, releases its worker, waits for completion and lets the asyncio executor shut down. It does not borrow a shared VM or change a device scheduler. For a production investigation, trace submission, readiness, actual byte progress, operation completion, buffer release and application acknowledgement separately, then identify the queue where time or ownership accumulates.

Windows [I/O completion ports](https://learn.microsoft.com/en-us/windows/win32/fileio/i-o-completion-ports) and BSD/macOS [kqueue](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/kevent.2.html) provide related but distinct contracts. The Apple manual is archived historical documentation; the native selector run is separate evidence about the local platform. Do not copy Linux flags, completion ordering or cancellation assumptions into another API by analogy alone.

## Reading path and connections

Remzi and Andrea Arpaci-Dusseau's *Operating Systems: Three Easy Pieces* provides checked chapters on [I/O devices](https://pages.cs.wisc.edu/~remzi/OSTEP/file-devices.pdf), [hard disks](https://pages.cs.wisc.edu/~remzi/OSTEP/file-disks.pdf) and [flash-based SSDs](https://pages.cs.wisc.edu/~remzi/OSTEP/file-ssd.pdf). Read devices first to separate protocol, transfer and notification, then compare how disk and flash mechanisms affect placement and scheduling. These chapters are the verified reading scope, not the whole book.

Connect [[os-scheduling]] to runnable workers and queue residence, [[os-synchronization]] to ownership and wakeup predicates, and [[os-file-systems]] to cache and persistence. [[os-memory-management]] explains mappings, residency and lifetime, while [[os-virtualization]] adds guest/host I/O queues and device mediation. The same questions apply to database clients and AI pipelines: who owns each buffer or job, what event releases it, and which later acknowledgement establishes the result the user actually needs.
