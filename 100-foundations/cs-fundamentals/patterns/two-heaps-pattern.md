---
title: "Two Heaps: Median Boundaries, Expiration and Eligibility"
created: 2026-02-08
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - heap-operations
  - median-computation
  - streaming-algorithms
  - data-partitioning
  - balanced-structures
prerequisites:
  - "[[heaps-priority-queues]]"
  - "[[big-o-complexity]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[heaps-priority-queues]]"
  - "[[k-way-merge-pattern]]"
  - "[[top-k-elements-pattern]]"
  - "[[sliding-window-pattern]]"
reading_time: 51
---

# Two Heaps Pattern

A median is an order boundary. For sorted values of odd cardinality, it is the middle occurrence; for even cardinality, this chapter uses the arithmetic mean of the two central occurrences. Equal values still occupy separate ranks, while a lower-median or upper-median convention answers a different question on even-sized input; Python’s [statistics documentation](https://docs.python.org/3/library/statistics.html) distinguishes those definitions.

Read [[heaps-priority-queues]] and [[top-k-elements-pattern]] first. A max-heap exposes the largest value in the lower group, while a min-heap exposes the smallest value in the upper group. Their contents need not be fully sorted. [[k-way-merge-pattern]] chooses among ordered source heads; this structure instead maintains a rank cut inside one changing collection. Later sections use two queues for eligibility and interval thresholds, with different correctness arguments.

## Two invariants determine the median

Let L be the lower group and U the upper group. Every value in L must be at most every value in U. Choose a consistent size convention: `len(L)=len(U)` or `len(L)=len(U)+1`. Because the size rule places the cut at the middle, reading the two roots locates the central ranks while cross-group order rules out an overlooked interior value. For odd cardinality, the answer is the lower root; for even cardinality, it is the mean of both roots.

```mermaid
flowchart TD
 A["Five values: 1,3,5,7,9"] --> B["Lower: 1,3,5; upper: 7,9"]
 B --> C["Sizes 3 and 2: median is 5"]
 C --> D["Insert 4 and restore the lower-biased size rule"]
 D --> E["Lower: 1,3,4; upper: 5,7,9"]
 E --> F["Sizes 3 and 3: median is (4+5)/2 = 4.5"]
```

Balance concerns occurrence counts, not the sum of values on either side. A seesaw metaphor can obscure that distinction. Five values cannot use an even-cardinality averaging rule, and adding a sixth value cannot make the cardinality odd. Similarly, the original ten grades have median 80; adding another grade of 80 gives eleven grades whose median remains 80. A size difference of six versus five is one, not a reason to average two roots.

For insertion, compare the new value with the lower root and place it on the appropriate side. If lower has two more values, move its maximum to upper; if upper has more values, move its minimum to lower. A moved boundary value preserves the cross-group order, and one insertion changes the required sizes by at most one. Induction from the empty structure proves both invariants after every insertion.

```mermaid
flowchart LR
 A["New value"] --> B{"Lower empty or value at most lower root?"}
 B -->|Yes| C["Insert into lower max-heap"]
 B -->|No| D["Insert into upper min-heap"]
 C --> E["Restore equal sizes or one extra in lower"]
 D --> E
 E --> F["Read the central root or pair of roots"]
```

Routing equal values to upper with a strict `<` comparison can also work: equality satisfies the order boundary on either side, provided the same size repair follows. Another valid design always inserts into lower, transfers its maximum to upper, then transfers back if upper is larger. The tests exercise both valid alternatives because an unrepaired insertion failure does not make every different tie policy incorrect.

```python
from two_heaps_models import MedianFinder
state = MedianFinder()
answers = []
for value in [1,5,2,10,3]:
    state.addNum(value)
    answers.append(state.findMedian())
assert answers == [1,3,2,3.5,3]
```

Insertion uses O(log(N+1)) heap operations, querying the boundary takes O(1) root accesses, and this append-only implementation retains O(N) values. Those are word/comparison-model bounds, not a throughput guarantee. Python’s dictionary operations use their usual expected-cost model, while arbitrary-precision keys and fraction normalization add bit-level work beyond root accesses. A different exact selection model or a small bounded key universe can have a different storage trade-off; two heaps do not prove that every possible median algorithm must retain the same representation.

## Arithmetic and queue APIs are part of the contract

Using `/2.0` prevents integer truncation but cannot repair an already-overflowed integer sum. The native implementation widens both `Int` roots to `Long` before addition. Its possible sum fits `Long`, and every resulting integer or half-integer median from `Int` inputs is exactly representable as `Double`. The [Kotlin numeric rules](https://kotlinlang.org/docs/numbers.html) explain the fixed-width arithmetic behind that choice.

Python integers avoid that fixed-width overflow, but conversion to a floating result can round a large exact median or overflow the floating range. The included `median_exact()` returns a [Fraction](https://docs.python.org/3/library/fractions.html); `findMedian()` preserves the familiar floating interface for callers that accept conversion. The examples reject floats and booleans as inputs, avoiding an implicit policy for NaNs or mixed comparison domains. Empty median queries are rejected before either root is read.

```python
from fractions import Fraction
from two_heaps_models import MedianFinder
state = MedianFinder()
state.addNum(2**100)
state.addNum(2**100+1)
assert state.median_exact() == Fraction(2**101+1,2)
assert Fraction(state.findMedian()) != state.median_exact()
```

[Python heapq](https://docs.python.org/3/library/heapq.html) includes public max-heap functions added in 3.14. Negated integer keys remain useful for older runtimes, while native minimum-integer negation needs its own range check. The native code uses a reverse comparator without negating `Int.MIN_VALUE`. Java’s [PriorityQueue](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/PriorityQueue.html) supports `remove(Object)`, but searching for an arbitrary value is linear; deletion is not an unavailable operation merely because its cost differs from removing the root.

```python
import heapq
values = [1,5,2]
heapq.heapify_max(values)
assert heapq.heappop_max(values) == 5
heapq.heappush_max(values,8)
assert heapq.heappop_max(values) == 8
```

## Expiration separates logical size from physical storage

A fixed-width window must remove the occurrence that leaves the window. With lazy deletion, its heap record can remain physically stored until it reaches a root. Rebalancing from physical queue lengths therefore counts dead records as live values. The original Python function fails its own canonical example: it returns final medians 3 and 3 where the correct answers are 5 and 6. Actual original Kotlin execution also exposes a reversed transfer direction that empties the lower side on `[1,2,3,4]` with width three.

The corrected structure gives every observation an immutable `(value,id)` key. It records which IDs remain live, which side owns each live ID and each side’s logical cardinality. Expiring an ID decreases its logical side count immediately. Before routing an insertion or moving a boundary, prune expired root records; transferring a live record updates its side ownership and both counts. Duplicate values cause no ambiguity because identity distinguishes their occurrences.

```mermaid
flowchart TD
 A["Expire the oldest occurrence ID"] --> B["Its logical side count drops now"]
 A --> C["Its physical queue record may remain buried"]
 B --> D["Prune expired roots; rebalance live counts and update ownership"]
 C --> D
 D --> E["Query clean roots using the live cardinality"]
```

Physical retention needs a separate bound. A monotone input can leave many expired values buried below valid roots, so unbounded lazy deletion can grow with total history N despite only W live observations. Heap operations then depend on the physical heap size, and O(W) auxiliary storage does not follow from the window width alone. An indexed heap with deletion handles, an augmented order-statistic tree, or bounded rebuilding provides a different way to meet the storage requirement.

The supplied implementation preserves lazy expiration and rebuilds when the combined physical queues exceed `2W`. It sorts the live `(value,id)` keys, repartitions them by the current live count and reconstructs queues and ownership. After each push, the queues contain at most `2W` records; immediately before rebuilding at most `2W+1` can remain. Live maps, rebuilding workspace and retained queue capacity also use O(W) words.

```mermaid
flowchart LR
 A["At most W live observations"] --> B["Expired records can remain below roots"]
 B --> C{"Physical records exceed 2W?"}
 C -->|No| D["Continue with clean roots and logical counts"]
 C -->|Yes| E["Rebuild from live IDs only"]
 E --> F["About half the live ranks in each heap; stale records gone"]
 F --> D
```

A rebuild costs O(W log(W+1)) here. After a rebuild, reaching the threshold again requires more than W net retained stale records, and each expiration can create at most one. Charging rebuilding work across those updates gives O(log(W+1)) amortized work per observation. Pruned records are removed at most once between rebuilds, and ordinary heap operations stay on O(W) records. A single update can still perform a large prune or rebuild, so the amortized guarantee does not establish a strict per-update latency bound.

```python
from two_heaps_models import medianSlidingWindow, median_sliding_exact
assert medianSlidingWindow([1,3,-1,-3,5,3,6,7],3) == [1,-1,-1,3,5,6]
assert medianSlidingWindow([1,2,3,4],3) == [2,3]
assert median_sliding_exact([-2**31,2**31-1],2)[0] == -0.5
```

The width must be in `1..N` because a materialized array query emits complete windows. The streaming window object also reports medians during warm-up using its actual live cardinality; the array wrapper emits only complete windows. Auxiliary state excludes the already resident input and the O(N-W+1) result. A rejected Python value is checked before the oldest live occurrence expires, and native occurrence IDs are checked before they could wrap.

```python
from two_heaps_models import SlidingMedian
bounded = SlidingMedian(7)
for value in range(1000):
    bounded.push(value)
    assert bounded.physical <= 14
assert bounded.rebuilds > 0
assert bounded.peak_physical <= 15
```

![[../figures/two-heaps-window-state.png]]

This trace counts queued records in the executable model, not allocated bytes or elapsed time. Both variants retain seven live observations; only the bounded variant rebuilds. Separate panels keep its small retained-state bound visible beside the history-sized unbounded queue. The diagnostic `compact=False` variant exists to demonstrate that missing guarantee, rather than to support the bounded-space claim.

## Project eligibility is a different two-queue problem

For the IPO-style problem, each project has a capital requirement and a profit. The model treats requirements as eligibility thresholds rather than withdrawals, and assumes independent single-use projects under an at-most-k objective. Move all affordable projects from a requirement-ordered min-heap into a profit-ordered max-heap, then choose the largest positive gain. Capital grows, so an affordable project does not become locked again.

```mermaid
flowchart LR
 A["Locked projects ordered by required capital"] --> B["Move every requirement at most current capital"]
 B --> C["Available projects ordered by profit"]
 C --> D["Choose best positive gain once"]
 D --> E["Add profit to capital; repeat up to k times"]
 E --> B
```

An exchange argument justifies that choice. Let g be the highest-profit initially affordable project and let an optimal sequence begin with a. If g is absent from the sequence, replacing a with g leaves at least as much capital at every following step. If g appears later, exchange its position with a: the intervening projects remain affordable, and a was affordable even at the initial capital. After both positions, total gain is unchanged. Thus an optimal sequence can start with g, and the argument repeats on the remaining projects.

Nonpositive-profit projects never unlock more capital in this independent, at-most-k model, so stopping before them is safe. If requirements are consumed as costs, dependencies unlock projects, or exactly k selections are mandatory, the exchange argument no longer establishes the same algorithm. For a budget-three knapsack, a cost-three/profit-five item loses to cost-one/profit-four plus cost-two/profit-four items; that is a different feasibility model. Two queues do not make every scheduling objective greedy.

```python
from two_heaps_models import findMaximizedCapital
assert findMaximizedCapital(2,0,[1,2,3],[0,1,1]) == 4
assert findMaximizedCapital(2,3,[2,4],[3,4]) == 9
assert findMaximizedCapital(5,0,[-1,0],[0,0]) == 0
```

Each project enters and leaves a queue at most once, giving O(N log(N+1)) worst-case queue work and O(N) state. Choosing a sorted requirement array and one profit heap is another valid implementation. The native API returns `Long`: positive profits from at most an `Int`-sized array plus nonnegative initial `Int` capital fit that range, while an unrestricted accumulated result need not fit `Int`.

## Right-interval search needs a monotone threshold

For each interval, find an interval with the smallest start at least its end. The examples allow zero-length intervals and duplicate starts; equal starts choose the smaller original index, and a zero-length interval may choose itself. Return -1 when no candidate exists. Neither input order nor a heap’s arbitrary equal-priority order should silently decide the answer.

Process interval ends in ascending order and keep starts in an ascending queue. Discard starts below the current end; every later end is at least as large, so a discarded start can never become eligible again. The remaining minimum start is the answer. The original descending-end/ascending-start combination violated that monotonicity: its largest end could discard starts that smaller future ends still needed. Actual native execution on `[[1,2],[2,3],[3,4]]` returns all -1, instead of `[1,2,-1]`.

```mermaid
flowchart TD
 A["Visit ends in ascending order: 2,3,4"] --> B["Discard starts below the current end"]
 B --> C["Remaining smallest start is eligible now"]
 C --> D["Later thresholds never decrease"]
 D --> E["Discarded starts cannot become useful again"]
 F["Counterexample: process end 4 first"] --> G["Starts 1,2,3 are discarded; later end 2 loses start 2"]
```

```python
from two_heaps_models import findRightInterval
assert findRightInterval([[1,2],[2,3],[3,4]]) == [1,2,-1]
assert findRightInterval([[3,4],[1,2],[2,3]]) == [-1,2,0]
assert findRightInterval([[1,1],[1,2],[1,1]]) == [0,-1,0]
```

This implementation uses O(N log(N+1)) work and O(N) state, while sorting the starts once and using [bisect](https://docs.python.org/3/library/bisect.html) for each end offers a simpler alternative; binary search finds a boundary efficiently, but insertion into an ordinary sorted Python list still shifts elements in O(N) time. Batch sorting, mutable rank maintenance and monotone sweeping have different update contracts.

## Exact medians, percentile structures and telemetry

A [TreeMap](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/TreeMap.html) supplies logarithmic key operations, not automatic order-statistic selection. A counted or augmented tree must account for occurrence multiplicity and rank; two counted maps can instead maintain a median boundary. For a genuinely small known key universe, a histogram or Fenwick tree can keep exact counts with storage tied to that universe. Approximate sketches exchange exactness for an explicit error and merge contract.

```mermaid
flowchart TD
 A["What statistic and update model are required?"] --> B["Append-only exact median: retain this two-heap rank cut"]
 A --> C["Expiring exact window: delete identities and bound stale storage"]
 A --> D["Small fixed key universe: counted histogram or indexed counts"]
 A --> E["Distributed approximate quantiles: choose an error and merge contract"]
```

Nor can local medians generally be merged into a global median. For shards `[0,1,100]` and `[2,3,4]`, their medians are 1 and 3, whose median is 2. The six pooled values have median 2.5. A pair of local summary values has discarded distribution information, even though the shards have equal sizes.

```mermaid
flowchart LR
 A["Shard A: [0,1,100]; median 1"] --> C["Median of local medians: 2"]
 B["Shard B: [2,3,4]; median 3"] --> C
 A --> D["Pooled order: 0,1,2,3,4,100"]
 B --> D
 D --> E["Actual global median: (2+3)/2 = 2.5"]
```

```python
from statistics import median
a,b = [0,1,100],[2,3,4]
assert median([median(a),median(b)]) == 2
assert median(a+b) == 2.5
```

The current [Prometheus histogram and summary documentation](https://prometheus.io/docs/practices/histograms/) separates distribution buckets from precomputed quantiles and explains their different aggregation and error properties. Native histograms, classic buckets and summary quantiles are not interchangeable exact median heaps. Connect this distinction to [[observability]] and [[ai-observability-monitoring]] before averaging worker p50 values or choosing a latency statistic. Claims such as a million updates per second need an implementation-specific measurement; asymptotic notation alone cannot supply that number.

## Complete native program and learning routes

Save the following as `TwoHeaps.kt`, compile with `kotlinc TwoHeaps.kt -include-runtime -d twoheaps.jar`, then run `java -jar twoheaps.jar`. It preserves all four original native families, adds bounded rebuilding and declares the wider capital result. The [[../examples/two_heaps_models.py|Python models]] preserve their three original families and add the right-interval API, exact rational medians and a diagnostic unbounded variant.

```kotlin
package twoheaps

import java.util.PriorityQueue

class MedianFinder {
    private val lower = PriorityQueue<Int>(reverseOrder())
    private val upper = PriorityQueue<Int>()
    fun addNum(value: Int) {
        if (lower.isEmpty() || value <= lower.peek()) lower.add(value) else upper.add(value)
        if (lower.size > upper.size+1) upper.add(lower.remove())
        else if (upper.size > lower.size) lower.add(upper.remove())
    }
    fun findMedian(): Double {
        require(lower.isNotEmpty()) { "median of empty input" }
        return if (lower.size > upper.size) lower.peek().toDouble()
        else (lower.peek().toLong()+upper.peek().toLong())/2.0
    }
}

private data class Key(val value: Int, val id: Long) : Comparable<Key> {
    override fun compareTo(other: Key): Int = compareValuesBy(this,other,{it.value},{it.id})
}

class SlidingMedian(val width: Int) {
    init { require(width >= 1) }
    private val lower = PriorityQueue<Key>(reverseOrder())
    private val upper = PriorityQueue<Key>()
    private val live = LinkedHashMap<Long,Int>()
    private val side = HashMap<Long,Boolean>()
    private var lowerSize = 0
    private var upperSize = 0
    private var nextId = 0L
    var rebuilds = 0L; private set
    var peakPhysical = 0L; private set
    val physical: Long get() = lower.size.toLong()+upper.size
    val liveSize: Int get() = live.size

    private fun prune(queue: PriorityQueue<Key>) {
        while (queue.isNotEmpty() && !live.containsKey(queue.peek().id)) queue.remove()
    }
    private fun balance() {
        prune(lower);prune(upper)
        while (lowerSize > upperSize+1) {
            prune(lower)
            val key=lower.remove();upper.add(key);side[key.id]=false
            lowerSize--;upperSize++
        }
        while (upperSize > lowerSize) {
            prune(upper)
            val key=upper.remove();lower.add(key);side[key.id]=true
            upperSize--;lowerSize++
        }
        prune(lower);prune(upper)
    }
    private fun rebuild() {
        val keys=live.map { Key(it.value,it.key) }.sorted()
        val cut=keys.size/2+keys.size%2
        lower.clear();upper.clear();side.clear()
        for ((i,key) in keys.withIndex()) {
            if (i < cut) { lower.add(key);side[key.id]=true }
            else { upper.add(key);side[key.id]=false }
        }
        lowerSize=cut;upperSize=keys.size-cut;rebuilds++
    }
    fun push(value: Int): Double {
        check(nextId < Long.MAX_VALUE) { "occurrence identity exhausted" }
        if (live.size == width) {
            val id=live.keys.first();live.remove(id)
            if (side.remove(id) == true) lowerSize-- else upperSize--
            balance()
        }
        val key=Key(value,nextId++)
        live[key.id]=value;prune(lower)
        if (lower.isEmpty() || key <= lower.peek()) {
            lower.add(key);side[key.id]=true;lowerSize++
        } else { upper.add(key);side[key.id]=false;upperSize++ }
        balance()
        peakPhysical=maxOf(peakPhysical,physical)
        if (physical > 2L*width) rebuild()
        return median()
    }
    fun median(): Double {
        require(live.isNotEmpty()) { "median of empty input" }
        return if (lowerSize > upperSize) lower.peek().value.toDouble()
        else (lower.peek().value.toLong()+upper.peek().value.toLong())/2.0
    }
}

fun medianSlidingWindow(values: IntArray, width: Int): DoubleArray {
    require(width >= 1 && width <= values.size)
    val state=SlidingMedian(width)
    val result=DoubleArray(values.size-width+1)
    for (i in values.indices) {
        val median=state.push(values[i])
        if (i >= width-1) result[i-width+1]=median
    }
    return result
}

private data class Project(val required: Int,val profit: Int,val id: Int)
fun findMaximizedCapital(k: Int,w: Int,profits: IntArray,capital: IntArray): Long {
    require(k >= 0 && w >= 0 && profits.size == capital.size && capital.all { it >= 0 })
    val locked=PriorityQueue<Project>(compareBy<Project> { it.required }.thenBy { it.id })
    for (i in profits.indices) locked.add(Project(capital[i],profits[i],i))
    val available=PriorityQueue<Project>(compareByDescending<Project> { it.profit }.thenBy { it.id })
    var current=w.toLong()
    repeat(minOf(k,profits.size)) {
        while (locked.isNotEmpty() && locked.peek().required.toLong() <= current)
            available.add(locked.remove())
        if (available.isEmpty() || available.peek().profit <= 0) return current
        current += available.remove().profit.toLong()
    }
    return current
}

fun findRightInterval(intervals: Array<IntArray>): IntArray {
    for (row in intervals) require(row.size == 2 && row[0] <= row[1])
    val starts=PriorityQueue(intervals.mapIndexed { i,row -> Key(row[0],i.toLong()) })
    val ends=PriorityQueue(intervals.mapIndexed { i,row -> Key(row[1],i.toLong()) })
    val result=IntArray(intervals.size) { -1 }
    while (ends.isNotEmpty()) {
        val end=ends.remove()
        while (starts.isNotEmpty() && starts.peek().value < end.value) starts.remove()
        if (starts.isNotEmpty()) result[end.id.toInt()]=starts.peek().id.toInt()
    }
    return result
}

fun main() {
    val finder=MedianFinder()
    check(listOf(1,5,2,10,3).map { finder.addNum(it);finder.findMedian() } == listOf(1.0,3.0,2.0,3.5,3.0))
    val large=MedianFinder();large.addNum(Int.MAX_VALUE);large.addNum(Int.MAX_VALUE)
    check(large.findMedian()==Int.MAX_VALUE.toDouble())
    check(medianSlidingWindow(intArrayOf(1,3,-1,-3,5,3,6,7),3).contentEquals(doubleArrayOf(1.0,-1.0,-1.0,3.0,5.0,6.0)))
    check(medianSlidingWindow(intArrayOf(1,2,3,4),3).contentEquals(doubleArrayOf(2.0,3.0)))
    check(findMaximizedCapital(2,0,intArrayOf(1,2,3),intArrayOf(0,1,1))==4L)
    check(findMaximizedCapital(2,0,intArrayOf(Int.MAX_VALUE,Int.MAX_VALUE),intArrayOf(0,0))==4294967294L)
    check(findRightInterval(arrayOf(intArrayOf(1,2),intArrayOf(2,3),intArrayOf(3,4))).contentEquals(intArrayOf(1,2,-1)))
    check(findRightInterval(arrayOf(intArrayOf(1,1),intArrayOf(1,2))).contentEquals(intArrayOf(0,-1)))
    println("8 Kotlin two-heaps main assertions passed")
}
```

[Princeton’s priority-queue chapter](https://algs4.cs.princeton.edu/24pq/) includes dynamic-median finding. Cormen and coauthors’ [book/errata route](https://www.cs.dartmouth.edu/~thc/) and Skiena’s [author site](https://www.algorist.com/) provide broader selection and data-structure context. For the historical storage question, see Munro and Paterson’s [1980 paper](https://doi.org/10.1016/0304-3975(80)90061-4), *Theoretical Computer Science* 12(3), 315–323, and its [registry record](https://api.crossref.org/works/10.1016/0304-3975(80)90061-4). Compare passes, key universe, word size and allowed error before transferring a storage bound between models.

Run `python3 check_two_heaps.py` from the examples directory for 32 named Python suites, eight Python fragments, a complete native main and 36 separate native conditions. The full check includes public max-heap APIs and requires Python 3.14 or later. Independent sorting/Fraction, exhaustive feasible-project sequences and interval scans verify the answers; identity and physical-state certificates test expiration and rebuilding. Original Python and native failures were reproduced separately from corrected examples, and the state-count figure is not a throughput or byte-memory benchmark.

Original practice routes remain available for [stream median](https://leetcode.com/problems/find-median-from-data-stream/), [window median](https://leetcode.com/problems/sliding-window-median/), [capital selection](https://leetcode.com/problems/ipo/) and [right interval](https://leetcode.com/problems/find-right-interval/). They are navigation links without unverified current difficulty or problem-body credit. Before continuing, explain why equal values can straddle the rank cut, why live counts do not bound physical queues, and why a maximum-profit eligibility proof differs from a median proof. Continue to [[intervals-pattern]] for endpoint semantics and compatible interval queries, and use [[patterns-overview]] to compare the learning routes.
