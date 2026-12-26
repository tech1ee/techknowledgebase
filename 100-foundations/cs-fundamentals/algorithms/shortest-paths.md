---
title: Shortest Path Algorithms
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
  - "[[graphs]]"
  - "[[greedy-algorithms]]"
  - "[[dynamic-programming]]"
prerequisites:
  - "[[graphs]]"
  - "[[graph-algorithms]]"
  - "[[heaps-priority-queues]]"
aliases:
  - Алгоритмы кратчайших путей
reading_time: 40
difficulty: 6
---

# Shortest Path Algorithms

A shortest-path query asks for a route with minimum total edge weight. Its answer may be a finite cost, an unreachable destination, or a reachable destination whose cost can be decreased without limit. Those outcomes need distinct meanings before an implementation can safely add numbers or reconstruct a path.

Read [[graphs]], [[graph-algorithms]] and [[heaps-priority-queues]] first. They establish representations, exact nonnegative Dijkstra routes and 0–1 BFS. This chapter develops negative weights, bounded-edge walks, weighted DAGs, all-pairs dynamic programming and Johnson reweighting. Complete new implementations appear in [Python](../examples/shortest_models.py) and [Kotlin](../examples/ShortestAlgorithms.kt); the earlier [exact route implementations](../examples/graph_algorithm_models.py) retain path and parallel-edge identity.

## Define the answer domain

For a walk `P` from `s` to `t`, its cost is the sum of the weights of its edges. Walks may revisit vertices or edges. When a finite optimum exists, nonnegative-cost cycles can be removed without worsening it, so an optimum can be chosen as a simple path with at most `V - 1` edges.

A negative cycle changes that argument. If the source can reach the cycle and the cycle can reach the target, repeated traversal drives the cost downward without bound. This is a statement about minimum-cost walks. Requiring a simple path even in the presence of negative cycles defines a different problem; ordinary Bellman–Ford does not solve that alternative optimization task.

| Result | Meaning | Companion representation |
| --- | --- | --- |
| Finite | An optimum exists and its exact cost is known | Python `finite(value)`; Kotlin `Finite(BigInteger)` |
| Unreachable | No permitted walk reaches the target | `UNREACHABLE` / `Unreachable` |
| Unbounded | Arbitrarily cheap source-to-target walks exist | `UNBOUNDED` / `Unbounded` |

A source-to-itself distance is normally zero, but becomes unbounded if a reachable negative cycle can return to the source. A negative cycle elsewhere does not automatically affect that query. An undirected negative edge permits repeated travel out and back. That closed walk has negative cost, so direction and revisiting rules change which optimization problem is being solved.

The optimal-substructure argument is equally precise. A subpath of a finite shortest route must be optimal between its endpoints, or replacing it by a cheaper route would improve the whole walk. Finite distances also satisfy the triangle inequality for composable finite routes. Directed distances can be asymmetric, and arbitrary signed weights do not define an ordinary metric.

## Relaxation updates a justified candidate

Relaxing an edge `u→v` considers `distance[u] + weight(u,v)` as a candidate for `distance[v]`. Perform that addition only when `u` is reachable. Absence is not a number. For example, if a disconnected vertex is represented by `INF`, an outgoing edge of weight `-10` produces `INF - 10`; a numeric comparison can then claim an improvement for a route that was never discovered. A legitimate reachable sum can also overflow after an unreachable-sentinel check.

The companions use absence internally for unreachable states and exact integers for reachable arithmetic. Python integers grow, and Kotlin uses `BigInteger`. Public result types distinguish unboundedness from absence. Choosing `Long.MAX_VALUE / 2` is safe only after proving bounds on every intermediate operation; division by two is not a general overflow remedy. Floating-point implementations additionally need finite-value, NaN, rounding and comparison policies.

## Reuse the nonnegative frontier when its assumptions hold

Dijkstra’s algorithm settles a distance at a fresh minimum extraction under nonnegative weights, including zero. It does not settle a vertex at first discovery. A source with edges of costs `2` and `1` first extracts itself, then the distance-one vertex, followed by distance-two entries. A teaching trace that extracts distance nine while distance eight remains pending violates the algorithm’s own priority invariant.

A lazy heap can contain obsolete entries, so compare an extracted value with the current best distance before expanding it or stopping at a target. The reviewed companions preserve exact route costs and edge IDs. Exact sums prevent fixed-width overflow, while edge IDs distinguish parallel alternatives that share the same endpoints. An indexed decrease-key heap has different space and operation bounds from the lazy implementation.

