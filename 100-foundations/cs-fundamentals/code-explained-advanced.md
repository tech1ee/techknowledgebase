---
title: Advanced Code Explained
created: 2026-02-09
modified: 2026-11-01
type: tutorial
status: published
tags:
  - topic/cs-fundamentals
  - type/tutorial
  - level/advanced
related:
  - "[[code-explained-from-zero]]"
  - "[[string-algorithms]]"
  - "[[dynamic-programming]]"
  - "[[network-flow]]"
  - "[[computational-geometry]]"
prerequisites:
  - "[[code-explained-from-zero]]"
  - "[[arrays-strings]]"
  - "[[recursion-fundamentals]]"
  - "[[dynamic-programming]]"
aliases:
  - Продвинутый код с объяснением каждой детали
reading_time: 100
difficulty: 8
---

# Advanced Code Explained

A useful walkthrough connects an operation to the fact that makes it legal. A table entry must mean something before a recurrence updates it; a geometric sign must have the same convention as the function consuming it; an inverse transform must undo the scaling introduced across all its stages. Reading code this way reveals errors that a familiar algorithm name or a correct-looking sample comment can hide.

This chapter retains nine connected areas from the original tutorial: strings, interval/subset/tree DP, DP optimization, modular arithmetic, suffix indexing, flow, FFT/NTT, tree decompositions and geometry. Start with [[code-explained-from-zero]], then follow each section’s invariant into its [complete Python engines](examples/advanced_walkthrough_models.py) and [native companion](examples/AdvancedWalkthrough.kt). Shared implementations remain linked where earlier chapters already provide the full algorithm, so the walkthrough can explain their integration without maintaining conflicting copies.

The native [matching](examples/StringAlgorithms.kt), [prefix and suffix](examples/StringPatterns.kt), [optimization](examples/DPOptimizations.kt), [number-theory](examples/NumberAlgorithms.kt) and [flow](examples/FlowAlgorithms.kt) companions supply the shared implementations, and their contracts remain the same when this chapter combines them.

For each example, identify the state, derive the transition, inspect one difficult case and account for representation costs. These are learning outcomes rather than contest-rating thresholds: a rating does not establish that someone can justify a recurrence or safely integrate a mutable index.

```mermaid
flowchart LR
  A["Define state and input meaning"] --> B["Derive transitions and a processing order"]
  B --> C["Check arithmetic, ownership and output"]
  C --> D["Execute a small independent reference"]
  D --> E["Then choose an optimization whose hypotheses hold"]
```

## String arithmetic records candidates and reusable equality

A polynomial fingerprint treats tokens as digits of a base-`b` expression modulo `q`. Prefix fingerprints let a half-open substring `[l,r)` remove the contribution before `l` by subtracting `h[l]*b^(r-l)` from `h[r]`. The operation count is constant after preprocessing, while the stored arrays and arithmetic operand sizes remain part of the cost.

The [prefix-hash companion](examples/string_pattern_models.py) owns those arrays and the parameters that define them. Its `equal_ranges` method checks lengths, fingerprints and actual tokens, because unequal strings can have the same fingerprint even with a large prime modulus and ordinary lowercase input. `zaagjrbu` and `rjefckql` provide such a concrete collision for base 31 and modulus 1,000,000,007 under the original encoding.

```python
from string_pattern_models import PrefixHashes
from string_models import kmp_search, z_search

h = PrefixHashes('zaagjrburjefckql')
assert h.substring_hash(0, 8) == h.substring_hash(8, 16)
assert not h.equal_ranges(0, 8, 8, 16)
assert z_search('a$', 'a') == (0,)
assert kmp_search('abxabcabcaby', 'abcaby').positions == (6,)
```

The Z implementation keeps a verified half-open prefix copy `[left,right)`. At an interior position it reuses `min(right-i,Z[i-left])`, then compares only what lies beyond that known equality. A literal `$` between pattern and text is unsafe when input can contain it; the shared matcher uses a private out-of-alphabet token instead.

KMP retains the length of a matched border. On mismatch, `j=pi[j-1]` follows the next possible border without moving the text cursor backward; after a complete match, the same fallback preserves overlaps. [[string-algorithms-advanced]] develops both proofs, safe concatenation and the correct all-occurrence cost of verified rolling hashes.

The native string companions report UTF-16-unit positions, whereas Python reports code-point positions. A visible character can span several units or code points, and normalization can change offsets, so a client highlighting source text needs the chosen token model and an offset map rather than a bare integer labelled “character position.”

```mermaid
flowchart LR
  A["Fingerprint or retained prefix evidence"] --> B["Which equality does it actually prove?"]
  B --> C["Hash equality needs token verification"]
  B --> D["KMP border or Z-box reuses proven token equality"]
```

## Interval DP follows the dependency length

For matrices `A_i` with dimensions `p[i]` by `p[i+1]`, define `dp[i][j]` as the minimum scalar-multiplication count for that consecutive chain. A split after `k` costs `dp[i][k]+dp[k+1][j]+p[i]*p[k+1]*p[j+1]`. Every dependency is shorter than the interval being solved, so increasing interval length provides the correct processing order.

One matrix needs no multiplication. For dimensions `[10,20,30,40]`, left association costs 18,000 and right association costs 32,000. These are arithmetic-operation counts for the specified matrix-chain model, not elapsed times for a particular matrix library.

```python
from advanced_walkthrough_models import matrix_chain, min_cuts

assert matrix_chain([10, 20, 30, 40]) == 18000
assert matrix_chain([2000, 2000, 2000, 1]) == 8000000
assert matrix_chain([]) == matrix_chain([7]) == 0
assert min_cuts('aab') == 1
assert min_cuts('') == 0
```

Intermediate costs need sufficient precision even when the final answer is small. With dimensions `[2000,2000,2000,1]`, a worse split contains an eight-billion multiplication; wrapping that value into a negative `Int` can make the minimum choose the wrong branch instead of the valid eight-million optimum. The native implementation uses `BigInteger` for every cost before comparison.

