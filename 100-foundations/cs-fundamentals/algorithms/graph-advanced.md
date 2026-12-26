---
title: Advanced Graph Algorithms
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
  - "[[shortest-paths]]"
  - "[[graphs]]"
  - "[[network-flow]]"
  - "[[dfs-bfs-patterns]]"
prerequisites:
  - "[[graphs]]"
  - "[[graph-algorithms]]"
  - "[[shortest-paths]]"
aliases:
  - Продвинутые алгоритмы на графах
reading_time: 55
difficulty: 7
---

# Advanced Graph Algorithms

A shortest-path algorithm makes an ordering claim: some partial results can be trusted before others. A graph decomposition makes a structural claim: some vertices belong together, or some connection is indispensable. Understanding those claims lets you choose an algorithm, justify its stopping rule, and recognize when an implementation has quietly changed the problem.

Read [[graphs]] for directed multigraphs and explicit DFS frames, [[graph-algorithms]] for BFS and nonnegative Dijkstra, and [[shortest-paths]] for signed distances. This chapter develops heuristic and bidirectional search, then connects DFS order to strongly connected components, bridges and articulation points. Complete [Python](../examples/advanced_models.py) and [Kotlin search](../examples/AdvancedSearch.kt) companions expose real paths and original edge IDs. Python additionally implements the structural decompositions and a 2-SAT reduction.

## Preserve the shortest-path invariant before changing the search

Relaxation proposes `distance[v] = min(distance[v], distance[u] + w(u,v))`, but its scheduling determines what a result means. Because every BFS transition has the same unit cost, ordering paths by depth also orders their costs; Dijkstra generalizes this frontier ordering to nonnegative weighted distances, while Bellman–Ford permits later improvements across signed edges. Floyd–Warshall orders permitted intermediate vertices, while Johnson changes edge costs without changing the best route between fixed endpoints.

These are different invariants. In particular, an in-place Bellman–Ford scan can propagate through several edges in one pass; it does not mean “exactly one more flight per day.” A bounded-edge problem needs a previous-layer snapshot. Likewise, finding a negative cycle does not make every pair unbounded: the source must reach that cycle and the cycle must reach the destination.

### Floyd–Warshall builds a sequence of permitted intermediates

Let `D_k[i,j]` be the best path whose internal vertices come from the first `k` vertices. Allowing the next vertex gives

`D_(k+1)[i,j] = min(D_k[i,j], D_k[i,k] + D_k[k,j])`.

The intermediate vertex belongs in the outer loop of the standard in-place implementation. Inner `i` and `j` loops then reuse already permitted subpaths. Reordering this as `i,j,k` can miss a route that needs a later improvement to another pair; [[shortest-paths]] supplies an executed counterexample rather than relying on a warning alone.

Initialize zero-length diagonal paths to zero and keep the minimum among parallel direct edges. Preserve a negative self-loop so that cycle detection can see it. Use explicit unreachable states and exact addition: a convenient finite number such as one billion is not infinity when legal paths may cost more.

