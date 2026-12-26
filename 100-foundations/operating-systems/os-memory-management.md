---
title: "Memory management: addresses, backing and pressure"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - memory
  - virtual-memory
  - paging
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-processes-threads]]"
  - "[[jvm-memory-model]]"
  - "[[jvm-gc-tuning]]"
prerequisites:
  - "[[os-processes-threads]]"
difficulty: 7
---

# Memory management: addresses, backing and pressure

A program can reserve a large address range while using relatively little physical memory. Another program can be killed for exceeding its memory budget while the host still has free RAM. A read-only mapping can reject a write even though its data is already resident. These outcomes describe different parts of memory management: addressing, backing, protection, residency and resource policy.

Begin with [[os-processes-threads]] for address spaces, resource sharing and lifecycle. This chapter develops the translation model, explains faults and reclamation, then connects them to allocators, JVMs, containers and diagnosis. Its exercises distinguish declared models from actual OS observations. You should finish able to explain which quantity changed, which mechanism could cause it and what evidence would discriminate among alternatives.

## An address space is a mapping context

A **virtual address** names a location in the process's address-space context. It is a real program address, but it is not generally the physical address of a RAM cell. The mappings and access permissions determine how an attempted read, write or instruction fetch can proceed. Two processes can use the same numerical virtual address for different backing, or deliberately share backing through different addresses.

