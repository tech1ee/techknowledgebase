---
title: "Binary Search Patterns"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - logarithmic-complexity
  - monotonic-predicate
  - search-space-reduction
  - invariant-maintenance
  - lower-upper-bound
  - divide-and-conquer
prerequisites:
  - "[[arrays-strings]]"
  - "[[searching-algorithms]]"
  - "[[sorting-algorithms]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[two-pointers-pattern]]"
  - "[[divide-and-conquer]]"
reading_time: 35
---

# Binary Search Patterns

Binary search turns one observation into a justified exclusion of many candidates. In a sorted dictionary, a middle word tells you which pages cannot contain your word. In a resource problem, a feasible capacity may tell you that every larger capacity is feasible too. The difficult part is establishing that implication and preserving it through every update.

Read [[arrays-strings]] and [[searching-algorithms]] first; [[sorting-algorithms]] explains where the order comes from. This chapter develops the recipes through their invariants, then uses counterexamples to separate problems that merely look similar. It moves from array membership to duplicate boundaries, feasible answers, rotated arrays and local peaks.

## From a guessing game to a boundary

If a number lies between 1 and 100, asking about the midpoint leaves at most half the candidates after a higher/lower response. A balanced exact-match search needs at most seven guesses. Sequential guessing takes up to 100, with mean 50.5 under a uniform distribution. These are counts of questions under that model, rather than latency measurements.

For a sorted array, the useful observation is not just equality. If `a[m] < target`, every earlier element is too small as well. Without order, that exclusion fails: a larger or equal answer could occur anywhere you have not inspected. For a general predicate, the equivalent requirement is a stable false prefix followed by a true suffix.

Let `P(i)` be true for indices at or after an unknown cut `b`. We allow `b = n`, meaning no real index is true. The virtual end is an answer position, not an array element to read. The domain has `n + 1` possible cuts, including an empty false prefix and an empty true suffix.

```mermaid
flowchart LR
  F["False prefix: indices 0 and 1"] --> B["Cut b = 2"]
  B --> T["True suffix: indices 2 through 7"]
  T --> E["Virtual end n = 8; never dereference"]
  I["Invariant: every index below low is false; every index at or above high is true"] --> C["Possible cut: low ≤ b ≤ high"]
```

Maintain `0 ≤ low ≤ b ≤ high ≤ n`, with every real index below `low` false and every real index at or above `high` true. Start with `low = 0, high = n`; both outside regions are empty. At a midpoint `m < high`, a true result permits `high = m`; a false result permits `low = m + 1`. Both preserve the cut and strictly reduce `high - low`.

At termination, `low = high = b`. This proves the boundary result even when the target does not occur. Saying “the target remains in the interval” would be insufficient for an absent target; the thing preserved here is its insertion boundary.

For `n > 0`, this loop uses at most `ceil(log₂(n + 1))`, equivalently `n.bit_length()` in Python, predicate calls. For `n = 0`, it makes none. Bounds for 100, 1,000, one million and one billion indexed elements are respectively 7, 10, 20 and 30 calls. The cost of each call still matters.

The trace model records the actual intervals so that this reasoning can be checked independently. Run the Python examples from `100-foundations/cs-fundamentals/examples/`.

```python
from binary_pattern_models import first_true_trace

cut, steps = first_true_trace(8, lambda i: i >= 2)
assert cut == 2
assert [(s.low, s.high, s.middle) for s in steps] == [
    (0, 8, 4), (0, 4, 2), (0, 2, 1)
]
assert first_true_trace(3, lambda _: False)[0] == 3
```

An arbitrary Boolean sequence is not enough. For `[False, True, False, True]`, the same midpoint decisions return index 3, although the first true index is 1. The implementation cannot repair a missing monotonicity premise. Validating the entire predicate sequence would itself require a linear scan; a changing remote predicate also needs a stable version or snapshot before this proof applies.

## Membership and duplicate ranges

An any-match loop may use the closed interval `[low, high]`, beginning at `[0, n - 1]`. It examines `low == high`, returns immediately on equality, and excludes the already examined midpoint after an inequality. An empty array begins with `high = -1`, so the loop does not run. Duplicate targets may produce any matching index.

A boundary loop uses different state. The unresolved indices occupy `[low, high)`, while the possible cut lies in the closed range `[low, high]`. Its upper endpoint may equal `n`. Retaining a true midpoint with `high = middle` is essential because that midpoint may be the first acceptable position.

