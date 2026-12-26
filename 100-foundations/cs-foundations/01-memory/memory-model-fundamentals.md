---
title: "Program memory: storage, lifetime and allocation"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 25
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[garbage-collection-explained]]"
  - "[[reference-counting-arc]]"
  - "[[kmp-memory-management]]"
prerequisites:
  - "[[code-explained-from-zero]]"
  - "[[os-processes-threads]]"
---

# Program memory: storage, lifetime and allocation

A function returns an object, another function borrows an array, and a worker updates a variable declared by its caller. All can be valid. Returning a pointer to an already-dead local object is different: the pointer does not extend that object's lifetime. The useful first question is therefore how long the object remains valid and who may access it, before asking which implementation region holds it.

Start with variables and calls in [[code-explained-from-zero]], then use [[os-processes-threads]] for execution and shared address spaces. This chapter connects language objects to allocation and runtime implementation. [[os-memory-management]] explains the separate OS questions of address translation, backing, residency and protection; [[os-synchronization]] explains ordering between concurrent accesses.

## Distinguish scope, lifetime, storage and access

**Scope** determines where a name can be used in source. **Lifetime** determines when an object exists for valid access. **Storage duration** describes how its storage is retained. **Ownership or borrowing rules** determine who must preserve that lifetime and which accesses are allowed. These concepts interact, but they are not synonyms.

C provides a concrete vocabulary: automatic, static, thread and allocated storage durations. A block-local automatic object's lifetime is tied to the applicable block execution; a static object can persist across calls; a thread-local object has a distinct instance for each thread; allocated storage is retained until it is released under the allocation API. The [public C11 committee draft, §6.2.4 and §7.22.3](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf), defines these contracts. It is a committee draft reference, not a claim that a final ISO edition was retrieved.

A pointer or reference designates something; creating another pointer does not necessarily create another object or another owner. In C, freeing an allocation ends its lifetime even if several pointer variables still contain related values. Assigning `NULL` to one variable does not repair every alias. In a managed runtime, a strong reference can instead contribute to reachability or retention, according to that runtime's rules. The source-level contract matters more than the shared word “reference.”

```mermaid
flowchart LR
    S["Select and preserve the lifetime contract"] --> A["Caller-owned automatic object alive"]
    A --> B["Helper or worker borrows access"]
    B --> C["Borrowed work completes; worker joined if needed"]
    C --> D["Caller may end object lifetime"]
    D --> E["Later access through old pointer is invalid"]
    S --> F["Allocator creates separately retained object"]
    F --> G["Creating function returns"]
    G --> H["Owner still uses live allocation"]
    H --> I["Release ends allocated lifetime"]
```

Lifetime alone is insufficient for concurrent access: two threads can still race on a live object. Conversely, automatic storage is not inherently inaccessible to another thread. A caller can pass a pointer to a worker, preserve the object's lifetime, and coordinate access correctly. The native example does exactly that and joins the worker before the caller's objects expire. Each thread's call stack belongs to its execution context, but those stacks inhabit the shared process address space.

## What a call stack represents

Nested ordinary calls need to retain enough state to resume their callers. A conventional activation record can hold saved state, local storage and information needed for return; an implementation can keep some arguments and values in registers instead. Inlining and tail-call transformations can remove or reshape physical frames. A source-level call is therefore not a promise of one fixed-size machine frame.

The last-in, first-out arrangement fits ordinary nested returns: the newest active call completes before its caller resumes. Reclaiming a contiguous frame can be inexpensive because the implementation knows which region is no longer needed. This does not mean stack data has no metadata, every function needs only one instruction to allocate it, or stack access is intrinsically faster than access to the same cached memory elsewhere.

The JVM makes the distinction especially explicit. Its specification describes per-thread JVM stacks and frames, permits fixed or dynamically expanding stacks, and allows implementation freedom such as heap-allocated frames and noncontiguous stack memory. It also defines other runtime areas besides stacks and the heap. See [JVMS §2.5–2.6](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-2.html). The abstract JVM operand stack is not simply the native machine's stack pointer.

