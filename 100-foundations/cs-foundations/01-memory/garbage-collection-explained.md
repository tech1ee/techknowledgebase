---
title: "Garbage collection: reachability, barriers and reclamation"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 26
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[memory-model-fundamentals]]"
  - "[[reference-counting-arc]]"
prerequisites:
  - "[[memory-model-fundamentals]]"
---

# Garbage collection: reachability, barriers and reclamation

A cache retains an object the application no longer needs. Somewhere else, two objects reference each other after their last external owner disappears. A tracing collector preserves the first object and can reclaim the second pair. Both decisions follow reachability; the collector does not know which data the product still considers useful.

Read [[memory-model-fundamentals]] first for object lifetime, storage and allocation. This chapter develops tracing through a finite object graph, then adds relocation, generations and mutation during marking. Runtime examples distinguish a language contract from an observed collection. [[reference-counting-arc]] develops ownership through reference counts, while [[memory-safety-ownership]] connects both approaches to valid access and resource lifetime.

## Roots define the collector's starting points

Represent objects as nodes and strong references as directed edges. Roots are the runtime's starting references into that graph: for example, relevant live references in execution state, globals or registered foreign handles. Their exact representation depends on the runtime. A source local that appears in scope is not necessarily retained as a root until the closing brace; compilers and runtimes reason about actual liveness.

On a fixed graph, tracing starts from roots and repeatedly visits strong outgoing edges. Objects reached through that process must be preserved under the model. Unreachable objects are candidates for reclamation. A visited set prevents a cycle from causing infinite traversal, and a shared target is visited as one object even when several paths reach it.

Run the Python graph examples from this chapter's `examples` directory.

```python
from tracing_models import Heap, Object

heap = Heap({
    "cache": Object(strong=frozenset({"payload"})),
    "payload": Object(size=8),
    "cycle_a": Object(strong=frozenset({"cycle_b"})),
    "cycle_b": Object(strong=frozenset({"cycle_a"})),
})
assert heap.trace({"cache"}) == {"cache", "payload"}
assert heap.unreachable({"cache"}) == {"cycle_a", "cycle_b"}
assert heap.trace(set()) == set()
```

The [executable graph model](examples/tracing_models.py) uses immutable named objects with declared byte sizes, strong edges and weak edges. It validates its graph before tracing. These identifiers are model identities, rather than native addresses or a complete runtime object layout. Deterministic ordering makes the examples reproducible; real collector cost also includes root discovery, scanned data, metadata and implementation work beyond an abstract graph walk.

```mermaid
flowchart LR
    subgraph Reachable["Reachable through a root"]
        R["Root slot: cache"] --> C["Cache owner"] --> P["Payload retained"]
    end
    subgraph Unreachable["No incoming path from a root"]
        A["Cycle A"] --> B["Cycle B"]
        B --> A
    end
```

A strong-reference cache can therefore create a **logical leak** while the collector behaves correctly. The remedy is to change retention policy, such as removing entries, closing subscriptions or bounding the cache. Repeatedly requesting GC cannot reclaim an object that the application still strongly retains. Conversely, dropping one reference does not prove that every other path has disappeared.

## Mark, reclaim and move are separate choices

A simple mark-and-sweep design marks reachable objects and makes unmarked storage available for reuse. Mark metadata might live in headers, side tables or another representation; one header bit is not a universal format. Sweeping can leave free ranges separated by surviving objects. The allocation consequences follow the fragmentation model in [[memory-model-fundamentals]].

A copying or compacting design moves surviving data into another layout and updates the references that must follow it. Forwarding information preserves identity when several references designate the same object, and cycles need consistent rewriting. A moving runtime must also manage roots, foreign handles, pinning or other supported interfaces so callers do not keep an invalid raw address.

The model's `copy_live` packs live objects into a fresh symbolic space, returns a forwarding map and rewrites modeled strong and weak fields. It refuses insufficient destination capacity without changing the source. The tests verify that two references to one target use the same new offset, a cycle's edges are both rewritten, and a weak-only target becomes absent. It is a layout model, not a native moving collector.

