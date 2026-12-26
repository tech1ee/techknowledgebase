---
title: Graph Algorithms
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[big-o-complexity]]"
  - "[[graphs]]"
  - "[[dfs-bfs-patterns]]"
  - "[[topological-sort-pattern]]"
prerequisites:
  - "[[graphs]]"
  - "[[stacks-queues]]"
  - "[[recursion-fundamentals]]"
aliases:
  - "Алгоритмы на графах: BFS, DFS, Dijkstra"
reading_time: 35
difficulty: 5
---

# Graph Algorithms

A graph algorithm combines a model of relationships with a rule for exploring or optimizing them. The same network can support several different questions: which vertices are reachable, which route uses the fewest edges, which route costs least, or which tasks can run before others. Choosing an algorithm begins with the question and its assumptions, rather than with a familiar queue template.

Read [[graphs]] first for representation, edge identity, snapshot ownership and complete basic traversals. This chapter develops their correctness arguments and applications, including multi-source search, binary edge costs, weighted path reconstruction, grid components, bipartite coloring and Euler trails. It builds on the reviewed [Python graph model](../examples/graph_models.py) and [Kotlin graph model](../examples/GraphAlgorithms.kt); new complete applications appear in [Python](../examples/graph_algorithm_models.py), [Kotlin](../examples/GraphAlgorithmApplications.kt) and [Java](../examples/GraphAlgorithmJava.java).

## Match the frontier to the invariant

A frontier holds discovered work that has not yet been completed. Its ordering must support the property being proved. A FIFO queue processes unit-cost distances in layers; a DFS frame stack preserves where exploration resumes; a priority queue selects the smallest tentative weighted distance. Merely replacing one container with another does not preserve the algorithm’s proof.

| Question | Required invariant | Appropriate mechanism |
| --- | --- | --- |
| Minimum number of edges | First discovery has minimum hop count | BFS with FIFO discovery layers |
| Reachability and completion structure | Resume a vertex after its current child finishes | DFS with recursion or explicit neighbor frames |
| Nonnegative weighted distance | Fresh minimum extraction settles a distance | Dijkstra with a min-priority queue |
| Weights restricted to zero or one | Process cheaper relaxations before cost-one relaxations | 0–1 BFS with a deque |
| Dependency order | Emit a vertex only after its predecessors | Kahn’s remaining in-degree queue |

Assume a finite, stable graph for one execution. Register vertices independently of edges so isolated vertices remain visible. Fix directedness and the meaning of a weight. A matrix that uses zero to mean “no edge” cannot also represent a legitimate zero-weight edge; use a distinct absence value. Adjacency lists enumerate neighbors in degree-proportional work, while a matrix requires a full row scan. The same traversal can therefore have different costs on different representations.

## BFS proves a minimum edge count

Assign the source distance zero, mark it discovered and place it in a FIFO queue. On first reaching an undiscovered neighbor `v` from `u`, assign distance `d[u] + 1` and record `u` as its parent before enqueueing it. This reserves the vertex and prevents repeated queue entries through another predecessor.

The queue processes nondecreasing distances. For a shortest path ending at a vertex whose true distance is `k`, its predecessor has distance `k - 1`; by induction that predecessor is processed before any later layer. The edge discovers the target by layer `k`, while the recorded parent chain itself supplies a path of that length. The algorithm neither overestimates nor invents a shorter path.

