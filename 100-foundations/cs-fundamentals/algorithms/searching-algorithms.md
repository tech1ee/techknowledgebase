---
title: Searching Algorithms
created: 2025-12-30
modified: 2026-10-31
type: deep-dive
status: published
difficulty: 4
confidence: high
cs-foundations:
  - logarithmic-complexity
  - sorted-data-invariant
  - binary-search-on-answer
  - lower-upper-bound
  - divide-and-conquer
  - monotonic-predicate
prerequisites:
  - "[[arrays-strings]]"
  - "[[sorting-algorithms]]"
  - "[[big-o-complexity]]"
related:
  - "[[binary-search-pattern]]"
  - "[[two-pointers-pattern]]"
  - "[[trees-binary]]"
aliases:
  - Search Algorithms
  - Алгоритмы поиска
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
reading_time: 35
---

# Searching Algorithms

A search starts with a question about a collection: does a value occur, where is its first occurrence, which records belong to a range, or what is the smallest feasible resource budget? These questions have different answer contracts. An arbitrary matching index cannot replace a first occurrence, and an insertion position does not establish membership.

Read [[arrays-strings]], [[big-o-complexity]] and [[sorting-algorithms]] first. This chapter develops search from a scan to ordered boundaries and then to implicit answer spaces. [[binary-search-pattern]] provides further problem patterns; [[divide-and-conquer]] explains the broader method of reducing a problem to smaller regions. Complete implementations accompany the prose in [Python](../examples/searching_models.py), [Kotlin](../examples/SearchingAlgorithms.kt) and [Java](../examples/SearchingJava.java).

## Begin with the question and its assumptions

Suppose a log contains request IDs in arrival order. A scan can find the first matching request without rearranging anything. Sorting the log changes its positions and costs work, so it is useful only if the resulting index will serve enough queries. A hash index can accelerate equality lookup, while an ordered index additionally supports predecessor and range queries. The appropriate structure depends on the workload and the meaning of the answer.

For an unindexed sequence of arbitrary values, an unsuccessful equality search may need to inspect every element. Any unexamined position could contain the target. This gives a linear worst-case lower bound in that model. It does not forbid a hash table from providing expected constant-time lookup after an index has been built.

Ordered search makes a stronger promise: all values before a boundary belong to one category and all values after it belong to another. Comparisons can then eliminate entire regions. Preserve that promise throughout the query. Concurrent mutation, an inconsistent comparator or a changed sort key can invalidate a previously sorted index.

| Task | Answer | Useful organization |
| --- | --- | --- |
| First occurrence in arrival order | Matching index or absence | Scan; an auxiliary index must preserve arrival positions |
| Membership only | Boolean or a witness | Scan, hash index, ordered index |
| First key at least a threshold | Insertion boundary, possibly the end | Sorted random-access sequence or ordered tree |
| Count keys in a closed range | Difference between two boundaries | Sorted index, frequency tree |
| Minimum feasible capacity | Feasible value or explicit infeasibility | Monotone predicate with justified bounds |

## Linear search: a useful baseline

A scan checks positions in order and returns at the first match. Its invariant is simple: no earlier position contains the target. Therefore it returns the earliest match even when duplicates occur. It needs constant auxiliary space and at most linear comparisons. A match near the front can finish after one comparison.

If the sequence is ascending, the scan can stop once a value exceeds the target: all later values are at least as large. That early exit preserves correctness but leaves the worst case linear. On the unsorted sequence `[8, 2]`, an early exit at `8` would miss `2`.

The companion `linear_first` and `sorted_linear_first` functions return `-1` when absent, as do their Kotlin equivalents. Keep absence distinct from index zero. A sorted scan can be reasonable for a short sequence, sequential storage or a stream where arbitrary midpoint access is unavailable.

## Binary search finds a boundary

Let `lower_bound(a, x)` return the first index whose value is at least `x`. Its result lies in `[0, n]`; `n` means every element is smaller. The related `upper_bound` finds the first value strictly greater than `x`. Both boundaries are useful even if the target is absent.

Consider `[1, 2, 5, 5, 5, 8]`. The lower boundary for `5` is `2`, and the upper boundary is `5`. The half-open slice `[2, 5)` contains exactly the three matching values.

