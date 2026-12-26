---
title: Divide and Conquer from Partition to Proof
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
prerequisites:
  - "[[recursion-fundamentals]]"
  - "[[big-o-complexity]]"
teaches:
  - decomposition-and-combination-invariants
  - stable-merge-and-cross-inversion-counting
  - three-way-partition-and-stack-bounds
  - recurrence-cost-models
  - exact-karatsuba-and-closest-pair
  - static-merge-sort-trees
related:
  - "[[sorting-algorithms]]"
  - "[[binary-search-pattern]]"
  - "[[dp-optimization]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
reading_time: 42
---

# Divide and Conquer from Partition to Proof

Divide and conquer solves a problem by decomposing it into smaller problems of a related form, solving those parts, and combining their answers. The useful question is not merely whether a function calls itself. It is **what each smaller result guarantees, and how the combination establishes the original contract**.

Merge sort asks each half to return a sorted sequence, then merges the sequences. Quicksort first partitions values into ordered regions, then sorts the unresolved regions. Closest-pair geometry needs more than the two answers from its halves: a better pair can cross the split. The combine step must account for that possibility without checking every pair again.

Begin with [[recursion-fundamentals]] and [[big-o-complexity]]. The [Kotlin module](../examples/DivideAlgorithms.kt) and [Python models](../examples/divide_models.py) provide complete implementations. Public interval APIs use zero-based half-open ranges `[left,right)`, with validated endpoints. Algorithms that require sorted input or a consistent comparator state that precondition explicitly.

## What must a decomposition preserve?

For an interval of length at least two, choose `middle=left+(right-left)//2`. The children `[left,middle)` and `[middle,right)` cover it exactly, do not overlap, and are both shorter. Empty and singleton intervals stop immediately. A safe midpoint expression only helps after the endpoints and their difference are valid in the chosen index domain.

A different inclusive convention can also work. The error is not the presence of `middle` in an expression; it is a gap, duplicated work, or a child that fails to shrink under that convention. For example, `[left,middle]` and `[middle,right]` overlap, and one child may equal the original two-element interval.