```python
from tracing_models import Heap, Object

heap = Heap({
    "a": Object(size=3, strong=frozenset({"b"})),
    "b": Object(size=5),
    "c": Object(size=2, strong=frozenset({"b"})),
})
copied = heap.copy_live({"a", "c"}, capacity=10)
assert copied["forwarding"] == {"a": 0, "b": 3, "c": 8}
assert copied["records"][0]["strong"] == (3,)
assert copied["records"][8]["strong"] == (3,)  # Both aliases still designate b.
```

In a pure equal-size two-space design, one space receives live data while the other is being reclaimed; enough destination space is essential. Region-based and generational implementations use different reserve arrangements. Treating “GC needs exactly twice the memory” or “optimal GC needs six times the memory” as a universal rule loses the collector, workload and accounting assumptions.

Tracing and naive immediate reference counting also answer different operational questions. In the model, peeling zero-count objects reclaims an unreachable acyclic chain but retains an unreachable strong cycle. Tracing from an empty root set reclaims that cycle. Real reference-counted runtimes can add weak references or cycle handling; their costs and behavior belong to the specific implementation. This comparison does not establish a universal throughput or latency winner.

## Generations collect a subset without forgetting incoming references

Generational collection exploits a workload tendency: many allocated objects become unreachable after a short lifetime. The tendency can justify frequent collection of a young population while scanning older data less often. It is an empirical design opportunity, not a fixed 80–90% survival statistic for every program. A cache-heavy or batch workload can have a different lifetime distribution.

Collecting only young objects introduces a correctness problem. A live old object can point into the young population even if no direct root names the young object. The collector needs a way to account for such incoming references. Remembered sets and coarse card tracking are examples; their representation and maintenance differ across runtimes.

```python
from tracing_models import Heap, Object

heap = Heap({
    "old_owner": Object(strong=frozenset({"young_payload"})),
    "young_payload": Object(),
})
young = {"young_payload"}
assert "young_payload" in heap.trace({"old_owner"})
assert heap.minor_live(young, {"old_owner"}, set()) == set()
assert heap.minor_live(young, {"old_owner"}, {"young_payload"}) == young
```

The middle result is the counterexample: a partial collector supplied with an incomplete boundary misses globally reachable data. The final result includes the remembered target and preserves it. This finite model does not configure a JVM card table; it explains why tracking incoming references is necessary when the collector deliberately avoids scanning part of the heap.

Extra remembered information can instead retain some garbage temporarily. That is an overhead or delayed-reclamation issue rather than the same failure as missing a live object. Young collection also does not claim to reclaim every old object. Promotion, aging thresholds and collection-set selection are additional policy decisions, not evidence that old data becomes permanently live.

## Mutation during marking requires a protocol

In a tricolor explanation, white objects have not been discovered, gray objects are discovered but still need their outgoing edges processed, and black objects have been scanned. On an unchanged graph, draining the gray work reaches a fixed point. If the application mutates references while scanning proceeds, the collector needs a protocol that preserves the reachability property it is trying to establish.

Consider rooted object A with no outgoing edges and otherwise-unreachable B. The collector scans A and makes it black. The application then stores A→B. If the collector simply finishes with no remaining gray work, B remains white despite now being reachable. The [incremental model and tests](examples/test_tracing_models.py) reproduce that schedule.

```mermaid
flowchart LR
    A["A scanned black; B still white"] --> B["Mutator stores A to B edge"]
    B --> C{"Insertion barrier used in this model?"}
    C -->|No| D["No gray work: new reachable B can be missed"]
    C -->|Yes| E["Shade B gray; enqueue its scan"]
    E --> F["Drain gray work; B becomes marked"]
```

The model's insertion-update barrier shades the newly referenced target when a black owner is changed. That maintains the chosen property for its fixed-object, single-threaded schedule. It does not implement allocation during marking, native races, weak processing or every production collector's invariant.

