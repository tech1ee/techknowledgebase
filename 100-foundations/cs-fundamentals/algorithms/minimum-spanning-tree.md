---
title: Minimum Spanning Tree (MST)
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
  - interview
related:
  - "[[graph-algorithms]]"
  - "[[union-find-pattern]]"
  - "[[greedy-algorithms]]"
prerequisites:
  - "[[graphs]]"
  - "[[graph-algorithms]]"
  - "[[sorting-algorithms]]"
aliases:
  - Минимальное остовное дерево (MST)
reading_time: 40
difficulty: 6
---

# Minimum Spanning Tree (MST)

A minimum spanning tree connects all vertices of a connected undirected weighted graph while minimizing the sum of the chosen edge weights. It buys a network once, rather than minimizing the cost of a particular journey through it. That distinction separates spanning-tree algorithms from [[shortest-paths]].

Read [[graphs]], [[graph-algorithms]] and [[sorting-algorithms]] first. The disjoint-set mechanism needed by Kruskal is introduced below, so [[union-find-pattern]] and [[greedy-algorithms]] provide further depth rather than an unexplained prerequisite. Complete [Python](../examples/mst_models.py) and [Kotlin](../examples/MstAlgorithms.kt) companions implement Kruskal, lazy and dense Prim, Borůvka, and both meanings of an alternative spanning tree.

## Define the result, including disconnected input

A spanning tree retains every vertex and uses a subset of the graph’s edges that is connected and acyclic. A tree on `V >= 1` vertices has exactly `V - 1` edges. If the graph has `C` connected components, a spanning forest has one tree per component and `V - C` edges. Minimizing each component’s tree gives a minimum spanning forest, or MSF.

The companions return a forest with its exact weight, original edge IDs, vertex count and component count. A tree-only wrapper returns absence for a disconnected graph. Under its explicit convention, a zero-vertex graph has an empty forest but no tree; a singleton has a zero-edge tree of weight zero. Isolated vertices count as components even when they appear in no edge record.

Negative and zero weights are allowed. A self-loop cannot belong to a tree, while parallel edges remain distinct alternatives with their own IDs. Fixed edge count and acyclicity prevent the unlimited negative-cycle repetition that matters for shortest walks.

The tree restriction is part of the objective. For nonnegative edge costs, an optimal connected network can be pruned to a tree without increasing its cost. With negative costs, the cheapest connected subgraph might retain a negative cycle and cost less than any spanning tree. An MST therefore does not solve every problem described casually as “connect everything cheaply.”

```mermaid
flowchart LR
  A["0"] ---|"2: selected"| B["1"]
  A ---|"2: direct shortest route"| C["2"]
  B ---|"1: selected"| C
  linkStyle 0,2 stroke:#15803d,stroke-width:4px
```

The green tree costs three in total. Its route from `0` to `2` costs three, while the original graph has a direct route costing two. A shortest-path tree and an MST optimize different quantities. Likewise, a production communication network may need redundancy after an edge failure; a tree alone loses connectivity when any selected edge fails.

## The exchange argument makes a greedy edge safe

A cut divides the vertices into `S` and `V - S`. An edge crosses it when its endpoints lie on opposite sides. A light edge has minimum weight among crossing edges. With ties, a particular light edge belongs to **some** MST; it need not belong to every MST.

Suppose an optimal tree `T` omits a light crossing edge `e`. Adding `e` creates a cycle. The original tree path between its endpoints must cross the cut through another edge `f`, whose weight is at least that of `e`. Removing `f` leaves a spanning tree of no greater weight, so an optimal tree containing `e` exists. If `e` is uniquely light across that cut, the inequality is strict whenever `T` omits it, forcing `e` into every optimum.

For an incremental algorithm, compatibility with earlier choices matters. A cut **respects** the selected forest when none of its selected edges crosses the cut. The exchange can then remove a crossing edge outside the already selected set, preserving all prior choices. This proves that adding the light edge extends the forest toward some optimum. Apply the argument within each connected component when constructing a forest.

```mermaid
block-beta
  columns 2
  S["S = vertices 0, 1"] T["Outside S = vertices 2, 3"]
  IS["Selected edge 0—1 stays inside S"] IT["Selected edge 2—3 stays outside S"]
  H["Crossing candidate 0—2: cost 5"] L["Crossing candidate 1—3: cost 2"]
  R["No selected edge crosses the cut; the cost-2 candidate is light"]:2
  style L fill:#dcfce7,stroke:#15803d,stroke-width:3px
```

