---
title: Segment Trees and Lazy Propagation
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
difficulty: advanced
prerequisites:
  - "[[trees-binary]]"
  - "[[arrays-strings]]"
  - "[[big-o-complexity]]"
teaches:
  - associative-ordered-range-folds
  - half-open-interval-contracts
  - point-replacement
  - lazy-actions-and-tag-composition
related:
  - "[[fenwick-tree]]"
  - "[[sparse-table]]"
  - "[[persistent-structures]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
reading_time: 42
---

# Segment Trees and Lazy Propagation

A segment tree stores summaries for a hierarchy of contiguous array ranges. It answers a range query by combining a small set of those summaries, and repairs only the affected ancestors after a point changes. The design sits between a raw array, which updates a point cheaply but scans for range sums, and prefix sums, which answer static sums cheaply but can require many repairs after a point change.

The useful guarantee is conditional: summaries must combine associatively, their cost must be included, and a lazy update must act consistently on those summaries. “Any operation with logarithmic range updates” is too broad. This chapter defines the interval, algebra, layout and numeric contracts before adding deferred work.

Read [[trees-binary]] for the hierarchy and [[arrays-strings]] for prefix sums. The public APIs here use **half-open ranges `[left, right)`**: include `left`, exclude `right`, and allow an empty interval when the two are equal. An empty query returns the summary’s identity. Invalid endpoints are rejected before an update mutates data.

## Cache a decomposition, then reuse it

For an eight-element array, split `[0,8)` into `[0,4)` and `[4,8)`, and continue until leaves each represent one element. The root summarizes the full array. A range such as `[2,7)` can use the three already stored regions `[2,4)`, `[4,6)` and `[6,7)`.

```mermaid
block-beta
    columns 9
    space:4 ROOT["[0,8): partial"] space:4
    space:2 L["[0,4): partial"] space:3 R["[4,8): partial"] space:2
    space A["[0,2): outside"] space B["[2,4): selected"] space C["[4,6): selected"] space D["[6,8): partial"] space
    space:6 E["[6,7): selected"] space F["[7,8): outside"]
    ROOT --> L
    ROOT --> R
    L --> A
    L --> B
    R --> C
    R --> D
    D --> E
    D --> F
```

With values one through eight, those selected sums are seven, eleven and seven, so the answer is twenty-five. Selected summaries and visited nodes are different counts: navigation also encounters partial or disjoint regions before stopping. A full-array query may return the root immediately, while a difficult interval follows both boundaries.

At each depth, at most two regions are partially intersected by the query’s endpoints. Fully contained regions contribute their cached summary and stop; disjoint regions contribute nothing and stop. This bounds the remaining frontier and gives logarithmic query work when each combination is constant work. Point replacement follows one root-to-leaf path and recomputes its ancestors. Building all summaries takes linear combinations.

These are operation counts under a model, not measured seconds or a universal time-limit prediction. The update/query mix, cache behavior, summary size and language representation affect actual performance.

## A summary operation needs a two-sided identity