Another family of protocols preserves a snapshot of reachability at the start of marking. G1's documented snapshot-at-the-beginning, or SATB, semantics can retain objects that become unreachable during that marking cycle; a later cycle can reclaim them. Its correctness argument is not the same as asserting that every black object always lacks a white outgoing edge. The checked [JDK 27 GC guide, G1 marking and remembered-set sections](https://docs.oracle.com/en/java/javase/27/gctuning/hotspot-virtual-machine-garbage-collection-tuning-guide.pdf), explains this behavior and its region/card tracking.

A GC write or read barrier is runtime bookkeeping tied to collector correctness. It is distinct from an application's mutex, memory-ordering fence or language happens-before relationship, even when an implementation uses ordering instructions internally. Adding a collector does not synchronize an application's shared mutable invariant; [[os-synchronization]] remains relevant.

Dijkstra, Lamport, Martin, Scholten and Steffens' [on-the-fly collection discussion](https://www.cs.utexas.edu/~EWD/transcriptions/EWD05xx/EWD595.html) develops collector/mutator cooperation and candidate invariants. The archive warns that this is an automatically prepared transcription. The selected invariant discussion was checked; it is not a proof that the small teaching model implements the whole historical algorithm.

## Concurrent, parallel and pause-free are different claims

**Parallel** collection uses several workers for collector work. **Concurrent** collection overlaps some collector work with application execution. A collector can have both properties and still include pauses, handshakes or other coordination boundaries. Concurrent marking can also consume CPU and memory bandwidth that the application would otherwise use.

Stop-the-world phases are useful when the runtime needs a stable state for particular operations. They are not a law requiring every collector to stop every application thread for the whole mark and sweep. Nor does “concurrent” certify a hard upper bound on application response time. Scheduling delay, reference processing, allocation pressure and implementation fallback paths all contribute to observed behavior.

