---
title: Heaps and Priority Queues
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
prerequisites:
  - "[[arrays-strings]]"
  - "[[trees-binary]]"
  - "[[big-o-complexity]]"
teaches:
  - heap-order-and-array-shape
  - sift-up-and-sift-down
  - linear-bottom-up-construction
  - top-k-merge-and-stream-median
  - indexed-and-lazy-priority-updates
unlocks:
  - "[[sorting-algorithms]]"
  - "[[graph-algorithms]]"
  - "[[greedy-algorithms]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
related:
  - "[[trees-advanced]]"
  - "[[top-k-elements-pattern]]"
reading_time: 50
---

# Heaps and Priority Queues

A priority queue answers “which item should be selected next under this ordering?” A binary heap implements that interface while keeping the best item at an array’s root. It supports a changing collection without sorting the entire collection after every insertion.

The ordering belongs to the application. A smaller deadline may mean higher urgency, while a larger score may mean a better candidate. Decide whether the next item is the minimum or maximum, how ties behave, and whether priorities can change. Those decisions matter more than memorizing that a language’s default queue is a min-heap.

This chapter moves from shape and order to operations and their costs, then to library contracts, streaming patterns and more advanced queues. Read [[trees-binary]] for complete-tree terminology and [[big-o-complexity]] for the distinction between a worst-case operation and amortized work over a sequence. Heap allocation in a runtime’s memory manager is a separate subject; a priority-queue heap need not implement the memory allocator’s “heap.”

## A heap preserves less order than a search tree

A binary min-heap has two invariants. Its shape is a **complete binary tree**, with all levels full except possibly the last, which fills from the left. Its ordering requires each parent to be no greater than its children. Following a path shows that the root is a global minimum. The same argument with the comparison reversed gives a max-heap.

The invariant permits equal priorities. It does not order siblings or entire left and right regions. For example, `[1, 3, 2, 7, 4, 5]` is a valid min-heap array, although it is not sorted. A BST’s whole-subtree rule supports ordered navigation; a heap’s parent-child rule supports efficient access to an extreme item. An arbitrary heap member can still require a linear search.

```mermaid
block-beta
    columns 7
    space:3 R["index 0: value 1"] space:3
    space L["index 1: value 3"] space:3 C["index 2: value 2"] space
    A["index 3: value 7"] space B["index 4: value 4"] space D["index 5: value 5"] space:2
    R --> L
    R --> C
    L --> A
    L --> B
    C --> D
```

Completeness makes the shape implicit in array positions. With zero-based indexing, a node at `i` has children `2i + 1` and `2i + 2`, when those indices are in range. A nonroot node has parent `floor((i - 1)/2)`. The root has no parent; do not apply the formula to zero and interpret language-specific negative division as a valid parent.

This representation avoids explicit child pointers, but the element layout remains language-specific. A JVM `ArrayList<Int>` stores references to boxed integers, while a primitive `IntArray` stores primitive elements. Array-backed navigation does not prove that payload objects are adjacent or that one implementation is a measured multiple faster. State what is stored, then measure the relevant workload if locality is part of the decision.

### Priority queue is the interface, heap is the representation

A minimal priority queue supplies insertion, inspection of the best item, and removal of that best item. Some APIs also expose a handle for priority changes, arbitrary removal, or melding two queues. Those operations do not come free from the basic three.