Palindrome partitioning has a different interval predicate. First compute whether `text[i:j+1]` is a palindrome from matching endpoints and the shorter interior; then let a prefix table minimize cuts over legal final pieces. The prefix base value `-1` makes one whole palindromic piece require zero cuts, while the empty-string API explicitly returns zero before entering that recurrence.

```mermaid
flowchart TB
  A["Interval [i,j]"] --> B["Choose split k"]
  B --> C["Shorter chain [i,k]"]
  B --> D["Shorter chain [k+1,j]"]
  C --> E["Add exact merge cost, then minimize"]
  D --> E
```

## Subset and tree states encode different feasible families

A Hamiltonian-tour state `dp[mask][last]` is the minimum cost of starting at vertex zero, visiting exactly the marked vertices and ending at `last`. Adding one unvisited vertex changes both the mask and endpoint. After the full mask is reached, add the edge back to zero; without that final edge the answer describes a path, not a tour.

There are `n*2^n` logical cells and up to `n` outgoing choices per cell, giving `O(n²2^n)` transition work. The companion checks a declared cell-allocation budget before construction. That budget counts slots rather than promising a byte limit, and a universal “bitmask DP works up to 20” slogan cannot replace the actual workload and representation.

```python
from advanced_walkthrough_models import tsp, independent_tree_sum, tree_diameter

assert tsp([[0, 600000000], [600000000, 0]]) == 1200000000
assert tsp([[7]]) == 0  # A one-vertex tour uses no edge in this API.
assert tsp([]) == 0
edges = [(0, 1), (0, 2), (1, 3)]
assert independent_tree_sum([10, 5, 6, 3], edges) == 13
assert tree_diameter(4, edges) == 3
```

Unreached cells use `None` in Python and nullable values natively. A finite sentinel such as `Int.MAX_VALUE/2` would incorrectly cap the valid 1.2-billion tour above, even though that answer fits `Int`. Here native input costs are `Int` values and supported masks have fewer than 31 vertices, so a sum of tour edges fits `Long`; matrix-chain products need a different arithmetic model.

```mermaid
flowchart LR
  A["Reachable (mask,last)"] --> B["Choose an unvisited next vertex"]
  B --> C["Set its bit and add edge cost"]
  C --> D["Minimize only a real reachable value"]
  D --> E["Full mask adds the return edge"]
```

For an independent set on a tree, `take[v]` includes the vertex weight and every child’s `skip`, while `skip[v]` includes each child’s better state. The two choices are feasible because distinct child subtrees have no cross edges. Applying the same recurrence to a cyclic graph’s DFS tree would discard constraints from the omitted edges.

The companion validates the tree and processes a parent-before-child order in reverse. This avoids recursive call-stack growth on a long chain. Empty selection is allowed, so all-negative weights produce zero; sums use exact integers. Diameter uses the two greatest child depths, and their sum counts edges on the longest path through the current vertex.

```mermaid
flowchart TB
  A["Validated tree and parent order"] --> B["Process children before parent"]
  B --> C["take[v] = weight[v] + child skip values"]
  B --> D["skip[v] = child maxima"]
  C --> E["Best feasible root state"]
  D --> E
```

## Optimize a recurrence only after checking its ordering

For `dp[i]=min_j(dp[j]+a[j]*b[i])`, each prior state supplies a line with slope `a[j]` and intercept `dp[j]`. Querying at `x=b[i]` recovers the transition minimum. This algebra identifies the relevant line problem; it does not automatically establish the monotone orders needed by a deque hull.

The [checked optimization companions](examples/dp_optimization_models.py) require nonincreasing slopes and nondecreasing query coordinates for `MonotoneHull`. A new line removes a middle line only when ordered intersections prove it cannot be optimal. A query can discard an older front line once the next line is at least as good and later queries cannot reverse that decision.

```python
from dp_optimization_models import MonotoneHull, zeta

h = MonotoneHull()
h.add(2, 5)
h.add(2, 1)  # Keep the better intercept for this repeated slope.
h.add(1, 4)
assert h.query(0) == 1
assert h.query(10) == 14
assert zeta([1, 2, 3, 4]) == (1, 3, 4, 10)
assert zeta([1, 2, 3, 4], supersets=True) == (10, 6, 7, 4)
```

Cross multiplication avoids division when comparing intersections, but fixed-width cross products can still overflow; the native hull therefore uses exact arithmetic. A Li Chao structure supplies another contract for arbitrary insertion and query order. [[dp-optimization]] explains those alternatives and the separate hypotheses behind divide-and-conquer or Knuth optimizations.

SOS DP is a transform over subsets. After processing a chosen set of bit positions, the current value sums the original masks that may differ only in those positions. When a bit is present, adding the value with that bit removed joins two disjoint families, so a contribution is counted once. Reverse the bit condition for supersets; the concrete `zeta` implementation validates a nonempty power-of-two array and infers its bit count from its shape.

```mermaid
flowchart TB
  A["Rewrite a DP transition algebraically"] --> B["Do slopes and queries have the required order?"]
  B -->|"Yes"| C["Monotone hull with exact intersection comparisons"]
  B -->|"No"| D["Choose an arbitrary-order representation"]
  E["SOS state"] --> F["Combine disjoint families one bit at a time"]
```

## Modular arithmetic describes residue classes

Extended Euclid returns coefficients satisfying `a*x+b*y=gcd(a,b)`. An inverse modulo `m` exists exactly when the gcd is one; primality of `m` is sufficient for nonzero residues but is not necessary. The [number-theory companion](examples/number_models.py) normalizes signs and uses a positive-modulus contract.

```python
from number_models import extended_gcd, inverse, crt

z = extended_gcd(35, 15)
assert 35*z.x + 15*z.y == z.gcd == 5
assert inverse(-3, 11) == 7
assert crt([(2, 3), (3, 5), (2, 7)]).residue == 23
assert crt([(2, 4), (6, 8)]).period == 8
assert crt([(1, 4), (2, 6)]) is None
```

