---
title: "Top K Elements: Ranking, Selection and Streams"
created: 2026-02-08
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - heap-operations
  - quickselect-algorithm
  - partial-sorting
  - frequency-counting
  - selection-algorithms
prerequisites:
  - "[[heaps-priority-queues]]"
  - "[[sorting-algorithms]]"
  - "[[hash-tables]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[heaps-priority-queues]]"
  - "[[two-heaps-pattern]]"
  - "[[k-way-merge-pattern]]"
  - "[[hash-tables]]"
reading_time: 52
---

# Top K Elements Pattern

A top-k query retains the best candidates under a declared order, while a rank query asks for one boundary value. The distinction determines what must be stored, whether the result must be sorted and how ties count. Choosing a heap before defining “best” can reverse the answer: high scores are better, but low running times and short distances are better.

Start with [[heaps-priority-queues]], [[sorting-algorithms]] and [[hash-tables]]. This chapter develops numeric ranks, frequency leaders, closest points, an append-only rank stream, frequency-grouped text and adjacency-constrained text. It then connects local selection to shard merging and retrieval pipelines.

## Specify occurrences, cardinality and tie order

For `[5,5,4]`, the second-largest occurrence has value 5; the second-largest distinct value is 4. The implementations here count occurrences for numeric rank and return exactly k occurrences for numeric selection. They require `1<=k<=n` for a rank, while cardinality queries allow `0<=k<=n` and return an empty result for zero. Frequency queries rank distinct keys, so their upper bound is the number of distinct keys, not the number of observations.

When scores tie, numeric and point selection prefer earlier input positions. Frequency selection prefers the key encountered first. These policies make results reproducible, but a word-ranking task may instead require lexicographic ties under its own alphabet contract. Choosing all items tied at the boundary is another valid query, whose output can exceed k; it is not the fixed-size contract implemented here.