Deep recursion, large automatic objects and implementation frame requirements can exhaust a stack budget. The available size and recursion depth depend on runtime settings, platform ABI, optimization and thread configuration. Replacing recursion with iteration can move state into an explicit data structure rather than eliminate its cost. Tail-call optimization only changes the relevant cases when the language and compiler support the transformation.

Suspending a coroutine also complicates the simple “one call, one temporary frame” picture. State needed after suspension must survive the suspension under the runtime's representation. That may involve continuation objects or other retained state; it cannot be inferred solely from the lexical nesting of the source. Continue with [[async-models-overview]] after the lifetime concepts are clear.

## Values and references describe behavior before placement

Consider this valid C fragment from the [complete native lab](examples/object_lifetime_lab.c):

```c
struct point { int x, y; };
static struct point make_point(void) {
    struct point value = {3, 4};
    return value;
}
static void move_copy(struct point value) {
    value.x = 99;
    (void)value;
}
static void move_borrow(struct point *value) {
    value->x = 9;
}
```

Returning `struct point` by value produces a valid result; it does not return a pointer requiring the original local object to stay alive. Passing that struct by value gives the called function its own parameter value. Passing a pointer to a live caller object instead allows the helper to mutate that caller object, subject to the access contract. An optimizer can implement these semantics without materializing every source variable at an address.

Swift similarly distinguishes value semantics for structures and enumerations from class-reference semantics. Value semantics does not require an immediate deep physical copy of every backing byte: copy-on-write implementations can preserve the visible behavior while sharing backing storage until a mutation requires separation. A value can also contain a reference to another object. The [Swift structures/classes guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/ClassesAndStructures.md) explains the language distinction; it is not a universal stack-placement rule.

In Kotlin, `val` prevents reassignment of the property or variable through that declaration; it does not make the referenced object's entire graph immutable. Two variables can designate the same mutable object, and updating through one can be observed through the other. Consult [Kotlin properties](https://kotlinlang.org/docs/properties.html), then trace the object rather than assuming a read-only binding makes all reachable state read-only.

A primitive value can be a local, an object field or an array element. Boxing and compiler transformations can alter its representation. A managed reference is also not guaranteed to be an eight-byte exposed machine pointer: runtime encoding and layout choices matter. The native fixture reports eight-byte pointers and an eight-byte `point` on its tested platform; those are observations about that C environment, not Kotlin, Swift or every JVM configuration.

## Dynamic allocation separates lifetime from one call

An allocator grants a block of storage under a particular size, alignment and release contract. A function can return ownership of such a block, allowing its caller to use it after the allocating function returns. The native lab's `make_values` allocates three integers, initializes them and returns the pointer. The caller checks allocation success, reads the live values, demonstrates a second alias, and releases the allocation exactly once.

A local pointer variable's lifetime and the allocated object's lifetime are separate. When the local pointer goes out of scope without releasing or transferring its allocation, the allocation can remain retained but become unreachable to the application. When the allocation is released too early, the pointer's source name may still be in scope but its target no longer exists. These are different failure modes.

Not every allocator searches one global linked list or takes one global lock for every request. Thread-local allocation paths, size classes, arenas, bump allocation and larger backing mappings provide different tradeoffs. Releasing an object to an allocator also need not immediately reduce process RSS or return pages to the OS. [[os-memory-management]] explains why reserved, committed or resident populations cannot be reduced to a live-object byte count.

The allocator's policy affects reuse and locality, while the application's data structure affects access patterns. A dynamically allocated contiguous array can have excellent spatial locality; a local array of pointers can lead to scattered objects. Compare allocation cost and subsequent access cost separately. Claims about universal cache-line sizes, nanosecond ratios or bookkeeping percentages need a specified machine and measured workload.

## Fragmentation is a concrete allocation constraint