```mermaid
block-beta
  columns 7
  h["Index"] i0["0"] i1["1"] i2["2"] i3["3"] i4["4"] i5["5"]
  v["Value"] v0["1"] v1["2"] v2["5"] v3["5"] v4["5"] v5["8"]
  b["For target 5"] s0["smaller"] s1["smaller"] s2["lower = 2"] s3["equal"] s4["equal"] s5["upper = 5"]
  style s2 fill:#dcfce7,stroke:#15803d
  style s5 fill:#dbeafe,stroke:#1d4ed8
```

Here is a complete half-open implementation. During the loop, every index before `lo` has a value smaller than the target, every index at or after `hi` has a value at least as large, and only `[lo, hi)` remains unresolved.

```python
from bisect import bisect_left, bisect_right

def lower_bound(a, target):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if a[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo

a = [1, 2, 5, 5, 5, 8]
p = lower_bound(a, 5)
assert p == bisect_left(a, 5) == 2
assert bisect_right(a, 5) - p == 3
q = lower_bound(a, 9)
assert q == len(a)
assert not (q < len(a) and a[q] == 9)
assert lower_bound([], 5) == 0
# bisect probes use extracted keys; insort receives the whole new record.
from bisect import insort_right
records = [(10, "a"), (20, "b"), (20, "c")]
assert bisect_left(records, 20, key=lambda row: row[0]) == 1
insort_right(records, (20, "d"), key=lambda row: row[0])
assert records[-1] == (20, "d")
```

If the midpoint value is smaller, sortedness proves that everything through `mid` is smaller, so advancing to `mid + 1` discards no answer. Otherwise the boundary is at `mid` or earlier, so `hi = mid` preserves it. Each update shortens the unresolved interval; when the endpoints meet, both established regions identify the boundary.

Changing the test to `a[mid] <= target` gives the upper boundary. To find an exact first match, calculate the lower boundary and then check `p < n` and equality. For the last match, calculate the upper boundary and check its predecessor. Never dereference the end sentinel. The number of occurrences is `upper - lower`; the count in `[x, y]` is `upper_bound(y) - lower_bound(x)` when `x <= y`.

The equality here must match the question. A comparator might regard two customer records as equal because their surnames agree while the records themselves have different IDs. A surname boundary locates an equivalence class; identifying one particular customer may require a second key or a scan within that class.

### Exact matches and interval conventions

A conventional exact search uses the inclusive interval `[lo, hi]`, continues while `lo <= hi`, returns immediately on equality and otherwise removes the midpoint. It can return any matching duplicate. A recursive version expresses the same reduction but adds logarithmic call-stack space; the iterative version uses constant auxiliary space.

These are interval design choices. A half-open exact search can use `lo < hi`, and a boundary search can use inclusive bounds with a different invariant. Memorizing a loop symbol without the interval meaning invites off-by-one errors. Check initialization, preservation, progress and the interpretation of the final state together.

For random-access arrays with constant-time comparison, boundary search takes `O(log(n + 1))` probes. A sequence has `n + 1` possible boundary positions, so a decision tree using binary predicate outcomes needs at least `ceil(log2(n + 1))` outcomes in its worst case. A source-language comparison may itself perform several primitive operations. Expensive string comparisons, key extraction and remote reads belong in the cost model.