The [MIT divide-and-conquer notes](https://ocw.mit.edu/courses/6-046j-design-and-analysis-of-algorithms-spring-2015/7463c413c944ed72b46a3c3d02b49448_MIT6_046JS15_lec02.pdf) illustrate both decomposition and the importance of the merge operation. Their convex-hull example contrasts a quadratic merge with a linear merge: divide and conquer can still produce a useful algorithm when combination is expensive, but the actual combination cost determines the recurrence.

### A tournament is not an improvement over every baseline

A knockout tournament among `n` candidates uses `n-1` comparisons to find a maximum, assuming comparisons define a consistent ordering. Every nonwinner must lose at least once. A sequential maximum scan also uses `n-1` comparisons. Comparing the tournament only with an unnecessary all-pairs round robin exaggerates the benefit.

The balanced tournament changes dependency depth and supports related selection tasks; it does not reduce comparison work below the linear scan. Similarly, logarithmic work per path is not the same as logarithmic work over an entire branching recursion tree. Always name the baseline and the resource being improved.

## Stable merge sort makes the combine invariant visible

Suppose the two halves are already sorted. Keep a pointer to the next unused value in each half. The smaller candidate is the smallest value not yet emitted, because every later value in either half is at least its current candidate. After emitting the smaller candidate, advance its pointer to expose the next candidate. When one half ends, append the other half’s remaining suffix.

Take the left candidate when keys compare equal. That tie rule preserves the original relative order of equal-key elements across the split; combined with stable child results, it makes the sort stable. The comparator must define a consistent ordering. A changing or contradictory callback invalidates the invariant.

```mermaid
block-beta
    columns 4
    Input["[4,2,3,1]"]:4
    Left["[4,2]"]:2 Right["[3,1]"]:2
    A["[4]"] B["[2]"] C["[3]"] D["[1]"]
    SortedLeft["Merge to [2,4]"]:2 SortedRight["Merge to [1,3]"]:2
    Output["Merge to [1,2,3,4]"]:4
```

The implementations copy the outer input once and reuse one scratch buffer. They read from the current array and write a merge into scratch before copying it back, so an early output cannot overwrite an unread input candidate. This ordinary array merge sort uses linear auxiliary element storage and logarithmic recursive control depth; specialized in-place merge algorithms have different tradeoffs.

```kotlin
import divides.mergeSort

fun main() {
    val records = listOf(2 to "a", 1 to "b", 2 to "c", 1 to "d")
    val result = mergeSort(records, compareBy { it.first })
    check(result.values == listOf(1 to "b", 1 to "d", 2 to "a", 2 to "c"))
    check(records.first() == 2 to "a")
    check(mergeSort(listOf(3, 1, 2, 1), naturalOrder()).inversions == 4L)
}
```

An inversion is a pair of positions `i<j` whose keys are strictly decreasing. When the right candidate is smaller than the left candidate, it is also smaller than **every remaining left value**; add the number of remaining left candidates. Equal keys add no inversions. Child counts cover pairs contained in a half, and this merge count covers cross-half pairs exactly once.

For `[3,4,1,2]`, both halves individually have zero inversions, yet four pairs cross the split. Returning only child counts misses all four. A descending sequence of 100,000 values has `4,999,950,000` inversions, so the native counter uses `Long`. [Princeton’s merge-sort treatment](https://algs4.cs.princeton.edu/22mergesort/) develops the sorted-half merge and its comparison bounds.

```python
from divide_models import merge_sort

values = [3, 4, 1, 2]
sorted_values, inversions = merge_sort(values)
assert sorted_values == [1, 2, 3, 4]
assert inversions == 4
assert values == [3, 4, 1, 2]
```

## Quicksort establishes order before recursing

Partition around a pivot into three regions: values smaller than it, values equal to it, and values larger than it. Only the first and third regions still need sorting. The equal region is already complete, so repeated keys do not keep returning as a nearly unchanged subproblem.

During the three-way partition, maintain four regions: `[left,low)` is smaller, `[low,scan)` is equal, `[scan,high)` is unclassified, and `[high,right)` is larger. A larger encountered value swaps with the final unclassified position; inspect the swapped-in value before advancing `scan`. Advancing immediately would skip an unknown value.

```mermaid
block-beta
    columns 4
    Header["Partition loop invariant"]:4
    Less["[left,low): less"] Equal["[low,scan): equal"] Unknown["[scan,high): unknown"] Greater["[high,right): greater"]
    Progress["Each step shrinks the unknown interval"]:4
    Finish["At completion, recurse only outside the equal block"]:4
```

Choosing a random pivot supports an expected-time analysis under an explicit randomness model. It does not remove every bad execution. A two-way partition that sends all equal keys to the same side can still take quadratic work on equal data, regardless of which equal occurrence is selected. [Princeton’s quicksort discussion](https://algs4.cs.princeton.edu/23quicksort/) treats randomization, partition variants and equal-key behavior separately.

The supplied sort recursively processes the smaller unresolved side and iterates over the larger side. Thus each nested recursive call has at most half as many unresolved elements as its parent, bounding control depth logarithmically even if partition work becomes quadratic. The public wrapper copies its input; the partition itself rearranges that copy in place. The sort is not stable.

```python
from divide_models import quick_sort, lower_bound

assert quick_sort([3, 1, 2, 1])[0] == [1, 1, 2, 3]
result, stats = quick_sort([7] * 1000)
assert result == [7] * 1000 and stats["partitions"] == 1
assert lower_bound([1, 2, 2, 2, 4], 2) == 1
```

Hoare and Lomuto partitions have different postconditions. Some schemes place one pivot occurrence at a final position, while others return a boundary without fixing that occurrence. Do not copy recursion endpoints from one scheme into another. An introspective fallback can add worst-case time protection; random pivot choice alone is not such a fallback.

## Binary search solves only one smaller problem

On a sorted random-access sequence, a lower-bound search finds the first position whose value is at least the target, or the end position if none exists. Its loop keeps the answer boundary inside a shrinking half-open interval. If the midpoint value is smaller, discard it and everything before it; otherwise retain that midpoint as a possible answer by moving the right endpoint to it.

This is often called decrease and conquer because only one smaller region remains. It needs no merge of two solved halves. Its logarithmic comparison bound assumes random-access indexing; the same source-level idea on a linked list has different traversal costs.

A search that returns any equal occurrence is not a lower bound. Kotlin’s [`binarySearch` contract](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/binary-search.html) explicitly makes no promise about which duplicate occurrence is found. Converting a negative miss result to an insertion point works only for misses; a successful arbitrary duplicate index cannot be used to count all values strictly below a target.

## Build the recurrence from executed work

For equally sized recursive children, a common model is

$$
T(n)=aT(n/b)+f(n),\qquad a\ge1,\ b>1.
$$

Here `f(n)` includes splitting, copying, partitioning and combination outside the recursive calls. The children need not cover every element independently; what matters is the actual algorithm. The Master Theorem is a tool for this recurrence family, not the definition of divide and conquer.

Let `p=log_b(a)` and assume a positive constant-size base cost and the theorem’s ordinary nonnegative-cost and rounding conditions. The [MIT *Mathematics for Computer Science* text, Theorem 22.4.2](https://courses.csail.mit.edu/6.042/spring18/mcs.pdf), states these useful cases:

| Condition on nonrecursive work | Result |
|---|---|
| `f(n)=O(n^(p-epsilon))` for some fixed positive epsilon | `Theta(n^p)` |
| `f(n)=Theta(n^p log^k n)` for a fixed `k>=0` | `Theta(n^p log^(k+1) n)` |
| `f(n)=Omega(n^(p+epsilon))`, with `a*f(n/b)<=c*f(n)` eventually for some `c<1` | `Theta(f(n))` |

The polynomial gap in the first and third cases matters. Merely being smaller or larger than `n^p` is not enough. The third case also needs the regularity condition. A logarithmic boundary such as `n/log n` may fall outside this stated version, so use a recursion tree, substitution or another applicable theorem rather than force a classification.

For merge sort, each of logarithmically many levels processes a linear total of elements. Binary search has `a=1` and `b=2` while nonrecursive work is constant. This makes `p=0`, so it belongs to the balanced second case with `k=0`, giving logarithmic time. Classifying it as root-dominated would be incorrect.

| Algorithmic model | Recurrence | Bound under its cost model |
|---|---|---|
| Balanced binary search | `T(n)=T(n/2)+Theta(1)` | `Theta(log n)` comparisons |
| Buffered merge sort | `T(n)=2T(n/2)+Theta(n)` | `Theta(n log n)` element work |
| Three-product integer multiplication | `T(n)=3T(n/2)+Theta(n)` | `Theta(n^log2(3))` bit work in the classical model |
| Seven-product block matrix multiplication | `T(n)=7T(n/2)+Theta(n²)` | `Theta(n^log2(7))` scalar operations |

General quicksort has children of sizes determined by the pivot and data; it does not automatically satisfy `2T(n/2)`. A worst-case chain obeys `T(n)=T(n-1)+Theta(n)`, giving quadratic work. Randomized expectations require their own argument. Unequal fixed fractions can sometimes fit Akra–Bazzi, whose assumptions also need checking.

Bentley, Haken and Saxe’s 1980 recurrence paper is identified by the [retrieved bibliographic record](https://api.crossref.org/works?query.title=A%20general%20method%20for%20solving%20divide-and-conquer%20recurrences&rows=1). That establishes the reference’s identity; the theorem statement above is checked against the accessible textbook rather than an unexamined full paper. No asymptotic class here is converted into invented milliseconds or speedup ratios.

## Karatsuba reduces recursive multiplications through algebra

Split nonnegative integers at a power of two `B`: `x=aB+b` and `y=cB+d`. Their product is `acB²+(ad+bc)B+bd`. Instead of separately multiplying `ad` and `bc`, compute

$$
ad+bc=(a+b)(c+d)-ac-bd.
$$

Only three recursive products remain: `ac`, `bd`, and `(a+b)(c+d)`. Save and reuse them. The sums can gain a bit, so the implementation must still guarantee progress and choose an appropriate small-input base case. The companion functions split exact integer magnitudes by bits, use a small direct-multiplication cutoff, and restore the result sign afterward.

```kotlin
import divides.karatsuba
import java.math.BigInteger

fun main() {
    val x = BigInteger.ONE.shiftLeft(150) + BigInteger.valueOf(7)
    val y = BigInteger.ONE.shiftLeft(130) + BigInteger.valueOf(3)
    check(karatsuba(-x, y) == -x * y)
    check(karatsuba(BigInteger.ZERO, y) == BigInteger.ZERO)
}
```

Using fixed `Long` arithmetic would defeat the purpose for arbitrary large inputs: intermediate products and shifts can overflow. [BigInteger’s arithmetic contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/math/BigInteger.html) supplies the native exact domain. The Python model uses exact integers and compares against the language’s multiplication.

The [GMP Karatsuba documentation](https://gmplib.org/manual/Karatsuba-Multiplication) explains three-product multiplication and practical thresholds. A teaching implementation is not expected to beat a tuned large-integer library; base-case choice, allocation and operand imbalance affect practical performance. The exponent improvement is a change in recursive structure, not merely a constant-factor trick.

```python
from divide_models import karatsuba

x, y = 2**150 + 7, 2**130 + 3
assert karatsuba(-x, y) == -x * y
assert karatsuba(1234, 5678) == 7006652
```

Strassen’s matrix method uses a related strategy to reduce eight block multiplications to seven, with quadratic block additions. Its [1969 paper record](https://api.crossref.org/works/10.1007/BF02165411) identifies *Gaussian Elimination Is Not Optimal*. The recurrence table explains the resulting exponent conditionally on that seven-product decomposition; the companion does not implement or benchmark a Strassen matrix engine. Floating-point stability, rectangular shapes and crossover thresholds need further treatment before using one in numerical software.

## Closest pair requires a linear combine step

For planar points, first sort by x-coordinate and split by position into balanced halves. Recursively find the best squared distance in each half. If their minimum is `delta²`, a better crossing pair must lie in the strip whose horizontal distance from the split is less than `delta`.

The crucial invariant is that **each recursive call also returns its points sorted by y**. Merge the two y-sorted child results in linear work. Re-sorting a strip or whole child set at every level instead adds `O(n log n)` combination work per call, leading to `O(n log² n)` overall in the worst case. The original advertised linear combine cannot justify that re-sorting implementation.

```mermaid
flowchart LR
    X["Sort once by x and stable identity"] --> L["Recurse on positional left half"]
    X --> R["Recurse on positional right half"]
    L --> M["Merge returned y orders in linear work"]
    R --> M
    M --> S["Build strip; compare at most seven following candidates"]
    S --> O["Return best squared distance and merged y order"]
```

Why can the strip scan use only a constant number of nearby candidates? Within either recursive half, no two points are closer than the known minimum. The usual packing argument bounds how many points from the two halves fit into the relevant strip-height rectangle; only the next seven in y-order need consideration. This is not an assumption that every cross-half pair is already separated by `delta`—those are precisely the pairs still being checked.

Partition tied x-coordinates by sorted position and stable identity, not by the test `x<splitX`, which could place all equal-x points in one child. Distinct observations can have identical coordinates; their answer is zero. Fewer than two observations have no pair, represented as `None` in Python and nullable `BigInteger` in Kotlin.

```kotlin
import divides.Point
import divides.closestSquared
import divides.MergeSortTree
import java.math.BigInteger

fun main() {
    check(closestSquared(listOf(Point(0, 0), Point(3, 4), Point(1, 0))) == BigInteger.ONE)
    check(closestSquared(listOf(Point(2, 2), Point(2, 2))) == BigInteger.ZERO)
    val counts = MergeSortTree(listOf(3, 1, 2, 1))
    check(counts.countLess(0, 4, 2) == 2)
}
```

The companion returns squared distance over exact integer coordinates. It avoids square-root rounding and floating-point NaN/infinity policies. Even two `Int` coordinates can differ by `2^32-1`, and two squared differences can exceed signed `Long`; native subtraction and squaring therefore use `BigInteger` before narrowing could occur. The [authored closest-pair explanation](https://cp-algorithms.com/geometry/nearest_points.html) supplies the y-merge and packing argument; its example numeric expressions should not be copied into a broader arithmetic domain without review.

The geometric operation-count bound is `O(n log n)` with linear peak auxiliary point storage and logarithmic control depth. Exact arithmetic on unbounded coordinates adds bit costs. The tests compare all small grid subsets and random samples against an independent all-pairs squared-distance reference, including duplicates, tied axes and extreme coordinates.

## Merge-sort trees retain sorted summaries for future queries

A static merge-sort tree stores a sorted list at every segment-tree node. Construction merges child lists, so each array level contributes linear many stored values. This gives `O(n log n)` construction and storage. A range query decomposes into logarithmically many canonical intervals, then uses a genuine lower bound in each sorted node list to count values strictly below a threshold. The resulting query bound is `O(log² n)` under random-access scalar comparisons.

The [segment-tree guide’s sorted-subsegment variant](https://cp-algorithms.com/data_structures/segment_tree.html) develops this construction. The companion is a static snapshot with validated bounds. Empty query ranges return zero. Duplicate-heavy references are essential: for `[2,2,2,1]`, the number below two is one, not an arbitrary equal element’s index in a sorted list.

```python
from divide_models import closest_squared, MergeSortTree

assert closest_squared([(0, 0), (3, 4), (1, 0)])[0] == 1
assert MergeSortTree([2, 2, 2, 1]).count_less(0, 4, 2) == 1
```

This connects decomposition to [[segment-tree]], [[persistent-structures]] and range order statistics. A persistent prefix-frequency tree can answer kth queries differently, while a merge-sort tree stores sorted summaries for threshold queries. Their preprocessing, version/update capabilities and query contracts should be compared rather than treated as interchangeable.

## Independence, dynamic programming and parallel work

Disjoint array halves are independent in merge sort, but “divide and conquer means no overlapping data” is too strong. Karatsuba’s subproducts use related derived operands; what matters is the result dependency graph and recomputation. Dynamic programming schedules or caches reusable states, and a divide-and-conquer optimization can appear inside a DP algorithm.

The [divide-and-conquer DP guide](https://cp-algorithms.com/dynamic_programming/divide-and-conquer-dp.html) requires a property such as monotonicity of optimal split positions; recursive partitioning alone does not establish it. FFT similarly combines even- and odd-index transforms with structured arithmetic rather than arbitrary independent halves. These are extensions to study after the decomposition and cost invariants are clear.

Independent child work may permit parallel execution, but total work and critical-path length differ. Sequential linear merging can still dominate a parallel merge-sort path, and copying, synchronization and task size affect actual speedups. A single maximum scan remains an excellent sequential baseline. No parallel execution or wall-clock benchmark is claimed by the examples here.

## Verify the divide, the children and the combination

Run `python3 check_divide.py` from the [examples directory](../examples/check_divide.py). The [verification receipt](../../../900-system/_audits/divide-checks-2026-10-31.json) separates Python cases, native Kotlin conditions, complete snippets and inspected diagrams.

Check partitions for complete coverage, strict progress and the unchanged multiset. Verify equal-key stability where promised, and compare inversion counts with all index pairs. Test lower bounds against direct counts over duplicate-heavy sorted slices. For Karatsuba, include signed, zero, unequal-length and carry-boundary operands and compare with exact multiplication.

For geometry, ensure tied coordinates still produce balanced positional children and that the returned y order is merged rather than repeatedly sorted. Compare with all pairs on small inputs. For range-counting structures, compare every small interval and threshold with a direct scan. These references complement the invariants and recurrence analysis, which explain why bounded successful examples extend to the stated problem domain.

Continue with [[sorting-algorithms]] for a broader comparison of sorting contracts, then [[searching-algorithms]] and [[binary-search-pattern]] for ordered search boundaries. Use [[dp-optimization]] after establishing the relevant dynamic-programming recurrence and split-position assumptions.