For weights restricted to zero and one, a deque can preserve the required priority order: cost-zero improvements enter at the front and cost-one improvements at the back. Distances can improve after discovery, so this remains a relaxation algorithm. A generic FIFO label-correcting algorithm can also converge on such inputs, but it does not inherit the deque ordering proof or linear bound merely by changing a container. The [authored 0–1 BFS derivation](https://cp-algorithms.com/graph/01_bfs.html) explains the special structure; the prerequisite chapter contains executable implementations.

A directed acyclic graph permits negative edges without repeated global relaxation. Process vertices in topological order; all predecessors of a vertex have already had their opportunity to improve it. Each edge is then relaxed once. [Princeton’s weighted-DAG implementation](https://algs4.cs.princeton.edu/44sp/AcyclicSP.java.html) states this positive/zero/negative-weight contract. The companion rejects cyclic or undirected input rather than silently applying a topological assumption.

```python
from graph_models import Graph
from shortest_models import dag_distances, finite, UNREACHABLE

g = Graph(4, [(0, 1, -5), (1, 2, 2), (0, 2, 8)], directed=True)
assert dag_distances(g, 0) == (finite(0), finite(-5), finite(-3), UNREACHABLE)
assert g.topological() is not None
```

## Bellman–Ford: repeated relaxation and cycle influence

Initialize the source to zero and all other vertices to unreachable. Scan every directed incidence and relax only from reachable origins. Repeat for at most `V - 1` full scans, stopping early if a scan makes no change.

After scan `k`, all shortest routes requiring at most `k` edges have had enough opportunities to propagate. In-place updates may propagate farther within one scan, depending on edge order. Thus “after exactly `k` scans the labels equal the optimum using at most `k` edges” is too strong for the usual in-place algorithm.

If a destination has a finite optimum, an optimum simple path uses at most `V - 1` edges, so that many scans suffice. The extra scan tests for a remaining reachable improvement. Such an improvement indicates a source-reachable negative cycle, but its updated endpoint need not itself lie on the cycle. Propagate from all improvable endpoints along outgoing edges to classify every affected destination as unbounded.

```mermaid
flowchart LR
  S["0: source, finite 0"] -->|"2"| A["1: unbounded"]
  A -->|"-2"| B["2: unbounded"]
  B -->|"1"| A
  B -->|"7"| T["3: unbounded"]
  S -->|"8"| F["4: finite 8"]
  U["5: unreachable"]
```

The cycle has total cost `-1`. It can reduce the cost to vertices `1`, `2` and `3` without limit, but it cannot return to `0` or reach `4`. Vertex `5` is disconnected. Reporting only “the graph has a negative cycle” would discard useful finite and unreachable answers.

```kotlin
import graphintro.*
import shortests.*
import java.math.BigInteger

fun main() {
    fun e(u: Int, v: Int, w: Long) = Edge(u, v, BigInteger.valueOf(w))
    val g = Graph(6, listOf(e(0,1,2), e(1,2,-2), e(2,1,1), e(2,3,7), e(0,4,8)), true)
    check(bellmanFord(g, 0) == listOf(
        Finite(BigInteger.ZERO), Unbounded, Unbounded, Unbounded,
        Finite(BigInteger.valueOf(8)), Unreachable))
}
```

A negative edge in an unreachable component must not fabricate source reachability. Likewise, a fixed number of scans does not literally return mathematical minus infinity by itself; its temporary numeric labels are simply not finite optima for affected vertices. Classification is an explicit algorithmic step.

The [Bellman–Ford explanation](https://cp-algorithms.com/graph/bellman_ford.html) discusses reachability guards, scans and negative cycles. [Princeton’s Bellman–Ford source](https://algs4.cs.princeton.edu/44sp/BellmanFordSP.java.html) uses a queue-based relaxation strategy and cycle detection; our complete fixed-scan implementation is a different execution policy with the same underlying relaxation principle.

### Bounded-edge walks require previous-layer snapshots

For an “at most `k` edges” problem, every update in layer `k` must read layer `k - 1`, even if another edge has already updated the new layer. Otherwise a single layer can accidentally traverse a whole chain. Copying the previous distance array allows a route using fewer edges to survive; initializing a fresh unreachable array instead computes routes using exactly `k` edges.

```mermaid
block-beta
  columns 4
  h["Edge budget"] a["Vertex 0"] b["Vertex 1"] c["Vertex 2"]
  k0["At most 0"] v00["0"] v01["unreachable"] v02["unreachable"]
  k1["At most 1"] v10["0"] v11["1"] v12["unreachable"]
  k2["At most 2"] v20["0"] v21["1"] v22["2"]
```

For edges `0→1` and `1→2`, each costing one, the one-edge layer must not reach vertex `2`. Reading the array being updated would violate that budget if the edges are scanned in chain order.

```python
from graph_models import Graph
from shortest_models import edge_budget, finite, UNREACHABLE

g = Graph(3, [(0, 1, 1), (1, 2, 1)], directed=True)
assert edge_budget(g, 0, 1) == (finite(0), finite(1), UNREACHABLE)
assert edge_budget(g, 0, 2) == (finite(0), finite(1), finite(2))
assert edge_budget(g, 0, 2, exact=True) == (UNREACHABLE, UNREACHABLE, finite(2))
assert edge_budget(Graph(1, [(0, 0, -2)], directed=True), 0, 5) == (finite(-10),)
```

Unlike an unconstrained distance table, the layer index is part of the state: two arrivals at the same airport with different remaining flight budgets cannot always be merged into one cheapest arrival.

A bounded number of edges keeps the optimum finite even when a negative cycle exists: the budget prevents unlimited repetition. In a flight problem, at most `k` intermediate stops normally permits at most `k + 1` flight edges, so name the budget rather than treating stops and edges as interchangeable. The snapshot implementation takes `O(k(V + E))` time including array initialization/copying, with `O(V)` rolling distance state plus stored graph/incidence data.

```kotlin
import graphintro.*
import shortests.*
import java.math.BigInteger

fun main() {
    val g = Graph(3, listOf(Edge(0,1), Edge(1,2)), true)
    val one = Finite(BigInteger.ONE)
    check(edgeBudget(g, 0, 1) == listOf(Finite(BigInteger.ZERO), one, Unreachable))
    check(edgeBudget(g, 0, 2, true) == listOf(Unreachable, Unreachable, Finite(BigInteger.TWO)))
}
```

## Floyd–Warshall: restrict permitted intermediate vertices

For all-pairs distances, let `D[k][i][j]` be the minimum cost from `i` to `j` whose internal vertices belong to `{0, ..., k - 1}`. Endpoints are not restricted by that set. The next stage either avoids vertex `k` or joins a route from `i` to `k` with one from `k` to `j`:

`D[k + 1][i][j] = min(D[k][i][j], D[k][i][k] + D[k][k][j])`.

Initialize diagonal distances to zero for empty walks, preserve a negative self-loop by taking the minimum, and retain the minimum among parallel edges. Absent off-diagonal edges remain unreachable. Add two subroute costs only when both subroutes exist.

When finite optima are well defined, vertex `k` has zero self-distance, so its row and column do not improve by passing through itself. This permits in-place updates for a fixed outer `k`. The standard single-sweep triple loop therefore puts `k` outside `i` and `j`; the inner two loops may be interchanged. Other correct formulations exist, but an arbitrary permutation of this in-place loop is not automatically one of them.

```mermaid
flowchart LR
  A["0"] -->|"1"| B["2"]
  B -->|"1"| C["3"]
  C -->|"1"| D["1"]
```

In this chain, the correct distance from `0` to `1` is three. A single `i-j-k` sweep processes pair `(0,1)` before the necessary subroutes have been completed, so it can leave that pair unreachable. The executable checks run this wrong-order counterexample as well as the correct algorithm.

```python
from graph_models import Graph
from shortest_models import floyd_warshall, finite, UNBOUNDED, UNREACHABLE

g = Graph(4, [(0, 2, 1), (2, 3, 1), (3, 1, 1)], directed=True)
assert floyd_warshall(g)[0][1] == finite(3)
roads = Graph(4, [(0, 1, 2), (0, 2, 1), (1, 3, 3), (2, 3, 4)])
assert floyd_warshall(roads)[0][3] == finite(5)
cycle = Graph(4, [(0, 1, 1), (1, 1, -1), (1, 2, 3)], directed=True)
r = floyd_warshall(cycle)
assert r[0][0] == finite(0) and r[0][2] == UNBOUNDED
assert r[2][1] == UNREACHABLE and r[3][3] == finite(0)
```

The second graph has two equal-cost routes from `0` to `3`, each costing five. A matrix entry of four would describe no actual route. Keeping the expected numeric answer next to an executable input prevents a contradictory drawing or arithmetic trace from becoming teaching material.

After the numeric Floyd sweep, a negative diagonal identifies a vertex with a negative closed walk. Pair `(i,j)` is unbounded exactly when some such `k` is reachable from `i` and can reach `j`. Classify affected pairs using that reachability information; temporary finite numbers for those pairs are not valid optima. Other pairs can remain finite or unreachable.

The [authored Floyd–Warshall explanation](https://cp-algorithms.com/graph/all-pair-shortest-path-floyd-warshall.html) develops the intermediate-vertex invariant and affected-pair criterion. [Princeton’s implementation](https://algs4.cs.princeton.edu/44sp/FloydWarshall.java.html) has its own negative-cycle API and numeric domain. The companion computes explicit per-pair states with exact arithmetic; it does not treat a library’s global failure flag as the only possible contract.

The triple loop costs `O(V³)` arithmetic/absence operations and stores `O(V²)` distances. The companion’s affected-pair classification also takes at most cubic work. A predecessor or next-hop matrix can reconstruct finite routes, but the current all-pairs API returns distance states only. Attempting route reconstruction for an unbounded pair would invent a minimum that does not exist.

## Johnson reweighting: remove negative edges without changing route preference

For sparse all-pairs problems without any negative cycle, Johnson computes a potential `h(v)` for each vertex. Conceptually add a new source with zero-cost edges to every vertex and run Bellman–Ford. The companion starts every potential at zero to implement the same initialization without a materialized extra vertex.

The shortest-potential inequality `h(v) <= h(u) + w(u,v)` implies that the reweighted edge

`w'(u,v) = w(u,v) + h(u) - h(v)`

is nonnegative. Along a whole path, intermediate potential terms cancel, leaving `w'(P) = w(P) + h(s) - h(t)`. Every route between the same endpoints gains the same constant, so their relative order is unchanged. Dijkstra is now valid on the transformed graph, and the original distance is `d(s,t) = d'(s,t) - h(s) + h(t)`.

```mermaid
flowchart LR
  A["0: h = 0"] -->|"original -4; reweighted 0"| B["1: h = -4"]
  B -->|"original 1; reweighted 0"| C["2: h = -3"]
  A -->|"original 9; reweighted 12"| C
```

The transformed optimum from `0` to `2` is zero, while the restored original optimum is `0 - 0 + (-3) = -3`. The direct edge costs twelve after reweighting and nine before it; the cheaper two-edge route stays cheaper. Potential signs are part of the algorithm, not an arbitrary shift applied independently to each edge.

```python
from graph_models import Graph
from shortest_models import johnson, floyd_warshall, finite

g = Graph(3, [(0, 1, -4), (1, 2, 1), (0, 2, 9)], directed=True)
assert johnson(g)[0] == (finite(0), finite(-4), finite(-3))
assert johnson(g) == floyd_warshall(g)
```

Because the virtual source reaches every vertex, Johnson rejects a negative cycle anywhere, including a component unreachable from an individual original source. Floyd–Warshall can instead return partial finite/unreachable/unbounded pair results. These APIs answer different failure-policy questions; neither should be substituted blindly for the other.

[NetworkX’s Johnson documentation](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.johnson.html) describes the transformation, while its [implementation](https://networkx.org/documentation/stable/_modules/networkx/algorithms/shortest_paths/weighted.html#johnson) exposes the potential formula and repeated Dijkstra calls. Inspect return semantics: NetworkX returns route lists, despite the documentation’s dictionary variable being named `distance`; our companion returns exact distance-state matrices.

```kotlin
import graphintro.*
import shortests.*
import java.math.BigInteger

fun main() {
    val g = Graph(3, listOf(
        Edge(0,1,BigInteger.valueOf(-4)), Edge(1,2), Edge(0,2,BigInteger.valueOf(9))
    ), true)
    check(johnson(g)[0] == listOf(Finite(BigInteger.ZERO), Finite(BigInteger.valueOf(-4)), Finite(BigInteger.valueOf(-3))))
    check(johnson(g) == floydWarshall(g))
}
```

For the companion’s lazy binary heaps, a conservative operation bound is `O(V(V + E) + VE log(E + 1))`, including potential scans, per-source initialization and the all-pairs output. It stores `O(V² + V + E)` data including the returned matrix and reweighted graph. An indexed binary heap gives a different repeated-search bound; Fibonacci-heap amortization yields the familiar `O(VE + V² log V)` theoretical form. That form must not be copied onto every concrete implementation, especially one that also materializes every route’s full vertex sequence.

## Select by graph structure, output and numeric model

| Input and query | Algorithm | Qualification |
| --- | --- | --- |
| Unit edge costs, one or several sources | BFS | Minimum hops, `O(V + E)` with adjacency lists |
| Only zero/one weights | 0–1 BFS | Relaxation plus deque ordering, `O(V + E)` |
| Weighted DAG, including negative edges | Topological relaxation | `O(V + E)`; acyclicity is required |
| General nonnegative weights | Dijkstra | Queue-specific bounds; zero is allowed |
| Negative weights, one source | Bellman–Ford | Classify source-reachable negative-cycle influence |
| Edge-count budget | Snapshot layered relaxation | At most versus exactly edges must be explicit |
| All pairs, matrix-friendly size | Floyd–Warshall | `O(V³)` time / `O(V²)` state, with per-pair cycle handling |
| All pairs, sparse graph without negative cycles | Johnson | Potential computation plus repeated nonnegative search |

Bellman–Ford’s fixed-scan work is `O(VE)` edge relaxations, plus `O(V + E)` setup and downstream classification. This matters on edgeless or disconnected inputs. Copied incidence lists and Kotlin defensive neighbor snapshots add representation storage beyond the rolling `O(V)` distance state. Exact integer addition/comparison has a bit cost in addition to these graph-operation counts.

Density does not imply that a Fibonacci heap is the practical choice. A straightforward array-based Dijkstra takes `O(V² + E)` operations and can suit dense graphs; object overhead and locality matter. Bucket methods also need an explicit integer-weight/range assumption. Dial-style bounds depend on the maximum edge cost and distance range, so bounded integers alone do not establish a universal `O(V + E)` implementation.

SPFA schedules Bellman–Ford relaxations with a queue and an in-queue flag. Its worst case remains `O(VE)` under the usual implementation; an unspecified random-input assumption does not justify a general “average linear” promise. Negative-cycle detection requires a proved invariant for the chosen counters and queue policy. Copying a threshold onto arbitrary relaxation or enqueue events is not itself a proof.

A* uses a target heuristic to prioritize `g + h`. Admissibility prevents overestimating remaining cost; consistency supports monotone priorities and settled-vertex reasoning, while inconsistent admissible heuristics can require reopening nodes. The trivial zero heuristic recovers Dijkstra-like behavior. [NetworkX’s A* API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.astar.astar_path.html) warns about inadmissible estimates and caches a node’s first heuristic value. A learned estimate is not automatically admissible, and no universal linear bound follows from knowing the target.

Bidirectional search requires correct reverse edges and a stopping condition based on the best complete route and remaining frontier bounds. The first meeting vertex does not justify a generic weighted stopping rule. Follow [[graph-advanced]] for further search structure rather than applying a heuristic as an unexplained speed switch.

## Practice and deeper sources

Use Network Delay Time to practice nonnegative relaxation, Cheapest Flights Within K Stops to separate stops from edge budgets, and Find the City With the Smallest Number of Neighbors to practice all-pairs distances. Reachable Nodes in Subdivided Graph additionally interprets distances inside subdivided edges. Check the objective before reusing additive code: Path With Minimum Effort minimizes the maximum edge effort, so its candidate is `max(currentEffort, edgeEffort)`, not their sum.

Path with Maximum Probability multiplies edge probabilities under the model’s composition assumptions. For positive probabilities at most one, `-log(p)` converts products into nonnegative additive costs; a zero-probability edge needs an explicit policy. Correlated real-world risks do not automatically obey the same product model. These are useful extensions of the reasoning, rather than permission to change one operator without checking monotonicity and state meaning.

Run `python3 100-foundations/cs-fundamentals/examples/check_shortest.py` from the vault root for the [complete checks](../examples/check_shortest.py). Individual Python fragments import the companion modules, so launch them from the examples directory or put that directory on the Python module path. Kotlin mains compile with the graph and shortest-path companions. The local checker uses the available cached compiler and executes each published main.

Bounded tests enumerate simple paths and negative cycles independently of the relaxation implementations. They compare all three answer states, bounded walks, wrong-loop counterexamples, potential restoration and values beyond signed `Long`. Dijkstra/0–1 implementations remain reviewed prerequisites; they receive no repeated named-test credit here. The tests do not execute SPFA, A*, a Fibonacci heap or a routing service.

For proofs, study *Introduction to Algorithms* by Cormen, Leiserson, Rivest and Stein alongside Sedgewick and Wayne’s [shortest-path treatment](https://algs4.cs.princeton.edu/44sp/). Bibliographic records identify [Dijkstra’s 1959 paper](https://api.crossref.org/works/10.1007/BF01386390), [Bellman’s 1958 routing paper](https://api.crossref.org/works/10.1090/qam/102435), [Floyd’s 1962 Algorithm 97](https://api.crossref.org/works/10.1145/367766.368168) and [Johnson’s 1977 sparse-network paper](https://api.crossref.org/works/10.1145/321992.321993). These records establish titles, authors and publication dates, not a claim to have read every original paper. Continue with [[minimum-spanning-tree]] to compare minimum route cost with minimum total network connection cost, then [[network-flow]] for capacity constraints.