[Python’s bisect documentation](https://docs.python.org/3/library/bisect.html) describes insertion boundaries and their ordering contract. The [C++ binary-search requirements](https://eel.is/c++draft/alg.binary.search) also distinguish comparison complexity from iterator movement: logarithmic comparisons need not imply logarithmic traversal on a non-random-access sequence.

## Arithmetic is part of the proof

For nonnegative array indices with `lo <= hi`, `lo + (hi - lo) / 2` avoids overflowing the sum of two large indices. It is not sufficient for every signed answer domain: `hi - lo` itself overflows when `lo` and `hi` span the full signed range. Python integers grow; Kotlin and Java fixed-width integer arithmetic require explicit reasoning.

The companion Kotlin functions use a signed floor average `(lo and hi) + ((lo xor hi) shr 1)` for arbitrary `Long` endpoints. Adding the low bit of `lo xor hi` gives the ceiling average. The bitwise identity separates shared bits from differing bits. Both intermediate operations remain representable across the signed domain. Use a proven helper rather than re-deriving this expression in each search.

[The Java language specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-4.html#jls-4.2.2) defines the fixed-width arithmetic behavior. [Joshua Bloch’s 2006 account](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/) shows how a midpoint-sum bug survived in widely used code. Boundary testing should include synthetic large indices; allocating a billion-element array is unnecessary to test the arithmetic.

## Search an implicit answer space

Binary search does not require a stored array. It requires a partition. For a predicate that changes from false to true, find its first true position. A useful index contract returns `n` if all positions are false and never evaluates the virtual endpoint `n`.

```mermaid
block-beta
  columns 7
  a["Position"] p0["0"] p1["1"] p2["2"] p3["3"] p4["4"] pn["n = 5"]
  b["Predicate"] f0["false"] f1["false"] t2["true"] t3["true"] t4["true"] virtual["not evaluated"]
  c["Result"] space space answer["first true = 2"] space space finish["all false returns 5"]
  style answer fill:#dcfce7,stroke:#15803d
  style virtual fill:#f1f5f9,stroke:#64748b
```

A closed numeric domain `[low, high]` can be entirely infeasible. An unconditional return of `high` would then falsely report success. The next function checks feasibility at the upper endpoint first. This is sufficient under the false-to-true monotonicity precondition.

```python
def first_true(low, high, feasible):
    if low > high:
        raise ValueError("empty answer domain")
    if not feasible(high):
        return None
    while low < high:
        mid = low + (high - low) // 2
        if feasible(mid):
            high = mid
        else:
            low = mid + 1
    return low

assert first_true(-10, 10, lambda x: x >= 3) == 3
assert first_true(-10, 10, lambda x: False) is None
assert first_true(-(2**63), 2**63 - 1, lambda x: x >= 0) == 0
# This predicate violates the precondition: the earlier true is lost.
p = [True, False, False, True]
assert first_true(0, 3, lambda i: p[i]) == 3
```

The counterexample explains why successful execution alone cannot prove that a predicate is suitable. A true value followed by a false value breaks the elimination argument. Establish monotonicity from the problem, then test boundary behavior against a small exhaustive oracle.

For a true-to-false predicate, `last_true` checks the lower endpoint and uses the ceiling midpoint. If `low` and `high` are adjacent, a floor midpoint equals `low`, so that update would make no progress. The ceiling midpoint ensures that retaining the upper half advances the lower endpoint.

```kotlin
import searchings.*

fun main() {
    check(midpointFloor(Long.MIN_VALUE, Long.MAX_VALUE) == -1L)
    check(midpointCeil(Long.MIN_VALUE, Long.MAX_VALUE) == 0L)
    check(firstTrue(Long.MIN_VALUE, Long.MAX_VALUE) { it >= 0L } == 0L)
    check(lastTrue(-10L, 10L) { it <= 3L } == 3L)
    check(firstTrue(1L, 20L) { false } == null)
}
```

If a probe costs `C`, a domain with `R` candidate integers costs `O(C log(R + 1))`, plus preprocessing and the endpoint check. `C` might include a graph traversal, dynamic program or database query; it need not be linear in any input size. For floating-point search, specify an error criterion and iteration budget. Rounding, noisy measurements and nondeterministic services can destroy the predicate’s monotonicity.

### Minimum processing rate

Suppose a worker processes one pile per hour, consuming at most `k` items from that pile during the hour. A pile of size `p` requires `ceil(p / k)` hours. Increasing `k` cannot increase the total, so “finishes within `h` hours” is monotone.

For positive integer piles, a nonempty input needs at least one hour per pile. If `h` is smaller than the number of piles, no rate can work. Otherwise `[1, max(piles)]` contains an answer: at the upper endpoint each pile takes one hour. An empty workload needs rate zero under the companion’s explicit convention.

Use `p / k` plus a remainder test for integer ceiling division. The familiar `(p + k - 1) / k` can overflow before division on fixed-width integers. The Kotlin implementation widens operands and stops counting once the remaining time budget is exceeded.

### Minimum shipping capacity

Now packages have positive weights, must remain in order and must ship within a given number of days. For a fixed capacity, greedily fill the current day until the next package would exceed it, then begin another day. This uses the fewest days: the greedy first day ships the longest feasible prefix, leaving no more work than any other first-day choice; apply the same argument to the suffix.

Larger capacity cannot require more days, so the feasibility predicate is monotone. The bounds are `[max(weights), sum(weights)]`: the largest package must fit, and the sum can ship everything in one day. The upper bound `max(weights)` from the processing-rate problem is invalid here. For weights `[3, 4]` and one day, capacity `4` fails while `7` succeeds.

```mermaid
flowchart LR
  W["Ordered weights: 3, 4; one day"] --> A["Capacity 4"]
  W --> B["Capacity 7"]
  A --> C["Day 1: 3; day 2: 4"] --> F["Infeasible"]
  B --> D["Day 1: 3 + 4"] --> T["Feasible"]
```

```python
from searching_models import min_rate, min_capacity

assert min_rate([3, 6, 7, 11], 8) == 4
assert min_rate([3, 6], 1) is None
assert min_rate([], 0) == 0
assert min_capacity([3, 4], 1) == 7
assert min_capacity([3, 4], 2) == 4
assert min_capacity([3], 0) is None
assert min_capacity([], 0) == 0
```

For `n` piles or packages, each feasibility check costs `O(n)` worst case. Processing-rate search costs `O(n log(max(piles) + 1))`; shipping search costs `O(n log(sum(weights) + 1))`. The bounds include preprocessing, and the companion rejects negative budgets and nonpositive elements. Do not silently assign these algorithms a business interpretation in which packages can be reordered or split: that changes the feasibility problem.

## Structured arrays require different invariants

### Rotated sorted arrays

An ascending array rotated at a pivot has two ascending runs. With distinct values, comparing the midpoint with an endpoint identifies a sorted half. Test whether the target lies within that half’s value range; retain it if so, otherwise retain the opposite half. The candidate interval contains every remaining possible occurrence and shrinks by a constant factor, so search takes logarithmic probes.

Duplicates can hide which half is sorted. In `[1, 0, 1, 1, 1]`, equal endpoints and midpoint do not reveal the location of `0`. The duplicate-aware implementation shrinks both endpoints when all three values agree and the midpoint is not the target. That is safe because the discarded endpoint values also differ from the target, but repeated ambiguity can reduce the worst case to linear time. A distinct-key algorithm does not become duplicate-safe merely because it works on a few repeated values.

To find the minimum, compare the midpoint with the right endpoint. A larger midpoint puts the minimum strictly to the right; a smaller one permits retaining the midpoint and the left region. Equality permits removing one rightmost duplicate. The result is a minimum value, not necessarily a uniquely identifiable original pivot.

### Peaks need an existence argument

A weak peak is at least as large as each existing neighbor. Every nonempty finite array has one; an endpoint can qualify. Compare `a[mid]` with `a[mid + 1]`. An uphill edge guarantees some weak peak to the right, while a flat or downhill edge permits retaining the left region through `mid`. The search maintains the existence of a peak in the retained region.

This proof does not require the whole array to be unimodal. `[1, 4, 2, 5, 3]` has several peaks, and its slope signs change repeatedly. Consequently this is not simply a first-true search over one globally monotone slope predicate. A weak peak also need not be the global maximum.

A strict peak uses `>` instead of `>=`. Adjacent unequal values make a weak peak strict; a flat array such as `[2, 2]` has no strict peak. State which definition the caller needs. [MIT’s introductory peak-finding notes](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/c32185c7158955425455159a8455298b_MIT6_006F11_lec01.pdf) develop the divide-and-conquer existence argument.

### Matrix order is a precondition

A rectangular matrix whose row-major flattened sequence is nondecreasing can be searched through virtual indices. For `c` columns, index `i` maps to row `i / c` and column `i % c`. The flattened array need not be allocated.

Rows and columns being individually sorted is weaker. `[[1, 4], [2, 5]]` has sorted rows and columns, but its row-major order is `[1, 4, 2, 5]`, so flat binary search is invalid. A staircase search from the top right instead eliminates a row or column and takes `O(rows + columns)` under that different contract.

The companion `MatrixIndex` copies and validates a rectangular globally ordered matrix once. Construction takes linear time and storage. Subsequent membership queries take logarithmic probes. This separates validation cost from query cost and prevents caller mutation from invalidating the index. Ragged rows are rejected, and an empty matrix has no matches. Kotlin multiplies dimensions as `Long` before computing the total; casting an already-overflowed `Int` product would be too late.

```python
from searching_models import MatrixIndex, rotated_any, rotated_min, weak_peak

assert rotated_any([4, 5, 6, 1, 2, 3], 2) == 4
assert rotated_any([1, 0, 1, 1, 1], 0, allow_duplicates=True) == 1
assert rotated_min([2, 2, 0, 1, 2]) == 0
values = [1, 4, 2, 5, 3]
i = weak_peak(values)
assert (i == 0 or values[i] >= values[i - 1])
assert (i + 1 == len(values) or values[i] >= values[i + 1])
assert MatrixIndex([[1, 2], [5, 8]]).contains(5)
try:
    MatrixIndex([[1, 4], [2, 5]])
except ValueError:
    pass
else:
    raise AssertionError("row/column order is insufficient")
```

## Other probe strategies

**Exponential search** first brackets a boundary by probing positions near `1, 2, 4, 8, ...`, then binary-searches the bracket. On a finite sorted array, guard doubling and cap the bracket at its end. If the lower-bound index is `i`, this needs `O(log(i + 1))` probes, with constant work for an answer at the front. For an unknown-length reader, define how end-of-input is reported. A truly unbounded stream with neither a target nor an eventual true predicate gives no general termination guarantee.

**Interpolation search** estimates a numeric key’s position using its distance between endpoint values. The estimate is `lo + (x - a[lo]) * (hi - lo) / (a[hi] - a[lo])`. Check that the target lies within the endpoint range, and handle equal endpoint values before dividing. The Kotlin companion widens the differences and product for its `Int` key/index domain; its bound does not automatically extend to arbitrary `Long` keys.

Interpolation can take linear time on skewed keys. Its often-quoted `O(log log n)` average behavior assumes an appropriate uniform-distribution model, as summarized by [NIST’s algorithm dictionary](https://xlinux.nist.gov/dads/HTML/interpolationSearch.html). Choosing it requires evidence about the actual distribution and probe cost, rather than a better-looking asymptotic label alone.

**Fibonacci search** uses Fibonacci-sized regions to organize comparisons. It remains a logarithmic ordered-search variant under the usual random-access comparison model; avoiding division does not establish a universal performance advantage on modern hardware. **Ternary membership search** splits an ordered region into thirds but spends more comparisons per iteration. Ternary optimization on a unimodal objective solves a different problem; neither unimodality nor monotone feasibility follows automatically from “find the best value.”

| Method | Worst-case probes or comparisons | Qualification |
| --- | --- | --- |
| Linear scan | `O(n)` | First matching arrival position without an index |
| Binary boundaries | `O(log(n + 1))` | Ordered partition and cheap random access |
| Exponential bracketing | `O(log(i + 1))` | Finite ordered array; `i` is the boundary index |
| Interpolation | `O(n)` | Distribution-dependent expected improvements |
| Distinct rotated search | `O(log(n + 1))` | Duplicate ambiguity can restore `O(n)` |
| Weak peak | `O(log(n + 1))` | Existence invariant, not global sortedness |

## Library contracts and application choices

[Kotlin `binarySearch`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/binary-search.html) and [Java `Arrays.binarySearch`](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Arrays.html) return a matching index when present and a negative encoding `-insertionPoint - 1` when absent. Decode a negative result as `-(result + 1)`. Neither promises the first matching duplicate. Search the same ordering and subrange used to build the index.

```kotlin
import searchings.*

fun main() {
    val a = intArrayOf(1, 2, 5, 5, 5, 8)
    check(lowerBound(a, 5) == 2 && upperBound(a, 5) == 5)
    check(firstMatch(a, 5) == 2 && lastMatch(a, 5) == 4)
    val miss = a.binarySearch(4)
    check(miss < 0 && -(miss + 1) == 2)
    check(a.binarySearch(5) in 2..4)
}
```

Java’s [list-search documentation](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Collections.html#binarySearch(java.util.List,T)) distinguishes logarithmic comparisons from linear link traversal for large sequential-access lists. Repeated midpoint indexing into a linked list can be still more expensive. Choose arrays or a suitable ordered tree when navigation cost matters. The following Java main verifies the observable duplicate and miss contracts without assuming a particular duplicate position.

```java
import java.util.Arrays;

public class SearchingExample {
    public static void main(String[] args) {
        int[] values = {1, 2, 5, 5, 5, 8};
        int miss = Arrays.binarySearch(values, 4);
        int hit = Arrays.binarySearch(values, 5);
        if (miss >= 0 || -(miss + 1) != 2 || hit < 2 || hit > 4)
            throw new AssertionError("binary-search contract");
    }
}
```

Python `bisect_left(records, key, key=extract)` applies `extract` to stored records, not to the already-extracted probe key. In contrast, `insort` extracts the new record’s key during its search and then inserts the record itself. Cache expensive keys or build a parallel key index when repeated queries justify it. Search is logarithmic, but inserting into a Python list still shifts a linear suffix. The module does not promise thread-safe operations on a shared mutating sequence.

```kotlin
import searchings.*

fun main() {
    check(minRate(intArrayOf(3, 6, 7, 11), 8L) == 4)
    check(minCapacity(intArrayOf(3, 4), 1L) == 7L)
    check(rotatedAny(intArrayOf(1, 0, 1, 1, 1), 0, true) == 1)
    check(MatrixIndex(arrayOf(intArrayOf(1, 2), intArrayOf(5, 8))).contains(5))
    check(matrixCoordinate(9_999_999_999L, 100_000, 100_000) == Pair(99_999, 99_999))
}
```

Database B-tree indexes apply ordered elimination across pages; hash indexes target equality and have different range capabilities. Prefix bounds connect searching to [[tries]] and text indexes. Parametric search composes with [[greedy-algorithms]], [[dynamic-programming]] and [[graph-algorithms]] only after a correct feasibility oracle has been established. A learning rate or a model-quality metric is not automatically a monotone answer space.

[Git bisect](https://git-scm.com/docs/git-bisect) uses good/bad classifications to narrow revision history. Commit history is a graph, and skipped or untestable commits can leave ambiguity. A useful regression test must be reproducible and consistent with the good/bad boundary being sought; an intermittent failure or a bug introduced, fixed and reintroduced can defeat a simple monotone interpretation.

## Practice and deeper study

Begin by tracing lower and upper boundaries for an empty sequence, a singleton, an absent target before and after the sequence, and several equal keys. Explain why every branch preserves the invariant. Then implement first and last occurrence from boundaries and handle absence explicitly.

Next derive the processing-rate and shipping predicates independently. Enumerate small candidate answers to confirm both the monotonicity argument and the reported optimum. Construct an impossible input and verify that it reports infeasibility. For rotated arrays, explain the duplicate counterexample before adding the ambiguity branch. For peaks, distinguish finding any local peak from finding the largest value.

The [executable checks](../examples/check_searching.py) compare small exhaustive cases with linear scans, Python bisect, direct feasibility enumeration and independent matrix references. They also exercise signed midpoint extremes, virtual large indices, actual Kotlin/Java library behavior and the published code blocks. Run `python3 100-foundations/cs-fundamentals/examples/check_searching.py` from the vault root. Kotlin and Java snippets use the companion module and the locally available cached compiler; source contracts reviewed against current documentation remain distinct from the actual JVM 17 execution.

For mathematical and implementation depth, Donald Knuth’s *The Art of Computer Programming*, volume 3, treats sorting and searching systematically; [his author page](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) identifies the editions. Jon Bentley’s *Programming Pearls* develops invariant-based program construction. Bentley and Andrew Chi-Chih Yao’s 1976 paper *An Almost Optimal Algorithm for Unbounded Searching* is a historical research reference; [its bibliographic record](https://api.crossref.org/works?query.title=An%20almost%20optimal%20algorithm%20for%20unbounded%20searching&rows=1) establishes identity rather than substituting for reading the paper. Continue with [[graphs]] to understand the representations that graph-search feasibility checks traverse.