| Desired result | Boundary predicate | Result contract |
|---|---|---|
| Lower bound | `a[i] >= target` | First position not smaller; may equal `n` |
| Upper bound | `a[i] > target` | First position strictly larger; may equal `n` |
| First occurrence | Lower bound, then guarded equality | Matching index or absence |
| Last occurrence | Upper bound minus one, then guarded equality | Matching index or absence |
| Number of equal keys | Upper bound minus lower bound | Nonnegative count |
| Inclusive value interval `[x, y]` | Lower bound of `x`, upper bound of `y` | Half-open index range; assume `x ≤ y` |

For `[1, 2, 4, 4, 4, 4, 5, 6]` and target 4, the lower boundary is 2 and the upper boundary is 6. Four positions match. For target 3, both boundaries are 2, which is an insertion position rather than a match. Membership after a lower-bound call therefore needs `position < n and a[position] == target`.

The choice of `<` versus `<=` follows the interval invariant, not the English name of the task. Membership can be implemented with a half-open lower bound plus equality; closed searches can also retain an explicit best boundary. A rule claiming that every exact search must use `<=` would reject correct implementations.

Library contracts also distinguish ordering from equality. Python’s `bisect_left` and `bisect_right` locate ordered boundaries; with `key=`, the search argument is already a key, while the key function is applied to stored records. `insort` instead takes a record to insert. Its list insertion remains linear even though locating the position is logarithmic. See the [official bisect contract](https://docs.python.org/3/library/bisect.html).

```python
from bisect import bisect_left
from binary_pattern_models import Record, SortedRecords

rows = [Record(1, "first"), Record(4, "second"), Record(4, "third")]
index = SortedRecords(rows)
assert index.range_for(4) == (1, 3)
assert index.between(2, 4) == (rows[1], rows[2])
assert bisect_left(rows, 4, key=lambda row: row.key) == 1
rows.clear()
assert index.range_for(4) == (1, 3)  # immutable records, independent container
```

The index snapshots and validates its records once in linear time, then supports logarithmic boundary queries. Returning `k` records additionally costs `O(k)` for the slice. Two different records can share a key, so a key range does not establish object identity. The index owns its snapshot, but the simple array algorithms below require the caller to keep the array stable during a call.

Kotlin’s standard `binarySearch` requires compatible sorted order and may return any duplicate match. An absent result encodes `-(insertionPoint + 1)`, so decode it before treating it as a position. A found duplicate is not guaranteed to be the lower bound. These details follow the [Kotlin API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/binary-search.html), rather than a universal meaning of a negative integer.

## Searching an answer requires a feasibility proof

Consider piles `[3, 6, 7, 11]`. In one hour a worker processes at most `rate` items from one pile and cannot use that hour’s leftover capacity on another pile. At rate `r > 0`, the required hours are the sum of `ceil(pile / r)`. Each term is nonincreasing as `r` increases, so `requiredHours(r) <= hours` is a false-to-true predicate.

At rates 2, 3, 4 and 6, the required hours are respectively 15, 10, 8 and 6. With eight available hours, the minimum rate is 4. A rate as large as the maximum pile needs one hour per positive pile; if only three hours are available for four piles, no rate works. Returning the upper endpoint without checking existence would falsely report a solution.

```mermaid
flowchart LR
  A["Rate 3: 1 + 2 + 3 + 4 = 10 hours"] --> F["False for an 8-hour budget"]
  B["Rate 4: 1 + 2 + 2 + 3 = 8 hours"] --> T["True; every higher rate is also feasible"]
  F --> C["First feasible rate = 4"]
  T --> C
  D["Only 3 hours for 4 positive piles"] --> N["No feasible rate; return absence"]
```

The closed-domain `firstTrue(low, high)` checks the high endpoint before keeping it as a feasible candidate. The dual `lastTrue` expects a true prefix and checks the low endpoint. These functions return nullable results instead of manufacturing `low - 1`, which might itself overflow at the signed minimum. The caller still proves monotonicity.

A last-true loop that retains `low = middle` needs an upward-rounded midpoint. With `[5, 6]`, a floor midpoint is 5; accepting it leaves the interval unchanged forever. A ceiling midpoint is 6, so either the low endpoint rises or the high endpoint falls. The corresponding first-true loop retains the high candidate and rounds downward.

```mermaid
flowchart TB
  A["Last true in [5, 6]; 5 accepted, 6 rejected"] --> B["Floor midpoint = 5"]
  B --> C["low = 5; no progress"]
  A --> D["Ceiling midpoint = 6"]
  D --> E["Reject 6; high = 5; terminate"]
```

Arithmetic must support the proof. For nonnegative array indices, `low + (high - low) / 2` avoids overflowing the sum. Across arbitrary signed `Long` endpoints, even the difference may overflow. The implementation below uses a floor average from bit operations and adds the low-bit parity for its ceiling average. The `shr` operation supplies signed floor division by two in that identity; see [[bit-manipulation]] for word representations.

Similarly, an `Int` expression `(pile + rate - 1)` may wrap before it is added to a `Long` accumulator. For a maximum `Int` pile and rate 2, that corrupts the ceiling calculation. Widen operands first, or use quotient plus a nonzero-remainder indicator. The checker also stops before adding hours beyond the budget. [Kotlin’s numeric documentation](https://kotlinlang.org/docs/numbers.html) explains overflow and conversion semantics.

Here is a complete Kotlin program preserving the membership, boundary and rate examples. Save it as `BinarySearchPatternLab.kt`; compile with `kotlinc BinarySearchPatternLab.kt -include-runtime -d binary-pattern.jar`, then run `java -jar binary-pattern.jar`.

```kotlin
package binarypatterns

// All arrays must stay stable during a call. Sortedness is a caller precondition.
fun search(values: IntArray, target: Int): Int {
    var low = 0
    var high = values.lastIndex
    while (low <= high) {
        val middle = low + (high - low) / 2
        when {
            values[middle] == target -> return middle
            values[middle] < target -> low = middle + 1
            else -> high = middle - 1
        }
    }
    return -1
}

fun lowerBound(values: IntArray, target: Int): Int {
    var low = 0
    var high = values.size
    while (low < high) {
        val middle = low + (high - low) / 2
        if (values[middle] >= target) high = middle else low = middle + 1
    }
    return low
}

fun upperBound(values: IntArray, target: Int): Int {
    var low = 0
    var high = values.size
    while (low < high) {
        val middle = low + (high - low) / 2
        if (values[middle] > target) high = middle else low = middle + 1
    }
    return low
}

// These signed Long averages avoid both low + high and high - low overflow.
fun midpointFloor(low: Long, high: Long): Long {
    require(low <= high)
    return (low and high) + ((low xor high) shr 1)
}
fun midpointCeil(low: Long, high: Long): Long =
    midpointFloor(low, high) + ((low xor high) and 1L)

fun firstTrue(low: Long, high: Long, works: (Long) -> Boolean): Long? {
    require(low <= high)
    if (!works(high)) return null
    var left = low
    var right = high
    while (left < right) {
        val middle = midpointFloor(left, right)
        if (works(middle)) right = middle else left = middle + 1
    }
    return left
}

fun lastTrue(low: Long, high: Long, works: (Long) -> Boolean): Long? {
    require(low <= high)
    if (!works(low)) return null
    var left = low
    var right = high
    while (left < right) {
        val middle = midpointCeil(left, right)
        if (works(middle)) left = middle else right = middle - 1
    }
    return left
}

fun canFinish(piles: IntArray, hours: Long, rate: Long): Boolean {
    require(hours >= 0 && rate > 0 && piles.all { it > 0 })
    var used = 0L
    for (pile in piles) {
        val value = pile.toLong()
        val needed = value / rate + if (value % rate == 0L) 0L else 1L
        if (needed > hours - used) return false
        used += needed
    }
    return true
}

fun minSpeed(piles: IntArray, hours: Long): Int? {
    require(hours >= 0 && piles.all { it > 0 })
    if (piles.isEmpty()) return 0
    if (hours < piles.size.toLong()) return null
    return firstTrue(1L, piles.max().toLong()) { canFinish(piles, hours, it) }!!.toInt()
}

fun integerSqrt(value: Long): Long {
    require(value >= 0)
    return lastTrue(0L, value) { it == 0L || it <= value / it }!!
}

fun main() {
    check(search(intArrayOf(1, 3, 5, 7, 9, 11, 13), 7) == 3)
    val repeated = intArrayOf(1, 2, 4, 4, 4, 4, 5, 6)
    check(lowerBound(repeated, 4) == 2)
    check(upperBound(repeated, 4) == 6)
    check(minSpeed(intArrayOf(3, 6, 7, 11), 8L) == 4)
    check(minSpeed(intArrayOf(Int.MAX_VALUE), 1L) == Int.MAX_VALUE)
    check(minSpeed(intArrayOf(3, 6, 7, 11), 3L) == null)
    check(minSpeed(intArrayOf(), 0L) == 0)
    check(lastTrue(1L, 10L) { it <= 5L } == 5L)
    check(integerSqrt(50L) == 7L)
    println("9 binary-pattern Kotlin main assertions passed")
}
```

For a numeric domain containing `R` integers, first/last feasibility search uses `O(log(R + 1))` predicate calls plus its endpoint check. The rate predicate scans `n` piles, including validation, giving `O(n log(M + 1))` work for maximum pile `M`, with constant auxiliary space. Mathematical operation counts assume fixed-width operands; Python’s arbitrarily large integers add bit-length costs.

The integer square-root example has a true-to-false predicate: find the largest nonnegative `x` with `x² ≤ value`. For 50, that answer is exactly 7 because `7² ≤ 50 < 8²`; it is a floor, not a real-valued approximation. `integerSqrt` avoids overflowing the square by testing `x ≤ value / x` for positive `x`, with a separate zero case.

The hours value represents a budget, not elapsed CPU time. Higher rate is guaranteed to help this processing model, but a real service may slow down under added concurrency. A noisy production measurement is not a monotone mathematical oracle simply because the parameter is called “capacity.”

### Ordered shipping and a returned plan

A related problem packs positive weights in their original order into at most `days` contiguous nonempty groups. For a fixed capacity, greedily extend each group until the next item no longer fits. This uses the fewest groups: the first greedy group ends no earlier than any feasible first group, and induction applies to the remaining suffix. Larger capacities preserve feasibility.

The search range is from the maximum item to the sum of all items. For `[3, 2, 2, 4, 1, 4]`, capacity 5 needs four groups, whereas capacity 6 permits sums `[5, 6, 5]` in three groups. The implementation returns original positions, so both the capacity and the actual partition can be certified. A numeric answer alone would conceal an invalid reordering.

```python
from binary_pattern_models import Shipping, shipping_plan, pair_sum
from searching_models import rotated_any, weak_peak

assert shipping_plan([3, 2, 2, 4, 1, 4], 3) == Shipping(
    6, ((0, 1), (2, 3), (4, 5))
)
assert shipping_plan([1], 0) is None
assert pair_sum([2, 2], 4) == (0, 1)
rotated = [1, 1, 1, 0, 1]
assert rotated[rotated_any(rotated, 0, allow_duplicates=True)] == 0
assert weak_peak([1, 4, 2, 3, 1]) == 3
assert weak_peak([2, 2]) == 0
```

For exactly `k` groups with `1 ≤ k ≤ n`, positive weights let you split existing groups without increasing the maximum load, so the same optimum applies. The objective is to minimize the maximum group sum, not maximize it. Negative weights invalidate this greedy proof: `[4, -3]` fits together at capacity 1, even though the first item alone exceeds that capacity. General signed partitioning needs a different decision procedure.

Empty work has capacity 0 and no groups in this API. Nonempty work with zero days is infeasible. Validate these contracts before choosing numeric bounds; neither an empty maximum nor an unchecked upper endpoint supplies an answer automatically.

## Rotations and peaks use different exclusion arguments

A rotation of a strictly increasing array has one sorted side at each midpoint. If the left side is sorted, test whether the target lies between its endpoint and the midpoint; otherwise search the other side. The proof follows the single rotation break rather than applying `a[i] >= target` to the entire rotated sequence. With distinct values, each iteration discards roughly half the candidates.

Duplicates can hide the break. In `[1, 1, 1, 0, 1]`, equal left, middle and right values do not identify the sorted side containing 0. After testing the midpoint for equality, the duplicate-aware search can discard equal endpoints, preserving membership but sometimes removing only two positions. Its worst case is linear: an all-equal observation cannot exclude a different value at an unexamined position in an arbitrary allowed rotation.

A peak search has another invariant. For a nonempty array, define a weak peak as an element no smaller than either existing neighbor. If `a[m] < a[m + 1]`, the interval to the right contains a weak peak: follow increasing values until they stop or reach the endpoint. Otherwise, an analogous peak remains on the left, including `m`. Maintain these interval-boundary guarantees while halving the index range.

```mermaid
flowchart LR
  A["Values: 1, 4, 2, 3, 1"] --> M["Middle index 2: value 2 is below next value 3"]
  M --> R["Keep indices 3 through 4"]
  R --> P["Return index 3: local peak value 3"]
  A --> G["Global maximum value 4 at index 1 may be discarded"]
```

The slope predicate need not be globally monotone. In `[1, 4, 2, 3, 1]`, upward and downward slopes alternate, and the algorithm returns the local peak 3 rather than the global maximum 4. This is an existence-preserving halving argument. Calling every halving algorithm a search on one monotone Boolean sequence obscures its proof.

For strict peaks, additionally require unequal adjacent elements; then the returned weak peak is strict. A plateau such as `[2, 2]` has weak peaks but no strict one. Endpoint comparisons use only existing neighbors, equivalently conceptual outside values below all elements. The empty case returns absence before any neighboring access.

## Choosing a recipe and accounting for the whole operation

First state the ordered domain and the exact answer: any match, a cut, the smallest feasible integer, or one local witness. Then write the exclusion argument, the absence convention and a decreasing interval measure. Finally check whether arithmetic, data access and mutations preserve those assumptions. This order lets you reconstruct an update instead of memorizing punctuation.

Binary search makes logarithmically many comparisons on a random-access array. Walking to midpoints in a linked structure can take linear total navigation; querying a remote store adds request and snapshot costs. Building or validating sorted data costs work before the first query, and inserting into a Python list shifts elements after the query. A database index has page and ordering semantics beyond this in-memory loop.

For one pair-sum query on sorted data, [[two-pointers-pattern]] can make one linear pass. Fixing each first position and binary-searching its complement instead costs `O(n log n)`; `pair_sum` above starts its second search at `i + 1` so one position cannot be reused. Repeated independent lookups may favor boundaries, while a hash table trades ordered ranges for expected exact lookup. The workload determines which operation matters.

[[divide-and-conquer]] processes one surviving subproblem here; merge sort processes both halves, producing a different recurrence. [[meet-in-the-middle]] uses sorted boundaries to join compatible partial sums, but the exponential state generation remains part of its cost. These connections explain why a logarithmic inner search does not make the entire surrounding algorithm logarithmic.

Integer and real domains also need different termination contracts. An integer interval has an exact final cut. A real-valued bisection usually maintains a bracket and stops after an error tolerance or iteration budget; floating-point midpoint rounding can cease to move an endpoint. Reject nonfinite inputs where the ordering proof requires finite values, and distinguish a numerical approximation from an exact integer boundary.

Joshua Bloch’s [June 2, 2006 account](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/) documents a JDK midpoint-overflow bug and its survival for roughly nine years. It supports a concrete arithmetic lesson, not a universal percentage of programmers who fail or a claim that all earlier binary searches were incorrect. His discussion connects the issue to Jon Bentley’s *Programming Pearls*.

For further study, use the authored [USACO binary-search lesson](https://usaco.guide/silver/binary-search) for feasibility variants and [Tyler Hou’s explanation](https://tylerhou.com/posts/binary-search-with-confidence/) for boundary reasoning. [Topcoder’s tutorial](https://www.topcoder.com/thrive/articles/Binary%20Search) supplies another progression through predicates. Donald Knuth’s [author catalogue](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) leads to *The Art of Computer Programming*, Volume 3, *Sorting and Searching*, for deeper study.

Practice in increasing order: [704: Binary Search](https://leetcode.com/problems/binary-search/), [34: First and Last Position](https://leetcode.com/problems/find-first-and-last-position-of-element-in-sorted-array/), then [875: Koko Eating Bananas](https://leetcode.com/problems/koko-eating-bananas/). Return to [[patterns-overview|the pattern map]] after writing the invariants yourself.

> [!question]- Explain the update before running the code
> With `[5, 6]` as a last-true interval, why must the midpoint round up? It makes the retained-low update increase the lower endpoint; otherwise accepting 5 repeats the same state. For a lower bound on `[1, 3]` with target 2, why is the result not membership? Position 1 is the first not-smaller value, but the value there is 3.

Try returning the entire duplicate range, a shipping partition and a strict peak on a plateau. The first needs two boundaries; the second needs a feasibility witness and an objective; the third has no answer. Explaining those differences is stronger evidence of understanding than reproducing one loop from memory.

The executable lab is [[../examples/binary_pattern_models.py|the boundary and certificate model]] with the complete Kotlin source in the adjacent examples directory. Run `python3 check_binary_patterns.py` there for the model, chapter snippets and local Kotlin checks. The shared searching implementations remain in [[../examples/searching_models.py|the searching foundations lab]].
