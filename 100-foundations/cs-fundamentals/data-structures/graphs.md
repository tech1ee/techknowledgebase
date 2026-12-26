---
title: Graphs
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: 5
confidence: high
cs-foundations:
  - graph-representations
  - graph-traversal-dfs-bfs
  - shortest-path-algorithms
  - topological-ordering
  - connectivity-components
  - weighted-vs-unweighted
prerequisites:
  - "[[arrays-strings]]"
  - "[[hash-tables]]"
  - "[[stacks-queues]]"
  - "[[recursion-fundamentals]]"
teaches:
  - adjacency-list-matrix
  - bfs-shortest-path
  - dfs-cycle-detection
  - topological-sort
  - dijkstra-algorithm
unlocks:
  - "[[graph-algorithms]]"
  - "[[union-find-pattern]]"
  - "[[shortest-paths]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - interview
related:
  - "[[graph-algorithms]]"
  - "[[union-find-pattern]]"
  - "[[shortest-paths]]"
aliases:
  - Графы (Graphs)
reading_time: 40
---

# Graphs

A graph models relationships between objects. A transit network asks which stations are reachable; a build system asks which prerequisites must finish before a task; a road network asks which route has the lowest total cost. These applications share vertices and edges, but their edge meanings determine which algorithms are valid.

Begin with [[arrays-strings]], [[hash-tables]], [[stacks-queues]] and [[recursion-fundamentals]]. This chapter establishes representations, traversal invariants and the contracts behind connectivity, cycles, ordering and shortest paths. Continue with [[graph-algorithms]] for a broader algorithm treatment. Complete companion implementations are available in [Python](../examples/graph_models.py), [Kotlin](../examples/GraphAlgorithms.kt) and [Java](../examples/GraphJava.java).

## Specify the graph before choosing its storage

Write a finite graph as `G = (V, E)`. Vertices represent entities; edges represent the relationship being modeled. A simple undirected graph has at most one edge for each pair of distinct vertices, so its edge set can be defined as unordered pairs. A directed edge is an ordered pair: permission to travel from `u` to `v` does not imply permission to travel back.

A multigraph permits parallel edges between the same endpoints. A self-loop joins a vertex to itself. These require an edge identity beyond the endpoint pair. Two flights between the same airports may have different departure times, prices and cancellation rules; collapsing them into one Boolean connection loses information.

A weight assigns a value to an edge. Distance, latency, price and risk are different objectives, and their composition rules need justification. Ordinary shortest paths add edge weights; multiplying independent probabilities requires a different formulation or a suitable transformation. A route with fewer edges is not necessarily cheaper.

| Concept | Meaning and boundary |
| --- | --- |
| Adjacent vertices | Joined by an edge; direction determines which way traversal is allowed |
| Incident edge | Has the vertex as an endpoint |
| Degree | Undirected incident-edge count; a self-loop contributes two |
| In-degree / out-degree | Directed incoming / outgoing edge count |
| Walk | Sequence of vertices connected by permitted edges, possibly with repetition |
| Simple path | Walk with no repeated vertices |
| Cycle | Closed walk with no repeated vertices except its endpoints; loops and parallel pairs count in the companion multigraph |
| Connected component | Maximal mutually connected region of an undirected graph |
| Strong component | Maximal mutually reachable region of a directed graph |
| DAG | Directed graph with no directed cycle |
| Bipartite graph | Vertices admit two groups, with every edge crossing between groups |

Terminology varies between books, particularly “path” versus “walk,” so inspect a source’s definitions. An undirected tree is a connected acyclic graph. Choosing a root gives each non-root vertex one parent; an unrooted tree has no privileged parent direction. A nonempty finite undirected graph is a tree when any two of connectedness, acyclicity and `|E| = |V| - 1` hold. A forest can have several tree components.

