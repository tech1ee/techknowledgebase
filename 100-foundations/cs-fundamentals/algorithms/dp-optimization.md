---
title: "DP Optimization Techniques"
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/expert
related:
  - "[[dynamic-programming]]"
  - "[[dp-patterns]]"
prerequisites:
  - "[[dynamic-programming]]"
  - "[[dp-patterns]]"
  - "[[binary-search-pattern]]"
  - "[[segment-tree]]"

reading_time: 55
difficulty: 9
---

# DP Optimization Techniques

A faster recurrence must answer the same problem as the slower one. If an optimization skips a predecessor, there must be a reason that predecessor cannot improve the result. A line envelope supplies a dominance argument; monotone split points supply search bounds; a subset transform shares repeated aggregations; matrix powers compose repeated transitions. Similar-looking formulas do not automatically provide those guarantees.

This is the third step after [[dynamic-programming]] and [[dp-patterns]]. It retains an unrestricted reference beside each partition optimization and checks accelerated results against small complete searches. [[computational-geometry]] supplies the orientation and exact-arithmetic background for envelopes, while [[segment-tree]] and [[divide-and-conquer]] explain the underlying search organizations. [[number-theory]] explains modular arithmetic without treating a modulus as a repair for overflow.

The complete [Python implementation](../examples/dp_optimization_models.py) and [Kotlin implementation](../examples/DPOptimizations.kt) cover monotone hulls, coordinate-compressed Li Chao trees, divide-and-conquer partitioning, Knuth's adjacent-merge specialization, subset/superset transforms and their additive inverses, matrix powers, linear recurrences, and fixed-length walk counts. Python also includes a causal affine-DP wrapper and generic forward subset aggregation. Run [check_dp_optimization.py](../examples/check_dp_optimization.py) to execute the references and all displayed programs. Python examples assume the companion directory is on `PYTHONPATH`; Kotlin examples import the compiled companion.

## Line envelopes: algebra first, eligibility second

Consider

$$
D_i=\min_{j<i}\{D_j+b_j a_i\},\qquad D_0=0.
$$

Each completed predecessor $j$ defines the line $y=b_jx+D_j$. Evaluating the recurrence is a minimum-line query at $x=a_i$. Insert the line for state zero, query for state one, then insert the newly completed state one. Continuing this sequence preserves $j<i$. Sorting all lines before solving is generally impossible because their intercepts contain answers not yet computed. Even if every intercept were known, inserting ineligible future states could change the problem.

The Python `affine_dp` pre-registers the query coordinates for a Li Chao tree, but inserts each line only after its state is solved. Knowing future query positions does not grant permission to use future answers. For `a = [0, 1]` and `b = [5, -100]`, the second state's answer is five. Inserting its own line prematurely could manufacture a lower answer from an invalid predecessor.

An envelope can be understood through three hypothetical tariffs: $A(x)=50+10x$, $B(x)=100+5x$, and $C(x)=200+2x$ for nonnegative distance. The best tariff changes at ten and $100/3$, not thirty. Although A and C intersect at $18.75$, B is cheaper there, so that intersection is not an active envelope breakpoint. Pairwise intersections and useful envelope transitions are different objects.

```mermaid
flowchart LR
    A[Completed state j] --> B[Eligible line: slope b_j, intercept D_j]
    B --> C[Query at a_i using only j less than i]
    C --> D[Compute D_i]
    D --> E[Insert state i for later queries]
```

![Lower line envelope and counted candidates for partition and merge optimizations](../figures/dpo-envelope-candidates.png)

The left panel plots the declared tariffs and their lower envelope. The other panels count actual candidates for weights `1..n`: four nonempty squared-sum groups and adjacent binary merging, each compared with unrestricted search. Their vertical axes are logarithmic candidate counts, not elapsed time. The [plot source](../examples/plot_dp_optimizations.py) exports these analytic and counted quantities.

### A checked monotone hull

The supplied minimum hull accepts nonincreasing slopes and nondecreasing query coordinates. Equal slopes are resolved first: retain the smaller intercept, because the other parallel line is never better. After removing equal slopes, let three candidates have $m_1>m_2>m_3$. Their consecutive intersection coordinates are