An unsorted array can append cheaply but scans to find the best item. A sorted array makes one extreme accessible at an end but may shift elements on insertion. A balanced search tree maintains more ordering information than a heap. A binary heap keeps just enough order to restore its extreme efficiently. [Princeton’s priority-queue chapter](https://algs4.cs.princeton.edu/24pq/) develops these representations and their tradeoffs.

Even an alternative’s complexity depends on the operation and representation. Removing the minimum at the **front** of an ascending dynamic array shifts entries; storing it at the accessible end can avoid that shift. Updating an item in an unsorted array is constant work only when its position is already known. “Decrease-key in constant time” without locating or identifying the item is an incomplete contract.

## Repair one path after an update

### Insertion: preserve shape first

Appending an item occupies the next complete-tree position. All old edges remain valid; only the new item’s ancestor path can violate ordering. Compare it with its parent and exchange them while the child is smaller. Stop at a satisfactory parent or at the root. This is **sift-up**, also called swim or bubble-up.

Start with `[2, 5, 3, 8, 9, 6]` and append one at index six. One exchanges with its parent three at index two, then with two at the root. The resulting array is `[1, 5, 2, 8, 9, 6, 3]`. It is a heap, not a newly sorted sequence. Searching downward as if this were a BST cannot choose the insertion position because the heap supplies no left-smaller/right-larger rule.

### Root removal: choose the better child

Save the root as the answer, remove the final element, and use that element to fill the root’s vacancy. The remaining shape stays complete. Only the replacement’s downward path can violate order. Compare its children, choose the smaller one for a min-heap, and exchange while that child is smaller than the replacement. Choosing an arbitrary child can leave a smaller sibling beneath a larger parent.

For `[1, 5, 2, 8, 9, 6, 3]`, removing one puts three at the root. Its children are five and two, so exchange with two. Three now has child six and can stop, leaving `[2, 5, 3, 8, 9, 6]`. Removing a singleton requires no replacement; removing from an empty heap follows the API’s explicit failure policy.

The complete integer implementation in [HeapAlgorithms.kt](../examples/HeapAlgorithms.kt) uses an `ArrayList`, throws on empty `peek` or `pop`, and exposes a copied snapshot for inspection. The sift-down loop first checks `i < size/2`, meaning the current position has a child, before calculating `2i + 1`. This also avoids overflowing child-index arithmetic for a hypothetical very large array.

```kotlin
import heaps.MinHeap

fun main() {
    val heap = MinHeap(intArrayOf(2, 5, 3, 8, 9, 6))
    heap.push(1)
    heap.validate()
    check(heap.peek() == 1)
    check(List(7) { heap.pop() } == listOf(1, 2, 3, 5, 6, 8, 9))
}
```

Sift work is bounded by the complete tree’s logarithmic height. Dynamic-array growth is a separate resource: an individual append may allocate and copy a linear number of elements. Thus a dynamically growing implementation has an amortized storage-growth cost even though its comparisons follow a bounded-height path. A fixed-capacity or preallocated representation has a different latency contract. None of these asymptotic bounds certifies a deadline for an operating-system task.

## Build bottom-up instead of inserting repeatedly

In a zero-based array of size `n`, internal nodes end at `n/2 - 1`; later positions are already leaf heaps. Sift down each internal node in reverse index order. When a node is processed, both child regions are heaps, so repairing that node establishes a heap for its whole subtree. This is Floyd’s bottom-up construction.

For `[4, 10, 3, 5, 1]`, first repair index one by exchanging ten with child one. Repairing the root then exchanges four with one, giving `[1, 4, 3, 5, 10]`. Other valid heap arrays may exist for the same multiset. Tests should check the invariant and extracted values rather than require one incidental arrangement from every library.

The linear bound follows from height distribution. A complete array has `floor(n / 2^j)` nodes with height at least `j`. Charging one downward level to each such node gives

$$
\sum_{j\ge1}\left\lfloor\frac{n}{2^j}\right\rfloor < n.
$$

Each loop level in this implementation performs at most two key comparisons: select the smaller child if both exist, then compare it with the current item. Therefore construction performs at most twice that height sum in key comparisons. Leaves contribute no sift-down levels. The root may require logarithmic work, but only a few nodes are that high.

![Computed comparison counts for heap construction and a complete-tree height budget](../figures/heap-construction-work.svg)

The first panel compares bottom-up construction with repeated insertion by counting actual comparisons in the teaching Python model on descending inputs. The second displays the height contributions for fifteen nodes. These are algorithmic counts, not elapsed time or memory measurements. The exact budget equals `n - popcount(n)`, a useful additional check obtained by summing binary quotients.

Bottom-up build is a **worst-case linear algorithm**, not an amortized statement that permits an occasional expensive build. Repeated insertion has a general `O(n log n)` upper bound and reaches logarithmic-per-insert sift work on descending inputs to a min-heap. Different inputs can make it cheaper; that does not invalidate the bottom-up guarantee.

### Extracting everything is sorting work

Repeatedly remove the minimum to produce sorted output, paying `O(n log n)` total heap work. A conventional in-place heapsort instead builds a max-heap in the target array, exchanges its root with the last active position, and shrinks the active prefix before sifting again. The suffix is already in its final ascending position. Its iterative index-based form uses constant auxiliary workspace and has a worst-case `O(n log n)` comparison bound.

The checked Python `heap_sort_in_place` reverses the encounter order of a two-equal-key record example, so the example directly demonstrates that this heapsort is not stable. Compare it with the specific quicksort or mergesort variant in [[sorting-algorithms]] rather than claiming that every quicksort is faster or every merge-based method needs the same storage. The choice depends on stability, worst-case requirements and actual implementation behavior.

## Use library contracts without importing accidental behavior

### Kotlin/JVM and Java

On the JVM, Kotlin can use `java.util.PriorityQueue`; importing it does not make it a portable implementation across every Kotlin target. Natural order selects the minimum. Reverse the order with a comparator such as `compareByDescending { it }` or `Comparator.reverseOrder()`.

```kotlin
import java.util.PriorityQueue

fun main() {
    val maximum = PriorityQueue<Int>(compareByDescending { it })
    maximum.offer(Int.MIN_VALUE)
    maximum.offer(Int.MAX_VALUE)
    check(maximum.poll() == Int.MAX_VALUE)
}
```

Do not subtract integers to implement a comparator: `b - a` can overflow and report the wrong sign. Java’s comparison helpers and [Kotlin’s comparator builders](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.comparisons/compare-by-descending.html) avoid that subtraction. The comparator must maintain a consistent ordering as items remain in the queue. [The Java Comparator contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Comparator.html) specifies sign, transitivity and equivalence requirements.

Derived priorities need their own numeric bounds. Widening coordinates **after** computing `x*x` is too late. The Kotlin `distanceSquared` widens first and restricts each coordinate to magnitude at most one billion so that the two-square sum stays within signed `Long`. Even widening arbitrary `Int` coordinates to `Long` is insufficient for every two-dimensional point: two `Int.MIN_VALUE` squares sum to `2^63`. [The Java fixture](../examples/HeapJava.java) checks that overflow and uses `BigInteger` for the full-domain result. A closest-points algorithm must also define tie selection and output order.

The current [PriorityQueue API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/PriorityQueue.html) distinguishes the following behaviors:

- `peek` and `poll` return null on an empty queue; `element` and no-argument `remove` throw.
- Null elements are forbidden. Natural ordering requires comparable elements.
- Ties may be broken arbitrarily unless a secondary key defines their order.
- Iteration does not promise sorted traversal. Repeated polling selects by priority and consumes the queue.
- `remove(Object)` and `contains(Object)` are linear-time searches, unlike root-removal operations.
- The queue is not synchronized, and its initial capacity is not a logical maximum size.

Use `(priority, sequence)` to provide FIFO selection among equal priorities, with a sequence-allocation and overflow policy appropriate to the application. This gives a selection order, not a guarantee about completion order or starvation under continuously arriving higher-priority work. A priority queue is a mechanism; fairness is a scheduling policy.

Changing an object’s priority field does not notify the queue. The native example mutates a nonroot item to become best, observes that `peek` still returns the old root, then explicitly removes and reinserts the object. This illustrates the missing repair; it is not an invitation to mutate ordered keys casually. Repeated linear removal can dominate a workload that needs indexed updates.

[PriorityBlockingQueue](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/concurrent/PriorityBlockingQueue.html) supplies thread-safe operations and blocking retrieval, but is logically unbounded and does not guarantee FIFO ties. An initial capacity of one still permits two successful offers. It does not provide bounded admission or producer backpressure merely because its name includes “blocking.” The Java 17 fixture checks public behavior; current Java 27 documentation is a separate source boundary, not a claim to execute that newer runtime.

### Python: current max-heaps and combined operations

[Python’s heapq documentation](https://docs.python.org/3/library/heapq.html) defines a min-heap over an ordinary list. `heapify` transforms that list in place in linear time. Public `heapify_max`, `heappush_max`, `heappop_max` and related max-heap operations were added in Python 3.14; the checks execute them on installed Python 3.14.4. Negating numeric keys remains a compatibility technique for earlier versions, not the only current option.

```python
import heapq

maximum = [1, 5, 2]
heapq.heapify_max(maximum)
assert heapq.heappop_max(maximum) == 5
heapq.heappush_max(maximum, 7)
assert heapq.heappop_max(maximum) == 7
```

Tuple comparison continues into later fields when earlier fields tie. A tuple `(priority, task)` therefore fails if equal priorities force comparison of unorderable task objects. Include a unique sequence before the payload, for example `(priority, sequence, task)`. Reject or normalize priorities that do not supply the application’s required ordering, such as NaN in a numeric-priority domain. The integer teaching models avoid that ambiguity explicitly.

`heappushpop(heap, item)` conceptually pushes then returns the smallest, while `heapreplace(heap, item)` removes the old root and inserts the new item. They are not interchangeable filters. With heap `[3, 5]` and candidate one, push-pop returns one and retains the heap; replace returns three and keeps one. `heapreplace` requires a nonempty heap. Consult the [pinned Python 3.14.4 implementation](https://raw.githubusercontent.com/python/cpython/v3.14.4/Lib/heapq.py) for the exact implementation route, while relying on the documented public behavior.

`nlargest` and `nsmallest` return sorted selected values under their documented ordering, unlike iterating a raw heap. `heapq.merge` lazily merges already sorted streams. Its sorted-input assumption is essential; it is not a sorter for arbitrary input streams. Copy the underlying list before heapifying when callers must retain the original arrangement.

## Top-K: retain candidates at the rejection boundary

For the largest `k` observations, keep a min-heap of the retained candidates. Once it is full, its root is the **smallest retained value**, the threshold a new value must exceed to displace one candidate. A max-heap of all input is also a correct batch method; it simply has a different storage and cost profile. The direction is determined by which item you need to reject cheaply.

```mermaid
flowchart LR
    N["One observation, with k greater than zero"] --> S{"Fewer than k retained?"}
    S -->|"Yes"| A["Insert"]
    S -->|"No"| B{"Exceeds the min root?"}
    B -->|"Yes"| R["Replace root"]
    B -->|"No"| D["Discard"]
```

The supplied `topKLargest` accepts nonnegative `k`, retains duplicates, returns all available values if `k` exceeds input size, and returns a **descending** result. Its final sort is explicit. The kth-largest function instead requires a one-based rank within the input size; `[9, 9, 7]` has second-largest value nine because this is observation rank, not distinct-value rank.

```kotlin
import heaps.topKLargest
import heaps.kthLargest

fun main() {
    val values = intArrayOf(5, 2, 9, 1, 7, 8, 3)
    check(topKLargest(values, 3) == listOf(9, 8, 7))
    check(topKLargest(values, 0).isEmpty())
    check(kthLargest(intArrayOf(9, 9, 7), 2) == 9)
}
```

For nonempty input and positive `k`, let `r = min(k, n)`. Scanning and maintaining candidates costs `O(n log(r + 1))` in the usual comparison model; asking for sorted output adds `O(r log r)`. Retained candidates occupy `O(r)` storage. The Kotlin function returns immediately for `k = 0`, and empty input has constant setup work. Writing `n log k` without a boundary convention obscures `k = 0` and `k = 1`, where a scan still matters. If all input is available, building a max-heap bottom-up then extracting `k` values costs `O(n + k log n)` heap work and retains the batch. It is not automatically an incorrect algorithm or always `O(n log n)`.

Top-frequency problems add counting first. If counting produces `d` distinct values, select among those counts rather than pretend the heap alone knows frequencies. Equal-frequency tie order can change both the comparator and the desired result. For closest points or word rankings, compute a safe priority and define which equal candidates survive. [[top-k-elements-pattern]] develops that family further.

## Merge sorted sources: one frontier item per source

For `k` nonempty sorted sources, the smallest unseen global item must be among their current heads. Keep one head per source in a min-heap. Remove the smallest, append or yield it, and insert its successor from the same source. This frontier invariant avoids holding every item in the heap.

[The complete copying implementations](../examples/heap_models.py) merge finite sorted sequences and retain source and position in each heap entry. They validate input order, preserve source lists and return a new result. The Kotlin version has the same policy. The validation pass costs `O(N)` for `N` items, heap work costs `O(N log(k + 1))`, and the returned result occupies `O(N)` storage beyond the frontier. Streaming `heapq.merge` can yield items without materializing that output.

For linked lists, the same head frontier can reuse nodes instead of copying values, but this changes ownership. A destructive merge must require acyclic, disjoint source chains or explicitly handle shared tails; aliasing can produce repeated nodes or cycles. Compare the ownership checks and identity reasoning in [[linked-lists]]. Calling the frontier `O(k)` does not erase an `O(N)` validation set or output array when an implementation uses one.

## Two heaps: median needs both order and size invariants

Split an append-only stream into a lower half in a max-heap and an upper half in a min-heap. Require every lower value to be no greater than every upper value, and let the lower heap have either the same number of items or one extra. The roots then identify the middle observation or observations.

The supplied update first inserts into lower, moves lower’s maximum to upper, then moves upper’s minimum back if upper became larger. The first transfer repairs the partition boundary; the possible second transfer repairs sizes. Tracking only size equality would be insufficient if the two value regions were interleaved.

```kotlin
import heaps.MedianFinder

fun main() {
    val stream = MedianFinder()
    stream.add(Int.MIN_VALUE)
    stream.add(Int.MAX_VALUE)
    stream.validate()
    check(stream.median() == -0.5)
}
```

For even counts, widen both integer roots **before adding**. `(Int.MAX_VALUE + Int.MAX_VALUE) / 2.0` overflows before conversion, while the checked implementation sums in `Long`. All possible averages of two `Int` values are represented exactly by this `Double` result. The Python model uses `Fraction` to preserve exact halves even for larger integers. An empty stream throws rather than returning a fabricated median.

Insertion uses logarithmic heap work, reading the median uses the roots in constant work, and storage grows linearly with observations. This is not an approximate constant-memory quantile sketch. Sliding-window median additionally needs removal and logical-size accounting; ordinary two-heap insertion alone does not solve it. Lazy deletion can retain stale physical entries, so a claim of `O(window_size)` memory needs an actual compaction or bounded-deletion argument.

## Changing priorities: locate or invalidate the old entry

An indexed heap maintains both the heap array and an inverse map from item ID to position. Every exchange must update both positions. With the position known, a decreased min-heap key sifts upward; an increase may require downward repair. The [Princeton indexed queue source](https://algs4.cs.princeton.edu/24pq/IndexMinPQ.java.html) documents and implements the inverse-array relationship. Its equal-key decrease policy differs from the teaching model’s accepted no-op, so read that detail before treating the APIs as identical.

The executable Python `IndexedMinQueue` supports unique integer IDs, insertion, decrease-only changes and root removal. Its validator checks inverse positions and heap order after each operation. The dictionary used for ID lookup adds the hash-table assumptions described in [[hash-tables]]; an array indexed by bounded IDs gives a different lookup contract. Finding an arbitrary object by scanning first still costs linear work.

Another approach inserts immutable **priority snapshots** and records which version is current. On removal, skip an entry whose version no longer matches. The supplied `LazyQueue` also handles cancellation and reinsertion without resurrecting an old entry. Its sequence gives deterministic FIFO order among live entries with equal priority. One removal can skip many stale entries, so its individual latency is not bounded by one logarithmic sift.

Logical and physical sizes differ. Updating the same live task a hundred times can leave a hundred physical entries for one live task. The checked model deliberately exposes that fact and supplies no compaction guarantee. A production design must decide when to rebuild, how to account for cancellation, and how versions and sequence numbers behave. Thread safety and admission limits remain separate requirements.

## Scheduling: specify the optimization problem

For one nonpreemptive processor, nonnegative durations and all jobs available at time zero, shortest-job-first minimizes the **sum of waiting times**. Consider adjacent durations `a > b` after an elapsed prefix `t`. Their waiting contributions in order `a,b` are `t` and `t+a`; reversing them gives `t` and `t+b`, reducing the sum by `a-b`. Completion of the pair is unchanged, so later waits are unchanged. Repeatedly remove inversions to obtain ascending durations.

`totalWaitingShortestFirst` uses checked `Long` additions to return that sum. It rejects negative durations and makes no release-time, preemption or deadline promise. For `[3, 1, 2]`, the selected order is `[1, 2, 3]`, waits are `[0, 1, 3]`, and the total is four. The original input is preserved.

Maximum waiting is a different objective, even though shortest-job-first is also optimal for it under these assumptions. The last job waits for every preceding duration, so putting any longest job last minimizes that maximum. Orders `[1, 2, 9]` and `[2, 1, 9]` both achieve maximum waiting three, but their totals are four and five. A routine that sums waits has not computed the maximum. If all durations are known, sorting once may be simpler than a heap; an online arrival process needs a different optimality analysis.

A task queue can also need aging, fairness, cooldowns, admission control or deadline feasibility. No such property follows merely from using a heap. Real Linux scheduling should be read through the current scheduler material, not inferred from a classroom priority-queue analogy. Likewise, routing products and financial exchanges require more than this data structure; asymptotic graph bounds do not establish seconds-versus-hours product claims.

## Beyond binary heaps: compare the operation set and model

An indexed binary heap supports logarithmic repair once a key’s position is known. A Fibonacci heap uses a forest with lazy consolidation, marked nodes and cascading cuts, giving amortized constant insertion, melding and decrease-key, and amortized logarithmic extract-min in the standard model. [MIT’s Fibonacci-heap notes](https://courses.csail.mit.edu/6.854/17/Notes/n1-fibonacci.html) explain the potential accounting and why marking is part of the bound. The [Fredman–Tarjan bibliographic record](https://api.crossref.org/works/10.1145/28869.28874) identifies the original paper; the bound here is supported by the retrieved teaching derivation, not a claim to execute a Fibonacci implementation.

For nonnegative-weight Dijkstra with an indexed binary heap, the usual accounting gives `O((V + E) log V)` heap-related work. A Fibonacci implementation yields `O(E + V log V)` under its amortized operation bounds. A lazy duplicate-entry queue has a different physical size and extraction count; analyze it rather than silently borrowing the indexed bound. [Princeton’s shortest-path chapter](https://algs4.cs.princeton.edu/44sp/) distinguishes implementations and states the nonnegative-weight assumption. A simple `O(V²)` selection method remains relevant for dense graphs; Fibonacci heaps are not universally “optimal” for every graph representation, key domain or practical workload.

Binomial heaps, pairing heaps and d-ary heaps explore different melding, locality and repair tradeoffs. A d-ary heap reduces height while inspecting more children per sift-down; the operation mix affects its useful branching factor. Binomial trees organize equal-size components for melding. A pairing heap uses a simpler linking scheme, but its precise decrease-key guarantees depend on the variant and analysis. None of these names by itself supplies a benchmark result.

[Gerth Stølting Brodal’s paper](https://www.cs.au.dk/~gerth/papers/soda96.pdf) gives worst-case constant make-queue, find-min, insertion, melding and decrease-key, with worst-case logarithmic delete-min and deletion in its stated model. The location/handle assumption for decreasing or deleting an item is explicit in the paper’s operation definitions. This is a valuable contrast with amortized bounds, rather than evidence that a simple binary heap secretly supports all those operations. The implementation complexity and operation model belong with the claim.

For historical reading, Williams’s *Algorithm 232: Heapsort* and Floyd’s *Algorithm 245: Treesort* are identified by the [corrected Williams metadata search](https://api.crossref.org/works?query.title=Algorithm%20232%20Heapsort&rows=3) and [Floyd record](https://api.crossref.org/works/10.1145/355588.365103). Their metadata supports attribution, not an unverified “first in history” superlative. Sedgewick and Wayne’s *Algorithms*, section 2.4, supplies the linked code and analysis; Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* develops heap and amortized proofs under the chosen edition’s chapter organization.

## Practice the boundary cases as well as the pattern

Run `python3 check_heaps.py` in the [examples directory](../examples/check_heaps.py). Complete Kotlin, Java and Python examples, exact model inputs and visual evidence are bound in [the verification receipt](../../../900-system/_audits/heap-checks-2026-10-31.json). Bounded enumerations remain samples within named tests; they complement the invariants and proofs instead of replacing them.

Start with insertion, root removal and bottom-up build. Trace a smaller right child, a parent with only a left child, equal keys, an empty heap and a singleton. Then compare extracted values with a directly sorted multiset across mixed operations. For cost, count comparisons under a declared model; do not turn a key count into an invented number of milliseconds.

Continue through kth-largest in a stream, stone-weight simulation and relative ranks, then Top-K frequencies, closest points and tied word ranks. K-way merge and streaming median add frontier or partition invariants. Sliding medians, pair sums, sorted-matrix selection and smallest covering ranges need explicit duplicate and visited-state policies. Greedy reorganization, cooldown scheduling, capital selection and building-resource allocation add a feasibility argument beyond “poll the best.” These are the original practice families, arranged by dependency rather than shifting problem-site labels.

Huffman coding repeatedly combines two least weights; other greedy tasks such as ordinary activity selection or fractional knapsack can be expressed with sorting and do not inherently require a heap. See [[greedy-algorithms]], [[graph-algorithms]] and [[sorting-algorithms]] for their own premises. Continue to [[tries]] for a structure organized by key prefixes rather than priority.