**Internal slack** is space reserved within a granted block beyond the requested payload, for example because of alignment or a size class. **External fragmentation** means available free ranges cannot satisfy a required contiguous request despite enough aggregate free space. Neither concept implies that every practical allocation request requires solving a general NP-hard packing problem; an online allocator follows a chosen policy under its constraints.

The [finite arena model](examples/allocation_model.py) keeps address-ordered free ranges, rounds requested sizes to its declared alignment, splits the selected range and coalesces adjacent free ranges on release. It supports first fit and best fit, with a lower-address tie rule. It does not represent a production allocator, OS page tables, compaction or thread synchronization.

Run this Python excerpt from the chapter's `examples` directory so the retained model is on the import path.

```python
from allocation_model import Arena

arena = Arena(capacity=32)
blocks = [arena.allocate(8) for _ in range(4)]
arena.release(blocks[0])
arena.release(blocks[2])
assert arena.statistics()["total_free"] == 16
assert arena.statistics()["largest_free"] == 8
assert arena.allocate(12) is None
arena.release(blocks[1])
assert arena.statistics()["largest_free"] == 24
assert arena.allocate(20).start == 0
```

After releasing blocks zero and two, the free ranges are `[0,8)` and `[16,24)`, separated by live allocations. Releasing block one joins adjacent free ranges into `[0,24)`. This explains both the refusal and the later success without treating “free memory” as a single scalar.

With an eight-byte alignment, a nine-byte request reserves sixteen bytes and has seven bytes of internal slack. A power-of-two buddy scheme uses a different rounding and merge rule: a 33-byte request rounded to a 64-byte block has 31 unused payload bytes. A statement about “less than half wasted” depends on using reserved size as the denominator and on the scheme's assumptions; 31/33 is a very different fraction. Buddy pairs must also meet the scheme's adjacency and size rules before merging.

Best fit is not universally best for the next requests. The tests start from free holes of sizes 24 and 16, separated by live allocations. A request for 12 selects the 24-byte hole with first fit and the 16-byte hole with best fit. If requests for 16 and then 12 follow, the first-fit trace succeeds where the best-fit trace is fragmented. Change the future sequence and the preference can change. OSTEP's checked [free-space management chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf) develops splitting, coalescing and these policies.

## Escape analysis can remove a representation, not change semantics

Escape analysis asks how an object can become reachable outside a region or computation, enabling optimizations when the compiler can establish sufficient facts. One possible optimization is scalar replacement: operations on an object become operations on its component values, so no corresponding heap allocation remains in generated code. That is different from promising to move every nonescaping object onto a physical stack.