[OSTEP's address-space chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-intro.pdf) introduces this abstraction. It provides flexibility and protection; it does not create infinite memory or make every address valid. A process image contains mappings with different purposes and permissions, including executable code, initialized data, zero-initialized storage, stacks, libraries and allocator regions. Their locations and organization depend on architecture, OS, loader and configuration. Address randomization contradicts the idea that every program always loads at one fixed address.

Describe a mapping in three parts: the virtual range, its backing object or anonymous storage, and the pages currently resident in physical memory. These properties can change independently, so a reserved range does not prove that all bytes have private resident backing, and residency does not establish that every kind of access is permitted.

## Pages, frames and translation

A **page** is a unit in the virtual-memory mapping model; a **frame** is a corresponding physical-memory unit when discussing ordinary RAM-backed mappings. Fixed-size pages simplify placement because a virtual range need not occupy one contiguous physical range. [OSTEP's paging chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-paging.pdf) develops the page-number and offset representation.

For an example with 4,096-byte pages, divide an address by 4,096. The quotient is the virtual page number and the remainder is the offset within the page. If virtual page one maps to frame 17, virtual address `0x1234` has offset `0x234`, so the modeled physical address is `17 * 4096 + 0x234 = 0x11234`. This arithmetic is a teaching example, not a lookup of this machine's physical frames.

```python
import sys
sys.path.insert(0, "100-foundations/operating-systems/examples")
from memory_models import AddressSpace, split

space = AddressSpace(4096)
space.map(1, 17, writable=False)
assert split(0x1234, 4096) == (1, 0x234)
assert space.translate(0x1234) == 0x11234
```

```mermaid
flowchart LR
    A["Virtual address<br/>page number + offset"] --> B["Address-space mapping<br/>translation and permission"]
    B --> C["Physical frame<br/>same offset within frame"]
    B --> D["Access cannot proceed directly<br/>fault handling or rejection"]
```

A mapping needs more than a frame number: permissions, presence and other architecture/OS metadata matter. A non-present entry does not automatically mean “the page is in swap.” The OS may need demand-zero allocation, file-backed data, a software-managed state transition or rejection of an invalid access. Page-table formats and software bookkeeping encode those cases differently.

**4 KiB is an example, not a universal page size.** The native fixture below queries its page size and observes **16 KiB** on the checked macOS ARM64 environment. Linux also has architecture- and configuration-dependent arrangements; its [page-table documentation](https://docs.kernel.org/mm/page_tables.html) describes the general hierarchy. Obtain runtime and platform information before aligning mappings, interpreting counters or estimating table coverage.

### Why page tables have levels

A flat entry for every addressable page can waste substantial memory. A hierarchical table allocates lower-level structures for the regions that need them. In a familiar four-level, 512-way example with 4 KiB leaves, four nine-bit indexes and a twelve-bit offset account for 48 address bits. That is a specific arrangement; a 64-bit pointer does not imply all 64 bits are usable as an arbitrary virtual address.

Linux documents both [x86 five-level paging](https://docs.kernel.org/arch/x86/x86_64/5level-paging.html) and [ARM64 memory layouts](https://docs.kernel.org/arch/arm64/memory.html). Architecture, implemented address width, canonical-address rules, kernel configuration and supported page sizes govern the actual arrangement. Huge mappings can also end a walk at a higher level. The operating system's generic hierarchy may include levels that a particular configuration folds away.

The [declared radix-tree model](examples/memory_models.py) counts one root plus the lower tables needed by supplied virtual page numbers. With four 512-way levels, one mapping needs four table pages; adjacent mappings at page numbers zero and one still use four. Adding page number 512 needs another leaf table, giving five. This demonstrates sparse allocation without pretending to reproduce kernel mappings, shared tables, huge-leaf mixtures or actual page-table memory usage.

```python
import sys
sys.path.insert(0, "100-foundations/operating-systems/examples")
from memory_models import radix_table_pages

assert radix_table_pages([0]) == 4
assert radix_table_pages([0, 1]) == 4
assert radix_table_pages([0, 512]) == 5
assert radix_table_pages([0, 1 << 27]) == 7
```

## The TLB caches translations, not application data

A **translation lookaside buffer**, or TLB, caches address translations and relevant attributes. It serves a different purpose from the data caches that hold program bytes. An access can have a cached translation yet still need data from RAM. It can also require translation work while the relevant data is already cached. [OSTEP's TLB chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-tlbs.pdf) explains why locality makes translation caching effective.

A TLB miss does not necessarily produce a page fault. The translation can be recovered from valid page tables, whose accesses can themselves benefit from caches and page-walk machinery. It is therefore incorrect to charge every memory access for four uncached RAM reads. TLB structures, associativity, page-size support and capacity differ across processors. A fixed “1,536 entries” is not an architectural constant, and different page sizes need not have identical entry capacity.

Switching address spaces also need not flush every cached translation. Address-space tags, invalidation mechanisms and hardware rules determine what can be retained and what must be invalidated. A universal process/thread switch-cost ratio cannot be derived from “different process means full TLB flush.” [[os-scheduling]] connects these mechanisms to execution, while [[memory-model-fundamentals]] covers caches, coherence and ordering.

Data layout affects both translation and cache behavior. A row-major matrix traversed by columns can touch many separated pages and cache lines; blocking the algorithm can improve reuse. That observation does not establish a universal tenfold slowdown or identify TLB misses as the sole cause. Preserve the layout, dimensions, hardware, compiler and measured counters when making a performance claim.

## A fault asks the OS to resolve an access

A **page fault** is an exception arising when the current mapping/protection state cannot satisfy an access directly. Some faults are expected parts of normal execution. Others reveal an invalid operation. The important first question is whether the address and access are allowed by the mapping's contract—not simply whether the present bit is zero.

```mermaid
flowchart LR
    A["Access cannot proceed directly"] --> B["Check mapping<br/>and access type"]
    B -->|"demand work"| C["Resolve backing or translation<br/>zero-fill or file input"]
    B -->|"private write"| D["Resolve copy-on-write<br/>provide private backing as needed"]
    B -->|"denied"| E["Invalid address or permission<br/>report exception or signal"]
    C --> F["Resume if resolution succeeds"]
    D --> F
```

On Linux, **minor faults** count faults serviced without the relevant I/O, while **major faults** involve the corresponding I/O work; [the resource-usage reference](https://man7.org/linux/man-pages/man2/getrusage.2.html) defines the counters. Demand-zero allocation, establishing a mapping to an already cached file page and copy-on-write can produce minor faults. Major faults are not restricted to swap: demand-loading file-backed data can also require I/O. These categories are not universal latency classes such as one microsecond and ten milliseconds.

An address or permission failure may become a signal or exception instead of a successful retry. The native macOS test below observes `SIGBUS` for its protected access; Linux and POSIX interfaces must be interpreted using their own contracts. The [POSIX protection interface](https://pubs.opengroup.org/onlinepubs/9799919799/functions/mprotect.html) describes allowed permissions. Do not assume every invalid access on every platform has one identical signal number.

A fault handler's work can fail too, for example when backing cannot be allocated or a mapped file no longer supplies the expected region. “A fault always loads a page and retries” omits both protection errors and resource failures. An application must still handle allocation errors and the lifecycle consequences of unrecoverable faults.

### Copy-on-write preserves private-write semantics

For appropriate private mappings, copy-on-write lets execution contexts share backing until a write requires private handling. Parent and child do not thereby share one identical page table: they need mappings that can evolve independently. The amount and granularity of copying depend on mappings, page sizes, sharing and implementation. A write does not mean that a fresh full copy must be made in every possible case.

[Linux's fork reference](https://man7.org/linux/man-pages/man2/fork.2.html) explains the implementation context. [[os-processes-threads]] separately tests the API-visible fact that a child's private variable update does not change the parent's variable. The mapping exercise here demonstrates private file writes without claiming to trace physical copying or count exact COW faults.

A forked background snapshot can increase memory demand while the parent continues modifying data. Plan for changed-page backing, metadata and snapshot duration as well as steady-state data size. [Redis's administration guidance](https://redis.io/docs/latest/operate/oss_and_stack/management/admin/) discusses its own fork, overcommit and transparent-huge-page concerns. Those workload-specific recommendations are not a universal tuning policy for every database, kernel and host.

## Demand paging, allocators and overcommit

Demand paging can postpone work until pages are accessed. This is different from a guarantee that `malloc` always creates a new unbacked mapping. An allocator may reuse blocks from an existing arena or obtain additional OS mappings. [Linux's allocator documentation](https://man7.org/linux/man-pages/man3/malloc.3.html) explains the API and implementation context. An allocation that succeeds does not prove every later access can avoid resource pressure.

Likewise, `free` returns an object to the allocator's ownership; it need not immediately reduce RSS or unmap a region. **Internal fragmentation** can waste space within allocation units; **external fragmentation** can leave free regions unsuitable for a larger requested arrangement. Distinguish an unreachable object leak from retained reusable allocator capacity and OS-level residency. The same symptom—memory remaining high after work ends—can have different causes.

Linux's [overcommit accounting](https://docs.kernel.org/mm/overcommit-accounting.html) describes mode zero's heuristic policy, mode one's permissive commit policy and mode two's commit accounting limit. `CommitLimit` and `Committed_AS` concern that policy; they are not RSS measurements. Mode two changes admission of committed memory under its accounting rules, rather than making every allocation or future operation infallible. Process limits, cgroups, stacks, mapping types and other resources still matter.

Do not treat filling an enormous buffer, disabling overcommit or making every important process OOM-ineligible as a routine diagnostic experiment. Use a bounded workload and identify the relevant failure scope. [Memory locking](https://man7.org/linux/man-pages/man2/mlock.2.html) has its own limits, permissions and semantics; it is not a substitute for sufficient capacity or a complete latency guarantee. Pre-touching shifts some work earlier but consumes startup resources and does not abolish future contention.

## Reclamation, working sets and replacement models

A **working set** describes the pages relevant over an interval of activity. Locality explains why a process can have a large address space while making progress with a smaller resident set. If active demand exceeds the effective budget, repeatedly evicting and reloading needed data can waste work and increase stalls. This can involve file-page refaults as well as swap activity; thrashing is not defined solely by nonzero swap counters.

Clean file-backed pages can often be discarded and reconstructed from the file. Dirty file-backed data may need writeback. Anonymous memory has different backing and swap considerations. A reclaim decision therefore concerns usefulness, cost and backing type as well as recency. “Every dirty page goes to swap” confuses file writeback with anonymous swapping.

[OSTEP's replacement-policy chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys-policy.pdf) compares textbook algorithms. **FIFO** evicts the oldest admitted page; **LRU** uses least recent access; **Clock** approximates recency with reference information; **OPT** assumes knowledge of future accesses and supplies an ideal comparison under the model. LRU is not identical to OPT and does not beat every other policy on every trace.

For the reference string `1,2,3,4,1,2,5,1,2,3,4,5`, the supplied initially empty unit-page model gives:

| Policy | Three resident slots | Four resident slots | What it demonstrates |
|---|---:|---:|---|
| FIFO | 9 faults | 10 faults | More capacity can increase misses under this policy: the FIFO anomaly |
| LRU | 10 faults | 8 faults | More capacity helps here;LRU's stack property differs from FIFO |
| OPT | 7 faults | 6 faults | Future knowledge improves this model's choice;it is not a deployable oracle |

```python
import sys
sys.path.insert(0, "100-foundations/operating-systems/examples")
from memory_models import faults, working_set

trace = (1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5)
assert (faults(trace, 3, "FIFO"), faults(trace, 4, "FIFO")) == (9, 10)
assert (faults(trace, 3, "OPT"), faults(trace, 4, "OPT")) == (7, 6)
assert working_set(trace, 3) == frozenset((3, 4, 5))
```

These are declared cache models with no fault latency, file writeback, cgroup or CPU TLB behavior. The working-set helper uses the last specified number of **references**, not elapsed seconds or a kernel measurement. Tests also examine LRU capacity monotonicity and OPT's lower bound over small exhaustive traces, without counting every generated trace as a separate test case.

Current Linux reclamation should not be reduced to “it uses Clock” or one timeless active/inactive-list story. [Multi-Gen LRU](https://docs.kernel.org/mm/multigen_lru.html) groups pages by access recency and develops reclamation choices across different memory contexts. Its [administration interface](https://docs.kernel.org/admin-guide/mm/multigen_lru.html) describes build and runtime enablement. Availability and active configuration must be established on the particular kernel; this chapter does not change the host's reclaim policy.

## Huge pages change granularity and tradeoffs

Larger mappings can reduce the number of translations needed for a large region and may reduce some page-table or fault work. They can also change allocation, compaction, reclamation, fragmentation and copy-on-write behavior. Benefits depend on access pattern and the actual translation structures. They are not a universal remedy for a large heap.

As arithmetic only, a 64 GiB region contains 16,777,216 units of 4 KiB, 32,768 units of 2 MiB or 64 units of 1 GiB. At eight bytes per **modeled leaf entry**, the first two require 128 MiB and 256 KiB of entry payload. These values omit higher levels, allocation granularity and other metadata; they are not complete page-table measurements. TLB capacity for each page size must be known separately before estimating coverage.

Linux distinguishes **Transparent Huge Pages**, or THP, from explicitly managed **HugeTLB** pages. The [THP documentation](https://docs.kernel.org/admin-guide/mm/transhuge.html) now includes multi-size THP, with power-of-two groups smaller than traditional PMD-sized huge pages. Some are still PTE-mapped, so “larger backing means fewer page-table entries” is not universally true. Enabled sizes and application support are version/configuration dependent.

The [HugeTLB documentation](https://docs.kernel.org/admin-guide/mm/hugetlbpage.html) describes reserved pools, access and accounting; HugeTLB pages are not swapped out under memory pressure. That reservation can reduce resources available for other uses. THP and HugeTLB should not be conflated, nor should a recommendation for one application's latency profile be generalized to every workload. Compare measured startup, steady-state and tail behavior before choosing a deployment policy.

NUMA adds placement to the question. Access to memory associated with another node can have different latency and bandwidth characteristics, but a fixed 80-versus-150-nanosecond table is insufficient. [Linux NUMA policy documentation](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html) explains placement policies and scope. Scheduling a thread elsewhere does not imply that every associated page immediately moves with it. Placement, CPU policy, migration and workload balance interact.

## Account for the budget that is actually enforced

**Virtual size** describes mapped/reserved address-space quantities under the tool's definitions. **RSS**, resident set size, counts resident mappings attributed to a process; shared pages can appear in more than one process's RSS. **PSS**, proportional set size, apportions shared resident pages among their users. [Linux's `smaps` reference](https://man7.org/linux/man-pages/man5/proc_pid_smaps.5.html) defines the reported fields. None alone is a complete measure of every system or cgroup resource charge.

For an explicit simplified example, suppose two processes each have 5 MiB of private resident pages and both map the same 10 MiB of shared resident pages. Each RSS is 15 MiB, so adding RSS gives 30 MiB; the represented unique physical pages total 20 MiB. Each PSS is 10 MiB under this two-user assumption. Private dirty copies, additional mappings and unaccounted kernel memory can change a real calculation.

A container's memory limit is not simply a cap on one JVM heap or one process's RSS. [Cgroup v2's memory interface](https://docs.kernel.org/admin-guide/cgroup-v2.html) accounts for workload memory and distinguishes `memory.high`, a throttle/reclaim-pressure boundary, from `memory.max`, which can invoke a cgroup OOM when usage cannot be reduced. The documentation also notes temporary overshoot and allocation-specific behavior. A cgroup can reach its limit while host-wide free memory remains available.

OOM selection and eligibility depend on the applicable scope and policy. `oom_score_adj` influences handling but cannot manufacture memory or guarantee service availability. `memory.oom.group` can govern whether a workload is treated together, with documented exceptions. [The kernel's `/proc` reference](https://docs.kernel.org/filesystems/proc.html) explains relevant process observations. Defaulting every critical process to maximum OOM protection can move failure elsewhere rather than solve capacity planning.

```mermaid
flowchart LR
    A["Workload demand<br/>heap, native, files and other charges"] --> B["Effective budget<br/>host, cgroup and policy"]
    B --> C["Pressure response<br/>reclaim, throttling or allocation failure"]
    C --> D["Application evidence<br/>stalls, retries, latency or termination"]
    D --> E["Adjust measured demand and admission<br/>evaluate capacity or policy changes"]
```

### JVM objects are one part of a process

The Java heap, metaspace, code cache, platform-thread stacks, direct buffers, native libraries and collector structures can all contribute to a workload's footprint. A maximum heap equal to the entire container limit leaves no allowance for the rest. A universal “heap must be exactly 75 percent” also lacks a workload model. Measure peak native and non-heap use, concurrency, collector behavior and the relevant accounting scope, then leave justified headroom.

The [JDK 27 launcher reference](https://docs.oracle.com/en/java/javase/27/docs/specs/man/java.html) describes options such as heap limits, `AlwaysPreTouch`, large-page support and native-memory tracking. Their effects and availability must be interpreted with the selected JVM, collector, OS and configuration. Garbage collection manages object reachability and reuse; it does not promise that every collection immediately returns resident pages to the OS. Collector work over a pressured heap can stall without a universal “full GC takes 500 ms” baseline.

The **Java Memory Model** concerns visibility, ordering and synchronization semantics. It is not the OS's virtual-address mapping model. Connect [[jvm-memory-model]] to concurrency correctness and [[jvm-gc-tuning]] to allocation/collector behavior, then connect both to measured process and cgroup resources. This keeps language-level guarantees separate from physical residency and deployment limits.

## Run bounded mapping experiments

The [native mapping lab](examples/memory_mapping_lab.c) and [runner](examples/check_memory_mapping_lab.py) create a small owned file, two shared mappings and one private mapping. A write through one shared view appears through the other and the file interface. A private write appears in its private view while leaving the shared views and backing-file byte unchanged. [POSIX `mmap`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/mmap.html) supplies the relevant mapping contracts; a private mapping is **not** a guaranteed consistent snapshot of concurrent file changes.

The lab protects one view with `PROT_NONE` and verifies that another view remains readable in this environment. An owned child attempts a protected read; its core-dump limit is disabled in that child, and the parent collects the resulting signal status. The checked macOS run observes signal 10, `SIGBUS`. The runner accepts the two named platform fault signals in its declared scope rather than promising a Linux signal on macOS. Apple's [archived protection manual](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/mprotect.2.html) is historical interface context, not current execution evidence; the retained native result supplies the latter.

The fixture then restores its own mapping permissions, unmaps all views, and touches four pages in a small anonymous mapping. It records self fault-counter deltas of four minor and zero major faults in this run. Those process counters can include surrounding work and do not prove one exact hardware event per modeled page. It performs neither a physical-frame lookup nor a forced swap experiment.

```bash
python3 -m unittest discover -s 100-foundations/operating-systems/examples -p test_memory_models.py -v
python3 100-foundations/operating-systems/examples/check_memory_mapping_lab.py
```

Run the commands and Python fences from the vault root. The model suite passes **38 standard-library tests**. The optimized C build passes **33 native assertions**, with one separate runner check of the backing-file byte after exit. Apple Clang 21.0.0/macOS 26.6.2 ARM64 reports 16,384-byte pages, 49,152 bytes per file view and 65,536 bytes for the anonymous mapping. These are fixture dimensions, not the complete process footprint. Native resource cleanup is checked through successful unmaps/closes, child reaping and temporary-directory removal.

Completed `msync` and `fsync` calls request synchronization under their interfaces; [POSIX `msync`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/msync.html) explains the mapping operation. The test does not simulate power loss or certify file/directory crash durability. It changes no global overcommit, OOM, huge-page, swap, NUMA, cgroup or page-cache settings and induces no host-wide pressure.

## Diagnose a memory symptom causally

Start with the relevant scope and time interval. Compare workload growth, mapping/residency fields, allocation failures, cgroup events, reclaim/refault activity and application latency. [Pressure Stall Information](https://docs.kernel.org/accounting/psi.html), or PSI, measures time stalled on resources. Its `some` and `full` categories describe different populations of stalled tasks; they are not counts of page faults or percentages of RAM used.

[The `vmstat` reference](https://man7.org/linux/man-pages/man8/vmstat.8.html) explains interval reporting and field units. Honor the selected tool/version's units, distinguish a first summary from interval samples, and correlate observations. Nonzero swap activity alone is not proof of catastrophic thrashing; no swap activity does not rule out repeated file-page refaults. Dropping a shared host's page cache changes the workload and can disrupt unrelated services, so it is unsuitable as a routine learning step.

A ten-millisecond wait per request also does not imply a system can process at most 100 requests per second. Several requests can wait concurrently, and their blocked times can sum to more than one wall-clock second. Separate serial dependency latency, I/O concurrency, service capacity and memory pressure. Likewise, a reciprocal-latency table is not a valid general IOPS or throughput model.

For a large virtual size with modest RSS, inspect mapping types and actual use before declaring a leak. For rising RSS after frees, distinguish live objects, allocator retention, private dirty pages and sharing. For a killed container on an otherwise quiet host, inspect its effective memory controls and event evidence rather than assume global exhaustion. For a latency regression after changing page policy, compare reclaim, compaction and application behavior instead of treating “huge” as inherently faster.

To check understanding, explain why the same virtual address can map differently in two model spaces, why a resident mapping can still fault, and why a private write need not update its backing file. Reproduce FIFO's three-versus-four-slot anomaly, then explain why it is not a prediction of Linux reclaim behavior. Finally, design a JVM memory budget that includes non-heap demand and names the failure scope.

Continue to [[os-scheduling]] for runnable work and placement, [[os-file-systems]] for file-backed state and persistence, and [[os-virtualization]] for container/guest accounting. [[memory-safety-ownership]] connects valid access to object lifetime and language safety. The four OSTEP chapters cited here provide reading roots; Linux and platform documentation supply implementation-specific details. Their current retrieval is separate from any claim that the entire operating-systems section has already been reviewed.
