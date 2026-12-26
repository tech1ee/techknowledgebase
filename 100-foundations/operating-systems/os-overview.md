---
title: "Operating systems: a learning map"
created: 2025-12-02
modified: 2026-10-30
type: overview
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - fundamentals
  - systems-programming
  - type/moc
  - level/beginner
related:
  - "[[os-processes-threads]]"
  - "[[os-memory-management]]"
  - "[[os-scheduling]]"
  - "[[os-synchronization]]"
  - "[[os-file-systems]]"
  - "[[os-io-devices]]"
  - "[[os-virtualization]]"
difficulty: 4
---

# Operating systems: a learning map

A server accepts a request, reads a file and waits for a database response. While it waits, another request runs. A second program cannot ordinarily read the server's private memory, yet both programs can share a file or exchange messages. The operating system supplies the mechanisms behind this combination of execution, sharing and protection. Understanding those mechanisms helps explain behavior that application code alone cannot reveal.

This section starts with processes and threads, then follows CPU time, memory, coordination, storage, devices and virtualization. You need to recognize a function, a variable and a file; familiarity with a terminal helps with the exercises. C becomes useful when reading kernel code, but it is not required for the first experiment. The goal is to explain an observation, choose the next measurement and identify the boundary of a guarantee—not to memorize a table of nanoseconds.

The section contains eight notes, including this map. All eight chapters in this operating-systems directory are now reviewed in English. Each chapter links its own technical evidence; coverage does not certify every platform or implementation. Links below describe the intended learning route rather than certify the linked material's current quality.

## What the operating system provides

An operating system manages resources and provides abstractions through which programs use them. A **process** groups an execution environment and resources; **virtual memory** supplies address mappings and protection; **files** and other I/O objects give programs interfaces for data exchange. Their implementations differ across systems, but the recurring questions are stable: who owns this resource, who may access it, who waits, and what survives failure?

