---
title: "Monotonic Stack Pattern"
created: 2025-12-29
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - stack-data-structure
  - monotonic-property
  - amortized-analysis
  - next-greater-smaller
  - contribution-technique
prerequisites:
  - "[[stacks-queues]]"
  - "[[arrays-strings]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[sliding-window-pattern]]"
  - "[[two-pointers-pattern]]"
reading_time: 50
---

# Monotonic Stack Pattern

A monotonic stack retains an ordered set of positions or summaries because some candidates become permanently irrelevant, and its correctness proof must justify every permanent removal. Sometimes the arriving value answers that entry’s pending query; sometimes it replaces a worse future candidate; sometimes it closes a geometric span whose area can now be computed.

Start with [[stacks-queues]], [[arrays-strings]] and [[big-o-complexity]]. [[sliding-window-pattern]] supplies the related distinction between dominance and expiration. This chapter develops nearest neighbours, temperature distances, histogram rectangles, water layers and online spans, then connects duplicate ownership to contribution sums and Cartesian trees.

## Two directions give a pop different meanings

For each position in `[2,1,2,4,3]`, the next strictly greater position is `[3,2,3,None,None]`; the corresponding values are `[4,2,4,None,None]`. “Next” means the nearest qualifying position to the right, rather than the largest value anywhere to the right. A positional answer also permits distances and distinguishes absence from an actual value of -1.

In a left-to-right scan, the stack contains positions still waiting for an answer. When value `x` arrives, pop waiting positions with values strictly smaller than `x` and assign the current index to them. Each popped position had no qualifying intervening value, or it would already have been resolved; the arriving position is therefore its first strictly greater successor.

In a right-to-left scan, the stack instead contains future candidates. Pop candidates whose values are at most the current value before querying the top. Such a candidate cannot answer the current query, and the current position is closer and at least as useful for every still-unprocessed position on the left. The two removal proofs differ because one pop answers a waiting query whereas the other discards a candidate, so their inequalities cannot be interchanged.

```mermaid
flowchart LR
  A["Input 2,1,2,4,3; arriving index 3 has value 4"] --> B["Forward waiting stack: indices [0,2], values [2,2]"]
  B --> C["Pop index 2 then 0; both get next-greater index 3"]
  D["Reverse candidate scan of 2,2,3"] --> E["For index 0, discard equal candidate index 1"]
  E --> F["Nearest strictly greater candidate is index 2, value 3"]
```

Forward strict-greater resolution leaves values nonincreasing from bottom to top because equal waiting values are retained, whereas reverse candidate search keeps values strictly decreasing after discarding equal candidates. Both are correct because each answers its query under a different stack role.

| Requested neighbour relation | Candidate scan: discard top when | Forward next-neighbour resolution: pop waiting value when |
|---|---|---|
| Strictly greater `>` | `top <= current` | `waiting < current` |
| Greater or equal `>=` | `top < current` | `waiting <= current` |
| Strictly smaller `<` | `top >= current` | `waiting > current` |
| Smaller or equal `<=` | `top > current` | `waiting >= current` |