Parent links reconstruct a path, while a distance alone answers only its length. Several minimum-length routes can exist, so tests should check edge validity and length rather than insist on one incidental neighbor order. The complete [Princeton BFS implementation](https://algs4.cs.princeton.edu/41graph/BreadthFirstPaths.java.html) shows both single-source and multi-source initialization.

### Several sources share one frontier

Initialize every source at distance zero and propagate one queue. Each vertex receives its distance to the nearest source. Duplicate sources should not create duplicate entries. The companion also records which source first claimed a vertex; equal-distance ties follow source and neighbor order rather than promising a unique nearest source.

```python
from graph_models import Graph
from graph_algorithm_models import multi_source

g = Graph(5, [(0, 2), (1, 2), (2, 3)], directed=True)
distance, owner = multi_source(g, [1, 1, 0])
assert distance == [0, 0, 1, 2, None]
assert owner == [0, 1, 1, 1, None]
assert multi_source(g, [])[0] == [None] * 5
```

Distances here count edges even if the stored graph has weights. Multi-source BFS models simultaneous unit-time spread, not an arbitrary weighted process. Rotting Oranges uses a frontier of initially active cells; a nearest-facility problem can use the same initialization. If different sources start at different times, assigning all of them zero changes the problem and may require a weighted initialization.

Early exit is valid when a unit-cost target is first discovered, provided its parent and distance have been assigned. If the caller needs all distances, continue the traversal. An empty source set gives no reachable vertices. A source-to-itself result is zero only after validating that the source exists.

### Binary costs need relaxation rather than permanent first discovery

For edge weights in `{0, 1}`, a newly found cost-zero continuation belongs at the deque’s front, while a cost-one continuation belongs at its back. Retain tentative distances and update them when a strictly cheaper route appears. The first discovered value is not necessarily final.

```mermaid
flowchart LR
  S["Source: distance 0"] -->|"cost 1: first discover target"| T["Target: 1 then improved to 0"]
  S -->|"cost 0: push front"| U["Intermediate: distance 0"]
  U -->|"cost 0: relax target"| T
```

In the diagram, freezing the target at its first discovery would return `1`; the route through the intermediate vertex costs zero. The deque preserves the necessary priority structure because outgoing tentative values differ by at most one from the current minimum. [The authored 0–1 BFS explanation](https://cp-algorithms.com/graph/01_bfs.html) derives that ordering; the companion additionally skips stale entries and validates the binary-weight domain.

```kotlin
import graphintro.*
import graphalg.*
import java.math.BigInteger

fun main() {
    val g = Graph(3, listOf(
        Edge(0, 1, BigInteger.ONE),
        Edge(0, 2, BigInteger.ZERO),
        Edge(2, 1, BigInteger.ZERO)
    ), true)
    check(multiSource(g, listOf(0)).first.contentEquals(intArrayOf(0, 1, 1)))
    check(zeroOne(g, 0) == listOf(BigInteger.ZERO, BigInteger.ZERO, BigInteger.ZERO))
}
```

With adjacency lists and bounded-cost distance arithmetic, ordinary BFS and 0–1 BFS take `O(V + E)` time. Full-size state initialization contributes `O(V)` even when the reachable region is small. A deque’s efficient end operations matter: repeatedly removing the first element of an array-backed list can introduce shifting costs. [Python deque](https://docs.python.org/3/library/collections.html#collections.deque) documents the appropriate primitive.

## DFS preserves a continuation

Recursive DFS discovers a vertex, explores one undiscovered neighbor completely, then resumes the remaining neighbors. The implicit call frame remembers both the current vertex and its next neighbor. An explicit frame with the same information preserves discovery and finish order without relying on runtime recursion depth.

A stack of pending vertex labels can compute reachability, but it need not preserve the same parent tree or finish events. If it permits duplicate pending entries, its stack can grow with edges rather than only active depth. Reversing neighbor order is not a substitute for defining the required invariant. [Princeton’s nonrecursive directed DFS](https://algs4.cs.princeton.edu/42digraph/NonrecursiveDirectedDFS.java.html) keeps adjacency iterators so that exploration resumes correctly.

```python
from graph_models import Graph

g = Graph(4, [(0, 1), (0, 2), (1, 3), (2, 3)], directed=True)
preorder, postorder = g.dfs(0)
assert preorder == [0, 1, 3, 2]
assert postorder == [3, 1, 2, 0]
assert set(preorder) == set(g.bfs(0)[0])
```

DFS finds some reachable path, but its first target path need not minimize edges. A chain `A→B→C→D` plus a direct `A→D` edge lets DFS find length three before length one. Finding all simple paths is a different task with potentially exponential output; one global visited set would incorrectly suppress valid alternative paths.

Both BFS and DFS normally allocate `O(V)` visited/result state. A frame DFS adds at most the active path’s frames; BFS adds its current frontier. Neither description establishes that one always uses less memory, and a deep chain can exhaust recursive call space even when a wide BFS frontier would be small. Use explicit frames for input-dependent depth rather than asserting a portable safe recursion threshold.

### Cycles depend on direction and edge identity

For a directed graph, an active vertex belongs to the current DFS path, while a finished vertex has completed its outgoing exploration. An edge back to an active ancestor closes a directed cycle, while a visited vertex in another completed branch does not establish one. The graph `0→1`, `0→2`, `1→2` is a DAG despite the cross-reference. [Princeton’s directed-cycle code](https://algs4.cs.princeton.edu/42digraph/DirectedCycle.java.html) maintains active-path state separately from discovery state.

For an undirected multigraph, skip only the parent **edge ID**. Skipping every edge to the parent vertex hides a second parallel edge and misses its two-edge cycle. A self-loop is also a cycle. Run detection across every registered component, since a cycle elsewhere need not be reachable from the first source.

### Reverse completion order and ready tasks

A topological order places `u` before `v` for every directed edge `u→v`. DFS provides such an order by reversing finish order only after establishing acyclicity. An edge to an active ancestor would require contradictory positions, so returning an order despite that edge is invalid.

Kahn’s alternative counts remaining incoming incidences and emits zero-in-degree vertices. Removing each outgoing incidence makes another vertex ready when its count reaches zero. The queue therefore represents dependency readiness, not shortest distance. Parallel incidences must be counted and removed consistently. [The complete indegree implementation](https://algs4.cs.princeton.edu/42digraph/TopologicalX.java.html) also detects failure when fewer than `V` vertices can be emitted.

For a task graph, `prerequisite → dependent` makes the returned order directly executable. Storing the reverse relation is a valid model with a different interpretation. A cycle can block downstream vertices that are not themselves on the cycle, so the leftover Kahn vertices are not an exact cycle witness. Test the ordering against all edges, not against one presumed unique sequence. Follow [[topological-sort-pattern]] for scheduling variants and [[graph-advanced]] for strongly connected components.

## Dijkstra settles a weighted distance

For nonnegative weights, maintain tentative source distances and repeatedly remove the minimum from a priority queue. Each tentative value is the cost of a concrete discovered path, so it is an upper bound on the optimum. When a fresh minimum entry for `u` is extracted, any hypothetical cheaper path would first cross from the settled region to an unsettled vertex. That crossing would already have supplied a tentative value no greater than the hypothetical path’s cost, contradicting the choice of `u`. Nonnegative remaining edges make this comparison valid.

The proof applies to a **fresh minimum extraction**, not to a stale heap entry or first discovery. A direct edge costing `10` can discover a target before a two-edge route costing `1 + 1`. The companion stops only after discarding stale entries and extracting the target with its current best value.

A lazy implementation inserts another heap entry for every successful improvement and ignores obsolete entries later. An indexed heap instead changes an existing key. [Princeton’s Dijkstra source](https://algs4.cs.princeton.edu/44sp/DijkstraSP.java.html) uses an indexed queue; our companions use lazy queues, so their heap-space and multigraph bounds differ.

The exact route result contains the total cost, vertex sequence and chosen edge IDs. Edge IDs distinguish parallel alternatives with different weights. Relax only on a strict improvement so equal-cost zero cycles do not repeatedly overwrite parents. An unreachable target returns absence, while a valid source-to-itself query returns a zero-cost route with no edges.

```kotlin
import graphintro.*
import graphalg.*
import java.math.BigInteger

fun main() {
    val g = Graph(3, listOf(
        Edge(0, 1, BigInteger.TEN),
        Edge(0, 2, BigInteger.ONE),
        Edge(2, 1, BigInteger.ONE)
    ), true)
    check(shortestRoute(g, 0, 1) == Route(BigInteger.TWO, listOf(0, 2, 1), listOf(1, 2)))
    val huge = BigInteger.ONE.shiftLeft(100)
    check(shortestRoute(Graph(3, listOf(Edge(0, 1, huge), Edge(1, 2, huge)), true), 0, 2)?.cost == huge * BigInteger.TWO)
}
```

Python integers and Kotlin/Java `BigInteger` preserve sums beyond signed `Long`. Reachability uses `None` or `null`, rather than reserving a valid integer value as infinity. Comparator subtraction is also unsafe when fixed-width values can overflow; use comparison operations. The Java companion orders heap records with `Comparator.comparing` and a vertex tie-breaker.

```java
import java.math.BigInteger;
import java.util.List;

public class GraphAlgorithmExample {
    public static void main(String[] args) {
        GraphAlgorithmJava g = new GraphAlgorithmJava(3, List.of(
            new GraphAlgorithmJava.Edge(0, 1, BigInteger.TEN),
            new GraphAlgorithmJava.Edge(0, 2, BigInteger.ONE),
            new GraphAlgorithmJava.Edge(2, 1, BigInteger.ONE)));
        GraphAlgorithmJava.Route route = g.route(0, 1);
        if (!route.cost().equals(BigInteger.TWO)
                || !route.vertices().equals(List.of(0, 2, 1)))
            throw new AssertionError("settled weighted route");
    }
}
```

### A negative-edge counterexample must match its arrows

Take directed edges `S→B` with cost `1`, `S→C` with cost `2`, and `C→B` with cost `-4`. A settled-vertex version extracts `B` at `1` before `C`, but the true optimum to `B` is `-2`. This graph is acyclic, so its failure does not depend on inventing a negative cycle or traversing an arrow backward.

```mermaid
flowchart LR
  S["S: source"] -->|"1"| B["B: tentative 1; optimum -2"]
  S -->|"2"| C["C: processed later"]
  C -->|"-4"| B
```

A reinsertion-based implementation might later repair this example by processing `B` again. That observation does not restore Dijkstra’s settlement proof, safe early exit or stated complexity; a reachable negative cycle can keep generating improvements. The companions reject every negative edge up front, including edges unreachable from the current source, so the graph contract is stable across queries.

For negative edges, use the algorithm justified by the remaining structure. A DAG allows relaxation in topological order. Bellman–Ford repeatedly relaxes edges and detects source-reachable negative cycles; affected targets have no finite optimum if they are reachable from such a cycle. An unrelated unreachable negative cycle does not change the source’s distances. [The shortest-path treatment](https://algs4.cs.princeton.edu/44sp/) develops these alternatives; [[shortest-paths]] covers their implementation in depth.

### Cost includes the actual queue and arithmetic

For general multigraphs, lazy Dijkstra takes `O(V + E log(E + 1))` graph/heap work and can retain `O(E + 1)` pending entries. Overall auxiliary storage is `O(V + E)`. With a simple graph, `E = O(V²)` lets the logarithm be expressed using `V`, but that does not turn a lazy heap into an `O(V)` indexed heap.

Exact arithmetic has a bit cost in addition to these operation counts. Arbitrary labels may need hashing or a separate heap sequence number; the companion’s integer vertices provide comparable tie-breakers. [Python heapq](https://docs.python.org/3/library/heapq.html) documents heap ordering and stable priority-queue patterns. A representation conversion, global weight validation and copied neighbor snapshots also contribute preprocessing work.

## Components, grids and two-coloring

To label every undirected component, traverse from each still-unvisited registered vertex. Retain the component labels when many later connectivity queries will reuse one snapshot. In a directed graph, reachability and mutual reachability differ; repeated outgoing traversals are not automatically an SCC decomposition.

A grid generates neighbors implicitly. Four-neighbor movement connects cells sharing a side; eight-neighbor movement also joins diagonals. Thus `['10', '01']` has two four-neighbor islands and one eight-neighbor island. Define which cells count as land and whether the function consumes the grid. The companion accepts a rectangular grid of character zeros and ones, copies its input and uses iterative traversal, preserving caller data even on a deep narrow island.

```python
from graph_models import Graph
from graph_algorithm_models import islands, two_color

grid = [list('10'), list('01')]
assert islands(grid) == 2
assert islands(grid, diagonal=True) == 1
assert grid == [list('10'), list('01')]
assert two_color(Graph(4, [(0, 1), (2, 3)])) == [0, 1, 0, 1]
assert two_color(Graph(3, [(0, 1), (1, 2), (2, 0)])) is None
```

For reverse-flow problems such as Pacific Atlantic Water, reverse the edge predicate as well as the search direction. If water can move from a cell to a neighbor of no greater height, a search starting from an ocean boundary climbs to neighbors of at least the current height. Searching downhill from the boundary answers a different question. Two boundary-origin traversals can then be intersected to find cells that reach both oceans.

An undirected graph is bipartite when every edge joins opposite color classes. Start a BFS or DFS in every component, alternate colors on discovery and reject an edge whose endpoints already have the same color. Along a path colors alternate, so an odd cycle creates a contradiction; an even cycle does not. A self-loop fails immediately, while parallel edges between opposite colors are harmless.

[Princeton’s bipartite implementation](https://algs4.cs.princeton.edu/41graph/BipartiteX.java.html) can also construct an odd-cycle witness. Our application returns a complete coloring or absence and does not claim to construct that witness. For directed relationships, decide whether the constraint is applied to the underlying undirected graph; silently checking only one traversal direction can miss constraints.

```kotlin
import graphintro.*
import graphalg.*

fun main() {
    check(twoColor(Graph(3, listOf(Edge(0, 1), Edge(1, 2), Edge(2, 0)))) == null)
    val grid = arrayOf("10".toCharArray(), "01".toCharArray())
    check(islands(grid) == 2 && islands(grid, true) == 1)
    check(String(grid[0]) == "10")
    check(eulerTrail(Graph(3, listOf(Edge(0, 1), Edge(1, 2)))) == listOf(0, 1, 2))
}
```

## Euler trails need connected edges as well as parity

An Euler trail uses every edge exactly once; a Hamiltonian path instead visits every vertex once. These are different problems. For a finite undirected graph with at least one edge, an Euler trail exists exactly when all non-isolated vertices belong to one connected component and either zero or two vertices have odd degree. Zero odd vertices permit a closed trail; two determine its endpoints.

Each intermediate visit pairs an arriving edge with a departing edge, explaining the parity requirement. Connectivity is necessary because a single continuous walk cannot jump between disconnected edge-bearing regions. Two disjoint triangles have only even degrees but no trail covering both. Isolated vertices do not prevent a trail over the edges that do exist.

```mermaid
flowchart LR
  subgraph A["Component A: all degrees 2"]
    direction TB
    A0["0"] --- A1["1"]
    A1 --- A2["2"]
    A2 --- A0
  end
  subgraph B["Component B: all degrees 2"]
    direction TB
    B0["3"] --- B1["4"]
    B1 --- B2["5"]
    B2 --- B0
  end
  A ~~~ B
```

The companion uses Hierholzer’s traversal: follow unused edges with a stack, and append a vertex to the result when no unused incident edge remains. Reverse that completion sequence to obtain the trail. Edge IDs ensure each undirected edge is consumed once even though it has two incidences; a self-loop still contributes two to degree. Checking that every edge was used rejects a disconnected edge-bearing component.

```python
from graph_models import Graph
from graph_algorithm_models import shortest_route, euler_trail

route = shortest_route(Graph(2, [(0, 1, 9), (0, 1, 2)]), 1, 0)
assert (route.cost, route.vertices, route.edge_ids) == (2, (1, 0), (1,))
assert euler_trail(Graph(3, [(0, 1), (1, 2)])) == [0, 1, 2]
disconnected = Graph(6, [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)])
assert euler_trail(disconnected) is None
assert euler_trail(Graph(3)) == []  # Explicit no-edge convention.
```

The no-edge result is an empty trail by the companion’s API convention; other libraries may return a singleton vertex. Directed Euler conditions differ and are deliberately rejected by this undirected function. [Princeton’s Eulerian-path implementation](https://algs4.cs.princeton.edu/41graph/EulerianPath.java.html) provides the parity, connectivity and edge-use reference.

## Choose the next algorithm from the missing assumption

| Algorithm | Main bound with adjacency lists | What the result means |
| --- | --- | --- |
| BFS / multi-source BFS | `O(V + E)` time, `O(V)` state | Minimum unit-cost hops from a source set |
| Frame DFS / components / two-coloring | `O(V + E)` time, `O(V)` state | Reachability, completion structure, undirected partitions |
| DFS or Kahn topological order | `O(V + E)` time, `O(V)` state | Dependency-compatible order or cycle failure |
| 0–1 BFS | `O(V + E)` time, `O(V + E)` conservative pending/state bound | Minimum cost with binary edge weights |
| Lazy Dijkstra | `O(V + E log(E + 1))`, `O(V + E)` state | Nonnegative weighted routes |
| Euler trail | `O(V + E)` time and state | Every undirected edge once, when feasible |
| Bellman–Ford | Standard `O(VE)` relaxation bound | Negative-edge distances plus negative-cycle handling |
| Floyd–Warshall | `O(V³)` time, `O(V²)` state | All-pairs distances with cycle/absence arithmetic |

Bounds count graph/heap operations, and vertex-state bounds exclude copied input or adjacency snapshots. Exact integer widths add arithmetic costs; the Kotlin applications also use defensive neighbor copies, with up to `O(V + E)` additional snapshot storage. A matrix traversal scans rows and can take `O(V²)`. Minimum spanning trees, SCCs and network flow solve different questions and lead to [[minimum-spanning-tree]], [[graph-advanced]] and later graph topics. DSU supports repeated undirected connectivity under insertions; ordinary union-find does not support arbitrary deletions or directed reachability.

## Learn through counterexamples and independent checks

Trace a diamond to explain first-discovery BFS parents, then add zero-weight edges and show why relaxation becomes necessary. Trace DFS frames and identify the precise moment each vertex finishes. Validate a topological answer by every edge’s endpoint positions. Finally contrast target discovery with Dijkstra settlement, and demonstrate the directed negative-edge counterexample without adding an unintended cycle.

Common practice problems teach distinct models: Number of Islands develops implicit components; Clone Graph needs an original-to-copy identity map; Course Schedule uses cycle detection; Word Ladder uses unit-cost transformations; Pacific Atlantic Water reverses the flow relation; Network Delay Time uses weighted relaxation; Rotting Oranges uses simultaneous sources; Graph Valid Tree combines connectivity and edge count under an undirected convention. Follow [[dfs-bfs-patterns]] once these contracts are secure.

The [executable checks](../examples/check_graphalg.py) compare bounded graph families with independent Floyd–Warshall, coloring enumeration, explicit grid components and edge-multiset references. They check route direction, edge identity and exact cost, along with empty/disconnected inputs, loops, parallel edges, invalid domains and a long narrow grid. Existing graph-foundation checks remain earlier evidence rather than additional new test credit.

For deeper study, Sedgewick and Wayne’s *Algorithms* connects the authored sources to implementations; Cormen, Leiserson, Rivest and Stein develop formal proofs in *Introduction to Algorithms*. Shimon Even’s [*Graph Algorithms*](https://api.crossref.org/works/10.1017/CBO9781139015165), edited by Guy Even, offers a dedicated treatment; the linked record verifies its bibliographic identity. The archive record of [Euler’s bridge paper](https://scholarlycommons.pacific.edu/euler-works/53/) distinguishes written and published dates, so a single unqualified historical year can be misleading. Records for [Kahn’s 1962 paper](https://api.crossref.org/works/10.1145/368996.369025) and [Bellman’s 1958 routing paper](https://api.crossref.org/works/10.1090/qam/102435) identify the original research without implying full-paper reading. Continue with [[shortest-paths]] for negative weights, all-pairs distances and further weighted-search choices.