The JDK 27 HotSpot performance documentation explicitly distinguishes allocation elimination from stack allocation in its described server-compiler escape analysis. Its categories are analysis results with implementation-specific uses, not a language law mapping every object to a mandatory region. See [HotSpot performance enhancements](https://docs.oracle.com/en/java/javase/27/vm/java-hotspot-virtual-machine-performance-enhancements.html).

A compiler can retain an allocation when it cannot establish an optimization's preconditions; a caller must still observe the required program behavior. Inlining, compilation mode and runtime profiling can change the generated representation. Benchmarking a source fragment that produces no observable result can instead measure an optimized-away computation. First inspect the operation being measured and its artifact; do not use an object-looking source expression as proof that an allocation happened.

This also explains why a universal “heap allocation is slow, stack allocation is fast” table is misleading. Some fast allocation paths mostly advance a pointer; some frame growth touches new pages or triggers limits. Reclamation, synchronization, metadata, locality and peak live memory remain costs, but they belong to a particular runtime path. The language contract is the stable foundation; a measurement establishes a narrower implementation fact.

## Detect lifetime failures without inventing defined outcomes

The [sanitizer fixture](examples/lifetime_counterexamples.c) deliberately attempts heap use-after-free, stack use-after-return and double release in separate instrumented child processes. These are invalid C programs. A returned integer, apparently successful exit or repeated-looking address would not make them valid, and a different compiler can behave differently because undefined behavior has no portable output contract.

AddressSanitizer detects the attempted invalid accesses in the final checked build. The initial optimized double-free fragment was eliminated before it produced the expected report; the runner correctly refused that result. The final diagnostic fixture uses volatile indirect release calls to retain the attempted operations. This is a controlled way to observe the sanitizer, not a way to make the underlying invalid access defined or guarantee that every bug is detected.

The [Clang AddressSanitizer guide](https://clang.llvm.org/docs/AddressSanitizer.html) describes instrumentation, stack-use-after-return support and limitations. Instrumentation and exercised paths matter. A quiet run proves neither general memory safety nor the absence of logically retained objects. The negative examples disable core dumps only in their own children and do not run against a service or foreign allocation.

Managed references reduce many manual lifetime hazards, but retained graphs can still cause logical leaks, and foreign pointers or unsafe interfaces retain their own contracts. A tracing collector may correctly preserve an object reachable from an unnecessary global cache. A foreign buffer can expire even while the managed wrapper remains reachable. GC, ARC, ownership and explicit resource cleanup answer overlapping but different questions; follow [[garbage-collection-explained]], [[reference-counting-arc]] and [[memory-safety-ownership]].

## Separate the language view from runtime and OS accounting

```mermaid
flowchart LR
    A["Language: values, objects, references and lifetime"] --> B["Runtime/compiler: frames, registers, allocation and reclamation"]
    B --> C["OS: virtual mappings, backing, permissions and residency"]
    C --> D["Machine: caches, physical memory and devices"]
    E["Synchronization and access rules"] --> A
    E --> B
```

Current Kotlin/Native stores objects in a shared heap and uses tracing GC; it does not switch Kotlin objects to Swift ARC merely because the target is iOS. Swift/Objective-C interop adds a bridge between different reclamation systems. The already-checked [Native memory documentation](https://kotlinlang.org/docs/native-memory-manager.html) and [ARC integration guide](https://kotlinlang.org/docs/native-arc-integration.html) establish that distinction. Sharing a heap still requires correct synchronization for shared mutation.

A JVM heap budget, Native live-object count, allocator-retained capacity and process/cgroup memory charge measure different populations. Thread stacks, native buffers, generated code, metadata and mappings can remain outside the heap figure a developer is watching. When memory grows, identify the population, then explain which lifetime or allocation policy retains it. Do not assume a GC invocation must shrink RSS or that free bytes in one arena satisfy a request in another.

## Run the examples and identify what they establish

The models use the Python standard library; the native C runner targets the tested macOS/Xcode command-line environment. From this chapter's directory:

```bash
python3 -m unittest discover -s examples -p 'test_allocation_model.py' -v
python3 examples/check_object_lifetime.py
```

Seventeen model tests cover capacity conservation, alignment, both fragmentation kinds, policy-sensitive traces, coalescing, stale/foreign releases and deterministic mixed operations. A 200-operation trace per policy is one property-style test, not hundreds of separately counted cases. The model's generation-tagged allocation objects describe cooperative bookkeeping, not native pointer validity or security capabilities.

The optimized C11/pthread program passes fourteen assertions for value copying, borrowing, allocated lifetime, static state and thread-local instances. A worker accesses a caller's automatic object under a valid lifetime and join protocol. Three separate instrumented children exit with the expected AddressSanitizer markers. These are separate evidence classes, not 31 new unit tests or a benchmark. The [execution record](../../../900-system/_audits/language-memory-checks-2026-10-30.json) retains final outputs and the initial diagnostic-preparation correction.

Remzi and Andrea Arpaci-Dusseau's checked OSTEP [memory API chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf) connects allocation and release failures to the interface. These two OSTEP chapters are the book-reading scope here. Continue to [[garbage-collection-explained]] for reachability and collectors, [[reference-counting-arc]] for retained relationships, and [[memory-safety-ownership]] for access and release rules. Revisit [[compilation-pipeline]] when a claim depends on generated code, and [[kmp-memory-management]] when tracing a Kotlin object across an Apple interop boundary.