For edges `0→1:5`, `1→2:3`, `2→3:1`, `0→3:10`, the result from zero is `0,5,8,9`; the indirect route beats the direct cost ten. A negative diagonal identifies a negative cycle’s influence, but an affected pair still needs reachability into and out of that cycle. The [authored Floyd–Warshall treatment](https://cp-algorithms.com/graph/all-pair-shortest-path-floyd-warshall.html) explains both the intermediate invariant and pair-specific cycle effects.

### Bellman–Ford separates finite, unreachable and unbounded

If a shortest walk has a finite minimum, nonnegative-cost cycles can be removed without increasing its cost, leaving a simple path of at most `V-1` edges. After enough complete relaxations, a further improvement reachable from the source identifies influence from a negative cycle. Propagating that influence marks downstream destinations whose infimum is unbounded below.

A parent chain affected by a negative cycle is not automatically a finite route; following parents until a missing sentinel may loop forever. Cycle-witness extraction is a separate operation with its own validation. The [reviewed shortest-path companion](../examples/shortest_models.py) returns explicit `finite`, `unreachable` and `unbounded` outcomes instead of disguising them as large signed integers.

SPFA changes which improved vertices are queued. It does not establish a general linear expected-time bound without a probability model. The [authored Bellman–Ford/SPFA reference](https://cp-algorithms.com/graph/bellman_ford.html) retains the `O(VE)` worst case and warns about constructed bad inputs. Queue optimizations and cycle detection need a justified invariant rather than an unexplained enqueue counter.

### Johnson reweights by a telescoping potential

A virtual source with zero-cost edges to every vertex makes every potential `h[v]` finite. Bellman–Ford then provides `h[v] <= h[u] + w(u,v)`, so

`w'(u,v) = w(u,v) + h[u] - h[v] >= 0`.

Along a path, internal potentials cancel, leaving `w'(P) = w(P) + h[source] - h[target]`; because this adjustment depends only on the endpoints, every competing route shifts by the same amount, preserving which routes attain the minimum. After nonnegative Dijkstra, restore `d(s,t) = d'(s,t) - h[s] + h[t]`. A negative cycle anywhere prevents this global potential construction.

For original edges `A→B:3`, `A→C:-2`, `B→D:1`, `D→C:2`, valid virtual-source potentials are `[0,0,-2,0]`. The reweighted costs are `3,0,1,4`; every one is nonnegative. Potentials that assign `B=-1` without a corresponding cheaper source route would not be the stated Bellman–Ford result.

The [NetworkX Johnson API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.johnson.html) returns paths. Its name and a published complexity line do not establish the exact heap, output or memory costs of every implementation. With a lazy binary heap, account for repeated Dijkstra runs, heap entries, initialization and the requested all-pairs output. Dense versus sparse is a useful starting point, not a universal performance ordering.

```python
from graph_models import Graph
from shortest_models import bellman_ford, edge_budget, floyd_warshall, johnson, finite, UNREACHABLE, UNBOUNDED

signed = Graph(4, [(0,1,3), (0,2,-2), (1,3,1), (3,2,2)], directed=True)
assert johnson(signed) == floyd_warshall(signed)
assert johnson(signed)[0] == (finite(0), finite(3), finite(-2), finite(4))
assert edge_budget(signed, 0, 1)[3] == UNREACHABLE
cycle = Graph(4, [(0,1,2), (1,1,-1), (1,2,3)], directed=True)
assert bellman_ford(cycle, 0) == (finite(0), UNBOUNDED, UNBOUNDED, UNREACHABLE)
```

## A* orders the frontier by an optimistic remaining cost

A* assigns a discovered route the priority `f(v) = g(v) + h(v)`. Here `g(v)` is the cost of an actual source-to-vertex route, and `h(v)` estimates the remaining cost to this particular target. The heuristic must use the same units as edge costs. Metres cannot be added directly to travel seconds.

For the finite nonnegative networks here, an **admissible** heuristic satisfies `0 <= h(v) <= trueDistance(v,target)` wherever the target is reachable, with `h(target)=0`. At unreachable vertices, any finite nonnegative estimate is still below the infinite remaining distance. The companion checks the numeric domain and goal value; it cannot infer that an arbitrary callback is admissible.

Why is an optimistic estimate useful? Before an optimal solution is found, some frontier entry on an optimal route has priority no greater than the optimum. A goal removed as the best current entry has `f=g`, because its heuristic is zero. If improved states remain eligible for expansion, that goal cannot be more expensive than an undiscovered cheaper solution.

The goal must be removed from the priority queue as a current entry. Merely generating it is insufficient: an expensive direct route can be discovered before a cheap indirect one. Stale entries whose stored `g` differs from the best known value are discarded.

### Admissibility and consistency answer different questions

A **consistent** heuristic satisfies `h(u) <= w(u,v) + h(v)` for every directed edge. This is a triangle inequality relative to the actual transition costs. Along a route it prevents `f` from decreasing, allowing the familiar Dijkstra-like permanent closure of an expanded state.

Admissibility alone allows inconsistent jumps. Consider `s→A:3`, `s→B:1`, `B→A:1`, `A→t:2`, with heuristic values `h(s)=4`, `h(A)=0`, `h(B)=3`, `h(t)=0`. All values are admissible. However, A* first expands `A` at cost three, then discovers its cheaper cost two through `B`. Refusing to reopen `A` leaves the goal cost five instead of the optimum four.

```mermaid
flowchart LR
  S["s: h=4"] -->|"3"| A["A: h=0; reopen g=3 to g=2"]
  S -->|"1"| B["B: h=3"]
  B -->|"1"| A
  A -->|"2"| T["t: h=0; optimum 4"]
```

The companion therefore reopens a vertex whenever a strictly smaller `g` is found. An optional consistency check rejects heuristics that violate an edge inequality. Reopening supports admissible inconsistent heuristics, but it cannot repair an overestimate: with `s→t:5`, `s→A:1`, `A→t:1`, setting `h(A)=100` makes the goal cost five win before the cost-two route is examined.

[Poole and Mackworth’s authored A* chapter](https://artint.info/3e/html/ArtInt3e.Ch3.S6.html) develops admissibility and heuristic design. [NetworkX’s current A* source](https://networkx.org/documentation/stable/_modules/networkx/algorithms/shortest_paths/astar.html) caches heuristic values and handles improved routes; check its actual callback and queue conventions before adapting it. A changing target, mutable graph or stateful heuristic is outside the static query contract used here.

```python
from graph_models import Graph
from advanced_models import astar

g = Graph(4, [(0,1,3), (0,2,1), (2,1,1), (1,3,2)], directed=True)
h = (4, 0, 3, 0)
route = astar(g, 0, 3, lambda vertex, target: h[vertex])
assert route.cost == 4 and route.reopens == 1
assert route.vertices == (0, 2, 1, 3) and route.edge_ids == (1, 2, 3)
assert astar(g, 0, 3).cost == 4  # Zero heuristic gives Dijkstra ordering.
```

```kotlin
import advancedstudy.*
import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger

fun main() {
    fun e(u: Int, v: Int, w: Long) = Edge(u, v, BigInteger.valueOf(w))
    val g = Graph(4, listOf(e(0,1,3), e(0,2,1), e(2,1,1), e(1,3,2)), true)
    val h = listOf(4L, 0L, 3L, 0L).map { BigInteger.valueOf(it) }
    val route = checkNotNull(astar(g, 0, 3, { vertex, _ -> h[vertex] }))
    check(route.cost == BigInteger.valueOf(4) && route.reopens == 1)
    check(route.edgeIds == listOf(1, 2, 3))
}
```

### Derive a heuristic from a relaxed movement model

On a four-neighbour grid with each orthogonal move costing at least `D`, `D*(dx+dy)` is an admissible Manhattan lower bound. Removing obstacles produces the relaxed problem; obstacles can force detours but cannot make that minimum cheaper. If zero-cost teleports exist, geometric distance may cease to be a lower bound.

For eight-neighbour movement with fixed orthogonal cost `D` and diagonal cost `D2`, the usual octile formula is `D*abs(dx-dy) + D2*min(dx,dy)`, under `D <= D2 <= 2D`. With both costs one, this becomes Chebyshev distance. With `D2=sqrt(2)*D`, it uses a real diagonal cost; an integer parameter cannot represent that irrational value exactly.

Euclidean distance is a lower bound when every route costs at least its geometric length in compatible units. It is also usable on appropriate four-neighbour grids, although Manhattan is more informative there. It can overestimate a unit-cost diagonal: from `(0,0)` to `(1,1)`, Euclidean distance is `sqrt(2)` while the actual cost is one. For travel time, straight-line distance divided by a valid global maximum speed supplies a possible lower bound.

With several proven admissible heuristics, their maximum remains admissible because each lies below the true remaining cost. Adding them can double-count the same work and overestimate. Landmark heuristics and learned estimates need the same proof obligation; predictive accuracy alone does not establish a lower bound.

A stronger heuristic does not guarantee fewer expansions in every implementation and tie policy. With consistency, finite explicit graphs recover familiar heap-based polynomial graph work. Inconsistent heuristics can cause repeated expansions, and implicit state spaces may grow exponentially with solution depth. No universal “good heuristic gives `b^(d/2)`” bound follows from the A* name.

## Bidirectional BFS must preserve complete distance layers

For unit-weight paths with known endpoints, search forward from the source and backward from the target. In a directed graph, backward traversal follows **incoming original edges**, using the transpose; it does not mean adding new reverse application edges. Store backward parents so that a reconstructed path still follows original edge directions toward the target.

Each frontier contains one complete distance layer. The companion expands the smaller frontier as a whole, gathers meeting candidates against the other discovered ball, and chooses the minimum combined distance before returning. Replacing “one layer” with “one queued vertex” while retaining the same first-meeting stopping rule changes the correctness argument.

Before the first intersecting expansion, the discovered forward and backward balls are disjoint. Any route shorter than their combined radii plus one would already connect those balls. The newly expanded layer supplies a route attaining that lower bound, which explains the stopping condition; the proof depends on BFS depth, not on drawing two circles.

```mermaid
flowchart LR
  subgraph F["Forward ball before expansion"]
    S["s: df=0"] --> A["a: df=1"]
  end
  subgraph R["Backward ball via incoming edges"]
    M["meeting: db=1; new df=2"] --> T["t: db=0"]
  end
  A -->|"Expand full df=1 layer; total 2+1=3"| M
  style M fill:#dbeafe,stroke:#1d4ed8
```

The [NetworkX unweighted implementation](https://networkx.org/documentation/stable/_modules/networkx/algorithms/shortest_paths/unweighted.html) also uses level frontiers and predecessors for directed reverse search. Its within-layer early return has a level-based invariant; our companion completes the layer and explicitly minimizes candidates. Checking overlap after both waves does not inherently “miss” already recorded visited vertices, although it may do unnecessary work.

```python
from graph_models import Graph
from advanced_models import bidirectional_bfs

g = Graph(5, [(0,1), (1,2), (2,4), (3,4)], directed=True)
route = bidirectional_bfs(g, 0, 4)
assert route.cost == 3 and route.vertices == (0, 1, 2, 4)
assert bidirectional_bfs(g, 4, 0) is None
assert bidirectional_bfs(g, 2, 2).vertices == (2,)
```

```kotlin
import advancedstudy.*
import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger

fun main() {
    val g = Graph(5, listOf(Edge(0,1), Edge(1,2), Edge(2,4), Edge(3,4)), true)
    val route = checkNotNull(bidirectionalBfs(g, 0, 4))
    check(route.vertices == listOf(0, 1, 2, 4) && route.cost == BigInteger.valueOf(3))
    check(bidirectionalBfs(g, 4, 0) == null)
}
```

Both traversals together use `O(V+E)` graph work and storage, including the transpose. The often quoted `O(b^(d/2))` estimate describes an idealized balanced tree-like search with branching factor `b` and depth `d`. A directed graph may have radically different forward and reverse branching, shared states or almost no useful reverse expansion. A chain has no exponential frontier to eliminate.

Bidirectional BFS requires unit costs. Weighted bidirectional Dijkstra needs different lower bounds and a best complete-route value; stopping at an arbitrary first touch is insufficient. Reverse traversal must also be computationally available, which may be difficult in an implicit state space such as program execution.

## Strongly connected components turn cycles into a DAG

In a directed graph, two vertices belong to the same strongly connected component when each reaches the other. These maximal mutually reachable sets partition the vertices. A component may contain one vertex without a self-loop, because a zero-length path reaches that vertex itself.

Contract each component into a vertex and retain edges between different components. This **condensation** is acyclic: a directed cycle among contracted components would make all of them mutually reachable, contradicting maximality. Dependency analysis can therefore separate cyclic groups from the DAG of relationships between them.

```mermaid
flowchart LR
  subgraph C0["SCC 0"]
    A["A"] --> B["B"] --> A
  end
  subgraph C1["SCC 1"]
    C["C"]
  end
  subgraph C2["SCC 2"]
    D["D"] --> E["E"] --> D
  end
  B --> C
  C --> D
```

The companion implements iterative Kosaraju: record genuine DFS exit order in the original graph, then traverse the transpose in decreasing exit order. Consider an edge from component `C` to different component `D`. The greatest finish time in `C` exceeds the greatest finish time in `D`; choosing the latest unfinished component first prevents transpose traversal from escaping into a component that should still be separate.

The orientation matters. [Princeton’s Kosaraju–Sharir implementation](https://algs4.cs.princeton.edu/42digraph/KosarajuSharirSCC.java.html) obtains order from the reverse graph before traversing the original. Both versions work, but their numerical component IDs have different ordering conventions. The companion explicitly assigns source-to-sink condensation IDs; callers must not assume an arbitrary library uses the same comparison.

Tarjan obtains components during one DFS using discovery indices, low-link information and a stack of vertices whose components are unfinished. A DFS-tree child propagates its low value; an edge to an active stack vertex contributes the appropriate discovery index in the standard formulation. Edges into a completed component must not merge it back into the active component.

When `low[v] == discovery[v]`, pop the active stack through `v` to form its component. This stack is different from the recursion or explicit traversal stack. [Princeton’s Tarjan source](https://algs4.cs.princeton.edu/42digraph/TarjanSCC.java.html) uses a completed-vertex sentinel variant; its state conventions should be read together rather than mixed with a different textbook recurrence. Both approaches take `O(V+E)` time. One DFS versus two does not establish a universal runtime winner.

## Bridges and articulation points measure different failures

For an undirected graph, a **bridge** is an original edge whose deletion increases the number of connected components. An **articulation point** is a vertex whose deletion, with its incident edges, increases that count. These definitions work for disconnected inputs too; deleting an isolated vertex does not make it an articulation point.

During DFS, `tin[v]` records discovery time. `low[v]` summarizes the earliest ancestor reachable from the subtree through tree edges followed by a non-parent back edge. For a DFS-tree edge `u→v`, a bridge requires `low[v] > tin[u]`: the child subtree cannot return even to `u` without that edge.

For a nonroot vertex `u`, articulation needs some child with `low[v] >= tin[u]`: that subtree cannot bypass `u` to a strict ancestor. Equality is sufficient for vertex failure, but insufficient for edge failure. A DFS root is special; it is an articulation point exactly when it has at least two DFS-tree children.

```mermaid
flowchart LR
  A["0"] ---|"edge 0"| B["1: articulation"]
  A ---|"edge 1: parallel backup"| B
  B ---|"edge 2: bridge"| C["2"]
```

In the diagram, neither parallel edge `0–1` is a bridge, because the other keeps those vertices connected. The DFS must skip only its **parent edge ID**, not every edge leading to the parent vertex. A self-loop provides no connection to a different component and is never a bridge.

The iterative companion updates a parent’s low value when a child frame finishes, exactly where recursive code would return. It also starts a DFS from every undiscovered vertex. The [bridge reference](https://cp-algorithms.com/graph/bridge-searching.html) discusses parallel-parent edges; the [articulation reference](https://cp-algorithms.com/graph/cutpoints.html) explains the inequality and root exception. SCC low links and undirected failure low links solve different problems and cannot be interchanged by renaming arrays.

```python
from graph_models import Graph
from advanced_models import strongly_connected, separators

g = Graph(5, [(0,1), (1,0), (1,2), (2,3), (3,4), (4,3)], directed=True)
scc = strongly_connected(g)
assert scc.groups == (frozenset({0,1}), frozenset({2}), frozenset({3,4}))
assert scc.condensation_edges == ((0,1), (1,2))
failures = separators(Graph(4, [(0,1), (0,1), (1,2), (1,1)]))
assert failures.bridges == (2,) and failures.articulation == frozenset({1})
```

A bridge describes failure under the graph’s connectivity model, not every real availability risk. Two parallel links may share one physical cable, power supply or cloud region. Modeling such correlated failures requires additional structure; a graph-theoretic certificate cannot establish infrastructure independence that the input never encoded.

## 2-SAT connects logical clauses to reachability

A clause `(a or b)` is equivalent to the implications `not a → b` and `not b → a`. Give each variable two vertices, one for its positive literal and one for its negation. Any satisfying assignment must respect every implication.

If a literal and its negation lie in one SCC, each implies the other. Setting either one true then forces its opposite, so the formula is unsatisfiable. Conversely, when every such pair belongs to different components, the condensation order permits a consistent assignment by deciding later components before their negated counterparts.

The companion uses signed **one-based** literals: `1` means variable zero is true, and `-1` means it is false; literal zero is rejected. Its source-to-sink component IDs allow `value[x] = component(x) > component(not x)`. Reversing the component order would reverse that comparison. The [authored 2-SAT treatment](https://cp-algorithms.com/graph/2SAT.html) explains the implication construction and ordering obligation.

```python
from advanced_models import two_sat

clauses = [(1, 2), (-1, 2), (-2, 1)]
assignment = two_sat(2, clauses)
assert assignment == (True, True)
assert all(any(assignment[abs(x)-1] == (x > 0) for x in clause) for clause in clauses)
assert two_sat(1, [(1,1), (-1,-1)]) is None
assert two_sat(0, []) == ()
```

This reduction solves clauses of at most two literals, with a unit clause represented by repeating its literal. It does not solve general 3-SAT by replacing a three-way clause with arbitrary two-way clauses; that transformation can change which assignments are allowed. Read [[network-flow]] for another example of proving both directions of a reduction.

## Choose the model, output and evidence together

| Need | Appropriate starting point | Essential qualification |
| --- | --- | --- |
| All pairs, signed costs | Floyd–Warshall or Johnson | Pair-specific unboundedness; Johnson rejects any negative cycle |
| One source, signed costs | Bellman–Ford | Only reachable negative-cycle influence matters |
| One target, useful lower bound | A* | Static admissibility; reopen unless closure has stronger justification |
| One pair, unit costs | Bidirectional BFS | Complete layers and actual reverse traversal |
| Directed cyclic dependency groups | SCC decomposition | Condensation order is a documented output convention |
| Single edge or vertex failure | Bridges or articulation points | Undirected connectivity and original edge identity |
| Binary logical clauses | Implication graph plus SCC | Preserve both implications and assignment ordering |

Planarity, Euler traversal and Hamiltonian search answer other questions. Kuratowski’s criterion forbids **subdivisions** of `K5` and `K3,3` as subgraphs, not only literal copies of those graphs. Subdividing an edge does not make the obstruction disappear. [The official planarity API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.planarity.check_planarity.html) distinguishes an embedding certificate from a nonplanarity obstruction.

Euler traversal covers edges; Hamiltonian traversal covers vertices. [[graph-algorithms]] states the connectivity and degree conditions for Euler routes, including isolates and original edge IDs. General Hamiltonian path decision is NP-complete; neither BFS nor an SCC partition decides it in general. The edge-versus-vertex objective explains why a fast Euler algorithm provides no general Hamiltonian shortcut.

A research result also needs its computational model. Duan and coauthors’ [2025 preprint, revised July 2025](https://arxiv.org/abs/2504.17033), states deterministic `O(m log^(2/3)n)` directed SSSP for real nonnegative weights in the comparison-addition model. Its abstract dates and theorem scope correct the earlier “2024 breakthrough” claim. This is a documented research result, not evidence that an ordinary binary-heap implementation has that bound or that every production routing stack has adopted it.

For explicit adjacency representations, Floyd–Warshall uses `O(V³)` main work and `O(V²)` distance space; Bellman–Ford uses `O(VE)` relaxation work and vertex state, in addition to the input. Johnson with the lazy heap used by the reused companion needs Bellman–Ford plus `V` Dijkstra runs: include `O(V²)` initialization/output and heap work up to `O(VE log(E+1))`, rather than importing a decrease-key heap bound from another implementation.

SCC decomposition and separator discovery scan vertices and adjacency records in `O(V+E)` time; the companion sorts distinct condensation edges and bridge IDs for deterministic output, and those presentation steps can therefore add up to `O(E log(E+1))` work. The core decomposition remains linear, but the complete returned-order contract has to be included when stating its implementation cost.

## Practice through proofs and witnesses

First reproduce the inconsistent-admissible A* example and explain why reopening changes five to four. Then deliberately overestimate and observe why reopening alone is insufficient. For a movement heuristic, identify the relaxed problem, units and minimum transition costs before writing a distance formula.

For bidirectional search, test a directed chain in both directions and verify every returned original edge. Explain which complete balls justify stopping. Compare a chain with a highly branching graph without claiming the balanced-tree estimate predicts every workload.

For structural algorithms, compare SCC labels against mutual reachability. Delete each candidate bridge or articulation vertex and recount components. Add a parallel parent edge, a self-loop, an isolate and a second disconnected component. Finally enumerate Boolean assignments for a small 2-SAT instance and compare both satisfiability and the returned witness.

Run `python3 100-foundations/cs-fundamentals/examples/check_advanced.py` from the vault root. The [combined checks](../examples/check_advanced.py) execute all chapter fragments, independent small-graph path/deletion/subset references, deep explicit traversals and native Kotlin search. Existing signed-distance modules are reused with regression examples; their earlier test cases receive no new review credit. No road service, game engine, native SCC implementation or research SSSP solver is implied by these checks.

For deeper study, use Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* for graph invariants, and Poole and Mackworth’s *Artificial Intelligence: Foundations of Computational Agents* for search. Records identify [Hart, Nilsson and Raphael’s 1968 A* paper](https://api.crossref.org/works/10.1109/TSSC.1968.300136) and [Tarjan’s 1972 DFS paper](https://api.crossref.org/works/10.1137/0201010); those records verify bibliographic identity rather than full-paper reading. Continue with [[string-algorithms]], revisit [[minimum-spanning-tree]] for cut/exchange reasoning, or use [[cs-fundamentals-overview]] to choose the next prerequisite branch.
