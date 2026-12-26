---
title: "K-way Merge: Ordered Frontiers, Selection and External Sorting"
created: 2026-02-08
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - heap-operations
  - merge-sort-concept
  - divide-and-conquer
  - priority-queue
  - external-sorting
  - streaming-algorithms
prerequisites:
  - "[[heaps-priority-queues]]"
  - "[[sorting-algorithms]]"
  - "[[linked-lists]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[heaps-priority-queues]]"
  - "[[top-k-elements-pattern]]"
  - "[[two-heaps-pattern]]"
  - "[[sorting-algorithms]]"
reading_time: 60
---

# K-way Merge Pattern

Merging works because each source has already solved part of the ordering problem. If every remaining value in a source is at least its current head, that head represents the whole unread suffix when choosing the next global value. A min-heap chooses among those representatives, then advances only the winning source. The frontier stays small.

Start with [[heaps-priority-queues]], the two-input merge in [[sorting-algorithms]] and node identity in [[linked-lists]]. [[top-k-elements-pattern]] explains a different reason for keeping a small heap: retaining a fixed number of best observations. Here K means the number of input sources; a separate lower-case k denotes an occurrence rank or requested result count. Confusing them hides both the correctness argument and the memory bound.

## The frontier contains one representative per active source

Take the sorted rows `[1,4,7]`, `[2,5,8]` and `[3,6,9]`. Initialize entries `(value,source,position)` as `(1,0,0)`, `(2,1,0)` and `(3,2,0)`. After emitting 1, replace its entry with `(4,0,1)`; the next winner is 2, not necessarily another element from the same row. Emitting 2 and then 3 exposes heads 4, 5 and 6. Continue until every source is exhausted, producing all nine occurrences exactly once.

```mermaid
flowchart TD
 A["Row 0: [1,4,7]; head 1"] --> H["Candidate entries: (1,0,0), (2,1,0), (3,2,0)"]
 B["Row 1: [2,5,8]; head 2"] --> H
 C["Row 2: [3,6,9]; head 3"] --> H
 H --> D["Emit 1; advance only row 0"]
 D --> E["New candidates: (2,1,0), (3,2,0), (4,0,1)"]
 E --> F["Next emission is 2; advance only row 1"]
```

For correctness, assume the emitted prefix is sorted and each active source contributes its least unread element. Every unread value is at least its own source head, which is at least the heap minimum. Emitting that minimum therefore extends the sorted prefix safely. Replacing it with its successor restores the invariant; an exhausted source contributes nothing. This induction also explains why an unsorted row such as `[4,1]` breaks the argument even though the priority queue itself remains valid.

Entries carry provenance so the algorithm knows which source to advance. A deterministic order `(value,source,position)` preserves within-source order, and source index resolves equal values across sources without asking an opaque iterator or node to define its own comparison method. Only one entry per source is queued, so an iterator or node payload never needs comparison to resolve a remaining tie. Java priority queues may otherwise break equal-priority ties arbitrarily; equal values are still numerically correct, but that weaker contract does not establish stable record order.

```python
from k_way_merge_models import merge_k_sorted_arrays, iter_entries
rows = [[1,4,7], [2,5,8], [3,6,9]]
assert merge_k_sorted_arrays(rows) == list(range(1,10))
assert list(iter_entries([[1,1],[1]])) == [(1,0,0),(1,0,1),(1,1,0)]
assert merge_k_sorted_arrays([[],[],[]]) == []
```

Let N be total occurrences and H the number of nonempty sources, with H at most K. Scanning the source collection costs O(K), heap construction costs O(H), and emitting N values costs O(N log(H+1)). The `+1` keeps the bound meaningful for a single source, where reading and writing still take linear work. Reading the root costs O(1); removal and successor insertion can traverse the heap height. Frontier state is O(H); a materialized result adds O(N). These are operation bounds under constant-cost key comparison, not measured speed ratios.

Python builds the frontier with `heapify`. The native program passes naturally ordered immutable entries to the collection constructor; the inspected [OpenJDK17 implementation](https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.base/share/classes/java/util/PriorityQueue.java) reaches bottom-up `heapify`. Repeated individual insertions instead have O(H log(H+1)) worst-case setup. The array wrappers check input order in O(K+N) time, and the native output accumulator plus final `IntArray` can coexist; neither validation nor output staging is free.