Let `op(a,b)` combine adjacent summaries, and let `e` represent an empty range. The required algebra is a **monoid**: `op` is associative and `op(e,x) = op(x,e) = x`. Commutativity is not required. [AtCoder Library’s segment-tree specification](https://atcoder.github.io/ac-library/production/document_en/segtree.html) states both these properties and the cost assumption for its operations.

| Query | Summary and combination | Empty identity |
|---|---|---|
| Sum | Add integer totals | Zero |
| Minimum | Take the smaller value | A valid positive-infinity representation or domain maximum |
| Maximum | Take the larger value | A valid negative-infinity representation or domain minimum |
| GCD | Combine nonnegative magnitudes with GCD | Zero |
| XOR | Bitwise XOR | Zero |
| Mean | Add `(sum, count)` pairs, divide only when requested | `(0,0)` |
| Ordered concatenation | Append the right sequence after the left | Empty sequence |

Scalar averaging is not associative: averaging zero and zero first, then averaging with nine, gives 4.5 rather than the correct three-observation mean of three. Retaining `(sum,count)` fixes the lost information. An empty mean remains undefined even though its summary identity is valid; the caller must handle count zero before division.

A median cannot generally be reconstructed from just two child medians. That does not prohibit every segment-tree-based order-statistics structure: richer summaries or nested structures can retain more information, with their own space and combination costs. “Associative summary” and “constant-size, constant-time summary” are separate requirements.

Floating-point addition also rounds and is not exactly associative. Decide whether the numerical contract tolerates regrouping error. The examples use exact integer domains or an explicit modular ring; they do not present a floating-point fold as bit-for-bit equivalent to every left-to-right sum.

### Preserve order in an iterative query

[SegmentAlgorithms.kt](../examples/SegmentAlgorithms.kt) contains a generic tree whose summaries are immutable and whose combination function is pure. The iterative query maintains a left accumulator and a right accumulator. A selected left block is appended to the left result; a selected right block is **prepended** to the right result. Combine left with right only at the end.

```kotlin
import segments.SegmentTree

fun main() {
    val tree = SegmentTree(listOf("a", "b", "c", "d", "e"), "") { a, b -> a + b }
    check(tree.prod(1, 5) == "bcde")
    tree.set(2, "X")
    check(tree.prod(1, 5) == "bXde")
    check(tree.all() == "abXde")
}
```

Reversing the right accumulation may pass every sum test because addition commutes, while producing the wrong sequence here. This string example verifies order, not constant-time combination: copying a long concatenation costs more than combining two fixed-size integers. [The library source](https://raw.githubusercontent.com/atcoder/ac-library/master/atcoder/segtree.hpp) uses the same ordered-accumulator principle in its retrieved implementation snapshot.

A mutable identity shared among many tree slots, or a combiner that changes its operands in place, can invalidate unrelated summaries. The generic class’s purity and immutability requirements belong to its API. It does not attempt to prove arbitrary user-supplied functions associative at runtime.

## Storage is a layout choice

A recursively split nonempty array with `n` leaves has `2n - 1` actual tree nodes. When `n` is not a power of two, this split tree need not be complete in the heap’s left-filled sense. Heap-style array indexing can leave gaps, so reserving `4n` slots is a convenient linear bound for a common recursive layout. Reserved capacity is not the same as actual node count.

The generic implementation instead pads the leaf count to a power of two `M >= max(1,n)` and reserves `2M` slots with one-based node indexing. Padding contains the identity, so it does not change the aggregate. This is still linear storage. A compact iterative `2n` layout is also possible with the corresponding query/update algorithm; declaring every `2n` allocation inherently wrong confuses layouts.

The padded layout keeps the whole-array root in the intended left-to-right order. Do not transplant root-index assumptions between compact and padded implementations, especially for noncommutative operations. Allocation arithmetic is checked before creating storage. [Java’s exact arithmetic helpers](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Math.html) describe the checked operations used by the Kotlin/JVM example; resource exhaustion remains a separate runtime outcome.

For `n = 0`, construction stores only identities and performs no recursive build. Query `[0,0)` succeeds; replacing point zero is invalid. The original recursive pattern `[0,n-1]` needs an explicit empty case or it can recurse through an invalid interval. Consistent half-open bounds avoid special “minus one” endpoints in the public interface.

### Numeric range is part of the result contract

The exact `SumTree` wrapper accepts `Int` leaves and returns `Long` sums. Even an `Int`-sized array of the largest-magnitude `Int` values has mathematical sums within signed `Long`, so this specific domain has a useful bound. Arbitrary `Long` leaves would not have the same guarantee. [Integer’s documented limits](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Integer.html) define the leaf domain; neither the aggregate type name nor a wider cast alone proves safety for every input.

```kotlin
import segments.SumTree

fun main() {
    val source = intArrayOf(1, 3, 5, 7)
    val tree = SumTree(source)
    check(tree.sum(1, 3) == 8L)
    tree.set(1, 10)
    check(tree.sum(0, 4) == 23L)
    check(source[1] == 3) // The source array is preserved.
}
```

The implementation copies initial values into its own summaries. An external change to the original array does not update the tree, and a tree replacement does not silently mutate that original array. A different API could promise synchronized ownership, but it must maintain that promise rather than expose a stale source array as authoritative.

## Lazy propagation needs a compatible action

A point tree can update an interval by replacing each affected leaf separately, costing up to `O(k log n)` for `k` points. A direct recursive traversal can instead touch the affected region in linear work; these are different baselines. Lazy propagation avoids descending to every covered leaf when the update can be applied to a whole summary and composed with earlier deferred updates.

For range addition on sums, adding `b` to every element changes a length-`length` sum by `b * length`. A bare sum is insufficient unless length is supplied by the interval or stored in the summary. More generally, an update mapping must preserve combination: applying the update to a combined summary must equal combining the independently updated adjacent summaries. Mappings must include an identity and be closed under composition. [AtCoder’s lazy-tree specification](https://atcoder.github.io/ac-library/production/document_en/lazysegtree.html) states this action model and includes the cost of mapping and composition.

Not every associative summary supports every interval update in constant time. Arrays `[2,4]` and `[2,2]` have the same length and GCD, but adding one produces GCD one and three respectively. Therefore `(gcd,length)` alone cannot determine the result of a uniform addition. Likewise, sum and length alone do not determine a range `chmin` result; additional extrema information and a different analysis may be necessary.

### Pick one meaning for a pending tag

The supplied lazy tree maintains this convention:

- A node’s sum already includes the updates recorded in **its own** tag.
- Its children may not include that tag until the node is pushed.
- Before descending through a node, apply its pending mapping to both child summaries and compose it into their tags, then reset the parent tag to identity.

Consequently, a fully covered query can return the current node sum without first pushing it. A partial query must push before relying on its children. A partial update must do the same, then recompute the parent after repairing the children. An untouched descendant can legitimately exclude an ancestor’s pending action; claiming that every stored node always includes every ancestor tag is too strong.

Another implementation can store debt that has not yet been applied to its own node sum, provided it applies that debt before reading the sum. The two conventions are both possible. Mixing their rules applies updates twice or misses them. [The retrieved lazy-tree source](https://raw.githubusercontent.com/atcoder/ac-library/master/atcoder/lazysegtree.hpp) illustrates the already-applied-to-node convention through `all_apply` and `push`.

A partial query may mutate the representation by pushing tags even though it does not change logical values. This matters for concurrency and persistent versions. A read-looking API is not automatically safe to call without synchronization or to run against shared immutable nodes.

## Assignment and addition expose composition order

Represent an element update as `f(x) = a*x + b`. Addition has `a=1`; assignment has `a=0`; identity is `(1,0)`. For summary `(sum,length)`, the new sum is `a*sum + b*length`. Length itself is unchanged.

If old pending mapping is `g(x) = c*x + d` and a new mapping `f` arrives, the deferred action must be **new after old**:

$$
(f\circ g)(x)=a(cx+d)+b=(ac)x+(ad+b).
$$

Addition-only tags commute and can hide an order bug. Assigning four before an addition of three produces seven, whereas applying that assignment last discards the earlier addition and leaves four. These completed states provide a small decisive test for the composition direction.

```mermaid
flowchart LR
    A["Initial [1,2,3,4]: sum 10"] -->|"assign zero"| B["Sum 0; children pending (0,0)"]
    B -->|"add five"| C["Sum 20; children pending (0,5)"]
    C -->|"push for a partial query"| D["Child sums 10 each; parent tag (1,0)"]
```

Assigning zero is a real action `(0,0)`, distinct from identity `(1,0)`. Using zero as “no assignment pending” loses that operation. A separate presence flag or an explicit tag type solves the same problem in a non-affine assignment implementation.

```kotlin
import segments.LazyAffineSum

fun main() {
    val tree = LazyAffineSum(longArrayOf(1, 2, 3, 4))
    tree.rangeAssign(0, 4, 0)
    tree.rangeAdd(0, 4, 5)
    check(tree.sum(0, 4) == 20L)
    check(tree.sum(1, 2) == 5L)
    tree.validate()
}
```

This Kotlin class explicitly computes **modulo 1,000,000,007**. Inputs and tags are normalized before multiplication, and each intermediate product/sum remains within signed `Long` for this fixed modulus. The modulus is part of its API; changing it arbitrarily can invalidate that safety argument. A modular result must not be mistaken for an exact revenue or count total.

The accompanying Python `AffineSum` supports exact integers by default and an optional modulus. [Python’s integer contract](https://docs.python.org/3/library/stdtypes.html#numeric-types-int-float-complex) provides arbitrary precision, but larger integers carry larger arithmetic and storage costs. A logarithmic count of visited tree nodes is not automatically logarithmic bit-operation time when values grow substantially.

```python
from segment_models import AffineSum

values = AffineSum([1, 2, 3, 4])
values.apply(0, 4, 0, 4)  # Assign four.
values.apply(1, 3, 1, 3)  # Add three to the middle two.
assert values.materialize() == [4, 7, 7, 4]
assert values.query(0, 4) == 22
values.validate()
```

Both implementations validate half-open ranges before mutation, accept empty updates as no-ops and have an explicit empty-tree branch. Their checkers recompute the relation between a node’s own tag, child summaries and length without first pushing away every tag. Independent naive-array updates verify actual values as well, so a self-consistent but wrong tag convention cannot pass solely by agreeing with itself.

## Choose the simplest structure that meets the operation mix

| Requirement | Useful starting point | Condition to retain |
|---|---|---|
| Static range sums | Prefix sums | Constant-time difference after linear preprocessing |
| Point additions and range sums | Fenwick tree | Arithmetic and additive-inverse conventions matter |
| Point replacement and general ordered range fold | Segment tree | Associative merge, identity and summary cost |
| Static range minimum/maximum/GCD | Sparse table | Overlapping-block constant queries require idempotence |
| Compatible interval actions and range folds | Lazy segment tree | Mapping and chronological composition must be valid |
| Historical point-updated versions | Persistent segment tree | Copy changed paths; preserve shared nodes |

[AtCoder’s Fenwick API](https://atcoder.github.io/ac-library/production/document_en/fenwicktree.html) supports point addition and interval sums. A point replacement can be expressed as an additive difference when the old value is known. Two Fenwick trees can also support interval addition and interval sums, so lazy segment trees are not necessary for every range-add/sum task.

To see the latter, write `D[j]` for the difference array. The sum of the first `x` elements is

$$
\sum_{i<x} A[i]=x\sum_{j<x}D[j]-\sum_{j<x}jD[j].
$$

An interval addition changes two difference positions, while two trees maintain the two prefix moments. This construction does not generalize unchanged to arbitrary assignments or every monoid. [[fenwick-tree]] develops the indexing and update details.

A standard sparse table’s two overlapping blocks work for minimum because duplicate contributions do not change the result. Overlap double-counts a sum. [The sparse-table guide](https://cp-algorithms.com/data_structures/sparse-table.html) distinguishes idempotent overlap from disjoint decompositions and disjoint sparse tables. A single future update does not universally force a segment tree: rebuilding a small static table, batching, or another representation may suit the actual workload. See [[sparse-table]].

An order-statistic search down a segment tree also needs a predicate or summary with the right monotonicity. Finding a prefix count threshold assumes nonnegative counts; signed sums can cross and recross a threshold. The source API’s `max_right`/`min_left` conditions should be read before borrowing their logarithmic bound.

## Extensions change storage and ownership

For a dense `R` by `C` grid with sums or similar compatible rectangle aggregates, a conventional tree of trees uses `O(RC)` storage and supports rectangle queries and point changes in `O(log R * log C)` combination work. That does not by itself supply arbitrary rectangle lazy updates. Sparse coordinates, update type and nested summaries alter the design. [The authored segment-tree guide](https://cp-algorithms.com/data_structures/segment_tree.html) includes concrete 2D, persistent and dynamic variants; those implementations are source reading here, not executions of this chapter’s one-dimensional code.

A persistent point-update tree creates new nodes on the changed root-to-leaf path and shares untouched subtrees. Starting with linear storage, `q` updates can add `O(q log n)` nodes for fixed-size summaries. A lazy persistent implementation must copy shared nodes before pushing or use a query that carries transformations without mutating shared state. Calling the ordinary mutating `push` on an old version breaks persistence. Continue through [[persistent-structures]].

A dynamic or implicit segment tree allocates only touched paths over a large coordinate universe of size `U`. Point updates can create `O(log U)` nodes apiece rather than allocate a leaf for every coordinate. Coordinate compression is another option when relevant coordinates are known. Compression preserves order, but not physical interval length: an update representing an integral or covered distance must retain the original gap lengths rather than use compressed index count blindly.

Merge-sort trees, nested ordered structures, and specialized conditional-update designs answer more demanding rank or range questions with different summaries and bounds. Graph path decompositions can reduce a path to several array ranges, adding another factor and possible orientation issues. The monoid’s left-to-right order still matters if the path aggregate does not commute.

The term “segment tree” also appears in computational geometry for storing intervals and answering stabbing/intersection questions. Relate those constructions carefully to this fixed-array range-fold tree rather than asserting a single precise invention history from an unverified citation. Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* explains augmentation principles; de Berg and coauthors’ *Computational Geometry* develops geometric range structures. Edition and problem model matter when choosing the relevant chapter.

## Practice the invariant before the variant

Run `python3 check_segments.py` in the [examples directory](../examples/check_segments.py). The [verification receipt](../../../900-system/_audits/segment-tree-checks-2026-10-31.json) records actual Kotlin/Python examples, versions, source hashes and inspected visuals. Finite test enumerations complement the algebraic argument; they do not prove an arbitrary user-supplied monoid or action correct.

Begin with a static prefix-sum comparison, then point-replaced range sum. Test empty arrays, singletons, non-power-of-two sizes, empty intervals and rejected endpoints. Use positive data for a minimum query so an incorrect zero identity becomes visible. Add GCD with a safe magnitude representation, and ordered concatenation to expose reversed accumulators.

For lazy updates, test a fully covered range followed by a partial query, a partial update under a pending root tag, zero assignment, negative values, and both orders of assignment and addition. A test suite containing only additions cannot reveal every composition-order defect. Numeric extremes need the declared exact or modular domain rather than an accidental overflow expectation.

The original practice route remains useful: mutable range sums, counting smaller later values, range-sum counts, falling-square overlap and calendar concurrency. Coordinate compression, sweep-line order, assignment-versus-addition and the chosen summary determine which variant each problem needs. Continue with [[fenwick-tree]] for a smaller additive structure, then [[sparse-table]] for static queries and [[persistent-structures]] for historical versions.