The complementary cycle rule needs the same attention to ties. A uniquely heaviest edge on a cycle belongs to no MST: removing it opens a cut with a strictly cheaper replacement on that cycle. If several cycle edges tie for maximum weight, a particular one may occur in an optimum. An equal-weight triangle has three possible two-edge MSTs; declaring every maximum edge forbidden would exclude the entire graph.

Distinct edge weights are sufficient for uniqueness, but not necessary. A graph that is already a tree has a unique spanning tree even if all weights are equal. [Sedgewick and Wayne’s MST treatment](https://algs4.cs.princeton.edu/43mst/) develops the cut argument under an explicitly stated distinct-weight simplification; the tie-aware exchange above preserves the weaker inequality instead of silently replacing it by a strict one.

## Kruskal sorts edges and joins components

Kruskal considers edges in ascending weight order. If an edge’s endpoints are already connected by the selected forest, adding it would create a cycle, so skip it. Otherwise merge their components and keep the edge. The edge is light across an appropriate component cut that respects the selected forest, which supplies the exchange proof.

A single visited flag per vertex cannot answer this question. Two vertices may both have been encountered but still belong to different selected components. A disjoint-set union structure, or DSU, tracks exactly that partition: `find(v)` returns a representative, and `union(u, v)` reports whether two components were merged.

The companion uses iterative path compression and union by size. On merging roots, the smaller tree is attached under the larger one. Compression redirects a searched path toward its root. Together they give the familiar amortized inverse-Ackermann bound over a sequence of operations; one operation is not literally guaranteed constant time.

```python
from mst_models import DisjointSet

dsu = DisjointSet(4)
assert dsu.union(0, 1)
assert dsu.union(2, 3)
assert dsu.find(0) != dsu.find(2)
assert dsu.union(1, 2)
assert not dsu.union(0, 3)
assert dsu.components == 1
```

Path compression is an optimization, not a requirement for correct connectivity. Union by size alone bounds depth logarithmically and is useful in rollback variants that deliberately avoid unrecorded compression writes. Rank-based variants track a historical height bound rather than the current compressed height or exact subtree size. [Princeton’s DSU source](https://algs4.cs.princeton.edu/15uf/UF.java.html) shows rank and path-halving choices; our size/full-compression implementation has the same abstract partition contract.

For edges `(2,3,1)`, `(0,2,2)`, `(3,4,2)`, `(0,3,3)`, `(0,1,4)`, `(1,3,5)` and `(1,4,6)`, Kruskal keeps weights `1, 2, 2, 4`. The weight-three edge closes a cycle and is skipped; the resulting tree weighs nine. Check that every vertex is included before calling a partial result an MST.

```python
from graph_models import Graph
from mst_models import kruskal, prim_lazy, prim_dense, boruvka

g = Graph(5, [(2,3,1), (0,2,2), (3,4,2), (0,3,3), (0,1,4), (1,3,5), (1,4,6)])
for algorithm in [kruskal, prim_lazy, prim_dense, boruvka]:
    result = algorithm(g)
    assert result.weight == 9 and result.components == 1
    assert len(result.edge_ids) == 4
```

The complete [Princeton Kruskal implementation](https://algs4.cs.princeton.edu/43mst/KruskalMST.java.html) and [authored DSU-based derivation](https://cp-algorithms.com/graph/mst_kruskal_with_dsu.html) connect sorting to cycle exclusion. The companions break equal-weight ties by original edge ID to make choices reproducible. That policy selects an optimum; it does not prove that the mathematical optimum is unique.

With comparison sorting, work is `O(V + E log(E + 1) + E alpha(V))`, including DSU initialization. Keep the `V` term for isolated vertices. For simple graphs, `E = O(V²)` relates `log E` to `log V`; multigraph multiplicity prevents silently applying that relation everywhere.

## Prim grows one component across its frontier

Prim begins with any vertex and repeatedly chooses the cheapest edge leaving the grown region. Its key is the weight of one connecting edge, rather than a cumulative distance from the source. This distinction explains why negative weights are valid and why Prim is not Dijkstra with a renamed result.

Lazy Prim puts candidate edges into a heap. After another edge joins their destination, some candidates become internal to the grown tree and must be skipped when removed. Restart at each unvisited vertex to compute a forest. Starting at an isolated vertex simply completes a singleton component; it does not inherently hang, and choosing a non-isolated start does not solve global disconnectedness.

An eager indexed implementation keeps one current best crossing edge per outside vertex and uses decrease-key. Repeatedly inserting new keys into an ordinary heap is still lazy with respect to obsolete entries; it does not inherit the indexed heap’s `O(V)` queue-space bound. [Princeton’s lazy source](https://algs4.cs.princeton.edu/43mst/LazyPrimMST.java.html) and [indexed source](https://algs4.cs.princeton.edu/43mst/PrimMST.java.html) expose the difference.

Dense Prim can instead keep a best-edge array and scan it to select the next vertex. The companion builds a matrix whose cells hold an edge ID and exact weight, preserving the cheapest parallel alternative and using absence for no edge. Its cost is `O(V² + E)` work and `O(V² + E)` storage including the materialized matrix/edge snapshot. An implicit complete graph can compute connection costs on demand to avoid storing all edges, but that is a different input interface. [The authored Prim explanation](https://cp-algorithms.com/graph/mst_prim.html) develops the dense/sparse alternatives.

```kotlin
import graphintro.*
import mststudy.*
import java.math.BigInteger

fun main() {
    val huge = BigInteger.ONE.shiftLeft(100)
    val g = Graph(3, listOf(Edge(0,1,huge), Edge(1,2,huge), Edge(0,2,huge + BigInteger.ONE)))
    for (algorithm in listOf(::kruskal, ::primLazy, ::primDense, ::boruvka))
        check(algorithm(g).weight == huge * BigInteger.TWO)
}
```

The exact total can exceed signed `Long`, even when individual application costs seem reasonable. Comparator subtraction can overflow too, so compare weights directly. The integer/`BigInteger` domain also avoids a floating NaN ordering policy. A production floating-point API must state what it accepts rather than quietly treating NaN as a cheap or absent edge.

## Borůvka merges component-level choices

In each round, every current component selects a cheapest outgoing edge. Scan the original edge list to discover these candidates, then use DSU to merge only endpoints that are still in distinct components. A candidate may have been selected twice, and equal-weight choices can form a cycle if blindly accepted together. Rechecking the partition handles both cases.

On a connected region with remaining outgoing edges, the selected component-level edges group at least two old components together, so the number of active components decreases geometrically. Components with no outgoing edge are finished. For a disconnected graph, terminate when a complete round performs no merge; waiting forever for one global component is incorrect.

```mermaid
flowchart LR
  subgraph A["Component 1"]
    I["0: isolated"]
  end
  subgraph B["Component 2"]
    U["1"] ---|"3"| V["2"]
  end
  subgraph C["Component 3"]
    X["3"] ---|"-1"| Y["4"]
  end
  A ~~~ B
  B ~~~ C
```

This graph has a minimum forest of weight two, three components and two selected edges. All four companion algorithms return that contract; the tree-only wrapper returns absence. [Princeton’s Borůvka implementation](https://algs4.cs.princeton.edu/43mst/BoruvkaMST.java.html) also explicitly computes a forest for disconnected graphs.

```kotlin
import graphintro.*
import mststudy.*
import java.math.BigInteger

fun main() {
    val g = Graph(5, listOf(Edge(1,2,BigInteger.valueOf(3)), Edge(3,4,BigInteger.valueOf(-1))))
    check(primLazy(g).components == 3 && boruvka(g).weight == BigInteger.TWO)
    check(minimumTree(g) == null)
    val dsu = DisjointSet(3)
    check(dsu.union(0,1) && !dsu.union(1,0) && dsu.components == 2)
}
```

The candidate reduction can be parallelized conceptually, but shared cheapest-edge updates and DSU mutations require synchronization or a staged reduction. A serial `for` loop is not a GPU/MapReduce implementation. The companion is sequential and uses deterministic weight/ID ordering. [NetworkX’s current MST API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.tree.mst.minimum_spanning_tree.html) documents its own Borůvka distinct-weight restriction; that library contract should not be generalized to every implementation of the algorithm.

## Different optimum and strictly heavier tree are separate questions

“Second-best MST” can mean the cheapest tree with a different edge set, which may tie the optimum, or the cheapest tree whose total is strictly greater. State which is required. A graph already equal to a tree has no alternative, and an equal-weight triangle has alternative optimal trees but no strictly heavier spanning tree.

Fix an MST `T`. Adding a non-tree edge `e=(u,v)` creates a cycle with the unique tree path from `u` to `v`. Removing a path edge restores a spanning tree. The exchange structure of spanning trees lets a minimum alternative be found among these one-edge replacements of the fixed optimum; it does not imply that every alternative tree differs by only one edge.

For the cheapest different tree, remove a maximum-weight edge on that path. Its cost is `weight(T) + weight(e) - maximum`. MST optimality ensures that the added edge is not cheaper than that maximum.

For the strictly heavier answer, remove the largest path weight **strictly below** the added weight. If the added weight equals the path maximum, removing a maximum produces another optimum and does not answer the strict question. Storing the two largest distinct path weights covers both cases: either the first is smaller than the added edge, or an equal first value requires the second.

```mermaid
flowchart LR
  T["Selected edges: e0 costs 1, e1 costs 2; total 3"] -->|"add e2 costs 2; remove e1 costs 2"| E["Different optimal tree: total 3"]
  T -->|"add e2 costs 2; remove e0 costs 1"| S["Strictly heavier tree: total 4"]
```


```python
from graph_models import Graph
from mst_models import alternatives

g = Graph(3, [(0,1,1), (1,2,2), (0,2,2)])
result = alternatives(g)
assert result.tree.weight == 3
assert result.different.weight == 3
assert result.strict.weight == 4
assert alternatives(Graph(3, [(0,1,1), (1,2,1), (0,2,1)])).strict is None
```

The returned replacement stores both the added and removed edge IDs. This matters for parallel edges: identical endpoints and weights can still form a different edge set. Self-loops cannot be replacements for a tree path and are skipped.

### Complete binary lifting, including negative weights

Preprocess each tree vertex’s ancestors at distances `1, 2, 4, ...` and the two largest distinct weights along each jump. Combine jump summaries while lifting the deeper vertex, then lift both endpoints toward their lowest common ancestor. The companion retains depth as query state, sizes the level table from the actual vertex count, and builds it iteratively to handle deep trees.

An empty path has no maximum, so represent its summary by an empty collection. Zero is not an identity for maximum over arbitrary signed weights: the maximum of edges `-9` and `-4` is `-4`, not zero. Keep an edge ID for each retained weight so the answer supplies a real exchange witness.

```python
from graph_models import Graph
from mst_models import kruskal, PathTopTwo, alternatives

g = Graph(3, [(0,1,-9), (1,2,-4)])
index = PathTopTwo(g, kruskal(g))
assert index.query(1,1) == ()
assert [weight for weight, _ in index.query(0,2)] == [-4, -9]
assert alternatives(g).different is None
```

The [authored second-tree/LCA explanation](https://cp-algorithms.com/graph/second_best_mst.html) develops exchange queries and two-weight summaries. Fixed numeric sentinels from a particular source implementation cannot be copied into an unrestricted negative-weight domain. The companion implements the complete query and replacement logic rather than leaving an LCA stub with a claimed logarithmic bound.

```kotlin
import graphintro.*
import mststudy.*
import java.math.BigInteger

fun main() {
    val g = Graph(3, listOf(Edge(0,1), Edge(1,2,BigInteger.TWO), Edge(0,2,BigInteger.TWO)))
    val result = alternatives(g)
    check(result.different?.weight == BigInteger.valueOf(3))
    check(result.strict?.weight == BigInteger.valueOf(4))
    check(PathTopTwo(g, result.tree).query(0,2).map { it.weight } == listOf(BigInteger.TWO, BigInteger.ONE))
}
```

After Kruskal, lifting costs `O(V log(V + 1))` preprocessing and each path query costs `O(log(V + 1))`. Testing all non-tree edges takes `O(E log(V + 1))`, in addition to initial sorting and exact-arithmetic costs. The companion requires a connected nonempty graph for alternative-tree queries; component-wise alternative forests would be a separate API.

## Choose by representation and required operations

| Algorithm | Main operation bound | Storage and qualification |
| --- | --- | --- |
| Kruskal | `O(V + E log(E + 1) + E alpha(V))` | Sorted edge copy and DSU; natural edge-list input |
| Lazy Prim | `O(V + E log(E + 1))` | Up to `O(E)` heap entries plus vertex state |
| Indexed Prim | `O((V + E) log(V + 1))` | One queued key per outside vertex; decrease-key implementation required |
| Dense Prim | `O(V² + E)` | Companion materializes a matrix; implicit-cost variant can store less |
| Borůvka with DSU | `O((V + E alpha(V)) log(V + 1))` conservative | Includes component scans and representative lookups |
| Alternative-tree queries | Sorting plus `O((V + E) log(V + 1))` | Two-distinct-maximum lifting summaries |

These count comparison/graph operations, not integer bit work. Kotlin also takes defensive adjacency/edge snapshots; dense matrices and lifting summaries have their own storage. The Kotlin adapter reconstructs the graph’s contiguous original edge-ID order in linear collection work, so it does not add an unnecessary sorting pass to Prim or Borůvka. A different adapter may have its own conversion cost, which belongs alongside the selection algorithm’s bound.

Avoid a universal “Kruskal for sparse, Prim for dense” rule. The distinction between an edge list, a matrix and an implicit complete graph can matter more than the name alone. Both methods can return edge witnesses and forests; neither is limited to reporting only a weight. Fibonacci heaps have useful theoretical amortized bounds, but their constants and implementation requirements do not establish a practical winner without measurement.

## Connections and limits of the model

For a complete pairwise dissimilarity graph, Kruskal’s components as the weight threshold increases give single-linkage clustering. Cutting the `k - 1` largest MST edges produces a maximum-spacing `k`-partition for `2 <= k <= V`; equal weights can yield several optimal partitions. This is a connectivity-by-threshold statement, not a promise of compact spherical clusters: single linkage can chain distant groups through intermediate points. [SciPy’s single-linkage API](https://docs.scipy.org/doc/scipy/reference/generated/scipy.cluster.hierarchy.single.html) defines its pairwise-distance input contract.

On a connected graph, the maximum edge on the MST path between two vertices minimizes the bottleneck over all possible graph paths. Otherwise a lighter-bottleneck path would cross the cut created by removing that maximum and permit a cheaper tree. This connects lifting queries to edge-length-limited connectivity and offline DSU processing. A same-vertex query uses an empty path and should not invent a numeric maximum.

For nonnegative travel costs, deleting an edge from a Hamiltonian tour leaves a spanning tree, so MST weight is a lower bound on tour cost. Metric triangle inequalities additionally justify shortcutting a doubled-tree walk in approximation algorithms. An MST by itself is not an exact traveling-salesperson solver, and signed weights require revisiting that lower-bound argument.

A general degree constraint changes the problem too: a spanning tree with maximum degree two is a Hamiltonian path. Thus ordinary MST greedy choices do not automatically solve degree-constrained design. Real networks can also require resilience, capacities, directed reachability or shared new junctions; those lead toward [[network-flow]], directed branching, survivable design or Steiner-tree models.

Brute-force spanning-tree search grows rapidly. A complete simple graph with `V >= 2` labeled vertices has `V^(V - 2)` spanning trees, so ten vertices already give one hundred million candidates. The [Prüfer-code derivation](https://cp-algorithms.com/graph/pruefer_code.html) explains this count. Greedy exchange avoids that enumeration; the small exhaustive tests below use it only as an independent correctness oracle.

## Practice and verification

Use Connecting Cities With Minimum Cost to distinguish a forest from a tree-only failure. Min Cost to Connect All Points emphasizes dense or implicit costs. Optimize Water Distribution adds a virtual source whose edges represent building individual wells. Find Critical and Pseudo-Critical Edges requires the tied-weight cut/exchange distinctions, while Checking Existence of Edge Length Limited Paths connects thresholds to DSU and bottleneck paths.

Trace the weight-nine Kruskal example, then construct an equal-weight cycle, a negative self-loop, two parallel edges and an isolated vertex. Verify component count, original edge IDs and total cost separately. For alternative trees, execute the reported add/remove IDs and check that the replacement remains connected and acyclic; a matching total alone is insufficient.

Run `python3 100-foundations/cs-fundamentals/examples/check_mst.py` from the vault root for the [complete checks](../examples/check_mst.py). Individual Python snippets need the examples directory on their module path; Kotlin mains compile with the graph and MST companions. Tests enumerate edge subsets independently of DSU to obtain minimum forest costs and both alternative meanings, then compare every implementation and its exchange witnesses. They also exercise deep iterative DSU/lifting, negative path maxima, dynamic levels, copied inputs and sums beyond `Long`.

For deeper proofs, study *Introduction to Algorithms* by Cormen, Leiserson, Rivest and Stein alongside the authored sources. The archive record identifies [Borůvka’s 1926 paper](https://dml.cz/handle/10338.dmlcz/500114), while bibliographic records identify [Kruskal’s 1956 paper](https://api.crossref.org/works/10.1090/S0002-9939-1956-0078686-7) and [Prim’s 1957 paper](https://api.crossref.org/works/10.1002/j.1538-7305.1957.tb01515.x). These records establish identity and publication dates rather than a claim to have read each original paper. Continue with [[network-flow]] for capacity and conservation constraints, and [[union-find-pattern]] for the partition data structure’s broader applications.