Collector selection therefore balances pause behavior, throughput, memory headroom, supported platforms and operational complexity. A pause target is not a hard application deadline. A change that lowers the largest GC pause can still worsen total CPU usage or request latency under constrained CPU quota. Use the [GC tuning introduction](https://docs.oracle.com/en/java/javase/27/gctuning/introduction-garbage-collection-tuning.html) to frame the competing goals, then measure the workload and its resource envelope.

## Read collector names through their runtime and version

The JDK 27 Oracle HotSpot guide describes Serial, Parallel, G1 and ZGC choices in its supported context. G1 uses generations and regions together: region layout does not make it nongenerational. Concurrent marking coexists with collection pauses and space-reclamation decisions. The [available-collector guide](https://docs.oracle.com/en/java/javase/27/gctuning/available-collectors.html) supplies the product-specific choices; it does not establish an eternal count of “seven JVM collectors.”

ZGC is designed for low pauses with concurrent work and its own resource tradeoffs. Generational ZGC was introduced before the nongenerational mode was removed in JDK 24; the old `ZGenerational` switch is not a current two-mode selection. See [JEP 490](https://openjdk.org/jeps/490) and the [current ZGC guide](https://docs.oracle.com/en/java/javase/27/gctuning/z-garbage-collector.html). Published latency goals and representative results are not a measured guarantee for an arbitrary deployment.

Vendor builds can support additional choices, and Android ART is a separate runtime. Do not copy a desktop HotSpot flag into an Android app or infer Native behavior from the same Kotlin source. The chapter's Java exercise deliberately selects the locally installed Serial collector so its actual execution evidence remains separate from the current documentation review.

Current Kotlin/Native documentation describes a shared heap with concurrent mark-and-sweep and no heap generations, with its own threads, marking participation and tuning options. It does not use Swift ARC for Kotlin objects. Its current CMS terminology must also be distinguished from the former HotSpot CMS collector, removed in JDK 14. Compare [Native memory management](https://kotlinlang.org/docs/native-memory-manager.html), [Native ARC integration](https://kotlinlang.org/docs/native-arc-integration.html) and [JEP 363](https://openjdk.org/jeps/363). Collector implementation and defaults can evolve; retained objects and cross-language release timing need the actual runtime's contract.

## Weak references and cleanup preserve separate lifetimes

A weak reference lets the application observe a target without keeping it strongly alive by that reference alone. If the application needs to use the target, it typically obtains and retains a suitable strong reference for the operation, then handles the missing-target case. The details of clearing and notification depend on the runtime. Java's [WeakReference](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/ref/WeakReference.html) and [Reference](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/ref/Reference.html) contracts explain reachability and queues; `reachabilityFence` addresses specific lifetime requirements rather than requesting a collection.

A finalizer or cleaner callback is not a deterministic transaction boundary. Finalization can delay reclamation, expose lifecycle hazards and fail to run when an application expects it. Java deprecated finalization for removal through [JEP 421](https://openjdk.org/jeps/421). Use explicit close, scoped cleanup or an ownership API for files, locks, network sessions and other resources whose timely release is part of correctness. A collector managing the wrapper's memory does not by itself close every external resource at the required time.

The local Java program first keeps an object in a strong static cache, then removes that root and observes weak-reference processing. It separately observes collection of an unreachable two-object cycle. These results hold for that run under explicit SerialGC/interpreter and heap flags. The [System.gc contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/System.html) gives a request rather than a guarantee that any particular object is collected or processed by a deadline.

The separate CPython program demonstrates reference counting plus cyclic collection. With automatic cyclic GC disabled only in its own process, an ordinary object is released while an unreachable strong cycle remains until explicit collection. A keeper list retains a logically unnecessary object, and promoting a weak target to a temporary strong reference preserves it for use. Read the [Python GC](https://docs.python.org/3/library/gc.html) and [weakref](https://docs.python.org/3/library/weakref.html) documentation with the recorded implementation version; these observations do not establish Kotlin or JVM timing.

## Diagnose the retained population and the cost boundary

When memory grows, separate live payload, unreachable-but-not-yet-reclaimed objects, collector metadata, reserved heap, allocator capacity, native buffers and resident process memory. A high live set can leave little reclaimable space; repeatedly collecting it cannot manufacture capacity. An unchanged RSS after collection also does not prove that no objects were reclaimed. Return-to-OS policy and backing/accounting are separate layers from [[os-memory-management]].

For latency, correlate collection events with application spans, allocation rate, post-collection live size, CPU quota and native/resource activity. Measure distributions and interval boundaries rather than assuming every frame hitch is GC or that a p99 pause is a worst-case bound. Object pooling can reduce some allocation while retaining more memory and adding reset/ownership complexity; it should address an observed workload rather than serve as a universal remedy.

From this chapter's directory:

```bash
python3 -m unittest discover -s examples -p 'test_tracing_models.py' -v
python3 examples/check_gc_observations.py
```

Twenty-eight model tests cover roots, strong/weak edges, unreachable cycles, naive counting, relocation, insufficient destination space, remembered targets and a controlled insertion-barrier schedule. The native exercises add six Java 17.0.12 checks and eight CPython 3.14.4 checks. They are separate from model counts and from JDK 27 or Native CMS execution. The [verification record](../../../900-system/_audits/gc-checks-2026-10-30.json) retains exact flags, observed collectors, outputs and source-quality corrections. Both child runtimes exit, temporary classes are removed and the Python collector setting is restored before exit.

## Roots for further study

John McCarthy's checked [Lisp paper](https://www-formal.stanford.edu/jmc/recursive.pdf) includes a storage-reclamation explanation based on following accessible structures. C. J. Cheney's 1970 *A nonrecursive list compacting algorithm* is another historical root; the [bibliographic record](https://api.crossref.org/works/10.1145/362790.362798) verifies its metadata here, rather than supplying a full-paper implementation review.

Bacon, Cheng and Rajan's [unified-theory publication](https://research.ibm.com/publications/a-unified-theory-of-garbage-collection) provides an author/publisher abstract connecting tracing and counting; the abstract was checked without claiming the whole proof was read. For a systematic book route, Richard Jones, Antony Hosking and Eliot Moss's [The Garbage Collection Handbook](https://gchandbook.org/) connects algorithms, concurrency and implementation tradeoffs; its author site verifies the book entry, not a full-book reading claim. Continue with [[reference-counting-arc]] to make retained relationships explicit, then [[memory-safety-ownership]] to examine valid access across ownership and borrowing boundaries.