[Remzi H. Arpaci-Dusseau and Andrea C. Arpaci-Dusseau's *Operating Systems: Three Easy Pieces*](https://pages.cs.wisc.edu/~remzi/OSTEP/) organizes the subject around virtualization, concurrency and persistence. Here, virtualization means creating useful abstractions of physical resources, including CPU time and memory. It is broader than running a guest machine in a hypervisor. Concurrency concerns overlapping activities and their coordination; persistence concerns data that must remain available after the current execution ends. The [introductory chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/intro.pdf) develops these themes through actual programs.

A useful first distinction is **mechanism versus policy**. A timer and context-switch mechanism can support several scheduling policies; a permission mechanism can support different access policies. The mechanism makes an action possible, while the policy decides when and for whom it is appropriate. Keep both visible when reading a design. A well-implemented queue cannot make an unsuitable admission policy meet a latency target.

Protection also depends on **least privilege**: a component should receive the authority needed for its work. Saltzer and Schroeder's [*The Protection of Information in Computer Systems*](https://web.mit.edu/Saltzer/www/publications/protection/Basic.html) provides the original discussion alongside principles such as complete mediation. Giving an application a separate process does not remove the need to restrict its files, credentials, devices and network authority.

## A program, a process and a thread

A program is code and associated data; a process is an instance of execution with an address space and resources. A thread is an execution sequence within that process. Threads in one process generally share its address space and many resources while maintaining their own execution state and stacks. The [OSTEP process chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-intro.pdf) explains why a running program needs more state than the executable file on disk.

Two threads can cooperate through ordinary shared memory, but this makes coordination necessary. If both read a value and then write an update, an intervening operation can be lost unless the algorithm supplies the required synchronization. Correctness is also constrained by the programming language's memory model and compiler transformations; it is not enough to imagine only a scheduler switching between source lines. In languages such as C and C++, an unsynchronized data race can invoke undefined behavior.

Separate processes usually provide a stronger default memory boundary. They can still deliberately share mappings, inherit descriptors and communicate over IPC—**interprocess communication**—such as pipes or sockets. A fault can also affect shared state or the wider service. Process isolation is consequently a useful building block for containment, not proof that any untrusted program is safely sandboxed.

A browser is a useful counterexample to the slogan ‘one tab, one process.’ [Chromium's process-model documentation](https://raw.githubusercontent.com/chromium/chromium/main/docs/process_model_and_site_isolation.md) organizes isolation around documents, principals, browsing context groups and site instances. A tab can contain frames whose process placement differs, and platform policies vary. Process boundaries support web security, but operating-system isolation and web-origin authorization remain distinct layers.

Read [[os-processes-threads]] next for creation, execution replacement, exit, waiting and IPC. Use it to explain which state is private, which is shared and who cleans up after a child. These questions apply to command-line tools, database workers, browsers and agent tools that launch subprocesses.

## How execution reaches the kernel

The **kernel** implements privileged resource management and services. Ordinary application code executes with restricted hardware privileges. A **system call** is a controlled way to request a kernel service, such as reading from a descriptor or changing a memory mapping. A library often wraps that interface, translating arguments and errors. [The Linux system-call reference](https://man7.org/linux/man-pages/man2/syscalls.2.html) distinguishes the kernel interface from library functions.

```mermaid
flowchart LR
    A["Application operation<br/>read a byte"] --> B["Runtime or library<br/>buffer, validate, encode"]
    B --> C["OS interface when needed<br/>read from a descriptor"]
    C --> D["Kernel service<br/>check, copy, wait or dispatch I/O"]
    D --> E["Application resumes<br/>data, partial result or error"]
```

One application call does not necessarily mean one system call. A buffered reader can satisfy many byte reads from memory; an allocator can reuse previously obtained memory without entering the kernel on every allocation. On Linux, the [vDSO](https://man7.org/linux/man-pages/man7/vdso.7.html) lets selected operations use kernel-provided code and data without a normal system-call transition. Conversely, one high-level operation can require several kernel interactions. Inspect the actual layer before counting crossings.

A transition into the kernel is not necessarily a **context switch** to a different thread. The same thread can enter the kernel and return directly. A context switch changes the scheduled execution context; an interrupt or exception transfers control for a different reason. Some events lead to scheduling another thread, but the terms are not interchangeable. This distinction prevents a common error: charging every library call for an assumed thread-switch cost.

Privilege names also depend on the architecture. Ring 3 and ring 0 are familiar x86 terminology; they should not be presented as universal names for every processor. [Microsoft's user-mode and kernel-mode explanation](https://learn.microsoft.com/en-us/windows-hardware/drivers/gettingstarted/user-mode-and-kernel-mode) illustrates the protection boundary. Kernel code is highly trusted, but systems can also authorize selected user-space access to devices or mapped resources. “Only the kernel can ever touch hardware” is too broad.

### Kernel structure changes the boundary

A monolithic kernel, such as Linux, keeps many services in privileged kernel space and can load modules. Microkernel designs place a smaller set of mechanisms in the kernel and implement more services in separate components. [seL4](https://sel4.systems/About/) is a useful example for studying a small kernel, capabilities and formal verification.

Neither label alone proves that a complete system is fast or secure. A small verified kernel does not automatically verify every driver, application, hardware assumption or configuration around it. Likewise, communicating with a separate service has costs whose importance depends on the implementation and workload. Study the actual trusted components and communication path instead of assigning a fixed speed penalty to a design family.

## CPU time: runnable work and waiting

**Concurrency** means activities can make progress during overlapping periods. **Parallelism** means work executes simultaneously on available execution resources. One logical CPU can interleave runnable threads; several CPUs can run more than one at once. Waiting for an I/O result is different from being runnable but waiting for CPU time. An application can therefore be slow while using little CPU.

```mermaid
flowchart LR
    R["Runnable<br/>ready for CPU"] -->|"scheduler selects"| X["Running<br/>executing instructions"]
    X -->|"preemption or yield"| R
    X -->|"wait for I/O or coordination"| B["Blocked<br/>not currently eligible to run"]
    B -->|"event makes progress possible"| R
```

A scheduler chooses among runnable execution contexts subject to priorities, policies and resource controls. It cannot make a thread progress while the thread is waiting for data or a lock. Preemption, blocking, wakeups and migration all affect the observed execution pattern. [[os-scheduling]] introduces the policy choices; current Linux fair-scheduling documentation discusses [EEVDF](https://docs.kernel.org/scheduler/sched-eevdf.html), while [CFS documentation](https://docs.kernel.org/scheduler/sched-design-CFS.html) supplies important historical context. A CFS-only description is insufficient for current Linux scheduling.

More tasks do not create more CPU capacity. With a sequential fraction `s` and `N` equally capable workers, the idealized Amdahl model bounds speedup by `1 / (s + (1-s)/N)`. At ten percent sequential work and eight workers, the model gives about 4.71, before coordination and resource costs. The unlimited-worker limit is ten, not a guarantee that a real system reaches it. The model's assumptions matter as much as the arithmetic.

A CPU-bound pool should be evaluated against the CPU resources actually available to the workload, including affinity, quotas and competition. An I/O-heavy service also needs enough outstanding work to cover waits, but that work may be represented by threads, runtime tasks or queued state. The number of accepted requests is not automatically the number of runnable OS threads. Bound admission, downstream concurrency and queued memory separately.

### Runtime tasks are another scheduling layer

A platform thread and a runtime-managed task need not have a one-to-one relationship. [JEP 444](https://openjdk.org/jeps/444) delivered Java virtual threads in JDK 21, allowing many virtual threads to use fewer carrier platform threads. They improve the practicality of thread-oriented code for suitable waiting workloads; they do not accelerate an arbitrary CPU computation. [JEP 491](https://openjdk.org/jeps/491), delivered in JDK 24, changes the earlier synchronization-related pinning behavior. Current advice must specify a JDK version rather than repeat every JDK 21 limitation indefinitely.

[Kotlin's coroutine guide](https://kotlinlang.org/docs/coroutines-basics.html) explains suspension and dispatchers. A `suspend` declaration does not transform arbitrary blocking code into nonblocking I/O. An event loop has the same basic constraint: a long synchronous computation can prevent it from serving other work. [Node's official guide](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop) distinguishes event-loop and worker-pool work. Kotlin Flow, coroutines, Java threads and OS scheduling are connected concepts, not interchangeable implementations.

Python adds its own runtime constraints. The [threading documentation](https://docs.python.org/3/library/threading.html) distinguishes the usual CPython GIL build from optional free-threaded builds. “Python threads can never run in parallel” is therefore an insufficient current statement. Check the interpreter, extension behavior and workload, then measure. [[jvm-concurrency-overview]] and [[kotlin-coroutines]] develop the corresponding runtime concepts; their pending review status remains independent of this overview.

## Virtual memory provides mappings and protection

A virtual address is interpreted in an address-space context. Hardware translation and OS-maintained mappings connect virtual pages to physical resources and enforce relevant permissions. Two processes can use the same numerical virtual address for different memory. They can also map the same underlying object intentionally. This is more precise than saying that each program believes it owns unlimited, contiguous physical RAM.

A **page fault** occurs when an access needs exception handling because the current translation or permissions cannot satisfy it directly. Demand-zero allocation and copy-on-write can produce recoverable faults without reading from disk. File-backed demand paging may require I/O, and an invalid access may become an application-visible fault instead. A **TLB miss**, involving the cache of address translations, is not automatically a page fault.

Reserved virtual address space, committed backing and resident physical memory are different quantities. A thread's reserved stack range is not necessarily fully resident. Adding a large virtual allocation does not prove that all those bytes are currently occupying RAM; nor does virtual addressing guarantee an allocation can eventually be backed. Processes can encounter allocation failure, memory-pressure stalls or termination under the system's policy. Read [[os-memory-management]] for mappings, page tables, copy-on-write and working sets. [Linux's mapping interface](https://man7.org/linux/man-pages/man2/mmap.2.html) is a concrete reference for protection and sharing semantics.

Android provides a practical connection to application lifecycle. The current [low-memory-killer documentation](https://source.android.com/docs/core/perf/lmkd) describes **lmkd**, a user-space daemon that observes memory state and responds to pressure. It should not be reduced to the old in-kernel LMK mechanism. A process can disappear and later restart, so important application state needs an appropriate persistence and restoration strategy. Reading a fixed “RAM per app” table cannot predict a particular phone's lifecycle. [[android-process-memory]] explores the platform-specific consequences.

## I/O objects and persistent data

Unix-like systems use file descriptors for regular files, pipes, sockets and other objects. This shared interface supports composition, but the objects do not have identical semantics. A pipe is a byte stream without ordinary file seeking; a socket has protocol and shutdown behavior; device-specific operations can require additional interfaces. “Everything is a file” is a useful design slogan with limits.

A descriptor is a process-local reference, not the data object itself. Duplicated descriptors can refer to the same **open file description**, including its offset. [The POSIX `dup` specification](https://pubs.opengroup.org/onlinepubs/9799919799/functions/dup.html) defines this relationship. Closing one descriptor does not necessarily close every reference to the underlying open object. This explains why a pipe reader may wait for EOF while some unintended writer reference remains open.

I/O also permits partial progress. [POSIX `read`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/read.html) can return fewer bytes than requested. A protocol reader must accumulate and frame data according to its contract rather than assume one read equals one message. Buffering can reduce calls at the OS interface, but it changes where bytes wait and when errors appear. [[os-io-devices]] connects these interfaces to interrupts, DMA, polling and device queues. DMA reduces CPU involvement in transfers; setup, completion and synchronization still require work.

A successful buffered write may leave data in the process. Flushing moves it through the library boundary; synchronizing a file requests the OS's specified persistence behavior. [Linux `fsync`](https://man7.org/linux/man-pages/man2/fsync.2.html) also explains why synchronizing a file alone may not persist its containing directory entry. Filesystem, device and failure-model details determine the complete guarantee. [[os-file-systems]] develops naming, metadata, journaling and crash consistency; the connection to [[databases-transactions-acid]] is the distinction between an operation returning and a durable transaction committing.

## Observe the boundaries in a small experiment

The [complete POSIX boundary lab](examples/os_boundary_lab.py) uses only owned temporary files, one child process and two worker threads. It demonstrates shared offsets through `dup`, a three-byte pipe read requested with a 4096-byte buffer, EOF after closing the last owned writer, and buffered versus unbuffered application reads. [Python's OS interface](https://docs.python.org/3/library/os.html) and [I/O documentation](https://docs.python.org/3/library/io.html) describe the APIs used.

```bash
python3 100-foundations/operating-systems/examples/os_boundary_lab.py
```

On the checked CPython 3.14.4/macOS ARM64 run, 65 one-byte read attempts over a 64-byte file produced 65 instrumented `os.read` calls without buffering and nine with an eight-byte buffer. Both returned identical content. These counters observe our wrapper's OS-interface invocations, not a kernel trace or a measured speedup. A real program's library, read size and data source can change the pattern.

The child reports wall time and process CPU time around a short sleep. They illustrate different clocks: elapsed time includes waiting, while process CPU time measures execution consumed by that process. The lab checks only nonnegative results and ownership relationships; it does not assert a timing ratio that depends on load. Two simultaneously alive worker threads share the process ID and have distinct native thread IDs. Those identifiers do not demonstrate simultaneous CPU execution or an absence of runtime restrictions.

The run passes **20 native observation checks**. It closes descriptors, reaps its child, joins its threads and removes its temporary directory. A completed `flush`/`fsync` on an owned file is checked, but there is no simulated power loss, crash-durability certification, Linux-kernel trace, scheduler fairness test or hardware benchmark. Each observation answers a narrow question that can support a larger investigation.

## Isolation and deployment

A virtual machine runs a guest environment with its own kernel through a hypervisor arrangement; hardware-assisted virtualization need not emulate every instruction. A container typically runs isolated processes using the host kernel's facilities, with namespaces, resource controls and filesystem configuration contributing different parts of the boundary. [Docker's container explanation](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/) describes the shared-kernel distinction. Containers and VMs can also be combined; local container tooling on a different host OS commonly uses a VM for its Linux environment.

Neither “containers are always faster” nor “a VM is automatically a secure sandbox” follows from the architecture alone. Compare startup, steady-state throughput, I/O paths, memory accounting, resource limits, isolation requirements and operations under the actual workload. A process, container, guest and cluster are different scopes; identify where a limit or failure is enforced. Continue with [[os-virtualization]] and [[docker-for-developers]] for deployment mechanisms.

Desktop/server, mobile, embedded and real-time systems emphasize different policies and constraints. **Real-time** concerns meeting timing requirements under a stated operating model; a low average response time is insufficient. Pinning a thread or raising a priority does not by itself bound every interrupt, lock, device or application delay. A complete argument needs the target platform, workload, worst-case considerations and failure response.

## A route from first explanation to deeper diagnosis

| Read next | Question to answer before moving on | Connection to application work |
|---|---|---|
| [[os-processes-threads]] | Which state is private, which is shared, and who owns creation and cleanup? | Subprocess tools, servers, browser isolation and IPC |
| [[os-memory-management]] | What distinguishes an address, a mapping, backing and resident memory? | Heap sizing, working sets, allocation failure and process lifecycle |
| [[os-scheduling]] | Is work running, runnable or blocked, and which policy controls CPU access? | Thread pools, quotas, latency and CPU saturation |
| [[os-synchronization]] | Which invariant requires coordination and what establishes ordering? | Shared caches, counters, deadlocks and language memory models |
| [[os-file-systems]] | Which data and metadata must survive which failure? | Transactions, logs, checkpoints and update installation |
| [[os-io-devices]] | Where are bytes queued, copied or transferred, and what completes the operation? | Network framing, asynchronous I/O and storage diagnosis |
| [[os-virtualization]] | Which kernel and authority boundary applies to this process? | Containers, guests, resource controls and deployment |

Use the route according to the problem. A backend engineer can follow a slow request from runnable time to lock waits and I/O. A mobile engineer can connect memory pressure to lifecycle and durable state. An AI engineer running tool processes needs ownership, deadlines, resource limits and cleanup before adding parallelism. A successful kernel lab alone does not make these production decisions automatic; repeat the reasoning with a representative application.

### Turn a symptom into a testable explanation

If a service has low CPU utilization but high latency, separate waiting for I/O, locks, downstream admission and CPU quota. Host-wide idle time does not prove that a particular constrained workload can run. If adding threads reduces throughput, inspect runnable work, contention, allocations and downstream capacity before attributing everything to context switches.

If a read returns a short result, consult the object's contract and message framing. If memory use looks large, distinguish reserved virtual ranges from resident pages and shared mappings. If a write returned successfully, identify the remaining library, OS, filesystem and device boundaries before calling the data durable. Each explanation should name a mechanism and an observation that could contradict it.

Avoid memorizing fixed costs such as “a syscall is 100 ns” or “every thread uses 8 MB.” Costs depend on hardware, kernel, runtime, configuration, mitigations, cache state and workload. For example, Linux's [x86 page-table-isolation documentation](https://docs.kernel.org/arch/x86/pti.html) explains a concrete security/performance mechanism; it does not establish one universal overhead for every architecture and system call. Preserve measurement provenance and separate direct cost from later cache or translation effects.

## Sources for a deeper study

Begin with *Operating Systems: Three Easy Pieces*. Its authors' site currently identifies version 1.10 and provides chapters on processes, memory, concurrency and persistence. The two linked chapters were read for this overview; the existence of the full book is not a claim that every chapter has been re-audited here. Work through examples, predict their outcomes and explain discrepancies before increasing complexity.

[MIT 6.1810's Fall 2026 site](https://pdos.csail.mit.edu/6.1810/2026/) provides the current course entry point and links to xv6 and labs. The retrieved landing page still labels its schedule under construction; check the actual selected lab's instructions rather than infer completeness from the year in the URL. A teaching kernel makes mechanisms inspectable, while production systems add compatibility, performance, hardware and operational complexity.

Use POSIX for portable interface contracts, the relevant OS's documentation for implementation details, and language/runtime documentation for execution semantics. They answer different questions. A Java memory-ordering rule is not a virtual-memory mapping rule; a Linux scheduler algorithm is not a Kotlin dispatcher's contract. This separation is the foundation for following the deeper chapters without turning their details into disconnected facts.