## Lazy consumption and pairwise alternatives

Python’s [heapq.merge](https://docs.python.org/3/library/heapq.html) returns an iterator over already sorted inputs. The included `iter_merge` makes the demand pattern visible: its first request obtains one head from each source, and a later request refills only the source whose value was just yielded. Pausing consumption does not pull the rest of every file into memory. Input iterators remain caller-owned; closing the merger cannot replace the surrounding resource scope that keeps their files open until consumption finishes.

A lazy reader cannot prevalidate an infinite source completely. The model checks observed successors and raises on an inversion, but values already yielded cannot be rolled back. Eager array APIs can check all rows first because their input is finite and resident. Those are different validation contracts; a locally valid heap cannot certify an unread suffix.

```python
from itertools import count, islice
from k_way_merge_models import iter_merge
stream = iter_merge([count(0,2), count(1,2)])
assert list(islice(stream,10)) == list(range(10))
stream.close()
```

Two sources need no tournament. Their heads can be compared directly. Balanced pairwise merging also achieves O(N log K): each occurrence participates in at most the number of tree levels, rather than every later merge. Repeatedly merging a growing accumulator with one more source can require O(NK) work on equally sized runs. Its result is still correct, and its cost depends on the merge schedule and run sizes.

```mermaid
flowchart TD
 A["Eight singleton runs"] --> B["Growing accumulator: output lengths 2+3+4+5+6+7+8"]
 A --> C["Balanced tree: three rounds, eight output items per round"]
 B --> D["35 materialized output items"]
 C --> E["24 materialized output items"]
 D --> F["Counts describe this model, not comparisons or elapsed time"]
 E --> F
```

The executable comparison counts 35 versus 24 materialized output positions for eight singleton runs. It does not predict a hardware speedup. Tournament and loser trees offer another O(log K) frontier-update mechanism, often useful when comparator costs matter; cache behavior and relative speed require an implementation and workload. A binary heap is not literally the same representation as a leaf-based tournament tree.

## Reusing linked nodes requires ownership and identity

For linked input, an entry stores a node reference, not an index that would require walking from the head. The core merger saves the node’s successor before rewiring it into the result, then queues that successor. It reuses the original nodes and ends the output chain explicitly. As with arrays, equal keys retain source order.

The trusted core requires sorted, finite, acyclic, disjoint chains under exclusive ownership. Shared tails are a structural problem: two queue entries can name the same node, so emitting them does not create two independent occurrences. A checked adapter performs [[fast-slow-pointers-pattern|Floyd cycle detection]] before mutation, checks sortedness and compares tail identity. Two finite acyclic singly linked chains intersect exactly when they share their final node, because their suffixes coincide after the first shared node.

```mermaid
flowchart LR
 A["Head A: 1"] --> C["Shared physical tail: 4"]
 B["Head B: 2"] --> C
 C --> D["Two references are not two owned nodes"]
 E["Cycle check, sortedness check, unique tail identities"] --> F["Reject invalid topology before rewiring"]
```

The tail test has a useful memory consequence: keeping one identity per source uses O(K) retained checking state, while storing every visited node would require O(N) on valid disjoint input. Valid input takes expected O(K+N) checking time with constant-cost identity-table operations. The Python adapter reuses the reviewed Floyd helper; Java’s [IdentityHashMap](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/IdentityHashMap.html) provides reference identity for native tail checks. These checks do not grant safe concurrent mutation: the same ownership contract must hold throughout checking and rewiring.

```python
from k_way_merge_models import ListNode, merge_k_lists_checked
a = ListNode(1,ListNode(4,ListNode(5)))
b = ListNode(1,ListNode(3,ListNode(4)))
c = ListNode(2,ListNode(6))
head = merge_k_lists_checked([a,b,c])
values = []
while head is not None:
    values.append(head.val)
    head = head.next
assert values == [1,1,2,3,4,4,5,6]
```

## Rank selection depends on the matrix contract

To find the kth-smallest occurrence, stop a merge after k emissions; repeated equal values occupy separate ranks. General sorted rows may be jagged, empty or have unordered first elements. Their frontier must represent every nonempty row. For example, `[[1,100],[0,2]]` has rank-one answer 0; seeding only its first row returns the wrong answer.

The original optimization is valid under its stronger matrix promise. If row heads are nondecreasing, a row with index at least k has at least k earlier row heads no greater than its head. That row cannot improve the kth value, so only the first `min(rows,k)` rows need seeding. Full row-and-column sorting is a convenient stronger promise that implies the ordered-head condition. The native and Python `kthSmallest`/`kth_smallest` APIs check a rectangular monotone matrix, while their general-row counterparts avoid that pruning.

```mermaid
flowchart TD
 A["What is guaranteed about the input?"] --> B["Only each row is sorted; empty and jagged rows allowed"]
 A --> C["Rectangular matrix; rows and columns sorted"]
 B --> D["Seed every nonempty row"]
 C --> E["First min(row count,k) rows suffice"]
 D --> F["Pop k occurrences; equal values count again"]
 E --> F
```

A prevalidated general-row query costs O(K + k log(H+1)) operations; checking every input value adds O(N). For the stronger matrix version, frontier size is at most `min(rows,k)`, although the provided order/shape checks still scan the matrix. The original 3-by-3 example has rank-eight answer 13, and the implementation also supports nonsquare rectangular matrices. Invalid rank zero, an oversized rank and an empty matrix are rejected instead of returning a fabricated zero.

```python
from k_way_merge_models import kth_smallest, kth_smallest_rows
assert kth_smallest([[1,5,9],[10,11,13],[12,13,15]],8) == 13
assert kth_smallest([[1,3,5],[2,4,6]],5) == 5
assert kth_smallest_rows([[1,100],[],[0,2]],1) == 0
```

[[binary-search-pattern|Value-domain binary search]] offers another rank strategy. For a row-and-column-sorted rectangular matrix, a staircase count of values at most a trial threshold takes O(rows+columns) steps, followed by integer interval narrowing. Its cost depends on the value range as well as shape, whereas partial merge depends on the requested rank. A row-only collection can count within each row by binary search instead. None of these alternatives is universally faster simply because it uses a different primitive.

## The smallest covering interval keeps all sources represented

A covering interval must contain an occurrence from every source. Keep one current value per source, its heap minimum L and its current maximum U. The frontier supplies a valid interval `[L,U]`; compare candidates first by width and then by smaller left endpoint. Empty sources make coverage impossible, so the typed APIs return `None` or `null` rather than sentinel endpoints. For a single nonempty source, its smallest value gives the first width-zero answer.

Advancing a nonminimum while keeping the minimum cannot increase the left endpoint and may increase the maximum. Advance a minimum instead. For any feasible target interval, the first frontier whose heads have all reached its left endpoint has no head above its right endpoint: each row still has a witness within that interval. Thus a visited frontier is at least as narrow as the target. When the minimum’s source is exhausted, every future left endpoint beyond that value would lose its last available witness; the best interval has already been considered.

```mermaid
flowchart LR
 A["One head from every source"] --> B["Evaluate [minimum head,current maximum]"]
 B --> C["Advance a source holding the minimum"]
 C --> D{"Does that source have a successor?"}
 D -->|Yes| E["Update maximum; restore complete frontier"] --> B
 D -->|No| F["Stop: no later left endpoint can cover that source"]
```

With rows `[4,10,15,24,26]`, `[0,9,12,20]` and `[5,18,22,30]`, the answer `[20,24]` covers witnesses 24, 20 and 22. The maximum can be updated monotonically because only a minimum is replaced by a nondecreasing successor. Both implementations take O(K + N log(K+1)) worst-case merge work and O(K) state after validation. The native width uses `Long`: the distance from `Int.MIN_VALUE` to `Int.MAX_VALUE` exceeds signed `Int`, and overflowing that comparison can preserve a worse interval.

```python
from k_way_merge_models import smallest_range
rows = [[4,10,15,24,26],[0,9,12,20],[5,18,22,30]]
assert smallest_range(rows) == [20,24]
assert smallest_range([[1,4],[2,5]]) == [1,2]
assert smallest_range([[],[1]]) is None
assert smallest_range([[-2**31,0],[2**31-1]]) == [0,2**31-1]
```

## Pair sums form virtual sorted rows

For sorted arrays A and B, row i consists of `A[i]+B[0]`, `A[i]+B[1]` and so on. Those rows are sorted without allocating the full Cartesian product. Their first values are ordered by A, which justifies seeding only the first `min(k,len(A))` rows for a request of k pairs. Popping `(sum,i,j)` advances only j in that row, so no visited-coordinate set is needed for this particular enumeration.

```mermaid
flowchart LR
 A["A=[1,7,11]; B=[2,4,6]"] --> B["Virtual rows: [3,5,7], [9,11,13], [13,15,17]"]
 B --> C["Emit pair indices (0,0), (0,1), (0,2)"]
 C --> D["Pairs: [1,2], [1,4], [1,6]"]
 E["Compare by exact sum, then i, then j"] --> C
```

Equal values at different indices remain separate pair occurrences. Pairs follow the order `(sum,i,j)`, k=0 returns no pairs, and an oversized request returns all available occurrences. Negative cardinality is rejected. The implementation validates both arrays first; unsorted A would invalidate seed pruning even if each virtual row happened to remain sorted.

Let L be `min(k,len(A)*len(B))` and Q be `min(k,len(A))` when both arrays are nonempty. Enumeration uses O(Q + L log(Q+1)) work and O(Q) frontier state, plus O(L) materialized output and input-validation work. The native sum widens an operand to `Long` before addition; widening an already-overflowed `Int` sum would preserve the wrong value. Python remains exact for larger integers, with arithmetic cost depending on bit length.

```python
from k_way_merge_models import k_smallest_pairs, smallest_pair_indices
assert k_smallest_pairs([1,7,11],[2,4,6],3) == [[1,2],[1,4],[1,6]]
assert smallest_pair_indices([1,1],[1,1],10) == [(0,0),(0,1),(1,0),(1,1)]
assert k_smallest_pairs([-2**31,0],[-2**31,0],1) == [[-2**31,-2**31]]
```

## External sorting budgets buffers as well as heap entries

Run generation reads a portion that fits the working-memory budget, sorts it and writes an ordered run. A merge pass reads several runs through input buffers, keeps their current heads in a frontier and writes through an output buffer. A dataset of size D split into runs of capacity C produces `ceil(D/C)` initial runs. C must leave room for sorting workspace, parsing and other live state; a nominal one-gigabyte memory budget does not permit an arbitrary one-gigabyte input chunk.

If one pass can merge F runs, repeated groups shrink the run count by ceiling division until one remains. The executable full-materialization model uses 100 data units, one-unit runs and fan-in ten: 100 initial runs become ten and then one, so two merge passes follow run generation. Counting one read and one write of all data per phase gives 600 transferred units, rather than a timing prediction. Real final streaming, compression, caching and run imbalance can change that accounting.

```mermaid
flowchart LR
 A["Run generation: 100 one-unit sorted runs"] --> B["Fan-in ten: first merge pass gives ten runs"]
 B --> C["Second merge pass gives one run"]
 D["Budget: input buffers, output buffer, frontier and workspace"] --> B
 C --> E["Ideal full materialization: read plus write in three phases"]
 E --> F["600 transfer units; no measured elapsed time"]
```

A practical fan-in budget includes F input buffers, one output buffer, heap records and codec workspace. Separate files also consume descriptors; engine-specific logical runs need not correspond one-to-one with physical files. The inspected [PostgreSQL tuplesort source](https://doxygen.postgresql.org/tuplesort_8c_source.html) describes balanced k-way merging and prereading about `workMem/M` bytes per logical input tape to improve locality. It also explains multiple passes and the change from pre-15 polyphase merging. These are source-level facts about that implementation, rather than a claim that every database sort or big-data sort uses an identical plan.

The [[../examples/k_way_merge_models.py|file fixture]] uses [ExitStack](https://docs.python.org/3/library/contextlib.html#contextlib.ExitStack) to close its small set of opened inputs and output on success or failure. It rejects output paths that resolve to an input or name the same existing file, using [samefile](https://docs.python.org/3/library/pathlib.html#pathlib.Path.samefile) for hard-link identity. Its integer-line output can be partial after malformed or unsorted input; atomic publication, crash recovery, secure path races and bounded multi-pass scheduling are separate engineering contracts. The fixture does not implement a database executor or a production external-sort service.

```python
from k_way_merge_models import external_plan
assert external_plan(100,1,10) == {
    'initial_runs':100, 'merge_passes':2, 'read_plus_write_bytes':600
}
assert external_plan(8,1,2)['merge_passes'] == 3
```

## An asynchronous source needs a bound before global emission

The head invariant assumes every live source is represented. If source A has supplied 5 while source B has not yet supplied its first value, emitting 5 can be wrong: B may later supply 3. A heap orders known candidates but cannot establish a lower bound on unseen data. Safe emission needs a head, exhaustion or a justified lower bound from each source under the declared ordering, including tie identifiers when stable order matters.

```mermaid
flowchart TD
 A["Source A has head 5"] --> C["Available minimum is 5"]
 B["Source B has no head or lower bound yet"] --> D["B may later supply 3"]
 C --> E["Emitting 5 now does not prove global order"]
 D --> E
 F["Obtain a head, EOF or a justified bound from every live source"] --> G["Then evaluate safe emission under the full order"]
```

[Flink’s watermark documentation](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/event-time/generating_watermarks/) explains progress bounds, out-of-order strategies, idle inputs and alignment. Its downstream watermark follows the slowest relevant input; faster inputs can force buffering, while idle-source policy affects progress. A configured watermark is a processing contract with a late-data policy, not a proof that arbitrarily late events are impossible. Unsorted event-time inputs also need suitable buffering before they can play the role of an ordered source.

This distinction connects frontier algorithms to [[event-driven-architecture]] and [[observability]]: key order, source progress, backpressure, cancellation and ownership belong in the surrounding protocol. Conversely, [Git merge](https://git-scm.com/docs/git-merge) combines changes and records ancestry, including multiple parents; its octopus strategy is not this numeric stream-merging algorithm. Shared vocabulary does not establish a shared ordering invariant.

## Complete native program and further study

Save the following as `KWayMerge.kt`, compile with `kotlinc KWayMerge.kt -include-runtime -d kway.jar`, then run `java -jar kway.jar`. It preserves the five original algorithm families, adds a general-row rank API and a checked linked-node adapter, and declares the nullable range result separately from its throwing legacy adapter.

```kotlin
package kway

import java.util.Collections
import java.util.IdentityHashMap
import java.util.PriorityQueue

private data class Entry(val key: Long, val source: Int, val position: Int,
                         val node: ListNode? = null) : Comparable<Entry> {
    override fun compareTo(other: Entry): Int =
        compareValuesBy(this, other, { it.key }, { it.source }, { it.position })
}

private fun validateRows(rows: List<IntArray>) {
    for (row in rows) for (j in 1 until row.size)
        require(row[j-1] <= row[j]) { "rows must be nondecreasing" }
}

private fun frontier(rows: List<IntArray>, limit: Int = rows.size): PriorityQueue<Entry> {
    val entries = ArrayList<Entry>()
    for (i in 0 until minOf(limit, rows.size)) if (rows[i].isNotEmpty())
        entries.add(Entry(rows[i][0].toLong(), i, 0))
    return PriorityQueue(entries)
}

private fun advance(rows: List<IntArray>, heap: PriorityQueue<Entry>, entry: Entry) {
    val next = entry.position + 1
    if (next < rows[entry.source].size)
        heap.add(Entry(rows[entry.source][next].toLong(), entry.source, next))
}

fun mergeKSortedArrays(rows: List<IntArray>): IntArray {
    validateRows(rows)
    val heap = frontier(rows)
    val result = ArrayList<Int>()
    while (heap.isNotEmpty()) {
        val entry = heap.remove()
        result.add(entry.key.toInt())
        advance(rows, heap, entry)
    }
    return result.toIntArray()
}

class ListNode(var `val`: Int, var next: ListNode? = null)

// Trusted entry: exclusively owned, sorted, finite, acyclic, disjoint chains.
fun mergeKLists(heads: Array<ListNode?>): ListNode? {
    val entries = ArrayList<Entry>()
    for ((i, node) in heads.withIndex()) if (node != null)
        entries.add(Entry(node.`val`.toLong(), i, 0, node))
    val heap = PriorityQueue(entries)
    val dummy = ListNode(0)
    var tail = dummy
    while (heap.isNotEmpty()) {
        val entry = heap.remove()
        val node = requireNotNull(entry.node)
        val following = node.next
        tail.next = node
        tail = node
        node.next = null
        if (following != null)
            heap.add(Entry(following.`val`.toLong(), entry.source, 0, following))
    }
    return dummy.next
}

fun mergeKListsChecked(heads: Array<ListNode?>): ListNode? {
    val tails = Collections.newSetFromMap(IdentityHashMap<ListNode, Boolean>())
    for (head in heads) {
        var slow = head
        var fast = head
        while (true) {
            val next = fast?.next ?: break
            slow = slow?.next
            fast = next.next
            require(slow !== fast) { "cyclic chain" }
        }
        var node = head
        var previous: Int? = null
        var last: ListNode? = null
        while (node != null) {
            val value = node.`val`
            require(previous == null || previous <= value) { "unsorted chain" }
            previous = value
            last = node
            node = node.next
        }
        if (last != null) require(tails.add(last)) { "shared tail" }
    }
    return mergeKLists(heads)
}

private fun validateRank(rows: List<IntArray>, k: Int) {
    val total = rows.sumOf { it.size.toLong() }
    require(k >= 1 && k.toLong() <= total) { "rank must be in 1..N" }
}

private fun rankFrom(rows: List<IntArray>, k: Int, limit: Int): Int {
    val heap = frontier(rows, limit)
    var result = 0
    repeat(k) {
        val entry = heap.remove()
        result = entry.key.toInt()
        advance(rows, heap, entry)
    }
    return result
}

fun kthSmallestRows(rows: List<IntArray>, k: Int): Int {
    validateRows(rows)
    validateRank(rows, k)
    return rankFrom(rows, k, rows.size)
}

fun kthSmallest(matrix: Array<IntArray>, k: Int): Int {
    val rows = matrix.asList()
    validateRows(rows)
    val width = rows.firstOrNull()?.size ?: 0
    require(rows.all { it.size == width }) { "rectangular matrix required" }
    for (i in 1 until rows.size) for (j in 0 until width)
        require(rows[i-1][j] <= rows[i][j]) { "columns must be nondecreasing" }
    validateRank(rows, k)
    return rankFrom(rows, k, minOf(rows.size, k))
}

fun smallestRangeOrNull(rows: List<List<Int>>): IntArray? {
    for (row in rows) for (j in 1 until row.size) require(row[j-1] <= row[j])
    if (rows.isEmpty() || rows.any { it.isEmpty() }) return null
    val entries = rows.mapIndexed { i, row -> Entry(row[0].toLong(), i, 0) }
    val heap = PriorityQueue(entries)
    var high = entries.maxOf { it.key }
    var best: IntArray? = null
    var bestWidth = Long.MAX_VALUE
    while (heap.isNotEmpty()) {
        val entry = heap.remove()
        val width = high - entry.key
        if (width < bestWidth || (width == bestWidth && entry.key < requireNotNull(best)[0])) {
            bestWidth = width
            best = intArrayOf(entry.key.toInt(), high.toInt())
        }
        val next = entry.position + 1
        if (next == rows[entry.source].size) break
        val value = rows[entry.source][next].toLong()
        high = maxOf(high, value)
        heap.add(Entry(value, entry.source, next))
    }
    return best
}

fun smallestRange(rows: List<List<Int>>): IntArray =
    requireNotNull(smallestRangeOrNull(rows)) { "one nonempty row per source required" }

fun kSmallestPairs(a: IntArray, b: IntArray, k: Int): List<List<Int>> {
    validateRows(listOf(a, b))
    require(k >= 0)
    if (a.isEmpty() || b.isEmpty() || k == 0) return emptyList()
    val entries = (0 until minOf(k, a.size)).map { Entry(a[it].toLong()+b[0], it, 0) }
    val heap = PriorityQueue(entries)
    val result = ArrayList<List<Int>>()
    while (result.size < k && heap.isNotEmpty()) {
        val entry = heap.remove()
        result.add(listOf(a[entry.source], b[entry.position]))
        val next = entry.position + 1
        if (next < b.size)
            heap.add(Entry(a[entry.source].toLong()+b[next], entry.source, next))
    }
    return result
}

fun main() {
    check(mergeKSortedArrays(listOf(intArrayOf(1,4,7),intArrayOf(2,5,8),intArrayOf(3,6,9))).contentEquals((1..9).toList().toIntArray()))
    val node = mergeKListsChecked(arrayOf(ListNode(1,ListNode(4)),ListNode(2)))!!
    check(listOf(node.`val`,node.next!!.`val`,node.next!!.next!!.`val`) == listOf(1,2,4))
    check(kthSmallest(arrayOf(intArrayOf(1,5,9),intArrayOf(10,11,13),intArrayOf(12,13,15)),8) == 13)
    check(kthSmallestRows(listOf(intArrayOf(1,100),intArrayOf(),intArrayOf(0,2)),1) == 0)
    check(smallestRange(listOf(listOf(4,10,15,24,26),listOf(0,9,12,20),listOf(5,18,22,30))).contentEquals(intArrayOf(20,24)))
    check(smallestRangeOrNull(listOf(emptyList(),listOf(1))) == null)
    check(kSmallestPairs(intArrayOf(1,7,11),intArrayOf(2,4,6),3) == listOf(listOf(1,2),listOf(1,4),listOf(1,6)))
    check(kSmallestPairs(intArrayOf(Int.MIN_VALUE,0),intArrayOf(Int.MIN_VALUE,0),1) == listOf(listOf(Int.MIN_VALUE,Int.MIN_VALUE)))
    println("8 Kotlin k-way main assertions passed")
}
```

[Princeton’s actual Multiway.java](https://algs4.cs.princeton.edu/24pq/Multiway.java.html) shows source-indexed priority-queue refill for ordered text inputs. Cormen and coauthors’ [book and errata route](https://www.cs.dartmouth.edu/~thc/) supplies the heap/merge background, while Knuth’s [author catalogue](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) identifies *Sorting and Searching*, volume three, second edition (1998). These reading routes complement the executable examples; a catalogue is not evidence that an entire book was inspected.

Run `python3 check_k_way_merge.py` from the examples directory for 28 named model suites, seven Python fragments, the complete native program and its separate contract checks. The suite compares merging and rank selection with full sorting, covering intervals with an independent Cartesian-product oracle, and pair enumeration with all index pairs. It checks actual node identities, rejected cycles/shared tails, native arithmetic extremes, lazy reads and real temporary-file resource cleanup. Compiler checks use the existing read-only local cache; the standalone commands above work with an installed Kotlin compiler.

Original practice routes remain available: [merged linked lists](https://leetcode.com/problems/merge-k-sorted-lists/), [matrix rank](https://leetcode.com/problems/kth-smallest-element-in-a-sorted-matrix/), [smallest pair sums](https://leetcode.com/problems/find-k-pairs-with-smallest-sums/), [prime fractions](https://leetcode.com/problems/k-th-smallest-prime-fraction/), [covering range](https://leetcode.com/problems/smallest-range-covering-elements-from-k-lists/), [pair distance](https://leetcode.com/problems/find-k-th-smallest-pair-distance/) and [gas-station spacing](https://leetcode.com/problems/minimize-max-distance-to-gas-station/). They are navigation links, without unverified current difficulty or problem-body claims. Fractions require choosing a monotone enumeration and exact comparison; pair-distance and spacing tasks often lead to value-domain feasibility counting rather than direct frontier merging.

Before continuing, explain why an empty merge source is harmless but an empty covering source is fatal, which matrix property permits row pruning, and why equal pair values do not imply duplicate coordinates. Derive the difference between balanced and accumulator merge schedules, then describe what information a silent asynchronous source must provide before a known value is safe to emit. Continue to [[two-heaps-pattern]] for a rank boundary that changes as one stream grows, and use [[patterns-overview]] to compare the different heap contracts.