$$
x_{12}=\frac{b_2-b_1}{m_1-m_2},\qquad
x_{23}=\frac{b_3-b_2}{m_2-m_3}.
$$

The middle line is unnecessary when $x_{12}\ge x_{23}$, because its competitors meet before it can own an interval of the lower envelope. Both denominators are positive; cross multiplication therefore compares their ordering directly with exact Python integers or Kotlin `BigInteger` products. Equality at a breakpoint is covered by the same rule, so a redundant line can be removed without choosing a floating-point epsilon.

At an increasing query coordinate, remove the front line while the next line is at least as good. Its smaller slope means it will remain at least as good at every later coordinate. Each line enters once and can leave each end only once, so the total hull work over $L$ insertions and $Q$ queries is $O(L+Q)$. This is not a worst-case constant bound for every individual call. The class rejects an increasing input slope or a decreasing query coordinate instead of silently returning an invalid answer; an empty hull returns no value.

If query order is arbitrary, a destructive front-pop hull cannot rewind. A non-destructive envelope can support binary search, or a Li Chao tree can handle arbitrary query order. The [authored envelope and Li Chao explanation](https://cp-algorithms.com/geometry/convex_hull_trick.html) develops this single-intersection structure.

A useful concrete recurrence is $D_i=\min_{j<i}(D_j+(x_i-x_j)^2+c)$. Expanding the square gives the query term $x_i^2+c$ plus lines with slope $-2x_j$ and intercept $D_j+x_j^2$. Nondecreasing positions therefore give nonincreasing slopes and increasing queries. Duplicate positions are valid parallel-line cases, and a negative penalty is still well-defined because predecessor indices make the state graph acyclic.

```python
from dp_optimization_models import MonotoneHull, affine_dp, quadratic_dp

hull = MonotoneHull()
for slope, intercept in [(10, 50), (5, 100), (2, 200)]:
    hull.add(slope, intercept)
assert [hull.query(x) for x in (0, 10, 20, 40)] == [50, 150, 200, 280]
assert affine_dp([0, 1], [5, -100]) == (0, 5)
assert quadratic_dp([0, 1, 3], 2) == (0, 3, 9)
```

### Li Chao on registered coordinates

A Li Chao node keeps the better line at its interval's midpoint. Two distinct lines cross at most once, so the losing line can improve on at most one side. Compare at the left endpoint and midpoint, keep the midpoint winner, and recurse with the loser into the potentially useful half. A query takes the minimum among stored lines on its root-to-leaf path.

This implementation sorts and deduplicates a fixed, nonempty list of integer query coordinates. Its depth is $O(\log q)$ for $q$ distinct registered coordinates, independent of the numerical span between them. Insertions and queries may arrive in arbitrary order; a query at an unregistered coordinate is rejected. Empty-tree queries return no value. Child pointers avoid overflowing a fixed-width heap index as a numerical-domain tree grows. Coordinate comparison and line evaluation still have integer bit costs.

```kotlin
import dpostudy.*
import java.math.BigInteger

fun main() {
    fun b(n: Long) = BigInteger.valueOf(n)
    val tree = LiChao(listOf(b(-2), b(0), b(3)))
    tree.add(b(2), b(3))
    tree.add(b(-1), b(4))
    check(tree.query(b(3)) == b(1))
    check(tree.query(b(-2)) == b(-1))
    check(quadraticDP(listOf(b(0), b(1), b(3)), b(2)) == listOf(b(0), b(3), b(9)))
}
```

## Divide-and-conquer partitioning: narrow candidates across a row

Let $D_g(r)$ be the minimum cost of splitting the prefix `[0, r)` into exactly $g$ nonempty contiguous groups. For an interval cost $C(l,r)$,

$$
D_g(r)=\min_{g-1\le k<r}\{D_{g-1}(k)+C(k,r)\}.
$$

The base is $D_0(0)=0$; other zero-group prefixes are unreachable. Unreachable predecessors remain absent values, so even a negative interval cost cannot accidentally make an impossible state feasible. The implementations skip absent predecessors and keep a consistent **leftmost** minimizer on ties. More groups than elements is impossible, and the empty prefix with zero groups has cost zero.

Suppose the leftmost optimal split in a fixed row never decreases as $r$ increases. Solve the middle output by scanning its legal candidate range. The left half then needs no split greater than that middle optimum, and the right half needs no smaller split. This reduces repeated search across outputs; it does not mean each middle scan has logarithmically many candidates.

```mermaid
flowchart TD
    A[Compute row midpoint: scan legal split candidates] --> B[Left outputs: upper split bound is midpoint optimum]
    A --> C[Right outputs: lower split bound is midpoint optimum]
    B --> D[Recurse with narrowed ranges]
    C --> E[Recurse with narrowed ranges]
```

At a recursion depth, candidate intervals partition the search range apart from shared boundary points. Their total scan work is linear in the row width, up to the number of active subproblems. Over logarithmically many depths this gives $O(n\log n)$ cost evaluations per row and $O(gn\log n)$ across $g$ groups, assuming constant-time interval costs. Prefix sums can supply those costs without rescanning each group.

For the concrete squared-sum cost, require nonnegative values. With $a\le b\le c\le d$, write the sums of `[a,b)`, `[b,c)`, and `[c,d)` as $x,y,z$. Then

$$
C(a,c)+C(b,d)-C(a,d)-C(b,c)=-2xz\le0.
$$

This Monge, or quadrangle, inequality is a sufficient condition for ordered row minimizers: adding a previous-row value to each candidate does not change the cross-difference. To see why the tie convention matters, suppose outputs $r_1<r_2$ choose crossing splits $k_1>k_2$, and define $F(k,r)=D_{g-1}(k)+C(k,r)$. Since $k_2$ is a smaller legal candidate at $r_1$, choosing the leftmost optimum $k_1$ requires $F(k_1,r_1)<F(k_2,r_1)$; optimality at $r_2$ also gives $F(k_2,r_2)\le F(k_1,r_2)$. Adding these contradicts the Monge inequality $F(k_2,r_1)+F(k_1,r_2)\le F(k_2,r_2)+F(k_1,r_1)$, so such crossing splits cannot occur. The condition is sufficient rather than necessary; monotone splits can arise for other reasons. The [divide-and-conquer derivation](https://cp-algorithms.com/dynamic_programming/divide-and-conquer-dp.html) explains the search organization.

The generic `partition(..., monotone=True)` requires the caller to prove that monotonicity. It does not certify arbitrary cost callbacks from sampled answers. A test includes a five-element interval-cost table where unrestricted search returns seven but unjustified pruning returns thirteen. `partition_squared` provides a checked nonnegative-input family with the proof above. Both versions reconstruct group boundaries; summing the declared piece costs then checks that the answer refers to actual nonempty pieces.

```python
from dp_optimization_models import partition_squared

values = [1, 2, 3]
fast = partition_squared(values, 2)
reference = partition_squared(values, 2, fast=False)
assert fast.cost == reference.cost == 18
assert fast.cuts == (0, 2, 3)
assert partition_squared([], 0).cuts == (0,)
assert partition_squared([1], 2) is None
```

## Knuth's bounds: two neighboring intervals, two hypotheses

Adjacent binary merging is a concrete interval problem. Merging two adjacent piles costs their combined weight; continue until one pile remains. For nonnegative weights and half-open intervals,

$$
D(i,j)=\min_{i<k<j}\{D(i,k)+D(k,j)+C(i,j)\},
\qquad C(i,j)=\sum_{t=i}^{j-1}w_t.
$$

A singleton needs no merge and has cost zero. The implementation treats an empty sequence the same way. Its split table uses the same half-open convention throughout, with singleton boundary entries initialized before longer intervals.

Knuth's optimization uses the bounds $\mathrm{opt}(i,j-1)\le\mathrm{opt}(i,j)\le\mathrm{opt}(i+1,j)$. A standard sufficient theorem requires both the quadrangle inequality and monotonicity of interval cost under containment: $C(b,c)\le C(a,d)$ for $a\le b\le c\le d$. These cost conditions are not themselves the split-point inequality. For nonnegative interval sums, the quadrangle inequality holds with equality and containment monotonicity follows immediately.

```mermaid
flowchart LR
    A[Shorter interval: opt i,j-1] --> C[Legal split search for interval i,j]
    B[Shorter interval: opt i+1,j] --> C
    C --> D[Intersect bounds with i less than k less than j]
    D --> E[Record leftmost optimum and a merge-plan split]
```

The source sample chooses the rightmost minimizer; our functions choose the leftmost. Reflecting an interval reverses its split indices and converts one convention to the other while preserving both cost hypotheses, so either convention gives the corresponding bounds when it is used consistently.

Search only the neighboring-optimum corridor, clipped to legal interior splits. Corridor widths telescope along diagonals: the total is $O(n^2)$ candidate evaluations across the table, even though unrestricted interval search is cubic. A particular interval can still scan a wide range; constant time per cell is not the guarantee. The companion reconstructs a postorder binary merge plan and checks its total cost separately.

Negative pile weights are rejected because they invalidate the supplied containment proof. Conversely, for nonnegative data, `abs(interval_sum)` equals the interval sum and therefore satisfies these conditions; classifying it as universally incompatible would be wrong. Squared sums require their own assumptions. General matrix-chain multiplication has a split-dependent multiplication term and does not automatically fit this interval-only cost. Merging a fixed number greater than two at each step introduces additional constraints; a “Knuth-like” label is not a proof for it.

Knuth's [1971 publication record](https://api.crossref.org/works/10.1007/BF00264289) identifies *Optimum Binary Search Trees*; Yao's [1980 record](https://api.crossref.org/works/10.1145/800141.804691) identifies *Efficient Dynamic Programming Using Quadrangle Inequalities*. Those records verify attribution and chronology, not full-paper reading. The [authored Knuth discussion](https://cp-algorithms.com/dynamic_programming/knuth-optimization.html) states the sufficient conditions used here. An optimal-search-tree implementation also needs a precise successful/unsuccessful search-frequency model; it is not simply this pile-merging function renamed.

```kotlin
import dpostudy.*
import java.math.BigInteger

fun main() {
    val values = listOf(1L, 2L, 3L).map { BigInteger.valueOf(it) }
    check(partitionSquared(values, 2)?.cost == BigInteger.valueOf(18))
    val fast = adjacentMerge(values)
    val reference = adjacentMerge(values, fast = false)
    check(fast.cost == reference.cost && fast.cost == BigInteger.valueOf(9))
    check(fast.splits.size == 2)
}
```

## Subset transforms: factor the aggregation by bits

For every mask, the subset zeta transform computes $F(S)=\sum_{T\subseteq S}A(T)$. Enumerating every `(S,T)` pair takes $3^n$ total pairs: each bit is absent from S, present only in S, or present in both. It is the all-mask computation that has this bound; one fixed mask has $2^{|S|}$ subsets. The [submask-count derivation](https://cp-algorithms.com/algebra/all-submasks.html) explains this distinction.

Process one bit at a time. After processing a set of bit positions, an entry aggregates exactly the masks obtainable by clearing any of those positions while preserving all unprocessed positions. For a set destination bit, combine the entry with its partner whose bit is clear. The two collections are disjoint, so no subset is counted twice. Repeating this for all bits performs $n2^{n-1}$ additions when $n>0$, using $2^n$ cells.

```mermaid
flowchart LR
    A[Before bit b: processed-bit subsets already aggregated] --> B[Destination has bit b set]
    A --> C[Partner has bit b clear]
    B --> D[Disjoint groups: retain b or clear b]
    C --> D
    D --> E[Combine once, then move to the next bit]
```

For superset sums, update destinations with the bit clear from partners with it set. Reversing numerical mask iteration alone does not turn subsets into supersets. During a single bit stage, the partner side is not updated, so ascending or descending mask order can work with the correct destination/source rule. The bit loop remains the stage boundary.

Additive Möbius inversion replaces each stage's addition by subtraction. It works over integers and over residues modulo any positive modulus, because its inverse stages use subtraction rather than division. Under modulus one every value is zero, and inversion recovers those normalized residues. The [SOS tutorial](https://usaco.guide/adv/dp-sos?lang=cpp) supplies the processed-bit interpretation.

Forward aggregation is not restricted to addition: associative commutative operations such as minimum, maximum, or XOR can combine the same disjoint groups. An inverse needs additional algebraic structure. Maximum loses information: arrays `[2, 1]` and `[2, 2]` produce the same subset maxima. Subtraction cannot recover which original array was supplied. The Python `subset_fold` exposes forward aggregation, while `zeta(..., inverse=True)` specifically implements additive inversion.

```python
from dp_optimization_models import zeta, subset_fold

values = [1, 2, 3, 4]
assert zeta(values) == (1, 3, 4, 10)
assert zeta(values, supersets=True) == (10, 6, 7, 4)
assert zeta(zeta(values), inverse=True) == tuple(values)
assert zeta(zeta(values, modulus=6), inverse=True, modulus=6) == tuple(values)
assert subset_fold([2, 1], max) == subset_fold([2, 2], max)
```

Array length must be a nonzero power of two; length one represents a zero-bit universe. An empty vector does not. Deriving the bit count from the validated length avoids a mismatched `n` argument or an overflowing `1 shl n` calculation. Allocation and integer-size costs remain real even when the transform's operation count is optimal for this representation.

## Matrix powers: compose a stationary transition

A fixed linear transition $v_{t+1}=Mv_t$ gives $v_{t+s}=M^s v_t$. Associativity permits repeated squaring; commutativity is unnecessary. For a $k$-term recurrence with coefficients $c_1,\ldots,c_k$, use the state `[f(t), f(t-1), ..., f(t-k+1)]`. The companion matrix's first row is the coefficients and its remaining rows shift older values down.

The implementation accepts initial values `[f(0), ..., f(k-1)]`. If the requested index is smaller than $k$, return its initial value. Otherwise raise the companion matrix to `index - k + 1` and apply it to the reversed initial vector. This handles Fibonacci and higher-order recurrences without an incorrect one-size-fits-all `M^(n-1)` base. An affine constant can be represented by adding a coordinate fixed at one. If the coefficients vary with time, each step can use a different matrix, so one stationary power is justified only after an additional structure, such as a known repeating block of transitions, has been proved.

The exponent is nonnegative. At exponent zero, return the identity, normalized under the chosen modulus. A negative exponent would require an inverse and a different contract. Python uses exact integers and Kotlin uses `BigInteger`; reducing a product **after fixed-width overflow** cannot restore it. Neither can a `multiplyMod` helper that performs the same overflowing multiplication internally. The [official BigInteger API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigInteger.html) documents the exact numeric operations used.

```mermaid
flowchart LR
    A[Exponent 13: binary 1101] --> B[Powers needed: M, M⁴, M⁸]
    B --> C[Three squarings build M², M⁴, M⁸]
    C --> D[Three accumulator products select the set bits]
    D --> E[M¹³ with six matrix multiplications in this implementation]
```

For a positive exponent $e$, the supplied loop performs `floor(log2(e))` squarings and `popcount(e)` accumulator products, avoiding an unused final square. At $10^9$, those counts are twenty-nine and thirteen: forty-two matrix multiplications, not exactly thirty. Exponent zero performs none. The [binary-exponentiation derivation](https://cp-algorithms.com/algebra/binary-exp.html) explains the logarithmic composition count. Dense multiplication costs $O(k^3)$ scalar operations, so the power costs $O(k^3\log e)$; direct scalar recurrence evaluation costs $O(ke)$, and a transition matrix–vector step costs $O(k^2)$.

Exact Fibonacci output at index $e$ has $\Theta(e)$ bits, so logarithmically many matrix products do not imply logarithmic bit work or a small output. Modular answers keep value sizes bounded by the modulus. Signed coefficients are allowed, and every modular entry is normalized to a residue from zero through modulus minus one. A prime-field assumption is unnecessary.

```python
from dp_optimization_models import matrix_power, linear_recurrence, count_walks

power = matrix_power([[1]], 10**9)
assert (power.squarings, power.accumulator_products) == (29, 13)
assert matrix_power([[3]], 0, modulus=1).matrix == ((0,),)
assert linear_recurrence([1, 1], [0, 1], 100) == 354224848179261915075
assert linear_recurrence([2, -1], [0, 1], 100, modulus=6) == 4
assert count_walks([[0, 2], [1, 0]], 2) == ((2, 0), (0, 2))
```

An adjacency entry records directed edge multiplicity. Its $e$th power counts **walks of exactly $e$ edges**, including repeated vertices and edges, not only simple paths. At length zero the identity counts one empty walk from each vertex to itself. Parallel edges contribute distinct choices, and loops are permitted. For a walk from $u$ to $v$ with $t+1$ edges, choosing its penultimate vertex $w$ partitions the possibilities into disjoint classes, and each class has $(A^t)_{uw}A_{wv}$ choices because an earlier walk can be followed by any of the corresponding final edges. The [fixed-length walk derivation](https://cp-algorithms.com/graph/fixed_length_paths.html) proves the multiplication rule by concatenating choices. Other semirings can express exact-length minimum-cost walks, but that min-plus variant is not implemented here.

```kotlin
import dpostudy.*
import java.math.BigInteger

fun main() {
    fun b(n: Long) = BigInteger.valueOf(n)
    val values = listOf(b(1), b(2), b(3), b(4))
    check(zeta(zeta(values), inverse = true) == values)
    val p = matrixPower(listOf(listOf(b(1))), b(1_000_000_000))
    check(p.squarings == 29 && p.accumulatorProducts == 13)
    check(linearRecurrence(listOf(b(1), b(1)), listOf(b(0), b(1)), b(100)) == BigInteger("354224848179261915075"))
    check(countWalks(listOf(listOf(b(0), b(2)), listOf(b(1), b(0))), b(2))[0][0] == b(2))
}
```

## Compare guarantees and verify the original objective

| Technique | Required structure | Executed improvement | Important boundary |
|---|---|---|---|
| Monotone hull | Ordered slopes and ordered query coordinates | Amortized constant hull operations | Equal slopes and causal eligibility explicit |
| Compressed Li Chao | Lines cross at most once; registered query coordinates | $O(\log q)$ operations | Arbitrary insertion/query order; unknown coordinate rejected |
| Divide-and-conquer row | Proven monotone leftmost minimizers | $O(gn\log n)$ cost evaluations instead of $O(gn^2)$ | Exactly $g$ nonempty groups; cost-query work additional |
| Knuth adjacent merging | Nonnegative interval sums satisfy both sufficient conditions | $O(n^2)$ instead of $O(n^3)$ candidates | Binary adjacent merge model; consistent half-open intervals |
| Subset/superset zeta | Bitwise disjoint aggregation stages | $O(n2^n)$ instead of $O(3^n)$ all-mask work | Additive inverse needs a group; forward maxima lose information |
| Dense matrix power | Repeated stationary associative composition | $O(k^3\log e)$ scalar work | Growing exact integers, exponent zero, modulus one, and walk semantics |

The [test suite](../examples/test_dp_optimization_models.py) contains thirty-two named Python cases. Direct line minima validate hulls under ties and arbitrary Li Chao insertion orders. Complete predecessor scans validate affine and squared recurrences, all cut combinations validate group costs, and all adjacent merge orders validate the Knuth specialization. Independent mask enumeration checks transforms and inversion; repeated matrix products and explicit edge-sequence enumeration check powers and walk counts. A deliberately invalid Monge example demonstrates the result of unjustified pruning rather than pretending the generic optimizer proves its own precondition. Thirty-one Kotlin conditions and three complete native mains check the same contracts separately.

Optimization should preserve more than a numeric sample. Reconstructed partition boundaries and merge plans verify that the answer still refers to legal objects. Candidate counters compare actual search work without inventing elapsed time or speedup factors. After a recurrence passes these references, choose a technique whose proof matches its structure; use [[cs-fundamentals-overview]] to continue through the remaining algorithm families.