For two congruences `x=r mod M` and `x=a mod m`, compatibility requires `a-r` to be divisible by `gcd(M,m)`. If compatible, solve the reduced coprime equation and obtain one class modulo `lcm(M,m)`. The [CRT derivation](https://cp-algorithms.com/algebra/chinese-remainder-theorem.html) distinguishes this case from the simpler product formula that assumes pairwise-coprime moduli.

A class has infinitely many representatives. The empty system therefore represents all integers, encoded as residue zero modulo one. Native `BigInteger` arithmetic protects intermediate products and coefficients, while its operand-size cost remains visible; reducing only the final overflowed `Long` cannot recover the lost value.

```mermaid
flowchart LR
  A["Two residue classes"] --> B["g = gcd(M,m)"]
  B --> C["Does g divide their residue difference?"]
  C -->|"Yes"| D["Merge into one class modulo lcm(M,m)"]
  C -->|"No"| E["No solution"]
```

## Suffix indexing separates text order from rank order

For `banana`, suffix order is `[5,3,1,0,4,2]`. Doubling sorts pairs of already known prefix ranks; a missing second block compares before a real one because a shorter otherwise equal suffix comes first. Equal pairs must retain equal ranks, even when their array positions differ.

```python
from string_pattern_models import ComparisonSuffixIndex

index = ComparisonSuffixIndex('banana')
assert index.sa == (5, 3, 1, 0, 4, 2)
assert index.lcp == (0, 1, 3, 0, 0, 2)
assert index.find_all('ana', text_order=True) == (1, 3)
assert index.distinct_count() == 15
```

Ordinary comparison sorting makes this builder `O(n log² n)`; a comment mentioning counting sort does not turn `sortedWith` into a radix pass. The separate radix companion in [[string-advanced]] implements the faster variant. Queries compare indexed tokens rather than repeatedly allocating complete suffix strings, and sorting returned starts into text order has its own cost.

Kasai scans text starts and reuses a common-prefix lower bound reduced by one. Its `LCP[r]` compares neighbouring suffix ranks, so the maximum gives a longest repeated substring and subtracting the LCP sum from `n(n+1)/2` counts distinct nonempty substrings. This walkthrough’s original native reduction already widened individual LCP values correctly; the important lesson is to inspect the concrete implementation rather than transplant a defect from a similar-looking example.

## Residual flow permits revision of earlier choices

A residual reverse arc records how much previous flow may be cancelled. It is neither an extra original capacity nor permission to violate conservation. After augmenting along a path, decrease each forward residual and increase its paired reverse residual by the same amount.

```python
from flow_models import FlowNetwork, verify

network = FlowNetwork(4, [(0, 1, 10), (0, 2, 5), (1, 3, 10), (2, 3, 10), (2, 1, 5)])
a = network.solve(0, 3, 'edmonds_karp')
b = network.solve(0, 3, 'dinic')
assert a.value == b.value == 15
assert verify(network, 0, 3, a)
assert verify(network, 0, 3, b)
assert network.solve(0, 3).value == 15
```

The [flow companions](examples/flow_models.py) snapshot original edges and create fresh residual state for each solve. Their per-edge feasible-flow and equal-capacity-cut certificates test the result independently. Parallel edges, opposite directions and self-loops keep separate identities rather than being silently conflated with reverse arcs.

Edmonds–Karp chooses a shortest augmenting path by BFS and has `O(VE²)` work. Ford–Fulkerson names the augmenting-path framework; arbitrary DFS does not inherit that BFS bound. Dinic builds levels and sends blocking flow before rebuilding them, giving the usual general `O(V²E)` bound.

The [Dinic derivation](https://cp-algorithms.com/graph/dinic.html) separates unit networks from arbitrary unit-capacity graphs. The `O(E sqrt(V))` bound needs the unit-network structure used by matching reductions. Also, a strict level-increase test is valid for a complete BFS labelling: a positive residual edge cannot jump forward by more than one level, so increasing implies the next level.

```mermaid
flowchart LR
  A["Original edge and paired reverse residual"] --> B["Augment a source-to-sink path"]
  B --> C["Forward residual decreases"]
  B --> D["Reverse residual increases: cancellation remains possible"]
  C --> E["Check conservation and an equal-capacity cut"]
  D --> E
```

## FFT and NTT change the coefficient representation

A polynomial can be represented by coefficients or by values at sufficiently many roots of unity. Evaluate both factors, multiply corresponding values and transform back. Zero padding to at least `len(a)+len(b)-1` prevents cyclic wraparound from mixing coefficients that belong at different degrees.

The radix-two FFT splits even and odd coefficients, or uses bit reversal to arrange the equivalent iterative butterflies. A butterfly combines `u+v` and `u-v`; its root factor determines the evaluation point. The [FFT derivation](https://cp-algorithms.com/algebra/fft.html) explains why either paired sign convention works, provided the inverse also has the correct scaling.

```python
from advanced_walkthrough_models import fft, convolution_real, convolution_mod, NTT_MOD

values = (1, 2, 3, 4)
assert max(abs(x-y) for x,y in zip(fft(fft(values), inverse=True), values)) < 1e-9
assert tuple(round(x) for x in convolution_real([1, 2, 3], [4, 5])) == (4, 13, 22, 15)
assert convolution_real([-2], [1]) == (-2.0,)
assert convolution_mod([-2], [1]) == (NTT_MOD-2,)
assert convolution_mod([NTT_MOD-1], [2]) != (2*(NTT_MOD-1),)
```

Normalize the inverse once by the full transform length, or by two at each recursive level. Dividing by the current subproblem length at every recursive return over-normalizes: a length-four round trip then halves every coefficient. The corrected iterative implementation divides once, and an independent direct DFT checks its phase and normalization.

Floating convolution returns approximate real coefficients. Adding 0.5 and truncating is not a signed rounding rule, and rounding a few successful examples does not prove an arbitrary integer convolution exact. The [official AtCoder convolution contracts](https://atcoder.github.io/ac-library/production/document_en/convolution.html) distinguish modular convolution from a separately bounded integer-output interface.

The radix-two NTT here works exactly modulo 998,244,353, with root 3 and supported lengths up to `2^23`. Normalize coefficients before multiplication so native products of canonical residues fit `Long`; require a supported transform length and divide by its modular inverse on the inverse pass. Recovering an unbounded integer product would additionally need coefficient bounds and sufficient CRT modulus, rather than merely relabelling a modular answer as exact integers.

```mermaid
flowchart TB
  A["Coefficients and zero padding"] --> B["Forward transform at supported roots"]
  B --> C["Pointwise products"]
  C --> D["Inverse and one full-length normalization"]
  D --> E["FFT: approximate real coefficients"]
  D --> F["NTT: exact field residues"]
```

## Tree decompositions solve different query problems

Heavy-light decomposition chooses a largest-subtree child, then visits that heavy child before beginning light chains. This makes each heavy path contiguous in the position array. Traversing a light edge at least halves the remaining subtree size, so a tree path crosses `O(log n)` chains even when the largest-child rule differs from a strict half-size threshold.

The [HLD treatment](https://cp-algorithms.com/graph/hld.html) describes this largest-child alternative. A vertex with one child always chooses that child as heavy; in the zero-based eight-vertex example, edges `4→7` and `3→6` must therefore continue their chains. A correct trace should follow the code’s actual rule rather than stop a chain at an arbitrarily convenient drawing boundary.

```python
from advanced_walkthrough_models import HeavyLight

values = [10, 20, 30, 40, 50, 60]
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5)]
index = HeavyLight(values, edges)
assert index.path_sum(3, 5) == 160
index.set(1, -20)
assert index.path_sum(3, 5) == index.path_sum(5, 3) == 120
assert index.path_sum(1, 1) == -20
```

This index owns a complete segment tree and the mapping from vertex values to heavy-path positions. Each internal range is half-open, while the public path includes both endpoint vertices. A point assignment costs `O(log n)` exact additions and a path query costs `O(log² n)`; an edge-weight API would need a different convention for the common ancestor.

Centroid decomposition instead removes a vertex whose remaining components have size at most half of the current component. The balanced decomposition has logarithmic depth, although a recursive size-collection DFS can still descend a whole input chain. The companion uses explicit stacks for both component work and distance collection.

```python
from advanced_walkthrough_models import CentroidIndex

index = CentroidIndex(5, [(0, 1), (1, 2), (2, 3), (2, 4)])
assert index.nearest(0) is None
index.activate(4)
assert index.nearest(0) == 3
assert index.nearest(3) == 2
assert index.count_pairs(2) == 4
assert all(2*p <= s for p,s in zip(index.largest_part, index.component_size))
```

For nearest activated vertices, precompute every vertex’s distance to its centroid ancestors. Activation improves each ancestor’s stored best distance, and a query minimizes that best value plus its own distance to the ancestor. Every candidate is a real route upper bound. When a centroid separates the query from a closest active vertex, their unique tree path passes through it, so the two stored distances add to the true optimum. The [authored centroid guide](https://usaco.guide/plat/centroid) develops this activation-only query model.

For fixed-distance pair counting, process one centroid branch at a time. Query its distances against previously seen branches before inserting them, so two endpoints in the same branch are deferred to that branch’s later decomposition. The [official fixed-length-path problem](https://cses.fi/problemset/task/2080) asks for one count, which can be computed without materializing all pairs. Enumerating every pair distance would still require quadratic output.

![Heavy-child continuity and centroid component balance](figures/advanced-walkthrough-tree-invariants.png)

The figure uses actual index state for one synthetic tree. Heavy paths preserve contiguous ranges; centroid certificates bound the largest remaining component. Both indexes validate and own a static tree, while value assignments and activations modify only their respective query state.

```mermaid
flowchart LR
  A["Vertex values and validated tree"] --> B["Heavy child first assigns positions"]
  B --> C["Owned segment tree stores those values"]
  C --> D["Split one vertex path into logarithmically many chains"]
  D --> E["Query ranges with one endpoint convention"]
```

```mermaid
flowchart TB
  A["Current component"] --> B["Choose a balanced centroid"]
  B --> C["Record distances to this centroid"]
  C --> D["Remove it and recurse on independent components"]
  D --> E["Nearest activation or fixed-distance pair counting"]
```

## Geometry needs compatible predicates and boundaries

A point denotes a position; subtracting two points produces a displacement vector. The dot product determines projection and angle through `a·b=|a||b|cos(theta)`, while the planar cross product gives signed parallelogram area. For three points, apply the cross product to `b-a` and `c-a` to determine orientation.

Near-zero floating determinants can change sign through roundoff. [Shewchuk’s authored robust-predicate overview](https://www.cs.cmu.edu/~quake/robust.html) explains adaptive and exact approaches; a fixed absolute epsilon is not an exact, scale-independent orientation test. The [geometry companion](examples/geometry_models.py) uses rational coordinates for topology and keeps approximate metric operations separate.

```python
from geometry_models import Point, hull, SimplePolygon, intersect, turn, distance2

boundary = hull([Point(0, 0), Point(4, 0), Point(2, 3), Point(2, 1)])
polygon = SimplePolygon(boundary)
assert polygon.area() == 6 and polygon.locate(Point(2, 1)) == 'inside'
assert polygon.locate(Point(0, 0)) == 'boundary'
assert turn(boundary[0], boundary[1], boundary[2]) > 0
assert intersect(Point(0, 0), Point(3, 0), Point(1, 0), Point(4, 0)).kind == 'overlap'
assert distance2(Point(0, 0), Point(3, 4)) == 25
```

Monotone-chain hull construction sorts distinct points and removes middle points that violate the chosen turn convention. Clockwise and counterclockwise output can both be valid, but a predicate requiring CCW edges will reject interior points if passed a CW hull. The shared hull uses a consistent CCW convention and treats duplicate or collinear input explicitly.

Point-in-polygon testing checks boundary membership before counting ray crossings. A half-open vertical crossing rule prevents a ray through a vertex from counting the same event twice; it does not by itself decide whether boundary points should be included. The result therefore distinguishes inside, outside and boundary instead of treating the left and right sides of a square differently.

Shoelace accumulation gives signed algebraic area for a closed walk. For a simple polygon, its absolute half-value is the region area; a self-intersecting walk needs a fill rule before that number can be called the enclosed area. Similarly, infinite-line intersection and closed-segment intersection are different APIs: the latter must check parameter bounds and represent a collinear overlap as a segment rather than forcing every answer into one point.

```mermaid
flowchart TB
  A["Coordinate and orientation model"] --> B["Hull output has a declared winding convention"]
  B --> C["Consumers use compatible predicates"]
  C --> D["Point classification includes a boundary result"]
  C --> E["Segment result is empty, point or overlap"]
```

## Complete native engines and verification route

The native program below implements the new interval/subset/tree DP, transforms, complete tree indexes and exact geometry integration. Compile it with [GeometryKernel.kt](examples/GeometryKernel.kt); the [composed checker](examples/check_advanced_walkthrough.py) also exercises the unchanged matching, optimization, number and flow companions. Kotlin string positions remain UTF-16 units, while geometric coordinates, matrix costs and weighted sums use exact integer arithmetic where required.

```kotlin
package walkthroughstudy

import java.math.BigInteger
import geometrystudy.GPoint
import geometrystudy.cross
import geometrystudy.onSegment
import geometrystudy.turn
import geometrystudy.hull
import geometrystudy.twiceArea
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.roundToLong

private val ZERO = BigInteger.ZERO
fun matrixChain(dimensions: IntArray): BigInteger {
    val p = dimensions.copyOf(); require(p.all { it > 0 })
    val n = maxOf(0, p.size - 1)
    if (n == 0) return ZERO
    val dp = Array(n) { Array(n) { ZERO } }
    for (length in 2..n) for (i in 0..n-length) {
        val j = i + length - 1
        dp[i][j] = (i until j).minOf { k ->
            dp[i][k] + dp[k+1][j] + BigInteger.valueOf(p[i].toLong()) * BigInteger.valueOf(p[k+1].toLong()) * BigInteger.valueOf(p[j+1].toLong())
        }
    }
    return dp[0][n-1]
}
fun minCuts(text: String): Int {
    val n = text.length
    if (n == 0) return 0
    val palindrome = Array(n) { BooleanArray(n) }
    for (length in 1..n) for (i in 0..n-length) {
        val j = i + length - 1
        palindrome[i][j] = text[i] == text[j] && (length <= 2 || palindrome[i+1][j-1])
    }
    val dp = IntArray(Math.addExact(n, 1)) { it - 1 }
    for (end in 1..n) dp[end] = (0 until end).filter { palindrome[it][end-1] }.minOf { dp[it] + 1 }
    return dp[n]
}
fun tsp(distances: Array<IntArray>, maxCells: Long = 1_000_000): Long {
    val rows = distances.map { it.copyOf() }; val n = rows.size
    require(rows.all { it.size == n } && maxCells >= 0 && n < 31)
    require(n.toLong() * (1L shl n) <= maxCells) { "state table exceeds declared slot budget" }
    if (n < 2) return 0
    val dp = Array(1 shl n) { arrayOfNulls<Long>(n) }; dp[1][0] = 0
    for (mask in 1 until (1 shl n)) for (last in 0 until n) {
        val before = dp[mask][last] ?: continue
        for (next in 0 until n) if (mask and (1 shl next) == 0) {
            val fresh = mask or (1 shl next); val cost = before + rows[last][next]
            if (dp[fresh][next] == null || cost < dp[fresh][next]!!) dp[fresh][next] = cost
        }
    }
    return (1 until n).minOf { dp.last()[it]!! + rows[it][0] }
}
private fun tree(size: Int, edges: List<Pair<Int, Int>>): Array<List<Int>> {
    require(size >= 0)
    val saved = edges.toList(); require(saved.size == maxOf(0, size-1))
    require(saved.all { (u,v) -> u in 0 until size && v in 0 until size })
    val adj = Array(size) { mutableListOf<Int>() }
    for ((u,v) in saved) { adj[u].add(v); adj[v].add(u) }
    if (size > 0) {
        val parent = IntArray(size) { -2 }; parent[0] = -1
        val stack = ArrayDeque<Int>(); stack.addLast(0)
        while (stack.isNotEmpty()) {
            val v = stack.removeLast()
            for (u in adj[v]) {
                if (u == parent[v]) continue
                require(parent[u] == -2) { "cycle or duplicate edge" }
                parent[u] = v; stack.addLast(u)
            }
        }
        require(parent.none { it == -2 })
    }
    return Array(size) { adj[it].toList() }
}
private fun order(adj: Array<List<Int>>): Pair<IntArray, List<Int>> {
    val parent = IntArray(adj.size) { -1 }; val order = mutableListOf(0); var index = 0
    while (index < order.size) {
        val v = order[index++]
        for (u in adj[v]) if (u != parent[v]) { parent[u] = v; order.add(u) }
    }
    return parent to order
}
fun independentTreeSum(values: LongArray, edges: List<Pair<Int, Int>>): BigInteger {
    val weights = values.copyOf(); val adj = tree(weights.size, edges)
    if (weights.isEmpty()) return ZERO
    val (parent, order) = order(adj)
    val skip = Array(weights.size) { ZERO }; val take = Array(weights.size) { BigInteger.valueOf(weights[it]) }
    for (v in order.asReversed()) if (parent[v] >= 0) {
        val p = parent[v]; skip[p] += maxOf(skip[v], take[v]); take[p] += skip[v]
    }
    return maxOf(skip[0], take[0])
}
fun treeDiameter(size: Int, edges: List<Pair<Int, Int>>): Int {
    val adj = tree(size, edges); if (size == 0) return 0
    val (parent, order) = order(adj); val depth = IntArray(size); var best = 0
    for (v in order.asReversed()) {
        var first = 0; var second = 0
        for (u in adj[v]) if (u != parent[v]) {
            val candidate = depth[u] + 1
            if (candidate > first) { second = first; first = candidate } else if (candidate > second) second = candidate
        }
        depth[v] = first; best = maxOf(best, first + second)
    }
    return best
}

data class Complex(val real: Double, val imaginary: Double = 0.0) {
    operator fun plus(z: Complex) = Complex(real+z.real, imaginary+z.imaginary)
    operator fun minus(z: Complex) = Complex(real-z.real, imaginary-z.imaginary)
    operator fun times(z: Complex) = Complex(real*z.real-imaginary*z.imaginary, real*z.imaginary+imaginary*z.real)
    operator fun div(x: Double) = Complex(real/x, imaginary/x)
    fun finite() = real.isFinite() && imaginary.isFinite()
}
fun fft(values: Array<Complex>, inverse: Boolean = false): Array<Complex> {
    require(values.all { it.finite() }); val n = values.size
    require(n == 0 || n and (n-1) == 0) { "radix-two length required" }
    val a = values.copyOf(); if (n == 0) return a
    var j = 0
    for (i in 1 until n) {
        var bit = n shr 1
        while (j and bit != 0) { j = j xor bit; bit = bit shr 1 }
        j = j xor bit
        if (i < j) { val saved = a[i]; a[i] = a[j]; a[j] = saved }
    }
    var length = 2
    while (length <= n) {
        val angle = (if (inverse) -1 else 1) * 2 * PI / length
        val root = Complex(cos(angle), sin(angle))
        var start = 0
        while (start < n) {
            var power = Complex(1.0)
            for (offset in 0 until length/2) {
                val u = a[start+offset]; val v = a[start+offset+length/2] * power
                a[start+offset] = u+v; a[start+offset+length/2] = u-v; power *= root
            }
            start += length
        }
        if (length == n) break
        length = Math.multiplyExact(length, 2)
    }
    if (inverse) for (i in a.indices) a[i] = a[i] / n.toDouble()
    check(a.all { it.finite() }) { "floating transform overflow" }
    return a
}
fun convolutionReal(left: DoubleArray, right: DoubleArray): DoubleArray {
    require(left.all { it.isFinite() } && right.all { it.isFinite() })
    if (left.isEmpty() || right.isEmpty()) return DoubleArray(0)
    val size = Math.addExact(left.size, right.size) - 1; var n = 1
    while (n < size) n = Math.multiplyExact(n, 2)
    val a = fft(Array(n) { Complex(if (it < left.size) left[it] else 0.0) })
    val b = fft(Array(n) { Complex(if (it < right.size) right[it] else 0.0) })
    return fft(Array(n) { a[it]*b[it] }, true).take(size).map { it.real }.toDoubleArray()
}
const val NTT_MOD = 998244353L
const val NTT_MAX = 1 shl 23
private fun power(base: Long, exponent: Long): Long {
    var b = base; var e = exponent; var value = 1L
    while (e > 0) { if (e and 1L != 0L) value = value*b % NTT_MOD; b = b*b % NTT_MOD; e = e shr 1 }
    return value
}
fun ntt(values: LongArray, inverse: Boolean = false): LongArray {
    val n = values.size; require(n == 0 || n <= NTT_MAX && n and (n-1) == 0)
    val a = LongArray(n) { Math.floorMod(values[it], NTT_MOD) }; if (n == 0) return a
    var j = 0
    for (i in 1 until n) {
        var bit = n shr 1
        while (j and bit != 0) { j = j xor bit; bit = bit shr 1 }
        j = j xor bit
        if (i < j) { val saved = a[i]; a[i] = a[j]; a[j] = saved }
    }
    var length = 2
    while (length <= n) {
        var root = power(3, (NTT_MOD-1)/length)
        if (inverse) root = power(root, NTT_MOD-2)
        var start = 0
        while (start < n) {
            var factor = 1L
            for (offset in 0 until length/2) {
                val u = a[start+offset]; val v = a[start+offset+length/2]*factor % NTT_MOD
                a[start+offset] = (u+v)%NTT_MOD; a[start+offset+length/2] = (u-v+NTT_MOD)%NTT_MOD
                factor = factor*root%NTT_MOD
            }
            start += length
        }
        length *= 2
    }
    if (inverse) { val scale = power(n.toLong(), NTT_MOD-2); for (i in a.indices) a[i] = a[i]*scale%NTT_MOD }
    return a
}
fun convolutionMod(left: LongArray, right: LongArray): LongArray {
    if (left.isEmpty() || right.isEmpty()) return LongArray(0)
    val size = Math.addExact(left.size, right.size)-1; require(size <= NTT_MAX)
    var n = 1; while (n < size) n *= 2
    val a = ntt(LongArray(n) { if (it < left.size) left[it] else 0 })
    val b = ntt(LongArray(n) { if (it < right.size) right[it] else 0 })
    return ntt(LongArray(n) { a[it]*b[it]%NTT_MOD }, true).copyOf(size)
}
private class SumTree(values: List<BigInteger>) {
    private val width: Int
    private val sums: Array<BigInteger>
    init {
        var n = 1; while (n < values.size) n = Math.multiplyExact(n,2)
        width = n; sums = Array(Math.multiplyExact(n,2)) { ZERO }
        for (i in values.indices) sums[n+i] = values[i]
        for (i in n-1 downTo 1) sums[i] = sums[2*i]+sums[2*i+1]
    }
    fun set(index: Int, value: BigInteger) {
        var i = width+index; sums[i] = value
        while (i > 1) { i /= 2; sums[i] = sums[2*i]+sums[2*i+1] }
    }
    fun sum(start: Int, end: Int): BigInteger {
        var left = width+start; var right = width+end; var result = ZERO
        while (left < right) {
            if (left and 1 != 0) result += sums[left++]
            if (right and 1 != 0) result += sums[--right]
            left /= 2; right /= 2
        }
        return result
    }
}
class HeavyLight(values: LongArray, edges: List<Pair<Int, Int>>) {
    private val size = values.size
    private val parent: IntArray
    private val depth = IntArray(size)
    private val head = IntArray(size)
    private val position = IntArray(size)
    private val segment: SumTree
    val positions: IntArray get() = position.copyOf()
    init {
        require(size > 0); val weights = values.copyOf(); val adj = tree(size, edges)
        val (p, order) = order(adj); parent = p
        val subtree = IntArray(size) { 1 }; val heavy = IntArray(size) { -1 }
        for (v in order.drop(1)) depth[v] = depth[parent[v]]+1
        for (v in order.drop(1).asReversed()) {
            val up = parent[v]; subtree[up] += subtree[v]
            if (heavy[up] == -1 || subtree[v] > subtree[heavy[up]]) heavy[up] = v
        }
        val pending = ArrayDeque<Pair<Int,Int>>(); pending.addLast(0 to 0); var next = 0
        while (pending.isNotEmpty()) {
            val (start,h) = pending.removeLast(); var v = start
            while (v != -1) {
                head[v] = h; position[v] = next++
                for (u in adj[v]) if (u != parent[v] && u != heavy[v]) pending.addLast(u to u)
                v = heavy[v]
            }
        }
        val ordered = MutableList(size) { ZERO }
        for (v in weights.indices) ordered[position[v]] = BigInteger.valueOf(weights[v])
        segment = SumTree(ordered)
    }
    private fun vertex(v: Int) { require(v in 0 until size) }
    fun set(v: Int, value: Long) { vertex(v); segment.set(position[v], BigInteger.valueOf(value)) }
    fun pathSum(from: Int, to: Int): BigInteger {
        vertex(from); vertex(to); var a = from; var b = to; var result = ZERO
        while (head[a] != head[b]) {
            if (depth[head[a]] < depth[head[b]]) { val saved = a; a = b; b = saved }
            val h = head[a]; result += segment.sum(position[h], position[a]+1); a = parent[h]
        }
        return result+segment.sum(minOf(position[a],position[b]), maxOf(position[a],position[b])+1)
    }
}
class CentroidIndex(size: Int, edges: List<Pair<Int,Int>>) {
    private val paths: List<List<Pair<Int,Int>>>
    private val groups: List<List<List<Int>>>
    private val best: IntArray
    private val componentSize: IntArray
    private val largestPart: IntArray
    val balanceCertificates: List<Pair<Int,Int>> get() = componentSize.indices.map { componentSize[it] to largestPart[it] }
    init {
        require(size > 0); val adj = tree(size, edges)
        val removed = BooleanArray(size); val routes = List(size) { mutableListOf<Pair<Int,Int>>() }
        val branches = MutableList<List<List<Int>>>(size) { emptyList() }
        componentSize = IntArray(size); largestPart = IntArray(size)
        val tasks = ArrayDeque<Int>(); tasks.addLast(0)
        while (tasks.isNotEmpty()) {
            val seed = tasks.removeLast(); val order = mutableListOf(seed); val parent = mutableMapOf(seed to -1); var at = 0
            while (at < order.size) {
                val v = order[at++]
                for (u in adj[v]) if (!removed[u] && u != parent[v]) { parent[u] = v; order.add(u) }
            }
            val sub = order.associateWith { 1 }.toMutableMap()
            for (v in order.drop(1).asReversed()) sub[parent.getValue(v)] = sub.getValue(parent.getValue(v))+sub.getValue(v)
            fun largest(v: Int): Int = maxOf(order.size-sub.getValue(v), adj[v].filter { !removed[it] && parent[it] == v }.maxOfOrNull { sub.getValue(it) } ?: 0)
            val parts = order.associateWith { largest(it) }
            val centre = order.minWith(compareBy<Int> { parts.getValue(it) }.thenBy { it })
            componentSize[centre] = order.size; largestPart[centre] = parts.getValue(centre); routes[centre].add(centre to 0)
            val saved = mutableListOf<List<Int>>()
            for (child in adj[centre]) if (!removed[child]) {
                val distances = mutableListOf<Int>(); val stack = ArrayDeque<Triple<Int,Int,Int>>(); stack.addLast(Triple(child,centre,1))
                while (stack.isNotEmpty()) {
                    val (v,p,d) = stack.removeLast(); routes[v].add(centre to d); distances.add(d)
                    for (u in adj[v]) if (u != p && !removed[u]) stack.addLast(Triple(u,v,d+1))
                }
                saved.add(distances.toList())
            }
            branches[centre] = saved.toList(); removed[centre] = true
            for (u in adj[centre]) if (!removed[u]) tasks.addLast(u)
        }
        paths = routes.map { it.toList() }; groups = branches.toList(); best = IntArray(size) { Int.MAX_VALUE }
    }
    private fun vertex(v: Int) { require(v in paths.indices) }
    fun activate(v: Int) { vertex(v); for ((c,d) in paths[v]) best[c] = minOf(best[c],d) }
    fun nearest(v: Int): Int? {
        vertex(v)
        return paths[v].filter { best[it.first] != Int.MAX_VALUE }.minOfOrNull { (c,d) -> d.toLong()+best[c] }?.let { Math.toIntExact(it) }
    }
    fun countPairs(distance: Int): Long {
        require(distance >= 0); var result = 0L
        for (branches in groups) {
            val seen = mutableMapOf(0 to 1L)
            for (branch in branches) {
                for (d in branch) result += seen.getOrDefault(distance-d,0)
                for (d in branch) seen[d] = seen.getOrDefault(d,0)+1
            }
        }
        return result
    }
}

enum class Location { INSIDE, OUTSIDE, BOUNDARY }
fun locateWalk(points: List<GPoint>, q: GPoint): Location {
    var winding = 0
    for (i in points.indices) {
        val a = points[i]; val b = points[(i+1)%points.size]
        if (onSegment(a,b,q)) return Location.BOUNDARY
        if (a.y <= q.y && q.y < b.y && turn(a,b,q).signum() > 0) winding++
        else if (b.y <= q.y && q.y < a.y && turn(a,b,q).signum() < 0) winding--
    }
    return if (winding == 0) Location.OUTSIDE else Location.INSIDE
}
data class RationalPoint(val xNumerator: BigInteger, val yNumerator: BigInteger, val denominator: BigInteger) {
    init { require(denominator.signum() > 0 && xNumerator.abs().gcd(yNumerator.abs()).gcd(denominator) == BigInteger.ONE) }
}
private fun rationalPoint(x: BigInteger,y: BigInteger,d: BigInteger): RationalPoint {
    require(d != ZERO)
    val sign = BigInteger.valueOf(d.signum().toLong()); val g = x.abs().gcd(y.abs()).gcd(d.abs())
    return RationalPoint(x/g*sign,y/g*sign,d.abs()/g)
}
data class SegmentHit(val kind: String, val points: List<RationalPoint> = emptyList())
fun lineIntersection(a: GPoint,b: GPoint,c: GPoint,d: GPoint): RationalPoint? {
    require(a != b && c != d) { "two nondegenerate lines required" }
    val r = b-a; val s = d-c; val denominator = cross(r,s)
    if (denominator == ZERO) return null // No unique intersection of these infinite lines.
    val t = cross(c-a,s)
    return rationalPoint(a.x*denominator+r.x*t,a.y*denominator+r.y*t,denominator)
}
fun segmentIntersection(a: GPoint,b: GPoint,c: GPoint,d: GPoint): SegmentHit {
    val r = b-a; val s = d-c; val denominator = cross(r,s)
    if (denominator != ZERO) {
        val sign = BigInteger.valueOf(denominator.signum().toLong()); val limit = denominator.abs()
        val t = cross(c-a,s)*sign; val u = cross(c-a,r)*sign
        return if (t in ZERO..limit && u in ZERO..limit) SegmentHit("point",listOf(lineIntersection(a,b,c,d)!!)) else SegmentHit("empty")
    }
    val shared = listOf(a,b,c,d).distinct().filter { onSegment(a,b,it) && onSegment(c,d,it) }.sorted()
    if (shared.isEmpty()) return SegmentHit("empty")
    val ends = if (shared.size == 1) shared else listOf(shared.first(),shared.last())
    return SegmentHit(if (ends.size == 1) "point" else "overlap",ends.map { rationalPoint(it.x,it.y,BigInteger.ONE) })
}

fun main() {
    check(matrixChain(intArrayOf(2000,2000,2000,1)) == BigInteger.valueOf(8_000_000))
    check(minCuts("aab") == 1 && minCuts("") == 0)
    check(tsp(arrayOf(intArrayOf(0,600_000_000),intArrayOf(600_000_000,0))) == 1_200_000_000L)
    val edges = listOf(0 to 1,0 to 2,1 to 3)
    check(independentTreeSum(longArrayOf(10,5,6,3),edges) == BigInteger.valueOf(13))
    check(treeDiameter(4,edges) == 3)
    check(convolutionReal(doubleArrayOf(1.0,2.0,3.0),doubleArrayOf(4.0,5.0)).map { it.roundToLong() } == listOf(4L,13L,22L,15L))
    check(convolutionReal(doubleArrayOf(-2.0),doubleArrayOf(1.0)).single() == -2.0)
    check(convolutionMod(longArrayOf(-2),longArrayOf(1)).single() == NTT_MOD-2)
    val h = HeavyLight(longArrayOf(10,20,30,40,50,60),listOf(0 to 1,0 to 2,1 to 3,1 to 4,2 to 5))
    check(h.pathSum(3,5) == BigInteger.valueOf(160))
    h.set(1,-20); check(h.pathSum(3,5) == BigInteger.valueOf(120))
    val c = CentroidIndex(4,listOf(0 to 1,1 to 2,2 to 3))
    check(c.nearest(0) == null)
    c.activate(3); check(c.nearest(0) == 3)
    check(c.countPairs(2) == 2L)
    check(c.balanceCertificates.all { (size,part) -> part <= size/2 })
    val polygon = hull(listOf(GPoint(0,0),GPoint(4,0),GPoint(2,3)))
    check(twiceArea(polygon).signum() > 0 && locateWalk(polygon,GPoint(2,1)) == Location.INSIDE)
    check(locateWalk(listOf(GPoint(0,0),GPoint(2,0),GPoint(2,2),GPoint(0,2)),GPoint(2,1)) == Location.BOUNDARY)
    check(segmentIntersection(GPoint(0,0),GPoint(2,2),GPoint(0,2),GPoint(2,0)).kind == "point")
    println("17 Kotlin advanced-walkthrough main assertions passed")
}
```

The independent references enumerate small matrix parenthesizations, palindrome partitions, feasible tours and independent sets; direct DFT and schoolbook convolution check the transform engines. BFS distances check diameter, every HLD path and centroid queries, while long-chain cases verify that component and path construction do not depend on the language call stack. These tests support the stated implementations and input models; they are not runtime measurements for every deployment.

## Use the chapter as a learning route

First explain what one state means and hand-trace a tiny input, then change a boundary condition such as empty text, a negative coefficient, a repeated slope or a path with identical endpoints. After the result is clear, justify the processing order and each reused lower bound. Finally, count stored state and output, choose arithmetic that preserves comparisons, and check whether an optimization’s hypotheses still hold for the new workload.

| Question | Evidence to produce |
| --- | --- |
| Why is an interval ready to compute? | Every dependency is shorter and already solved |
| Why is a mask cell reachable? | A concrete previous endpoint and visited-set transition |
| Why may a hull line disappear? | Ordered slopes/intersections and the query-order promise |
| What does a modular result mean? | One compatible residue class or field coefficient |
| Why is an inverse really an inverse? | An independent DFT and round-trip normalization |
| Why do tree queries stay logarithmic? | Chain-halving or centroid component certificates |
| Why can geometry routines compose? | Matching coordinate, winding and boundary conventions |

Continue to [[patterns/patterns-overview]] to connect the completed pattern families, then use the interview and competitive-programming guides for their different practice goals. [[persistent-structures]] develops versioned state; [[network-flow]] covers matching, cuts and costed extensions; [[computational-geometry]] develops exact predicates and region contracts beyond these examples.

## Books and primary references

[Cormen’s author page](https://www.cs.dartmouth.edu/~thc/) supplies the CLRS editions and errata route for DP, matching, flow and transform foundations. Specialized techniques such as HLD, centroid decomposition and SOS have their own linked derivations; a general textbook citation does not establish that every technique appears in that edition.

[Steven and Felix Halim’s project catalogue](https://cpbook.net/) identifies *Competitive Programming 3* and its 2013 edition alongside later editions. [Antti Laaksonen’s book page](https://cses.fi/book.html) supplies the free *Competitive Programmer’s Handbook* and the related printed book. Use those as study routes, and follow the implementation-specific primary links above when deciding whether a particular numerical or complexity guarantee applies.
