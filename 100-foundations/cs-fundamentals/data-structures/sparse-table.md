---
title: Sparse Tables and Static Range Queries
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
difficulty: advanced
prerequisites:
  - "[[arrays-strings]]"
  - "[[big-o-complexity]]"
  - "[[bit-manipulation]]"
teaches:
  - power-of-two-range-precomputation
  - associative-and-idempotent-folds
  - ordered-disjoint-query-decomposition
  - disjoint-sparse-tables
  - euler-tour-lca-and-two-dimensional-rmq
related:
  - "[[segment-tree]]"
  - "[[fenwick-tree]]"
  - "[[trees-binary]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
reading_time: 38
---

# Sparse Tables and Static Range Queries

Suppose a sequence is fixed while many questions ask for its minimum between two positions. Scanning every requested interval repeats comparisons over the same elements. A sparse table pays for those reusable comparisons once, storing the result for every valid interval whose length is a power of two. A later query combines a few stored answers.

For minimum, two overlapping blocks suffice, giving constant query work after `O(n log n)` preprocessing and storage. The same table can also support ordered disjoint decomposition for an associative operation such as sum or concatenation, using logarithmically many blocks. A **disjoint sparse table** changes the precomputation to recover constant query work for general associative operations. The algebra belongs to the query method, not to the name “sparse table.”

Read [[arrays-strings]], [[big-o-complexity]] and [[bit-manipulation]] first. This chapter uses zero-based positions and **nonempty half-open ranges** `[left,right)`. An empty structure can be constructed, but it has no valid nonempty query. Rejecting an empty minimum is more honest than inventing a zero result or accidentally indexing a logarithm table at zero.

## Store every valid power-of-two block

Let `table[k][i]` summarize `[i,i+2^k)`. Level zero contains individual elements. A block of length `2^k` splits into a left half and a right half of length `2^(k-1)`:

$$
T[k][i]=f(T[k-1][i],T[k-1][i+2^{k-1}]).
$$

The merge operation must be **associative**, so changing the grouping does not change the result. Preserve the halves’ left-to-right order; commutativity is a separate property. No identity is needed to summarize a nonempty block.

For `[3,1,4,1,5,9,2,6]`, a minimum table has these valid rows:

| Level | Length | Minima at successive starting positions |
|---|---|---|
| 0 | 1 | `3,1,4,1,5,9,2,6` |
| 1 | 2 | `1,1,1,1,5,2,2` |
| 2 | 4 | `1,1,1,1,2` |
| 3 | 8 | `1` |

A level has `n-2^k+1` valid cells. The [Kotlin implementation](../examples/SparseAlgorithms.kt), [primitive Java version](../examples/SparseJava.java) and [Python models](../examples/sparse_models.py) allocate only those cells. A rectangular layout with unused suffix cells is also valid, provided queries never read them. Neither layout stores every possible interval: the full set contains `n(n+1)/2` nonempty intervals, while this selection needs `O(n log n)` summaries.

### Calculate levels with integer operations

For positive `n`, the number of levels is `floor(log2(n))+1`. In a 32-bit index domain, that is `32 - Integer.numberOfLeadingZeros(n)`. It is **not** universally `ceil(log2(n))+1`; a non-power-of-two length exposes the difference. For a positive query length, the largest fitting level is one less than the bit length.