A complete simple undirected graph on `n` vertices has `n(n - 1)/2` edges. A complete loop-free directed graph has `n(n - 1)` arcs. These counts do not describe arbitrary multigraphs, where parallel-edge multiplicity can grow independently of `n`. [Sedgewick and Wayne’s undirected-graph chapter](https://algs4.cs.princeton.edu/41graph/) supplies definitions and the representation/traversal foundation.

## Representations expose different operations

A graph is the mathematical relationship, not one particular data structure. An edge list, adjacency list and adjacency matrix can represent the same graph. Choose according to the operations that the application repeatedly performs.

An adjacency list stores one row per vertex. The row contains outgoing neighbors, optionally with weights and edge IDs. Reading the row reference can take constant time, but enumerating `d` neighbors takes `Theta(d)` time: returning a container and consuming all its contents are different operations. For undirected graphs, store both incidences of each edge. An undirected self-loop therefore appears twice in its row under the companion convention.

```mermaid
flowchart LR
  G["Directed edges: 0 to 1; 0 to 2; 1 to 2"] --> E["Edge list: (0,1), (0,2), (1,2)"]
  G --> L["Adjacency: 0:[1,2]; 1:[2]; 2:[]"]
  G --> M["Matrix rows: 011 / 001 / 000"]
```

A Boolean matrix stores whether each ordered pair is adjacent. For an undirected graph it is symmetric. A weighted matrix needs a separate absence value, such as `None`, because zero can be a valid weight. If parallel edges are collapsed to their minimum weight, that is an explicit aggregation policy: it preserves ordinary minimum-distance choices but loses multiplicity, degree and individual edge identity. The companion matrix conversion performs exactly this aggregation and leaves the diagonal absent unless a real self-loop exists. A shortest-path distance matrix separately initializes each diagonal distance to zero.

| Representation | Space including vertices | Test an edge | Enumerate outgoing neighbors |
| --- | --- | --- | --- |
| Array of adjacency lists | `Theta(V + E)` | `O(out-degree)` scan | `Theta(out-degree)` |
| Adjacency hash sets | `Theta(V + E)` | Expected `O(1)` | `Theta(out-degree)`; duplicates need a policy |
| Adjacency matrix | `Theta(V²)` cells | `O(1)` cell access | `Theta(V)` row scan |
| Edge list plus vertex registry | `Theta(V + E)` | `O(E)` scan | `O(E)` scan |

Appending a list incidence is amortized constant time without duplicate checks; deleting one requires locating it. Sets change the membership and multiplicity contract. Sorted neighbor arrays enable binary-search membership but make middle insertion costly. Compressed sparse row storage groups neighbors in contiguous arrays with offsets; [Boost’s CSR documentation](https://www.boost.org/doc/libs/1_85_0/libs/graph/doc/compressed_sparse_row.html) describes a compact representation whose topology is suited to construction followed by traversal, rather than arbitrary edge mutation.

Memory estimates must name the storage unit. A million-by-million matrix has `10^12` cells, which is about one terabyte at one byte per cell and one eighth of that if perfectly bit-packed, before metadata. Lists holding hundreds of millions of boxed references can also be enormous. Density alone does not select a universally best representation; measure adjacency access, membership frequency, update rate, locality and actual object overhead.

The companions register vertices `0 .. n-1` independently of edges, so isolated vertices survive. They copy input edges, retain insertion order and prevent callers from mutating the stored adjacency. Python supports exact integer weights; Kotlin uses immutable `BigInteger` weights. Directedness is fixed at construction. Every vertex argument is validated, including a shortest-path query whose start equals its end. An empty graph cannot have source vertex zero.

## Breadth-first search: discover each layer once

For unit-cost edges, breadth-first search assigns the source distance zero and explores with a FIFO queue. When an undiscovered neighbor `v` is first reached from `u`, assign `distance[v] = distance[u] + 1`, record `parent[v] = u`, and enqueue it. Marking at discovery ensures that each vertex enters the queue once.

```mermaid
flowchart LR
  subgraph D0["Distance 0"]
    A["0: source"]
  end
  subgraph D1["Distance 1"]
    B["1"]
    C["2"]
  end
  subgraph D2["Distance 2"]
    D["3: discovered from 1"]
  end
  A --> B
  A --> C
  B --> D
  C --> D
  X["4: unreachable"]
```

In this diamond, both `1` and `2` lead to `3`. The first discovery reserves `3`; the second edge does not enqueue it again. FIFO processing ensures that all vertices at distance `k` are processed before those at distance `k + 1`. If a shorter route to a newly discovered vertex existed, its predecessor would have belonged to an earlier layer and would already have discovered it. This proves minimum edge counts.

```python
from collections import deque

def bfs(adjacency, start):
    # Preconditions: registered integer vertices; every neighbor is valid.
    distance = [None] * len(adjacency)
    parent = [None] * len(adjacency)
    distance[start] = 0
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adjacency[u]:
            if distance[v] is None:
                distance[v] = distance[u] + 1
                parent[v] = u
                queue.append(v)
    return distance, parent

adjacency = [[1, 2], [3], [3], [], []]
distance, parent = bfs(adjacency, 0)
assert distance == [0, 1, 1, 2, None]
assert parent[3] == 1
```

Use a real deque: removing index zero from an array-backed list shifts its suffix. [Python’s deque documentation](https://docs.python.org/3/library/collections.html#collections.deque) describes efficient end operations. The Kotlin implementation uses `addLast` and `removeFirst`; the Java version uses `ArrayDeque` explicitly.

A reconstructed path follows parent links backward from the target and then reverses that sequence. Return absence when the target is unreachable, and return `[source]` for a valid source-to-itself query. Multiple shortest paths may exist; input neighbor order controls the chosen parent but not the minimum distance. [Princeton’s BFS source](https://algs4.cs.princeton.edu/41graph/BreadthFirstPaths.java.html) makes discovery, distance and predecessor state explicit.

Marking only when removing a queued vertex is not universally incorrect. A carefully designed variant can skip repeated entries and remain correct, but it can enqueue duplicates and complicate parent and space bounds. The discovery-time formulation gives a simpler one-entry-per-vertex invariant. Calling the alternative inherently invalid hides the actual reason for the choice.

With adjacency lists, traversal work is proportional to reachable vertices and incidences; allocating full-size state arrays adds `O(V)` initialization. A whole-graph traversal is `O(V + E)`. With a matrix, scanning full rows costs up to `O(V²)`. BFS has `O(V)` auxiliary state and may retain a wide frontier; counting queue width alone omits visited, distance and parent arrays.

```kotlin
import graphintro.*

fun main() {
    val g = Graph(5, listOf(Edge(0, 1), Edge(0, 2), Edge(1, 3), Edge(2, 3)), true)
    check(g.bfs(0).distance.contentEquals(intArrayOf(0, 1, 1, 2, -1)))
    check(g.shortestPath(0, 3) == listOf(0, 1, 3))
    check(g.shortestPath(0, 4) == null)
    check(g.shortestPath(4, 4) == listOf(4))
}
```

## Depth-first search: remember where a call will resume

Depth-first search explores one undiscovered neighbor, completes that descendant’s exploration, then resumes the current vertex’s remaining neighbors. A recursive implementation naturally stores the resume position on its call stack. The following small example shows both discovery and completion order.

```python
adjacency = [[1, 2], [3], [3], []]
seen, preorder, postorder = set(), [], []
def visit(u):
    seen.add(u)
    preorder.append(u)
    for v in adjacency[u]:
        if v not in seen:
            visit(v)
    postorder.append(u)
visit(0)
assert preorder == [0, 1, 3, 2]
assert postorder == [3, 1, 2, 0]
```

An explicit stack of frames can reproduce these orders without recursive calls. Each frame stores a vertex and the next neighbor to examine. Push a child frame when descending; pop the current frame only after its neighbor sequence is exhausted. The companion Python uses iterators, while Kotlin and Java store a neighbor index. This makes the continuation visible and supports deep chains without relying on a fixed runtime recursion limit.

A simpler stack of pending vertices can correctly compute reachability, but its order and pending-space bound depend on when vertices are marked and how neighbors are pushed. Pushing all neighbors with deferred marking can accumulate `O(E)` pending entries, including duplicates. Reversing neighbors alone does not establish every desired recursive discovery/finish invariant. Frame DFS uses at most one active frame per discovered path vertex, plus `O(V)` visited state. A recursive depth threshold such as “10,000 is safe” has no portable basis.

DFS finds a path if one exists in the finite reachable subgraph, but its first path need not be shortest. In edges `A-B`, `B-C`, `C-D` and `A-D`, a DFS that explores `B` first can reach `D` after three edges even though the direct edge has length one. BFS chooses a minimum edge count under the unit-cost contract.

```java
import java.util.Arrays;
import java.util.List;

public class GraphExample {
    public static void main(String[] args) {
        GraphJava g = new GraphJava(5, new int[][]{{0,1},{0,2},{1,3},{2,3}});
        if (!Arrays.equals(g.distances(0), new int[]{0,1,1,2,-1})
                || !g.dfs(0).equals(List.of(0,1,3,2)))
            throw new AssertionError("BFS distances and DFS frame order");
    }
}
```

## Connectivity and cycle detection

One traversal visits only vertices reachable from its source. To label every undirected component, iterate over the entire registered vertex set and start another traversal whenever an unlabeled vertex is found. Each traversal assigns one component ID, including singleton isolated vertices. Precomputed labels answer subsequent static connectivity queries in constant time; rerunning a full traversal for every pair is unnecessary.

For directed graphs, ordinary reachability is asymmetric. Weak connectivity ignores direction, while strong connectivity requires paths both ways. Repeated outgoing traversals do not automatically produce strongly connected components. [Princeton’s directed-graph chapter](https://algs4.cs.princeton.edu/42digraph/) explains the distinction and leads to dedicated SCC algorithms.

For an undirected simple graph, DFS can ignore the edge leading back to its parent. A visited neighbor reached by another edge reveals a cycle. In a multigraph, track the **parent edge ID**, not merely the parent vertex. Two distinct edges between `u` and `v` form a two-edge cycle; ignoring every incidence to the parent would miss it. A self-loop is a one-edge cycle. [Princeton’s cycle implementation](https://algs4.cs.princeton.edu/41graph/Cycle.java.html) also treats parallel edges specially.

Directed cycle detection instead uses three states: undiscovered, active and finished. An edge to an active ancestor closes a directed cycle; an edge to a finished vertex may simply connect two branches. In `0→1`, `0→2`, `1→2`, the graph is acyclic even though the last edge can encounter a previously visited vertex.

```mermaid
flowchart LR
  W["Undiscovered"] -->|"enter DFS frame"| G["Active on current path"]
  G -->|"all neighbors completed"| B["Finished"]
  U["Current vertex examines neighbor"] -->|"neighbor active"| C["Directed cycle"]
  U -->|"neighbor finished"| S["No cycle proved by this edge"]
```

The active state must correspond to the current DFS continuation, not every vertex waiting somewhere in a generic work stack. A large explicit pending set is not itself a recursion path. Frame-based DFS makes this distinction reliable.

## Topological ordering and dependency direction

A topological order lists every directed edge’s source before its target. It exists exactly when the graph is a DAG. For scheduling, choose `prerequisite → dependent`; an in-degree-zero task has no unfinished predecessors and can run first. A graph that instead stores `dependent → prerequisite` is a valid model too, but the required processing order must be interpreted accordingly. Direction is a modeling convention, not an intrinsic truth about the word “depends.”

DFS builds a topological order by reversing completion order after verifying that no active-state back edge exists. Along a DAG edge `u→v`, either `v` finishes during `u`’s exploration or has already finished, so reverse completion places `u` before `v`.

Kahn’s algorithm counts incoming incidences, puts all zero-in-degree vertices in a ready queue, emits one, and subtracts each outgoing incidence from its target’s remaining count. Parallel edges must be counted and removed consistently. If fewer than `V` vertices are emitted, a cycle prevents completion. Vertices left over can include descendants blocked by a cycle, so the residual set is not exactly the set of vertices belonging to cycles.

Neither method promises a unique order. A FIFO ready queue gives an insertion-dependent valid answer; a priority queue can select the smallest ready label at additional cost. Kahn’s readiness queue is not a shortest-distance BFS frontier. [The complete Princeton indegree implementation](https://algs4.cs.princeton.edu/42digraph/TopologicalX.java.html) shows this dependency-removal invariant.

```python
from graph_models import Graph

courses = Graph(4, [(0, 1), (0, 2), (1, 3)], directed=True)
for order in [courses.topological(), courses.dfs_topological()]:
    assert len(order) == 4
    positions = {v: i for i, v in enumerate(order)}
    assert all(positions[u] < positions[v] for u, v, _ in courses.edges)
assert Graph(2, [(0, 1), (1, 0)], directed=True).topological() is None
assert Graph(2, [(0, 1), (0, 1)]).undirected_cycle()
assert Graph(4, [(0, 1)]).components()[0] == 3
```

## Weighted paths: choose an algorithm with the right proof

BFS minimizes edge count. If a direct edge costs `10` while a two-edge route costs `1 + 1`, the fewest-edge route costs more. For nonnegative edge weights, Dijkstra’s algorithm repeatedly selects the smallest tentative distance and relaxes outgoing edges. Nonnegativity ensures that reaching an unprocessed vertex through another unprocessed region cannot improve an already-minimal extracted distance.

Zero weights are allowed. Negative edges invalidate the greedy finalization argument: a later route may decrease a previously finalized distance. Reject negative weights explicitly rather than hoping that a particular example happens to work. The companions validate every stored edge, including currently unreachable ones, to keep the graph-level contract stable between sources.

A lazy binary heap inserts a new `(distance, vertex)` entry after each successful improvement. When an old entry is removed, compare it with the current best distance and skip it if stale. [Python heapq](https://docs.python.org/3/library/heapq.html) supplies the heap operations; the integer vertex label provides a deterministic tie-breaker. Arbitrary payload objects may require a separate sequence number so equal priorities do not compare unorderable payloads.

The lazy heap can retain `O(E)` entries. Its general multigraph bound is `O(V + E log(E + 1))` work and `O(V + E)` auxiliary storage, apart from integer bit costs; an indexed decrease-key heap has different bounds. Do not copy an `O(V)` heap-space claim from an indexed implementation onto a lazy one. Kotlin’s exact distances use `BigInteger`, Python’s integers grow, and unreachable distance is `null`/`None`. This avoids both overflowing path sums and confusing a legitimate maximum value with an infinity sentinel.

```kotlin
import graphintro.*
import java.math.BigInteger

fun main() {
    val huge = BigInteger.ONE.shiftLeft(100)
    val g = Graph(4, listOf(Edge(0, 1, huge), Edge(1, 2, huge)), true)
    check(g.dijkstra(0) == listOf(BigInteger.ZERO, huge, huge * BigInteger.TWO, null))
    val parallel = Graph(2, listOf(Edge(0, 1), Edge(0, 1)))
    check(parallel.undirectedCycle())
}
```

[Princeton’s shortest-path chapter](https://algs4.cs.princeton.edu/44sp/) develops relaxation and algorithm selection. Its [Dijkstra implementation](https://algs4.cs.princeton.edu/44sp/DijkstraSP.java.html) uses an indexed priority queue and a different numeric representation; it is a source reference, not the code executed by the companion checks.

| Problem contract | Algorithm and main bound | Qualification |
| --- | --- | --- |
| Minimum edge count | BFS, `O(V + E)` | Adjacency lists and unit edge costs |
| Nonnegative weighted source paths | Dijkstra | Bound depends on priority queue and arithmetic |
| Negative edges | Bellman–Ford, `O(VE)` standard relaxation bound | Detect source-reachable negative cycles; no finite optimum for affected targets |
| Weighted DAG | Relax in topological order, `O(V + E)` | Negative weights are allowed because no cycle exists |
| All pairs | Floyd–Warshall, `O(V³)` time / `O(V²)` state | Requires negative-cycle handling and safe absence arithmetic |
| Minimum spanning forest | Kruskal or Prim | Undirected total connection cost, not shortest routes from a source |
| Repeated undirected connectivity after insertions | Disjoint-set union | Amortized inverse-Ackermann operations; ordinary DSU does not support arbitrary deletions |

A reachable negative cycle does not make every target’s distance unbounded: it affects targets reachable from that cycle. An unreachable negative cycle cannot alter source distances. Bellman–Ford and Floyd–Warshall need to report or propagate the appropriate condition rather than returning a finite number as if an optimum existed.

A minimum spanning tree minimizes the total weight needed to connect vertices; it need not preserve any source’s shortest routes. Kruskal sorts edges and joins different components, commonly costing `O(E log E)` plus union-find work; Prim grows a tree across its minimum crossing edge, with bounds dependent on heap or dense-matrix storage. Disconnected graphs produce a spanning forest. [Princeton’s MST chapter](https://algs4.cs.princeton.edu/43mst/) supplies the cut/cycle reasoning. Network flow adds capacities and conservation constraints; [the max-flow exercises](https://algs4.cs.princeton.edu/64maxflow/) connect that optimization model to edge-disjoint and vertex-disjoint paths. These algorithms deserve their own proofs rather than being interchangeable uses of a generic traversal.

```python
from graph_models import Graph

g = Graph(4, [(0, 1, 10), (0, 2, 1), (2, 1, 1)], directed=True)
assert g.shortest_path(0, 1) == [0, 1]  # Minimum hops, not minimum weight.
assert g.dijkstra(0) == [0, 2, 1, None]
zero = Graph(2, [(0, 1, 9), (0, 1, 0)], directed=True)
assert zero.matrix() == [[None, 0], [None, None]]
assert zero.dijkstra(0) == [0, 0]
```

## From stored edges to real systems

A grid is an implicit graph: coordinates are vertices, permitted moves generate neighbors, and obstacles remove vertices or edges. Four-direction and eight-direction movement have different connectivity and distance contracts. Word transformations similarly generate implicit neighbors; constructing every pairwise edge can dominate the traversal itself.

Multi-source BFS initializes all valid sources at distance zero and propagates their shared frontier. This finds the distance to the nearest source under equal edge costs, as in simultaneous infection or nearest-facility problems. Bipartite testing colors each component with alternating colors and rejects any edge joining equal colors; odd cycles and self-loops provide counterexamples. Graph cloning needs an original-to-copy identity map before descending so cycles and shared neighbors stay shared.

Dependency graphs appear in compilers, package managers, deployments and agent workflows. A cycle can indicate a mistaken dependency, a legitimate feedback loop requiring explicit iteration, or a modeling boundary that needs changing. A DAG alone does not schedule scarce workers, model failures or guarantee that an external action is idempotent.

Graph storage also appears in recommendation systems, relational join models, graph databases and knowledge-base links. A hyperlink edge means “references,” which need not mean “requires prior understanding.” Learning paths should therefore distinguish prerequisite direction from an associative cross-link. PageRank is a historical example of ranking through a link graph and a random-surfer model; [Brin and Page’s search-engine paper](https://snap.stanford.edu/class/cs224w-readings/Brin98Anatomy.pdf) gives the original context without establishing how any current search product ranks every query.

For a production graph, specify identity, edge provenance, snapshot versus concurrent mutation, duplicate policy, ordering and access control. A traversal over a changing graph may observe no single coherent version. Immutable local adjacency snapshots help stabilize the algorithm input, but they do not solve distributed consistency or authorization.

## Practice and deeper reading

Start with reachability and path reconstruction. Trace the diamond by hand, verify that every discovered vertex enters the BFS queue once, and compare a DFS first path with a BFS shortest path. Then add an isolated vertex, a self-loop and two parallel edges. Explain how each changes degree, reachability and cycle behavior.

For topological ordering, validate every edge against the returned positions rather than requiring one particular ordering. Add a cycle with an outgoing edge to an otherwise acyclic vertex and explain why that descendant is blocked without belonging to the cycle. For Dijkstra, compare the implementation against exhaustive small-graph distances, then test zero edges, stale heap entries, unreachable vertices, negative-edge rejection and sums larger than signed `Long`.

Practice problems can be organized by the model they teach: Flood Fill, Number of Islands, Number of Provinces, Keys and Rooms and Find if Path Exists develop connectivity; Town Judge develops degree reasoning; Course Schedule and Course Schedule II develop cycle/order contracts; Clone Graph develops identity preservation; Is Graph Bipartite develops coloring; Network Delay Time develops weighted relaxation; Rotting Oranges develops multi-source layers; Shortest Path in Binary Matrix and Word Ladder develop implicit graphs. Alien Dictionary adds ordering inference, Reconstruct Itinerary needs Eulerian traversal, and Critical Connections requires bridge reasoning. Follow [[dfs-bfs-patterns]], [[topological-sort-pattern]], [[union-find-pattern]], [[shortest-paths]], [[minimum-spanning-tree]] and [[graph-advanced]] as those prerequisites become secure.

Run the [complete graph checks](../examples/check_graphs.py) from the vault root with `python3 100-foundations/cs-fundamentals/examples/check_graphs.py`. Bounded exhaustive graph families use independent Floyd–Warshall, permutation, forest-edge and recursive-order references. These samples support concrete implementation contracts; they are not performance benchmarks or executions of every advanced algorithm mentioned here.

For foundational study, Robert Sedgewick and Kevin Wayne’s *Algorithms*, fourth edition, connects the linked authored explanations to full implementations. Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* develops proofs across traversal, shortest paths, spanning trees and flows. Reinhard Diestel’s [author site](https://diestel-graph-theory.com/) identifies *Graph Theory*, sixth edition (2025), for deeper mathematical work. The bibliographic records for [Dijkstra’s 1959 paper](https://api.crossref.org/works/10.1007/BF01386390) and [Tarjan’s 1972 paper](https://api.crossref.org/works/10.1137/0201010) identify historical roots; metadata and abstracts do not substitute for reading the full papers. Continue to [[graph-algorithms]] after the representation and traversal invariants are clear.
