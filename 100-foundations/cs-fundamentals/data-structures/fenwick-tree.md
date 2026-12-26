---
title: Fenwick Trees and Cumulative Frequencies
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
difficulty: advanced
prerequisites:
  - "[[arrays-strings]]"
  - "[[bit-manipulation]]"
  - "[[big-o-complexity]]"
teaches:
  - lowbit-block-invariant
  - point-add-and-prefix-fold
  - linear-construction
  - difference-and-moment-trees
  - cumulative-frequency-selection
related:
  - "[[segment-tree]]"
  - "[[sparse-table]]"
  - "[[binary-search-pattern]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
reading_time: 34
---

# Fenwick Trees and Cumulative Frequencies

A Fenwick tree stores selected blocks of an array so that a prefix can be assembled from a small number of blocks. A point addition changes only the stored blocks that contain that point. This gives logarithmic prefix queries and updates with linear storage, without retaining every node of a conventional segment-tree layout.

The representation is compact, but correctness still needs an indexing convention, an arithmetic domain and a clear update meaning. “Eight lines of code” is not a substitute for those contracts. Start with [[arrays-strings]] and [[bit-manipulation]]; compare the general ordered-fold alternative in [[segment-tree]].

This chapter uses **zero-based public points** and **half-open ranges**. `prefix(end)` means the sum of `A[0:end]`, and `sum(left,right)` means the sum of `A[left:right]`. Internally, cells are numbered one through `n`. Public point zero becomes internal index one; internal cell zero is never updated.

## The block ending at an internal index

For positive internal index `i`, define `lowbit(i) = i & -i`. Cell `bit[i]` stores the half-open source interval `[i - lowbit(i), i)` in public coordinates. It ends just before position `i` and contains `lowbit(i)` elements.

| Internal cell | Binary index | Block length | Public array interval |
|---|---|---|---|
| 1 | `0001` | 1 | `[0,1)` |
| 2 | `0010` | 2 | `[0,2)` |
| 3 | `0011` | 1 | `[2,3)` |
| 4 | `0100` | 4 | `[0,4)` |
| 6 | `0110` | 2 | `[4,6)` |
| 8 | `1000` | 8 | `[0,8)` |
| 11 | `1011` | 1 | `[10,11)` |

The structure’s logical navigation is implicit in these blocks. It is not a complete binary tree whose explicit child pointers should be copied from a heap picture. The same cell can participate in different query or update paths without being duplicated in storage.

### Why the low-bit expression works

Write a positive integer as a higher-bit prefix, a lowest set bit, and trailing zeros. In two’s-complement arithmetic, negation complements the bits and adds one. Bits below that lowest set position become zero again, that position remains one, and the higher bits no longer overlap the original. Bitwise AND therefore isolates the lowest set bit.