[`Integer.numberOfLeadingZeros`](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Integer.html#numberOfLeadingZeros(int)) specifies the bit operation, while Python documents [`int.bit_length`](https://docs.python.org/3/library/stdtypes.html#int.bit_length). A precomputed integer-log array is an alternative, using `log[x]=log[x//2]+1` for `x>=2`. Such an array is not mandatory for constant query work in a fixed-word index model. Avoid floating-point logarithms whose rounding must then be repaired near powers of two.

The examples validate positive lengths before finding a level. They also widen construction widths before doubling them. Java-family [fixed-width arithmetic](https://docs.oracle.com/javase/specs/jls/se27/html/jls-4.html#jls-4.2.2) can wrap; replacing an index shift with `1L shl k` does not itself validate a range or make an impossible allocation feasible.

## Why two overlapping blocks answer a minimum

For length `d=right-left`, choose `k=floor(log2(d))` and width `w=2^k`. The query reads `[left,left+w)` together with `[right-w,right)`, anchoring a width-`w` block at each boundary. Because `w<=d<2w`, their union covers the query without a gap. They can overlap, and for an exact power-of-two length they coincide completely.

The query `[2,7)` of the example array has length five and width four. Its blocks are `[2,6)` containing `4,1,5,9` and `[3,7)` containing `1,5,9,2`. Both minima are one; their minimum is the correct answer.

```mermaid
block-beta
    columns 5
    A["Query [2,7)"]:5
    I2["2: 4"] I3["3: 1"] I4["4: 5"] I5["5: 9"] I6["6: 2"]
    L["Left block [2,6), minimum 1"]:4 space
    space R["Right block [3,7), minimum 1"]:4
    Result["Combine the two minima: 1"]:5
```

Idempotence means `f(x,x)=x`. Together with associativity, it explains why repeating the overlap does no harm. Split the query into a left-only part `A`, an overlapping part `B`, and a right-only part `C`. Combining the two block folds gives `A·B·B·C`; associativity puts the two summaries of `B` together, and idempotence removes the repetition. The result is `A·B·C`. If a part is empty, omit it rather than assume an undeclared identity.

This proof does not require commutativity in one dimension. The operation “return the left argument” is associative and idempotent but noncommutative, and the overlap query still returns the first element correctly. In contrast, arithmetic mean is idempotent but not associative: combining halves loses their sizes and can change the result. Idempotence alone is insufficient.

```kotlin
import sparses.SparseTable

fun main() {
    val values = mutableListOf(3, 1, 4, 1, 5, 9, 2, 6)
    val minima = SparseTable(values, ::minOf)
    check(minima.overlap(2, 7) == 1)
    check(minima.overlap(4, 8) == 2)
    values[3] = 100
    check(minima.overlap(2, 7) == 1) // An immutable snapshot.
}
```

## What breaks when overlap changes the answer

For `[1,2,3]`, the two length-two block sums are three and five. Adding them gives eight, whereas the desired sum is six. Only the overlapping middle element is duplicated; the error is not generally “twice the whole answer.” XOR also fails this overlap rule because a repeated nonzero contribution cancels rather than remaining unchanged.

A standard sparse table can still answer either operation. Decompose the query into **disjoint blocks in order**, repeatedly taking the largest power-of-two length that fits. A length of thirteen becomes eight plus four plus one. The number of blocks is the population count of the length, at most logarithmic. The first block initializes the answer, so even this query does not need an identity.

```python
from sparse_models import SparseTable

sums = SparseTable([1, 2, 3], lambda a, b: a + b)
assert sums.overlap(0, 3) == 8  # Deliberate counterexample.
assert sums.ordered(0, 3) == 6
text = SparseTable(list("abcdef"), lambda a, b: a + b)
assert text.ordered(1, 5) == "bcde"
```

The API deliberately exposes `overlap` and `ordered` as different methods. Generic code cannot establish associativity or idempotence for an arbitrary callback. The caller must supply a pure operation over stable summaries. Kotlin’s `toList()` and Python’s tuple snapshot copy the outer sequence, not every object reachable from it. Mutating a stored payload or making `combine` depend on external state can invalidate the table.

For plain static sum, ordinary prefix sums are usually a better baseline: linear construction and storage, followed by subtraction for each query. Logarithmic sparse-table sum queries are useful for understanding decomposition, not evidence that sum inherently requires a segment tree. See [[fenwick-tree]] when point updates enter the workload.

### Numeric domains remain part of the operation

Minimum over `Int` values does not add them, so it avoids sum overflow. A generic sum over arbitrary `Long` inputs has no such guarantee. The complete Kotlin examples use `BigInteger` when demonstrating exact large sums, and Python integers remain exact with growing arithmetic cost.

GCD is normally reported as a nonnegative magnitude. `abs(Int.MIN_VALUE)` cannot be represented as positive `Int`; widen before taking its magnitude or use an appropriate wider domain. The native GCD example uses normalized `BigInteger` values and its [documented gcd operation](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/math/BigInteger.html#gcd(java.math.BigInteger)). Floating-point NaNs and signed zeros also need an explicit comparison policy before a generic “minimum” callback is trusted.

## Disjoint sparse tables change the precomputation

A disjoint sparse table stores suffixes and prefixes around selected midpoints. At level `k`, divide positions into blocks of length `2^(k+1)`. Within each block, store every suffix of the left half ending just before the midpoint, and every prefix of the right half starting at the midpoint.

For a non-singleton query `[left,right)`, let `last=right-1` and choose the highest set bit of `left XOR last`. At that level, the endpoints lie in opposite halves of the same block. The stored suffix from `left` and prefix through `last` are disjoint and exactly cover the query. Combining them once needs associativity and the correct order, without idempotence or inverses. A singleton returns its source element before evaluating the zero XOR.

```mermaid
block-beta
    columns 8
    Header["Level 2: block [0,8), midpoint 4"]:8
    A["a"] B["b"] C["c"] D["d"] E["e"] F["f"] G["g"] H["h"]
    space Left["Suffix [1,4): b then c then d"]:3 Right["Prefix [4,7): e then f then g"]:3 space
    Query["Query [1,7): bcdefg, with no duplicated element"]:8
```

Building a left-half suffix while moving left must **prepend** the current value: `suffix[i]=combine(value[i],suffix[i+1])`. Right-half prefixes instead append. Reversing the suffix arguments silently assumes commutativity. Sum and minimum tests can miss that defect, while concatenation exposes it immediately.

```kotlin
import sparses.DisjointSparseTable
import java.math.BigInteger

fun main() {
    val text = DisjointSparseTable("abcdefgh".map { it.toString() }) { a, b -> a + b }
    check(text.query(1, 7) == "bcdefg")
    val huge = BigInteger.TEN.pow(80)
    val sums = DisjointSparseTable(listOf(huge, BigInteger.valueOf(-3), huge)) { a, b -> a + b }
    check(sums.query(0, 3) == huge * BigInteger.TWO - BigInteger.valueOf(3))
}
```

The [authored sparse-table guide](https://cp-algorithms.com/data_structures/sparse-table.html) distinguishes the disjoint variant from overlap queries. A retrieved [library implementation](https://raw.githubusercontent.com/sotanishy/cp-library-cpp/main/data-structure/disjoint_sparse_table.hpp) illustrates why source inspection and noncommutative tests matter: its left suffix recurrence combines the previous suffix before the new value. On the concatenation fixture above, that recurrence produces `dcbefg` instead of `bcdefg`. The companion checks reproduce this specific order defect; they do not claim every version or every operation of that external library is broken. The supplied implementation preserves order and passes direct string-fold references.

Under constant-size summaries and constant-cost combination, disjoint preprocessing and storage are `O(n log n)`, with constant query work. Concatenation is a correctness demonstration of order, not a constant-time string-building claim. Storing every increasingly long string can require much more total payload space than storing a scalar per cell.

## Two-dimensional minimum uses four corner blocks

For a static matrix, define `T[kx][ky][i][j]` as the minimum over a rectangle of height `2^kx` and width `2^ky`. Build horizontal summaries and then vertical combinations, or use another consistent dependency order. Every referenced smaller rectangle must already exist.

Given a nonempty query `[top,bottom) × [left,right)`, choose the largest power-of-two height and width that fit. The four rectangles anchored at its corners cover it. Their overlaps are harmless for minimum, producing four lookups and a constant number of comparisons. This construction uses `O(RC log R log C)` scalar cells and preprocessing work.

```kotlin
import sparses.Min2D

fun main() {
    val grid = Min2D(arrayOf(intArrayOf(8, 3, -1, 7), intArrayOf(2, 9, 6, 0), intArrayOf(4, 5, -2, 1)))
    check(grid.query(0, 1, 3, 4) == -2)
    check(grid.query(0, 0, 2, 2) == 2)
}
```

The example validates rectangular shape, copies base values and rejects empty or out-of-bounds query rectangles. Empty dimensions can be constructed without reading `matrix[0]`. The algebra here is specifically commutative idempotent minimum: the one-dimensional proof does not license arbitrary noncommutative folding of four overlapping rectangles in an unspecified order. Rectangle sums instead have familiar 2D prefix-sum alternatives, and dynamic rectangle problems need another update contract.

## Lowest common ancestors become depth range minima

In a rooted tree, the lowest common ancestor of vertices `u` and `v` is their deepest shared ancestor. A depth-first traversal records a vertex when entering it and again after returning from each child. This **Euler walk** has `2n-1` entries for a nonempty tree. Record each vertex’s first position and the depth at each walk position.

For parents `[-1,0,0,1]`, the tree has root zero, children one and two, and vertex three below one. The walk is `[0,1,3,1,0,2,0]`, with depths `[0,1,2,1,0,1,0]`. Between the first appearances of three and two, the minimum depth occurs at vertex zero, their LCA.

The walk between those appearances passes through their common ancestor and may enter side subtrees. Those detours only add vertices below that ancestor, so none has a smaller depth. A minimum over depths therefore finds the LCA. Store the **position attaining the minimum**, with deterministic tie-breaking, rather than only its numeric depth; the answer must identify a vertex. The [authored LCA explanation](https://cp-algorithms.com/graph/lca.html) derives this reduction.

```kotlin
import sparses.LCA

fun main() {
    val tree = LCA(intArrayOf(-1, 0, 0, 1))
    check(tree.query(3, 2) == 0)
    check(tree.query(3, 1) == 1)
    check(tree.query(3, 3) == 3)
    check(tree.eulerLength() == 7)
}
```

The complete implementation uses explicit traversal frames, so a chain does not depend on the process’s recursion limit. A parent array must describe exactly one connected rooted tree: one `-1` root, valid other parent indices, no self-parent and no disconnected cycle. Invalid vertices are rejected. If starting from an adjacency list instead, establish that it represents a tree; traversing a general graph’s DFS tree does not answer a general-graph LCA problem.

Building the Euler walk is linear, then a sparse table over its positions gives `O(n log n)` preprocessing and storage with constant LCA query work. Kth-ancestor queries are different: binary lifting stores repeated parent jumps, whereas the sparse table here stores range minima along a walk. Heavy-light decomposition and other tree techniques solve additional path/update workloads; their existence does not make this reduction interchangeable with them.

### How specialized depth minima allow linear preprocessing

Consecutive depths in this Euler walk differ by exactly `+1` or `-1`. That restriction allows a smaller preprocessing scheme. Let the walk length be `m` and choose block length on the order of `½ log2(m)`, clamped for tiny inputs. A block’s relative shape depends on its sequence of depth changes, not its absolute starting depth.

A block of length `b` has `2^(b-1)` possible shapes, so this choice gives `O(sqrt(m))` shapes. Precompute every within-block range answer for each shape in `O(sqrt(m) log²(m))` work, which is `O(m)` asymptotically. Store each real block’s shape and minimum, then build an ordinary sparse table over the `O(m/log m)` block minima. That larger-scale table also takes `O(m)` preprocessing and storage.

A query uses one within-block lookup if both endpoints share a block. Otherwise combine the left suffix, right prefix and the minimum of any whole blocks between them. Only a constant number of answers are combined. Handling the final partial block and ties remains part of a real implementation; a diagram of the idea does not supply those details.

The [Farach-Colton–Bender exposition](https://cp-algorithms.com/graph/lca_farachcoltonbender.html) develops this specialized construction. Bender and Farach-Colton’s 2000 *The LCA Problem Revisited* is identified in the [bibliographic record](https://api.crossref.org/works?query.title=The%20LCA%20problem%20revisited&rows=1). This supports the paper’s identity, not a claim that the classical Euler reduction first appeared there. The companion executable implements the ordinary sparse-table solution; the specialized microblock scheme is explained and source-reviewed here.

## Choose by workload and payload cost

| Workload | Useful baseline | Reason |
|---|---|---|
| Static sums or XOR with an inverse | Prefix aggregates | Linear storage and constant query work |
| Static minimum/maximum and other associative idempotent folds | Ordinary overlapping sparse table | Two summaries answer a query |
| Static general ordered associative fold | Disjoint sparse table | Constant number of disjoint summaries |
| Few queries or very small arrays | Direct scans | Avoid preprocessing and storage overhead |
| Changing values with general interval folds | [[segment-tree]] | Logarithmic point updates and range queries |
| Additive point updates and prefix/range sums | [[fenwick-tree]] | Compact logarithmic block maintenance |
| Every fixed-width sliding maximum | Monotonic deque | Linear total work without a full range table |

Sparse tables represent snapshots. Mutating the source sequence does not update stored summaries. Rebuilding costs `O(n log n)` under the scalar model, but the stronger claim that a single change necessarily touches `n log n` cells is wrong. At level `k`, at most `2^k` valid intervals contain a chosen point; summed over levels this is less than `2n`. Selective repair can therefore still be linear in the worst case, which is unsuitable for many dynamic workloads. The supplied API offers no update method.

For storage planning, multiply the actual valid-cell count by the payload representation and include containers, references and copied inputs. A rectangular twenty-level table of one million four-byte scalars alone occupies 80 million bytes, not a measured complete-process footprint. A Kotlin generic `List<Int>` is not the same layout as Java’s primitive `int[][]`. Byte counts, megabytes versus mebibytes, build cost and cache behavior matter more than an invented “three to five times faster” promise. Benchmark the actual implementation and query distribution when choosing between candidates.

Sliding-window maximum can be implemented by a maximum sparse table and one query per window. The companion functions demonstrate that reduction and validate `1<=width<=n`. For the single pass over all windows, the monotonic deque from [[stacks-queues]] has better linear total preprocessing/work. Dynamic programming examples that insert newly discovered scores, such as constrained increasing subsequences, generally require dynamic range maxima rather than this immutable table. Weighted interval scheduling has its own sorted-DP and predecessor-search formulation; a familiar problem name does not establish sparse-table suitability.

## Practice that tests the explanation

Run `python3 check_sparse.py` in the [examples directory](../examples/check_sparse.py). The [verification receipt](../../../900-system/_audits/sparse-checks-2026-10-31.json) separates Python cases, native Kotlin/Java conditions, complete chapter snippets and diagram inspection.

First check every valid stored block against a direct fold, including singleton and exact power-of-two lengths. Then compare every small query against a scan. Use min/max, exact sum, XOR and concatenation so no accidental commutativity or idempotence assumption hides. Include an idempotent nonassociative callback as a counterexample, and make the distinction between a rejected range and a valid query explicit.

For LCA, compare every pair in small rooted trees with an independent parent-chain ancestor search. Include a long chain, another root position and invalid parent relations. For the 2D table, compare every rectangle of a small matrix with a nested scan. Finally explain why the overlap, ordered decomposition and midpoint queries each use the blocks they do; passing bounded examples complements rather than replaces those arguments.

Continue with [[persistent-structures]] to study how multiple versions can share unchanged structure. Return to [[cs-fundamentals-overview]] for the wider dependency path.