For candidate scans, traverse right-to-left for next neighbours and left-to-right for previous neighbours. Query after eliminating failures and before pushing the current position, which excludes self-matching. The table does not say that a previous query is impossible with another scan/role design; it describes these specific invariants. The authored [USACO stack lesson](https://usaco.guide/gold/stacks) develops nearest-smaller scanning.

The original visibility example mixed directions: in heights `[160,150,180,155]`, the next greater value for 150 is 180 on its right, while 160 is its previous greater value. A view or skyline metaphor needs an explicit direction and blocking rule before it becomes an algorithm. Keeping indices avoids confusing an entry’s position with its height.

Run the Python examples from `100-foundations/cs-fundamentals/examples/`.

```python
from monotonic_stack_models import neighbours, forward_greater, circular_greater, daily_temperatures

assert neighbours([2,1,2,4,3]) == [3,2,3,None,None]
assert forward_greater([2,1,2,4,3]) == neighbours([2,1,2,4,3])
assert neighbours([2,2,3]) == [2,2,None]
assert neighbours([2,2,3], relation=">=") == [1,2,None]
assert neighbours([-2,-1]) == [1,None]
assert circular_greater([1,2,1]) == [1,None,1]
assert daily_temperatures([23,24,22,25,21,20,26]) == [1,2,1,3,2,1,0]
```

Daily Temperatures converts a strictly greater future index into a positive distance and uses zero when no warmer observation exists in the supplied sequence. The original eight-day example `[73,74,75,71,69,72,76,73]` returns `[1,1,4,2,1,1,0,0]`. Equal temperatures do not count as warmer, and observations need not represent consecutive calendar days.

For a circular query, scan the positions twice but push each original position only on the first pass. The second pass resolves candidates across the end boundary. A strict comparison cannot choose the same position as its own answer; empty input needs no modulo operation. Using two passes also avoids forming an overflowing native `2*n` loop bound.

## Why a long pop burst does not make the batch quadratic

Every original index is pushed once and popped at most once in the ordinary scans. Unresolved entries may remain at the end, so “every entry is popped exactly once” is false. The total number of stack mutations is at most `2n`, while output allocation, predicate checks and validation add their own linear work.

A potential argument makes the cost unit explicit. If an arrival performs `k` pops and one push, its mutation cost is `k+1` and the potential `stack.size` changes by `1-k`. The amortized mutation charge is therefore 2. One arrival can still take linear time, and a decreasing price sequence can retain every past entry; amortized constant update work is not a worst-case latency or bounded-memory guarantee.

Python’s [list-as-stack documentation](https://docs.python.org/3/tutorial/datastructures.html) uses append/pop at the end. The native Kotlin examples likewise use the last end as the top through [ArrayDeque operations](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/-array-deque/). Java’s [Deque interface](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Deque.html) also supports a head-based push/pop convention. Choose matching end operations rather than mixing those conventions or assuming Java method names exist on Kotlin’s deque.

## Histogram rectangles need completed boundaries

For unit-width bars `[2,1,5,6,2,3]`, the maximum rectangle has height 5 across positions 2 and 3, giving area 10. Its half-open span is `[2,4)`. Height 6 limits a narrower rectangle, and the lower bar at position 4 closes both pending high candidates.

```mermaid
flowchart LR
  A["Bars [2,1,5,6,2,3]"] --> B["At right index 4, incoming height 2 closes height 6 at index 3"]
  B --> C["Then pop height 5 at index 2; remaining top is index 1"]
  C --> D["Left = 1 + 1; right = 4; width 2; area 5 × 2 = 10"]
```

Maintain indices with nondecreasing heights. When a lower bar arrives, pop a pending bar; the current index is its right limit and the new stack top determines the left limit. Compute width `right-leftBarrier-1`. The example implementation then explicitly drains real indices at end-of-input, so it never needs to push or dereference a virtual array position.

With equal heights retained, a left barrier after one pop may be equal rather than strictly smaller. In `[2,2,1]`, the later height-two bar first receives a narrower interval; the earlier equal bar subsequently receives the full plateau width. This suffices for the maximum objective, although it is not a proof that every popped bar immediately receives its widest possible interval.

A zero sentinel with strict popping can also be correct on nonnegative heights. It flushes positive bars but may leave zero bars, which cannot improve the area and therefore do not establish an incorrect maximum. Explicit draining merely makes completion and index validity easier to inspect.

The Python rectangle result carries area, height, original anchor and the exact half-open span. Check that all covered bars reach the proposed height and that `area = height * width`. Empty or all-zero input returns the zero-area empty certificate. Native multiplication widens before computing the product; two maximum `Int` bars have area 4,294,967,294, not an overflowing `Int` result. [Kotlin numeric semantics](https://kotlinlang.org/docs/numbers.html) explain the intermediate-expression issue.

```python
from monotonic_stack_models import Rectangle, histogram_rectangle, trap_layers

assert histogram_rectangle([2,1,5,6,2,3]) == Rectangle(10,2,4,5,2)
assert histogram_rectangle([2,2]).area == 4
assert histogram_rectangle([0,0]).area == 0
assert trap_layers([0,1,0,2,1,0,1,3,2,1,2,1]) == 6
```

A divide-and-conquer histogram method also needs its minimum-query cost stated. Scanning each interval for its minimum gives quadratic worst-case work on an unbalanced split. A range-minimum structure changes that recurrence; it does not make every divide-and-conquer implementation automatically `O(n log n)`. The stack computes the required boundary structure directly in linear total transitions.

## Water is accumulated in layers, not as histogram rectangles

For trapped water, keep a nonincreasing stack of wall indices. An arriving higher wall pops a basin bottom; the remaining top supplies a left wall. If no left wall remains, that pop encloses no water. Otherwise the new layer has width `right-left-1` and depth `min(leftHeight,rightHeight)-bottomHeight`.

```mermaid
flowchart LR
  A["Heights 3,1,2: right wall 2 closes bottom 1"] --> B["Layer: width 1 × depth 1 = 1"]
  B --> C["Append height 3: close the height-2 candidate"]
  C --> D["New layer: width 2 × depth 1 = 2; total 3"]
```

These layers occupy different vertical bands, which is why a wider later layer does not recount the lower water already added. The original twelve-bar example totals 6. [[two-pointers-pattern]] computes the same quantity by finalizing column heights with constant auxiliary state; this stack variant uses linear candidate storage. The Java implementation preserves the original layer method and widens both width/depth arithmetic and the accumulated total.

![[../figures/monotonic-water-layers.png]]

The lower blue cell remains after the fourth wall arrives, while the upper teal band adds two cells over different columns; it therefore adds area 2 without counting the original cell twice.

## Online stock spans compress past observations

A stock span counts the consecutive suffix of observations whose values are at most the current value, including the current observation. It describes the supplied history rather than forecasting a price or return. For `[100,80,60,70,60,75,85]`, the spans are `[1,1,1,2,1,4,6]`.

Store decreasing `(price,span)` summaries. When the next price is no smaller than the top price, absorb that top’s entire span. The summaries partition the processed history into contiguous blocks; their span weights sum to the number of observations. Equal values must merge for this at-most relation even though equal temperatures do not satisfy strictly warmer queries.

```mermaid
flowchart LR
  A["Before 85: [(100,1),(80,1),(75,4)]"] --> B["Start current span at 1; absorb (75,4) and (80,1)"]
  B --> C["Stop at price 100; current span = 1 + 4 + 1 = 6"]
  C --> D["After: [(100,1),(85,6)]; weights still partition all 7 observations"]
```

Here is a complete Python program retaining the original stateful API. Validation occurs before mutation, and its counters expose the aggregate push/pop argument.

```python
def integer(value):
    if type(value) is not int: raise ValueError("exact integer required")
    return value


class StockSpanner:
    def __init__(self):self.stack=[];self.seen=0;self.total_pops=0;self.last_pops=0
    def next(self,price):
        integer(price)
        span=1;pops=0
        while self.stack and self.stack[-1][0]<=price:
            span+=self.stack.pop()[1];pops+=1
        self.stack.append((price,span));self.seen+=1;self.last_pops=pops;self.total_pops+=pops
        return span

prices = [100,80,60,70,60,75,85]
stock = StockSpanner()
assert [stock.next(value) for value in prices] == [1,1,1,2,1,4,6]
assert stock.stack == [(100,1),(85,6)]
assert stock.total_pops <= stock.seen
```

This update can answer immediately because it asks about the past. A next-greater query asks about the future and may remain unresolved until a later arrival or end-of-stream. A batch histogram also needs completion of pending bars; an increasing prefix does not automatically give an online maximum just because no pops have occurred yet.

## Contributions require one owner for equal minima

To sum all subarray minima, assign each interval to one occurrence of its minimum. The contribution of index `i` is `a[i] * (i-L) * (R-i)`, where `L` and `R` are blocking indices. The factors are distances, not the boundary indices themselves.

For rightmost-minimum ownership, use a strictly smaller blocker on the left and a smaller-or-equal blocker on the right, so equal minima may occur to the owner’s left but not to its right. On `[2,2]`, index 0 owns only its singleton, while index 1 owns its singleton and the full interval. The total is 6.

```mermaid
flowchart LR
  A["Values [2,2]: three nonempty intervals"] --> B["Rightmost ownership: index 0 gets 1 interval; index 1 gets 2"]
  B --> C["2 × 1 + 2 × 2 = 6"]
  A --> D["Strict blockers on both sides let both indices claim the full interval"]
  D --> E["Incorrect total 8; duplicate ownership counted twice"]
```

Using non-strict blockers on both sides can instead leave an interval unclaimed. The symmetric alternative, previous smaller-or-equal and next strictly smaller, assigns leftmost ownership and is equally valid if used consistently. Duplicate overlap is harmless when taking a maximum over histogram candidates, but it is wrong when adding ownership contributions.

The lab returns exact signed integer totals. If a problem requests a modulus, apply that contract to the sum; reducing values before order comparisons would change the minima. Sum of subarray maxima uses the dual relation, and the difference between maximum and minimum contributions gives the sum of subarray ranges.

```python
from monotonic_stack_models import minimum_contributions, sum_subarray_minima, cartesian_tree, tree_rmq

assert [c.count for c in minimum_contributions([2,2])] == [1,2]
assert sum_subarray_minima([2,2]) == 6
assert sum_subarray_minima([-1,-1]) == -3
values = [2,1,5,6,2,3]
tree = cartesian_tree(values)
assert tree_rmq(tree,2,5) == 4  # inclusive query: minimum over positions 2..5
```

## Cartesian trees connect the scan to range queries

A minimum Cartesian tree keeps the original position order in an inorder traversal and obeys a min-heap order by value. The lab breaks equal-value ties by `(value,index)`, so its root choice prefers the leftmost minimum. This is a separate tie contract from the rightmost contribution ownership above.

```mermaid
flowchart TB
  N1["Index 1: value 1"] --> N0["Index 0: value 2"]
  N1 --> N4["Index 4: value 2"]
  N4 --> N2["Index 2: value 5"]
  N4 --> N5["Index 5: value 3"]
  N2 --> N3["Index 3: value 6"]
```

Build it with a stack of the current rightmost path. A new lower-priority node pops the suffix it will adopt as its left subtree; the remaining top, if any, becomes its parent and receives it as a right child. Each node is pushed and popped at most once. The [authored RMQ-to-LCA explanation](https://cp-algorithms.com/graph/rmq_linear.html) develops this connection.

The lowest common ancestor of the endpoint positions identifies a range minimum. The lab’s reference query walks parent chains and can take linear time, since the Cartesian tree need not be balanced. Faster RMQ needs additional preprocessing, such as a suitable LCA structure or [[sparse-table]]; dynamic value updates require a different maintenance contract, as in [[segment-tree]]. A linear tree construction is not by itself a constant-time query engine.

## Complete native programs and further study

The Kotlin program preserves the original next-greater, temperature and histogram families. Its primary neighbour result is an index, with -1 as an impossible index; the legacy value adapter preserves the old -1 output convention and its ambiguity when -1 is a real value. Save it as `MonotonicStacks.kt`, compile with `kotlinc MonotonicStacks.kt -include-runtime -d monotonic.jar`, and run `java -jar monotonic.jar`.

```kotlin
package monotonicstacks

// Every stack uses its last end as the top. Arrays stay stable during scans.
fun nextGreaterIndices(a: IntArray, orEqual: Boolean = false): IntArray {
    val result = IntArray(a.size) { -1 }
    val stack = ArrayDeque<Int>()
    for (i in a.lastIndex downTo 0) {
        while (stack.isNotEmpty()) {
            val top = stack.last()
            val failsRelation = if (orEqual) a[top] < a[i] else a[top] <= a[i]
            if (!failsRelation) break
            stack.removeLast()
        }
        if (stack.isNotEmpty()) result[i] = stack.last()
        stack.addLast(i)
    }
    return result
}

// This legacy value adapter cannot distinguish a real -1 from absence.
fun nextGreaterElement(a: IntArray): IntArray =
    nextGreaterIndices(a).map { if (it < 0) -1 else a[it] }.toIntArray()

fun nextGreaterForward(a: IntArray): IntArray {
    val result = IntArray(a.size) { -1 }
    val stack = ArrayDeque<Int>()
    for (i in a.indices) {
        while (stack.isNotEmpty() && a[stack.last()] < a[i]) {
            result[stack.removeLast()] = i
        }
        stack.addLast(i)
    }
    return result
}

fun dailyTemperatures(a: IntArray): IntArray =
    nextGreaterForward(a).mapIndexed { i, j -> if (j < 0) 0 else j - i }.toIntArray()

fun largestRectangleArea(a: IntArray): Long {
    require(a.all { it >= 0 })
    val stack = ArrayDeque<Int>()
    var best = 0L
    fun finish(right: Int) {
        val anchor = stack.removeLast()
        val left = if (stack.isEmpty()) 0 else stack.last() + 1
        best = maxOf(best, a[anchor].toLong() * (right - left).toLong())
    }
    for (i in a.indices) {
        while (stack.isNotEmpty() && a[stack.last()] > a[i]) finish(i)
        stack.addLast(i)
    }
    // Real indices only: end of input closes every remaining candidate.
    while (stack.isNotEmpty()) finish(a.size)
    return best
}

fun main() {
    val a = intArrayOf(2, 1, 2, 4, 3)
    check(nextGreaterIndices(a).contentEquals(intArrayOf(3, 2, 3, -1, -1)))
    check(nextGreaterElement(a).contentEquals(intArrayOf(4, 2, 4, -1, -1)))
    check(nextGreaterForward(a).contentEquals(nextGreaterIndices(a)))
    val temperatures = intArrayOf(73, 74, 75, 71, 69, 72, 76, 73)
    check(dailyTemperatures(temperatures).contentEquals(intArrayOf(1, 1, 4, 2, 1, 1, 0, 0)))
    check(largestRectangleArea(intArrayOf(2, 1, 5, 6, 2, 3)) == 10L)
    check(largestRectangleArea(intArrayOf(2, 2)) == 4L)
    check(largestRectangleArea(intArrayOf(Int.MAX_VALUE, Int.MAX_VALUE)) == 4294967294L)
    check(nextGreaterIndices(intArrayOf(2, 2), true).contentEquals(intArrayOf(1, -1)))
    println("8 Kotlin monotonic-stack main assertions passed")
}
```

For the Java layer implementation, save `MonotonicWater.java`, compile with `javac -d out MonotonicWater.java`, then invoke `java -cp out monotonicstacks.MonotonicWater`.

```java
package monotonicstacks;

import java.util.ArrayDeque;

public final class MonotonicWater {
    private MonotonicWater() { }

    public static long trap(int[] heights) {
        for (int height : heights) {
            if (height < 0) throw new IllegalArgumentException("nonnegative heights required");
        }
        ArrayDeque<Integer> stack = new ArrayDeque<>();
        long water = 0;
        for (int right = 0; right < heights.length; right++) {
            while (!stack.isEmpty() && heights[stack.peekLast()] < heights[right]) {
                int bottom = stack.removeLast();
                if (stack.isEmpty()) break;
                int left = stack.peekLast();
                long width = (long) right - left - 1;
                long depth = (long) Math.min(heights[left], heights[right]) - heights[bottom];
                water += width * depth;
            }
            stack.addLast(right);
        }
        return water;
    }

    public static void main(String[] args) {
        if (trap(new int[]{0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1}) != 6L) {
            throw new AssertionError();
        }
        if (trap(new int[]{Integer.MAX_VALUE, 0, 0, Integer.MAX_VALUE}) != 4294967294L) {
            throw new AssertionError();
        }
        if (trap(new int[0]) != 0L) throw new AssertionError();
        boolean rejected = false;
        try { trap(new int[]{-1}); }
        catch (IllegalArgumentException error) { rejected = true; }
        if (!rejected) throw new AssertionError();
        System.out.println("4 Java monotonic-water main assertions passed");
    }
}
```

The Python read-only functions snapshot and validate their integer input, so include that linear storage alongside result arrays and candidate stacks. Diagnostic stack snapshots may add quadratic storage on a worst-case stack, while the ordinary scans retain only linear state. Integer comparison and multiplication costs also depend on bit length for arbitrary Python integers.

For repeated mutable range queries, nearest-neighbour preprocessing is not a substitute for a maintained range-query structure. For fixed-window maxima, a deque additionally expires old positions from its front while discarding dominated candidates from its back, so a stack that only removes from its top cannot implement both duties. The [minimum queue construction](https://cp-algorithms.com/data_structures/stack_queue_modification.html) explains why both ends matter when candidates can expire. [[sliding-window-pattern]] covers that expiration contract, whereas [[divide-and-conquer]] explains alternative recurrences and their query assumptions.

Thomas Cormen’s [book and errata routes](https://www.cs.dartmouth.edu/~thc/) and Steven Skiena’s [Algorithm Design Manual site](https://www.algorist.com/) identify books behind amortized analysis and algorithm design; they are catalogue routes, and their presence here does not claim a full-book review. Practise nearest greater (496), warmer distances (739), circular greater (503), histogram area (84), water (42), online span (901) and minimum contributions (907), then return to [[patterns-overview|the pattern map]]. The original [template discussion](https://leetcode.com/discuss/post/2347639/a-comprehensive-guide-and-template-for-m-irii/) is a navigation aid, not a scan-independent correctness rule.

> [!question]- What does this pop mean?
> A forward waiting-stack pop answers the popped position, whereas a reverse candidate pop discards a dominated future answer; a histogram pop instead closes a rectangle candidate. Explain the equality rule and what remains unresolved before choosing the loop.

The complete [[../examples/monotonic_stack_models.py|Python model]] provides all eight nearest-neighbour relations, exact certificates and the Cartesian reference. Run `python3 check_monotonic_stacks.py` from the examples directory for the chapter programs, models and native checks. Study [[fast-slow-pointers-pattern]] next to compare a different invariant-driven family with these ordered-candidate scans.