The [Counter documentation](https://docs.python.org/3/library/collections.html#collections.Counter) defines first-encounter order for equal counts. Kotlin’s [linked map](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/linked-map-of.html) preserves encounter order during counting, after which the code stores immutable count/order records. An API that deliberately clamps oversized k is also valid; the chapter’s checked APIs reject it so invalid ranks do not masquerade as real data values such as -1.

## Keep the worst retained candidate at the root

For the k largest scores, a bounded min-heap exposes the smallest retained score. Before it is full, insert the arrival. Once full, reject an arrival no better than the root, or replace that root with a better arrival. An induction over the processed prefix proves the invariant: the heap contains the best min(k,seen) candidates, and every discarded candidate is no better than the current boundary.

```mermaid
flowchart TB
 A["Scores 5,3,8,1,9,2,7; retain three"] --> B["Boundary 7: worst retained score"]
 B --> C["Retained score 9"]
 B --> D["Retained score 8"]
 E["Valid heap array: [7,9,8]; not a sorted result"] -.-> B
```

For the k smallest running times, reverse the boundary: retain a max-heap so its root is the slowest retained runner. This is why applying a “min-heap for leaders” slogan directly to lower-is-better times is wrong. The same reversal handles closest points, whose farthest retained candidate is the one eligible for eviction.

```mermaid
flowchart LR
 A["Larger score is better"] --> B["Bounded root: minimum score"] --> C["Replace only with a larger score"]
 D["Smaller time is better"] --> E["Bounded root: maximum time"] --> F["Replace only with a smaller time"]
```

A full max-heap is still a valid way to obtain k largest values: heapify all n values and remove the maximum k times. Its state is O(n), while a bounded candidate heap uses O(k). Neither design is inherently incorrect. Python’s [heapq reference](https://docs.python.org/3/library/heapq.html) now includes public max-heap helpers added in 3.14; negated integer keys remain a portable alternative, while fixed-width negation must respect the minimum integer’s range.

Heap order is partial. Java’s [PriorityQueue contract](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/PriorityQueue.html) does not promise sorted iteration, so converting a heap to an array does not automatically produce ranked output. The numeric model returns sorted occurrence indices, while the kth-only routine reads the boundary without sorting all retained candidates.

```python
from top_k_models import largest_indices, kth_heap, quickselect, select_deterministic
values = [5, 3, 8, 1, 9, 2, 7]
indices = largest_indices(values, 3)
assert indices == [4, 2, 6]
assert [values[i] for i in indices] == [9, 8, 7]
assert kth_heap([3, 2, 1, 5, 6, 4], 2) == 5
assert quickselect([3, 2, 1, 5, 6, 4], 2, mode='last').value == 5
assert select_deterministic([3, 2, 1, 5, 6, 4], 2) == 5
```

For `k>=1`, bounded selection takes O(n log(k+1)) comparison work in the usual word model. Sorted output can add O(k log(k+1)); a kth boundary does not need that ordering. The Python numeric heap bulk-builds its first k candidates, then only replaces the root for improving arrivals. Rejected arrivals still require inspection, so asymptotic formulas are not literal operation counts or measured speed ratios.

## Partition finds a rank without sorting both sides

The kth-largest occurrence occupies zero-based sorted index `n-k`. Quickselect partitions an active interval, then continues only in the side containing that target. The [quicksort exposition](https://algs4.cs.princeton.edu/23quicksort/) explains partitioning, while the [Quick.select source](https://algs4.cs.princeton.edu/23quicksort/Quick.java.html) shows why selection continues on only one side. The chapter uses three bands: values smaller than the pivot, values equal to it and values larger than it.

```mermaid
flowchart LR
 A["Current interval: less | equal | unknown | greater"] --> B["Smaller arrival: swap into less; advance scan"]
 A --> C["Equal arrival: advance scan"]
 A --> D["Larger arrival: swap with unknown right edge; re-examine scan"]
 B --> E["After completion: target left, inside equal band, or right"]
 C --> E
 D --> E
```

A larger-than-pivot swap brings an unexamined value into the scan position, so that position must be examined again. When the target lies in the equal band, selection can finish immediately; otherwise the next interval excludes that entire band and strictly shrinks. On all-equal input, this implementation needs one partition pass, while a distinct increasing input with the last element always chosen as pivot still exhibits quadratic work for an extreme rank.

Kotlin’s [Random.nextInt](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.random/-random/next-int.html) supplies uniformly distributed values in the requested half-open range. Random pivots give expected linear work under the usual randomized-pivot model, while the worst case remains quadratic. The original fixed-right-pivot loop cannot inherit that expectation merely because its name is Quickselect. Seeds make these examples reproducible in the checked runtime; they do not create a universal worst-case guarantee. The implementation is iterative, mutates its owned input and uses constant auxiliary words when diagnostic snapshots are disabled.

Deterministic selection has a different proof. Split into groups of five, sort each small group, select the median of their medians and use it as a pivot. Enough full groups have at least three values on each relevant side of that pivot. Allowing for the pivot group, an incomplete group and rounding gives a conservative discard bound of `3n/10-6`, so the main recursive side has at most `7n/10+6` elements. It is not an exact thirty-percent guarantee at every small input size.

```mermaid
flowchart LR
 A["Groups of five; small-group sorting is constant work each"] --> B["Select pivot from about n/5 medians"]
 B --> C["Partition original values around that pivot"]
 C --> D["Recurse into at most 7n/10 + O(1) values"]
 D --> E["T(n) <= T(ceil(n/5)) + T(7n/10+O(1)) + O(n)"]
```

The [Rivest publication route](https://people.csail.mit.edu/rivest/pubs.html) links the [1973 Blum–Floyd–Pratt–Rivest–Tarjan paper](https://people.csail.mit.edu/rivest/pubs/BFPRT73.pdf), which establishes worst-case linear selection through PICK. The included Python teaching selector uses allocating group and partition lists, so its auxiliary space is O(n); it does not reproduce PICK’s optimized comparison constant or an in-place implementation.

“Introselect” also needs an implementation-specific contract. A fallback label alone does not prove linear worst-case work: the fallback cost and the work spent before reaching it both matter. [NumPy partition](https://numpy.org/doc/stable/reference/generated/numpy.partition.html) documents its introselect guarantee, but `numpy.partition` returns a copy while `ndarray.partition` mutates its array. Its algorithm-workspace column is not the full public API’s allocation cost, and the unsorted partitions should not be presented as a fully sorted top-k result.

## Frequency leaders require aggregation before selection

Let n be observations and m distinct keys. Build the count map first, then rank its m entries by count and the chosen tie rule. A heap of k candidates does not eliminate that O(m) exact-count state. With expected constant-cost hashing, the heap route takes expected O(n + m log(k+1)) work, while an occurrence-frequency bucket route takes expected O(n+m) work and O(n+m) storage because positive counts cannot exceed n.

```mermaid
flowchart LR
 A["Observations [1,1,1,2,2,3]; n = 6"] --> B["Counts: {1:3, 2:2, 3:1}; m = 3"]
 B --> C["Candidate heap: two best count/order records"] --> E["Ordered result: 1,2"]
 B --> D["Buckets: count 3 = [1], count 2 = [2], count 1 = [3]"] --> E
```

A bucket scan must handle k=0 before appending its first key. Iterating equal-count keys in first-encounter order makes the bucket and heap methods agree without sorting every bucket. Python uses n+1 buckets with an unused zero-count slot; Kotlin uses n buckets and stores frequency f at index f-1. Both charge their allocation explicitly rather than claiming O(k) total storage.

A comparator that consults a count map is valid while those live priorities remain unchanged. The original batch map was frozen before heap construction, and its reorganization routine updated counts only for entries outside the heap. By contrast, changing a queued key’s count without repairing its position can invalidate the boundary. The new examples use immutable priority records and reinsert changed records explicitly. Approximate frequency summaries or mutable-key queues require their own contracts; they are not bounded exact counting merely because they expose a small result.

```python
from top_k_models import top_frequent_heap, top_frequent_bucket
values = [1, 1, 1, 2, 2, 3]
assert top_frequent_heap(values, 2) == [1, 2]
assert top_frequent_bucket(values, 2) == [1, 2]
assert top_frequent_bucket(values, 0) == []
assert top_frequent_heap([9, 1], 1) == [9]  # First encounter wins this tie.
```

## Exact distance ordering needs adequate arithmetic

For Euclidean distance to the origin, squaring preserves order on nonnegative distances, so comparing `x*x+y*y` avoids a square root. Computing a square root is not inherently incorrect. The dangerous case is overflowing the squares or their sum before the comparison, which can make a distant point appear close.

```mermaid
flowchart LR
 A["x = y = Int.MIN_VALUE"] --> B["Each square is 2^62"] --> C["Sum is 2^63: exceeds signed Long maximum"]
 C --> D["Use exact BigInteger distance before ordering"]
 E["Point (1,0): distance squared 1"] --> D
 D --> F["Nearest of these two is (1,0)"]
```

![[../figures/top-k-closest-points.png]]

The declared two-dimensional example places squared distances 8 and 10 at or within the retained boundary, while distance 26 lies outside it. The circle visualizes Euclidean distance; selection still compares the exact integer squares.

The [native integer ranges](https://kotlinlang.org/docs/numbers.html) make arithmetic width part of the contract. Even widening each coordinate before multiplication is insufficient for all native `Int` pairs: two minimum-int squares sum to `2^63`. The Kotlin program uses [BigInteger arithmetic](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigInteger.html), while Python integers retain the exact value. Arithmetic cost still depends on integer bit length for unbounded Python coordinates.

The default `PriorityQueue<IntArray>()` expression can compile; inserting non-comparable arrays without a comparator is the runtime failure. The comparator must rank the actual quality, with a deterministic occurrence tie where required. Returned point coordinates are owned copies, and candidate records store immutable distances, so a later caller edit does not change an already returned point or a queued priority.

```python
from top_k_models import closest_points, closest_indices
assert closest_points([(1, 3), (-2, 2), (5, -1)], 2) == [(-2, 2), (1, 3)]
minimum = -(2**31)
assert minimum*minimum + minimum*minimum == 2**63
assert closest_indices([(minimum, minimum), (1, 0)], 1) == [1]
assert closest_indices([(1, 0), (0, 1)], 1) == [0]
```

## An append-only rank stream has a warmup phase

A positive fixed k and a bounded min-heap maintain the kth-largest observed value after every arrival. Before k observations, that rank does not exist, so the general API returns `None` or native `null`. Some task interfaces promise enough observations before every query; under that stronger promise, a nonnullable return can be appropriate. The distinction is the public contract rather than a special value of the input domain.

```python
from top_k_models import KthLargest
stream = KthLargest(3)
assert [stream.add(value) for value in [4, 5, 8, 2, 3, 10]] == [None, None, 4, 4, 4, 5]
assert len(stream.heap) == 3
```

Rejected arrivals need not be inserted and immediately removed. Once ready, the kth-largest boundary cannot decrease in an append-only stream because no old candidate is deleted. This does not implement a rolling window: expiration can make a previously discarded observation relevant again, so [[sliding-window-pattern]] needs a different retention and removal policy. Concurrent updates to the stateful object also need serialized ownership.

## Frequency groups and adjacency constraints use different schedules

Frequency sorting counts each code point, then emits whole groups in descending frequency and first-encounter tie order. Reorganization instead emits one item at a time while keeping the last emitted item outside the eligible heap until another item has been chosen. Returning it only after that next choice prevents an immediate repeat, while reinserting its immutable remaining-count record repairs the priority correctly.

```mermaid
flowchart LR
 A["Eligible counts: a:3, b:2, c:1"] --> B["Emit a; hold a:2 outside heap"] --> C["Eligible: b:2, c:1; choose b"]
 C --> D["Return a:2; hold b:1 outside heap"] --> E["Next choice may use a, never the just-emitted b"]
```

For n code points and largest frequency M, separating the repeated item requires `M<=ceil(n/2)`. That bound is also sufficient: fill alternating positions with the largest group, then place the remaining groups in decreasing count across the remaining even positions and the odd positions. The held-item heap constructs its output one position at a time from those completed counts. With r positions remaining, the previously emitted symbol has at most floor(r/2) remaining copies, while every other symbol has at most ceil(r/2). Choosing a largest eligible count preserves this invariant. On even r, its count drops into the new forbidden limit and every other count already fits the new available limit. On odd r, at most one eligible symbol can reach the larger bound, so choosing a maximum removes that critical demand. An eligible symbol therefore remains until the output is complete, and the model checks its witnesses against independent finite-state search on small strings. Empty text is a valid empty result, while impossible input has explicit absence; the original empty-string failure convention remains available through a native adapter.

Python strings iterate by code point. Kotlin’s [String.codePoints](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/String.html#codePoints()) avoids splitting a valid supplementary character into UTF16 halves, and the native builder emits complete code points. The native code also materializes that code-point array, so its storage is not just the count map. These examples neither normalize text nor treat a combining sequence or joined emoji as one grapheme; well-formed Unicode input supplies the cross-language code-point comparison contract.

```python
from top_k_models import frequency_sort, reorganize
from collections import Counter
assert frequency_sort('K🙂K🙂a') == 'KK🙂🙂a'
result = reorganize('aaabbc')
assert result is not None and Counter(result) == Counter('aaabbc')
assert all(a != b for a, b in zip(result, result[1:]))
assert reorganize('aaaabc') is None and reorganize('') == ''
```

For m distinct code points, frequency grouping costs expected O(n + m log(m+1)) work plus emitted output, while reorganization performs up to n heap choices and costs expected O(n log(m+1)). Both retain their count and queue state, and the output has linear size. No comparison-only byte estimate or interview prevalence statistic follows from those bounds.

## Local candidates compose only under the final ranking rule

For fixed numeric scores under one consistent total order, any item discarded from a shard’s local top k has at least k local items ahead of it. Those items also compete globally, so the discarded item cannot enter the global top k. Merge the local candidate sets and select again; occurrence multiplicity and globally consistent tie identifiers must survive the merge.

Frequency leaders behave differently because aggregation changes the score. One shard containing `a:10,x:9` and another containing `b:10,x:9` each discard x from their local top one, yet x is the global winner with count 18. Aggregate the relevant key counts before final truncation, or use a distributed summary with a separately justified guarantee.

```mermaid
flowchart LR
 A["Shard A counts: a:10, x:9"] --> C["Local winners only: a,b; x discarded"]
 B["Shard B counts: b:10, x:9"] --> C
 A --> D["Aggregate counts first: x:18, a:10, b:10"]
 B --> D
 D --> E["Global frequency winner: x"]
```

The same condition matters in [[retrieval-and-rag-foundations]]: a later reranker can change the ordering, so first-stage truncation does not prove that every final winner survived. Candidate recall and final-score quality are separate properties. The local numerical and frequency models establish these ordering examples, rather than claiming execution of a distributed search service.

## Complete native program and learning routes

Save this program as `TopK.kt`, compile with `kotlinc TopK.kt -include-runtime -d topk.jar`, then run `java -jar topk.jar`. It includes all numeric, frequency, point, stream and text families with complete helpers. The three-way native selector is randomized Quickselect; the separately linked Python deterministic selector has its own allocation contract.

```kotlin
package topk

import java.math.BigInteger
import java.util.PriorityQueue
import kotlin.random.Random

private fun cardinality(k: Int, size: Int) { require(k >= 0 && k <= size) }
private fun rank(k: Int, size: Int) { require(k >= 1 && k <= size) }

fun findKthLargestHeap(values: IntArray, k: Int): Int {
    rank(k, values.size)
    val heap = PriorityQueue<Int>()
    for (value in values) {
        if (heap.size < k) heap.offer(value)
        else if (value > heap.peek()) { heap.poll(); heap.offer(value) }
    }
    return heap.peek()
}

fun findKthLargestQuickSelect(values: IntArray, k: Int, seed: Int = 7): Int {
    rank(k, values.size)
    val random = Random(seed)
    val target = values.size - k
    var left = 0
    var right = values.lastIndex
    fun swap(i: Int, j: Int) {
        val held = values[i]; values[i] = values[j]; values[j] = held
    }
    while (left <= right) {
        val pivot = values[left + random.nextInt(right - left + 1)]
        var lo = left
        var i = left
        var hi = right
        while (i <= hi) {
            when {
                values[i] < pivot -> { swap(lo, i); lo++; i++ }
                values[i] > pivot -> { swap(i, hi); hi-- }
                else -> i++
            }
        }
        when {
            target < lo -> right = lo - 1
            target > hi -> left = hi + 1
            else -> return values[target]
        }
    }
    error("partition invariant violated")
}

private data class Frequency(val key: Int, val count: Int, val first: Int)
private fun frequencies(values: IntArray): List<Frequency> {
    val counts = linkedMapOf<Int, Int>()
    for (value in values) counts[value] = (counts[value] ?: 0) + 1
    return counts.entries.mapIndexed { first, item -> Frequency(item.key, item.value, first) }
}
private val frequencyBest = compareByDescending<Frequency> { it.count }.thenBy { it.first }
private val frequencyWorst = compareBy<Frequency> { it.count }.thenByDescending { it.first }

fun topKFrequentHeap(values: IntArray, k: Int): IntArray {
    val counts = frequencies(values)
    cardinality(k, counts.size)
    if (k == 0) return intArrayOf()
    val heap = PriorityQueue(frequencyWorst)
    for (entry in counts) {
        heap.offer(entry)
        if (heap.size > k) heap.poll()
    }
    return heap.sortedWith(frequencyBest).map { it.key }.toIntArray()
}

fun topKFrequentBucket(values: IntArray, k: Int): IntArray {
    val counts = frequencies(values)
    cardinality(k, counts.size)
    if (k == 0) return intArrayOf()
    // Frequency f uses index f-1, avoiding an unused extra bucket.
    val buckets = Array(values.size) { mutableListOf<Int>() }
    for (entry in counts) buckets[entry.count - 1].add(entry.key)
    val result = IntArray(k)
    var size = 0
    for (bucket in buckets.reversed()) {
        for (key in bucket) {
            result[size++] = key
            if (size == k) return result
        }
    }
    error("frequency invariant violated")
}

fun exactDistance(x: Int, y: Int): BigInteger =
    BigInteger.valueOf(x.toLong()).pow(2).add(BigInteger.valueOf(y.toLong()).pow(2))
private data class PointCandidate(val index: Int, val x: Int, val y: Int, val distance: BigInteger)
private val pointBest = compareBy<PointCandidate> { it.distance }.thenBy { it.index }
private val pointWorst = Comparator<PointCandidate> { a, b -> pointBest.compare(b, a) }

fun kClosest(points: Array<IntArray>, k: Int): Array<IntArray> {
    require(points.all { it.size == 2 }) { "two coordinates required" }
    cardinality(k, points.size)
    if (k == 0) return emptyArray()
    val heap = PriorityQueue(pointWorst)
    for ((index, point) in points.withIndex()) {
        val entry = PointCandidate(index, point[0], point[1], exactDistance(point[0], point[1]))
        heap.offer(entry)
        if (heap.size > k) heap.poll()
    }
    return heap.sortedWith(pointBest).map { intArrayOf(it.x, it.y) }.toTypedArray()
}

class KthLargest(private val k: Int, values: IntArray = intArrayOf()) {
    private val heap = PriorityQueue<Int>()
    init {
        require(k > 0)
        for (value in values) add(value)
    }
    fun add(value: Int): Int? {
        if (heap.size < k) heap.offer(value)
        else if (value > heap.peek()) { heap.poll(); heap.offer(value) }
        return if (heap.size == k) heap.peek() else null
    }
    fun retained(): Int = heap.size
}

fun frequencySort(text: String): String {
    val counts = frequencies(text.codePoints().toArray())
    val heap = PriorityQueue(frequencyBest)
    heap.addAll(counts)
    val result = StringBuilder()
    while (heap.isNotEmpty()) {
        val entry = heap.poll()
        repeat(entry.count) { result.appendCodePoint(entry.key) }
    }
    return result.toString()
}

fun reorganizeOrNull(text: String): String? {
    val points = text.codePoints().toArray()
    val counts = frequencies(points)
    if ((counts.maxOfOrNull { it.count } ?: 0).toLong() > (points.size.toLong() + 1) / 2) return null
    val heap = PriorityQueue(frequencyBest)
    heap.addAll(counts)
    var held: Frequency? = null
    val result = StringBuilder()
    var emitted = 0
    while (heap.isNotEmpty()) {
        val current = heap.poll()
        result.appendCodePoint(current.key)
        emitted++
        val previous = held
        if (previous != null && previous.count > 0) heap.offer(previous)
        held = current.copy(count = current.count - 1)
    }
    return if (emitted == points.size) result.toString() else null
}

// Legacy task adapter uses the same empty string for failure and valid empty input.
fun reorganizeString(text: String): String = reorganizeOrNull(text).orEmpty()

fun main() {
    val values = intArrayOf(3, 2, 1, 5, 6, 4)
    check(findKthLargestHeap(values, 2) == 5)
    check(findKthLargestQuickSelect(values.copyOf(), 2) == 5)
    check(topKFrequentHeap(intArrayOf(1, 1, 1, 2, 2, 3), 2).contentEquals(intArrayOf(1, 2)))
    check(topKFrequentBucket(intArrayOf(1, 1, 1, 2, 2, 3), 2).contentEquals(intArrayOf(1, 2)))
    check(kClosest(arrayOf(intArrayOf(1, 3), intArrayOf(-2, 2), intArrayOf(5, -1)), 2)[0].contentEquals(intArrayOf(-2, 2)))
    val stream = KthLargest(3)
    check(listOf(4, 5, 8, 2, 3, 10).map { stream.add(it) } == listOf(null, null, 4, 4, 4, 5))
    check(frequencySort("K🙂K🙂a") == "KK🙂🙂a")
    check(reorganizeOrNull("aaabc") != null && reorganizeOrNull("aaaabc") == null)
    println("8 Kotlin top-k main assertions passed")
}
```

Use Thomas Cormen’s [book and errata route](https://www.cs.dartmouth.edu/~thc/) for order-statistic background and Steven Skiena’s [Algorithm Design Manual site](https://www.algorist.com/) for design context. The [[../examples/top_k_models.py|complete Python models]] expose occurrence indices, partition certificates and the deterministic reference. Run `python3 check_top_k.py` from the examples directory for the model suite, five Python fragments and complete Kotlin program. The full standard-library check includes heapq’s public max-heap operations and therefore requires Python 3.14 or later. The separate [[../examples/check_top_k_numpy.py|NumPy contract check]] exercises its real copy/in-place API on owned arrays.

Practise [215: Kth Largest](https://leetcode.com/problems/kth-largest-element-in-an-array/), [347: Top K Frequent](https://leetcode.com/problems/top-k-frequent-elements/), [973: Closest Points](https://leetcode.com/problems/k-closest-points-to-origin/), [703: Streaming Rank](https://leetcode.com/problems/kth-largest-element-in-a-stream/), [451: Frequency Sort](https://leetcode.com/problems/sort-characters-by-frequency/) and [767: Reorganize String](https://leetcode.com/problems/reorganize-string/). Then compare [692: Frequent Words](https://leetcode.com/problems/top-k-frequent-words/), whose tie rule matters, [658: Closest Elements](https://leetcode.com/problems/find-k-closest-elements/), whose sorted input admits a different search, and [895: Maximum Frequency Stack](https://leetcode.com/problems/maximum-frequency-stack/), whose recency tie is a separate stateful contract.

> [!question]- What is the root allowed to prove?
> It is the worst retained candidate under the chosen order, so it can certify replacement only while the live priorities and input contract remain valid. It does not prove sorted iteration, a completed warmup or correct aggregation across changed scores.

Continue to [[k-way-merge-pattern]] for merging ordered sources, and compare [[two-heaps-pattern]] for a rank boundary whose position changes as the stream grows. Return to [[patterns-overview|the pattern map]] when choosing the result, ownership and memory contract.