For twelve, `00001100 & 11110100 = 00000100`, so its block length is four. [Java’s integer-operation specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-4.html#jls-4.2.2) supplies the fixed-width arithmetic context, and [`Integer.lowestOneBit`](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Integer.html#lowestOneBit(int)) exposes the equivalent operation. The example checks both expressions on positive indices. The index domain deliberately excludes zero from the update loop, because `lowbit(0)` is zero and cannot advance it.

A genuine zero-based Fenwick implementation is also possible, using different transitions such as `i | (i + 1)`. The mistake is mixing its formulas with a one-based low-bit loop, not exposing zero-based points in a validated public API.

## Query removes a completed block; update visits containing blocks

To query `prefix(11)`, read `bit[11]` for `[10,11)`, subtract its block length to reach ten, read `[8,10)`, then read `[0,8)`. These disjoint blocks exactly cover the desired prefix. Each subtraction clears one set bit, so the number of cells read is the population count of the endpoint, bounded logarithmically in the array length.

For a point addition at public index two, start at internal three. Its containing stored blocks are internal three, four and eight when `n=11`. Adding the current low bit finds the next such block. The next proposed jump after eight would leave the array, so stop.

```mermaid
flowchart LR
    subgraph Query["prefix(11): collect disjoint blocks"]
      Q11["bit[11]: [10,11)"] -->|"subtract 1"| Q10["bit[10]: [8,10)"]
      Q10 -->|"subtract 2"| Q8["bit[8]: [0,8)"]
      Q8 -->|"subtract 8"| Q0["zero: stop without reading bit[0]"]
    end
    subgraph Update["add at public point 2, n=11"]
      U3["bit[3]: [2,3)"] -->|"add 1"| U4["bit[4]: [0,4)"]
      U4 -->|"add 4"| U8["bit[8]: [0,8)"]
      U8 --> G["next jump leaves array: stop"]
    end
```

The query walks blocks from right to left. Addition commutes, so adding them in that order is harmless. An ordered noncommutative prefix fold would need to prepend each block to the accumulated result; that distinction returns in the algebra section.

A validated update converts the point to a positive internal index before entering the loop. The Kotlin implementation also checks whether `lowbit(i) > n - i` **before** adding it to `i`. Computing `i + lowbit(i)` first can overflow a signed index near its limit even when the intended next position lies beyond the array. A synthetic arithmetic test verifies that guard without allocating a gigantic array.

## Build and update under an explicit value domain

[The complete Kotlin implementation](../examples/FenwickAlgorithms.kt) stores copied `Int` leaves and `Long` block sums. A point replacement computes `newValue.toLong() - oldValue.toLong()`, then adds that difference to containing blocks. Widening only after subtracting two extreme `Int` values is too late.

`add(index,delta)` means addition, while `set(index,value)` means replacement. In this bounded-leaf API, adding past the `Int` leaf domain throws before any block is changed. Every aggregate remains an exact `Long` sum because an `Int`-sized collection of `Int` leaves has a mathematical sum within signed `Long`. That guarantee would not hold unchanged for arbitrary `Long` leaves.

```kotlin
import fenwicks.Fenwick

fun main() {
    val source = intArrayOf(3, 2, -1, 6, 5, 4)
    val tree = Fenwick(source)
    check(tree.prefix(4) == 10L)
    check(tree.sum(1, 5) == 12L)
    tree.add(2, 5)
    check(tree.sum(1, 5) == 17L)
    check(source[2] == -1)
    tree.validate()
}
```

An empty prefix returns zero, including for an empty structure. Empty ranges are valid; points and endpoints outside the public domain are rejected. Initial input is copied, so later external changes do not update the tree and tree changes do not mutate the source array.

### Linear construction starts from empty cells

Repeatedly adding each input value builds a tree in `O(n log n)` block updates. A linear constructor instead processes internal cells in increasing order: add the current leaf contribution to its cell, then add the completed cell total to its next containing parent if one exists. Each cell forwards its completed total once.

Starting from zero is part of that argument. A public `build` method that merely repeats these additions over old data accumulates stale totals rather than rebuilding the same structure. The companion constructors allocate fresh storage, and their validators independently recompute each cell’s source interval.

The [authored Fenwick guide](https://cp-algorithms.com/data_structures/fenwick.html) develops linear construction and both indexing styles. [AtCoder’s API](https://atcoder.github.io/ac-library/production/document_en/fenwicktree.html) and [retrieved header](https://raw.githubusercontent.com/atcoder/ac-library/master/atcoder/fenwicktree.hpp) provide another concrete interface. Its fixed-width overflow behavior is documented modulo the type’s bit width; it must not be confused with this chapter’s exact bounded-leaf contract.

## Prefix folding and range subtraction require different algebra

For additive data, `sum(left,right) = prefix(right) - prefix(left)`. The subtraction cancels the excluded prefix. An analogous XOR structure cancels with XOR. This range-from-two-prefixes technique needs an appropriate inverse, but a **prefix query by itself** does not universally require one.

The checked Python `PrefixMin` supports prefix minimum with monotone decreases. Lowering a point lets every containing block keep the smaller of its old minimum and the new value. Increasing a former minimum may require rediscovering other elements, so this particular API rejects increases. Moreover, two prefix minima cannot determine every range minimum: arrays `[1,2,9]` and `[1,8,9]` have identical minima for the first one and first three entries, but different minima over `[1,3)`.

```python
from fenwick_models import PrefixMin, StaticFold

minimum = PrefixMin([5, 7, 3])
minimum.decrease(1, 2)
assert minimum.prefix(2) == 2
ordered = StaticFold(list("abcdef"), "", lambda left, right: left + right)
assert ordered.prefix(5) == "abcde"
```

`StaticFold` demonstrates another boundary: precomputed Fenwick-shaped blocks can answer an associative **noncommutative** prefix fold when blocks are combined in order. It has no general dynamic-update API and uses a straightforward `O(n log n)` block construction under constant-cost combination. String concatenation itself costs output work. This does not imply that the ordinary “add delta to every containing block” update extends unchanged to arbitrary noncommutative replacements.

Use a segment tree when the needed general ordered updates or range summaries fit its algebra more naturally. Avoid the stronger, false claim that Fenwick-shaped structures can never support minimum or ordered operations in any form. The restrictions belong to a particular update/query interface.

## Interval addition through differences

Let `D[0]=A[0]` and `D[j]=A[j]-A[j-1]` for later positions. Adding `delta` to `[left,right)` changes only `D[left] += delta` and `D[right] -= delta`, with the second change omitted when `right == n`. Taking the prefix of `D` through a point recovers that point’s current value.

```python
from fenwick_models import RangeAddPoint

values = RangeAddPoint(5)
values.add(1, 4, 7)
assert [values.get(i) for i in range(5)] == [0, 7, 7, 7, 0]
values.add(0, 5, 2)
assert [values.get(i) for i in range(5)] == [2, 9, 9, 9, 2]
```

The cancellation position is `right` under this half-open public convention. A one-based **inclusive** API instead cancels at `right + 1`. Both are correct in their own coordinates. Copying the extra one from another convention introduces an off-by-one error, and forgetting cancellation makes the addition persist beyond the intended range.

### Two prefix moments also recover range sums

An element `D[j]` contributes to exactly `x-j` of the first `x` array positions. Therefore

$$
P(x)=\sum_{i<x}A[i]
=x\sum_{j<x}D[j]-\sum_{j<x}jD[j].
$$

Maintain one Fenwick tree for `D[j]` and another for `j*D[j]`. Each endpoint change updates both trees. Querying the two prefix moments yields `P(x)`, and a range sum is `P(right)-P(left)`. This is why compatible range additions and range sums do not always require lazy propagation in a segment tree.

```mermaid
flowchart LR
    R["Add delta on [left,right)"] --> E["Change D at left; cancel at right if right is in range"]
    E --> A["BIT 0 stores D[j]"]
    E --> B["BIT 1 stores j times D[j]"]
    A --> P["P(x) = x times prefix0(x) minus prefix1(x)"]
    B --> P
    P --> S["Range sum = P(right) minus P(left)"]
```

The weighted moment introduces a numeric hazard: `delta * index`, negation, or a difference of extreme input values can overflow even when a later cancellation makes the final answer small. [BigInteger’s contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/math/BigInteger.html) provides arbitrary-precision integer arithmetic. The Kotlin `RangeAddSum` converts before subtraction, weighting and negation, and uses `BigInteger` in both internal trees. The Python counterpart uses its [arbitrary-precision integer domain](https://docs.python.org/3/library/stdtypes.html#numeric-types-int-float-complex).

```kotlin
import fenwicks.RangeAddSum
import java.math.BigInteger

fun main() {
    val values = RangeAddSum(longArrayOf(1, 2, 3))
    values.add(0, 3, 5L)
    check(values.sum(1, 3) == BigInteger.valueOf(15))
    val delta = BigInteger.TEN.pow(40)
    values.add(0, 3, delta)
    check(values.sum(0, 3) == delta * BigInteger.valueOf(3) + BigInteger.valueOf(21))
}
```

Logarithmic navigation counts remain valid, while the cost of arithmetic grows with integer bit length. An application using fixed-width weighted trees instead needs a proven bound or an explicit overflow policy. Merely changing the cell type to `Long` does not establish that bound. [Checked arithmetic helpers](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Math.html) distinguish detected overflow from silent wrapping; the bounded point API uses them before committing a replacement.

## Cumulative frequencies support direct rank selection

If each array position stores a nonnegative count, prefix totals are monotone. The observation at one-based rank `k` belongs to the first position whose inclusive cumulative count reaches `k`. A position with count three occupies three ranks; this is a multiset operation, not selection among distinct keys.

Binary-searching positions with a Fenwick prefix query costs `O(log² n)`: each of logarithmically many comparisons performs another logarithmic walk. Direct **binary lifting** inspects the stored blocks instead and costs `O(log n)` block checks. Start before the array and try descending powers of two. Skip a candidate block only when its count is strictly below the remaining rank, subtract that count, and retain the skipped prefix position.

For counts `[0,2,0,3]` and rank three, the full block of five cannot be skipped. The first two positions contain two observations, so skip them and reduce the remaining rank to one. The next zero-count position can also be skipped. The answer is public index three, the first position containing that next observation. The implementation returns a zero-based position and rejects ranks below one or above total count.

```kotlin
import fenwicks.Frequencies
import fenwicks.inversionCount

fun main() {
    val counts = Frequencies(intArrayOf(0, 2, 0, 3))
    check(counts.select(1) == 1)
    check(counts.select(3) == 3)
    counts.add(1, -2)
    check(counts.select(1) == 3)
    check(inversionCount(intArrayOf(3, 1, 2)) == 2L)
    check(inversionCount(intArrayOf(2, 2, 1)) == 2L)
}
```

The `Frequencies` wrapper enforces nonnegative counts, including after deletions. A general additive Fenwick tree may correctly contain negative values, but its prefixes are then not necessarily monotone. Counts `[5,-3,4]` produce totals that cross a threshold, fall below it and cross again. Applying monotone rank selection to that data is invalid even if the final total is positive.

### Inversions count strictly smaller observations to the right

For each input value, count smaller values already encountered while scanning from right to left. Coordinate compression maps distinct sorted values to frequency positions. Querying `prefix(rank)` excludes the current rank under the half-open convention, so equal values are not counted as inversions. Then increment the current value’s frequency.

The supplied function preserves input, supports negative values and duplicates, and returns `Long`. A descending array of 100,000 elements has `4,999,950,000` inversions, beyond signed `Int`. Native tests check that result as well as an independent all-pairs oracle on small inputs.

Compression preserves ordering, not distances or multiplication. For reverse-pair conditions such as `A[i] > 2*A[j]`, compute the transformed comparison value in a safe numeric domain and search the appropriate boundary among original values. Doubling a compressed rank does not mean doubling the original value. Related smaller-after-self, range-sum-count and insertion-cost problems need their own inclusive/strict boundary analysis.

## Two dimensions repeat the block rule

A dense 2D Fenwick tree stores blocks with side lengths `lowbit(i)` and `lowbit(j)`. A point addition walks containing row and column blocks through nested update loops. A prefix query collects a rectangle through nested downward loops. With `P(x,y)` denoting rows `[0,x)` and columns `[0,y)`, a rectangle sum is

$$
P(x_2,y_2)-P(x_1,y_2)-P(x_2,y_1)+P(x_1,y_1).
$$

The shared corner was subtracted twice and is added back once. This is the same inclusion-exclusion reasoning as ordinary 2D prefix sums, with dynamic block maintenance. Point updates and rectangle queries use `O(log R * log C)` arithmetic operations and a dense representation occupies `O(RC)` cells.

```kotlin
import fenwicks.Fenwick2D
import java.math.BigInteger

fun main() {
    val grid = Fenwick2D(2, 3)
    grid.add(0, 0, BigInteger.valueOf(2))
    grid.add(1, 2, BigInteger.valueOf(5))
    check(grid.rectangle(0, 0, 2, 3) == BigInteger.valueOf(7))
    check(grid.rectangle(1, 1, 2, 3) == BigInteger.valueOf(5))
}
```

Both supplied 2D examples allow empty dimensions and empty query rectangles but reject out-of-range point updates. They use exact arithmetic rather than assume arbitrary accumulated deltas fit a machine word. Sparse coordinate sets can require offline compression or nested structures; a dense grid over an enormous mostly empty coordinate universe is a different storage decision. Point-add/rectangle-sum code does not automatically implement rectangle-add updates.

## Compare implementations by the operations they actually support

| Operation family | Fenwick approach | Important condition |
|---|---|---|
| Point addition, prefix or range sum | One additive tree | Correct endpoint and numeric contracts |
| Point replacement | Add the difference from the old value | Retain or retrieve the old value safely |
| Interval addition, point query | One tree over differences | Cancel at the excluded endpoint |
| Interval addition, interval sum | Two weighted difference trees | Account for weighted arithmetic growth |
| Nonnegative cumulative-frequency rank | Binary lifting | Monotone totals and valid one-based rank |
| Monotone prefix minimum | Restricted minimum tree | Decreases only in this implementation |
| General ordered fold or compatible complex interval actions | Often a segment tree | Appropriate monoid/action and summary cost |

The standard additive tree stores `n + 1` cells and has short loops, which often makes it an attractive starting point. A segment tree also has linear storage; `O(4n)` is still `O(n)`, and its exact slots depend on layout. Neither code-line counts nor a generic “two to three times faster” claim establish performance. Benchmark the actual operation mix, payload types and implementation if that distinction matters.

A static sum workload may need only prefix sums. Static idempotent range queries may suit [[sparse-table]]. One future update does not automatically rule out rebuilding or batching. General ordered updates, assignment actions and richer summaries can favor [[segment-tree]]. The structure should follow the required operations rather than a ranking of names.

## Practice with an independent source of truth

Run `python3 check_fenwick.py` in the [examples directory](../examples/check_fenwick.py). The [verification receipt](../../../900-system/_audits/fenwick-checks-2026-10-31.json) records bounded naive-array, rectangle, pair-count and expanded-frequency oracles alongside native examples and inspected diagrams. Index-overflow guards are tested with arithmetic fixtures, not a claimed allocation of billions of elements.

Begin by checking every internal block against its source slice, then every small prefix and interval. Mix addition with replacement so their meanings cannot be accidentally swapped. Cover point zero, the final point, empty arrays, empty ranges and rejected endpoints. For a range update, check both sides of the cancellation boundary and an update ending at `n`.

Next compare rank selection against a fully expanded small multiset, including leading, middle and trailing zero counts. Validate frequency deletions before selection. For inversions, include equal keys and a direct pair-count reference. For 2D queries, compare every rectangle of a small matrix with a direct nested-loop sum. These tests expose indexing defects while the block invariant and arithmetic derivations explain why the algorithm generalizes.

Peter M. Fenwick’s 1994 *A New Data Structure for Cumulative Frequency Tables* is identified by the [retrieved bibliographic record](https://api.crossref.org/works?query.title=A%20new%20data%20structure%20for%20cumulative%20frequency%20tables&rows=2). The metadata supports attribution, not an exclusive historical-priority claim or a full-paper reading claim. The authored guide and official library specification provide inspectable contemporary implementations. Continue with [[sparse-table]] for the static-query contrast, and use [[bit-manipulation]] to connect the navigation rules to broader bitwise reasoning.
