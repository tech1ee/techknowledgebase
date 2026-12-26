---
title: "Topological Sort Pattern"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - directed-acyclic-graph
  - topological-ordering
  - indegree-outdegree
  - dependency-resolution
  - cycle-detection
prerequisites:
  - "[[graphs]]"
  - "[[dfs-bfs-patterns]]"
  - "[[stacks-queues]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[dfs-bfs-patterns]]"
  - "[[dp-patterns]]"
reading_time: 35
---

# Topological Sort Pattern

A topological order lists every vertex of a directed graph so that each edge `u→v` places `u` before `v`. It answers a precedence question: which tasks can be placed after their prerequisites? The order need not be unique, and the graph must permit an order at all. A cycle creates mutually contradictory precedence requirements, while disconnected components simply contribute more choices.

Read [[graphs]], [[dfs-bfs-patterns]] and [[stacks-queues]] first. The pattern builds on graph discovery but uses the count of unfinished incoming constraints as its central state. This chapter develops Kahn’s removal rule, DFS finishing order, ambiguity and residual diagnostics, then applies them to builds, inferred alphabets, weighted DAG paths and task timing. The shared graph modules remain unchanged dependencies; new adapters give every edge a consistent meaning.

## Define the edge before choosing an algorithm

Here `before→after` means that `before` must precede `after`. A course pair `(course, prerequisite)` therefore becomes `prerequisite→course`. A build pair `(first, second)` already has the required edge direction. A dictionary of a task’s prerequisites has the reverse storage shape: the key names the dependent task and its values name predecessors. Translating among these interfaces is part of modeling the problem, rather than an implementation detail to guess later.

Indegree counts incoming constraints; outdegree counts outgoing ones. A *source* has indegree zero and can appear first. A *sink* has outdegree zero and can appear last. Repeated constraints must be handled consistently: either deduplicate both the adjacency list and the indegree contribution, or keep both copies and decrement both. Counting two incoming copies but storing only one outgoing copy can make an acyclic graph appear blocked.

```mermaid
flowchart TB
    V0["0"] --> V1["1"]
    V0 --> V2["2"]
    V1 --> V2
    V1 --> V3["3"]
    V1 --> V4["4"]
    V2 --> V3
```

This graph’s indegrees are `(0,1,2,2,1)`. Both `(0,1,2,4,3)` and `(0,1,2,3,4)` satisfy every edge. The diagram expresses precedence; its automatic drawing ranks are not a timetable or shortest-path distances. Reachability gives the implied transitive constraints without requiring a separately materialized transitive closure.

## Why an order exists exactly for finite DAGs

If a directed cycle exists, following its precedence requirements would place a vertex before itself. Conversely, every nonempty finite directed acyclic graph has a source: if each vertex had a predecessor, repeatedly following predecessors would eventually repeat a vertex and create a cycle. Remove a source and its outgoing edges. The remainder is still a DAG, so the same argument applies inductively until the graph is empty. The removed sequence is a topological order; the empty graph has one empty order.

Kahn’s algorithm implements this proof. Keep the indegree in the remaining graph, initialize the ready collection with every zero-indegree vertex, remove one ready vertex, and decrement its outgoing neighbors. A neighbor becomes ready exactly when its remaining incoming count reaches zero. Every emitted vertex therefore has all of its predecessors earlier in the sequence. [Princeton’s queue-based implementation](https://algs4.cs.princeton.edu/42digraph/TopologicalX.java.html) maintains the residual counts and rejects an incomplete result.

For the five-vertex example, a FIFO queue evolves as follows. Counts change when a predecessor is removed, and newly ready vertices join the end of the current queue.

| Removed vertex | Queue after its outgoing edges are handled | Emitted prefix |
|---|---|---|
| Initially | `0` | empty |
| 0 | `1` | `0` |
| 1 | `2,4` | `0,1` |
| 2 | `4,3` | `0,1,2` |
| 4 | `3` | `0,1,2,4` |
| 3 | empty | `0,1,2,4,3` |

```python
from collections import deque
from topological_models import Graph, kahn, can_finish

def fifo_order(graph):
    if not graph.directed:
        raise ValueError("Directed precedence edges required")
    incoming = [0] * graph.size
    for row in graph.adj:
        for arc in row:
            incoming[arc.to] += 1
    ready = deque(v for v in range(graph.size) if incoming[v] == 0)
    order = []
    while ready:
        vertex = ready.popleft()
        order.append(vertex)
        for arc in graph.adj[vertex]:
            incoming[arc.to] -= 1
            if incoming[arc.to] == 0:  # The final unmet predecessor was removed.
                ready.append(arc.to)
    return tuple(order) if len(order) == graph.size else None

graph = Graph(5, [(0, 1), (0, 2), (1, 2), (1, 3), (1, 4), (2, 3)], directed=True)
result = kahn(graph)
assert result.order == (0, 1, 2, 4, 3)
assert fifo_order(graph) == result.order
assert fifo_order(Graph(0, directed=True)) == ()
assert fifo_order(Graph(1, [(0, 0)], directed=True)) is None
assert kahn(graph, lexical=True).order == (0, 1, 2, 3, 4)
assert result.unique is False
assert kahn(Graph(0, directed=True)).order == ()
assert can_finish(0, [])  # A valid empty order is different from failure.
```

## A blocked remainder includes more than cycle members

If the ready collection empties before every vertex is emitted, each remaining vertex has a predecessor still in the remainder. Following those predecessors finds a cycle, which proves failure of a complete order. It does **not** prove that every blocked vertex itself lies on a cycle. In `A→B→A` with an additional edge `B→C`, C is blocked by the cycle but has no return path into it.

```mermaid
flowchart LR
    subgraph Blocked["Blocked remainder"]
        A["A: cyclic"] --> B["B: cyclic"]
        B --> A
        B --> C["C: downstream; not cyclic"]
    end
    subgraph Prefix["Processable prefix"]
        X["X"] --> Y["Y"]
    end
```

The local result separates `order`, `prefix`, `blocked` and `unique`. On a DAG, `order` is complete, `blocked` is empty, and uniqueness is a Boolean. On failure, `order` and `unique` are absent, while the prefix and residual vertices remain diagnostic evidence. These are graph-processing states; the function has not executed any tasks. A complete-order API must not silently return its partial prefix as success.

More precisely, the final Kahn remainder consists of cycle vertices and vertices reachable from cycles. Each such descendant retains an unmet incoming constraint; tracing residual predecessors backward from any blocked vertex reaches a cycle that can lead to it. To identify the cyclic groups themselves, use strongly connected components from [[graph-advanced]]. Ordering the condensation DAG arranges the groups but does not resolve contradictory precedence inside a cyclic group.

## DFS gives a second construction

A proper DFS marks active vertices gray and completed vertices black. An edge to a gray ancestor proves a directed cycle. If no such edge occurs, append each vertex only after all outgoing neighbors are processed, then reverse the finish sequence. For every edge `u→v`, v either finishes beneath u or was already completed before u finishes; reversing these times places u before v. A black destination can be a shared dependency, so visited-only cycle detection is insufficient.

The outer traversal must include every unvisited vertex, including isolated vertices and separate components. The reviewed graph helper uses explicit suspended-neighbor frames, which preserve recursive finish events without a recursive call for each vertex. [The DFS-based companion implementation](https://algs4.cs.princeton.edu/42digraph/Topological.java.html) combines cycle detection and reverse finish order. Calling this approach DFS does not require a recursive implementation.

```kotlin
import topopatterns.*

fun main() {
    val prerequisites = listOf(1 to 0, 2 to 1)
    check(findOrder(3, prerequisites) == listOf(0, 1, 2))
    check(findOrderDFS(3, prerequisites) == listOf(0, 1, 2))
    check(canFinish(0, emptyList()))
    val blocked = kahn(courseGraph(3, listOf(1 to 0, 0 to 1, 2 to 1)))
    check(blocked.order == null && blocked.blocked == listOf(0, 1, 2))
    check(blocked.unique == null)
}
```

Kahn and DFS may return different valid sequences because they break incomparable choices differently. Reversing an arbitrary vertex list or a generic LIFO worklist is not a substitute for the finish-event invariant. Removing sinks and reversing the resulting removal order is another possible construction, but it requires updating outgoing counts and predecessor links consistently; merely swapping the word source for sink in Kahn’s code does not preserve its proof.

## Uniqueness, canonical choices and all orders

A DAG has a unique topological order exactly when Kahn has one available vertex at every step. If two vertices are ready together, either can be chosen first; removing either source leaves a DAG that can still be completed, so at least two full orders exist. If the choice is forced at every step, every valid order must make that same sequence of choices. An empty graph’s unique order is the empty tuple.

To obtain the lexicographically smallest order, use a min-heap over the currently ready vertices. Choosing the smallest legal next vertex gives the smallest possible first difference from any competing order, and the source-removal proof ensures it can be extended. A FIFO queue with sorted initial sources is insufficient: a smaller vertex can become ready after a larger vertex is already waiting. In the five-vertex example, removing 2 releases 3 while 4 is pending, so the heap chooses 3 next and the FIFO queue chooses 4. [The official NetworkX lexicographic interface](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.lexicographical_topological_sort.html) also distinguishes canonical tie breaking from the graph’s possible orders.

A deterministic canonical result does not imply that the underlying order is uniquely determined. The Python enumerator instead branches over every currently ready vertex, decrements its outgoing counts, explores, and restores the counts before the next branch. It snapshots each complete answer. With no edges, V vertices admit `V!` orders, so materializing every length-V answer requires factorial output space and work. Streaming changes retention, not the amount of required output. [NetworkX exposes an all-orders generator](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.all_topological_sorts.html); the small local reference deliberately materializes its answers for inspection and returns no full orders for a cyclic graph.

## Infer an alphabet from ordered words

Adjacent dictionary words provide constraints only at their **first differing code point**. For `az` before `ba`, the evidence is `a<b`; the later letters do not imply `z<a`. If one word is a prefix of the other, the shorter must come first. Thus `abc` before `ab` is invalid even if the graph built from other comparisons is acyclic. Register every observed symbol before sorting so that isolated letters are retained. Once every adjacent pair is valid under a candidate alphabet, lexicographic transitivity orders the whole list.

For `wrt, wrf, er, ett, rftt`, the adjacent comparisons give `t<f`, `w<e`, `r<t`, `e<r`. These constraints force `wertf`. A single word `cba`, however, gives no pairwise alphabet constraints: many alphabets can contain that word, and the canonical code-point tie order is `abc`. Only symbols actually observed in the input can be reconstructed.

The implementations deduplicate inferred edges, distinguish invalid-prefix and cyclic errors, and separate a valid empty alphabet `""` from an absent result. Python iterates code points; Java uses `String.codePoints()` and counts processed symbols separately from UTF-16 string length. A supplementary symbol can occupy two Java `char` units, so either splitting it or comparing output character-unit length with the symbol count can produce an incorrect result. [The official String API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/String.html) defines the code-point interface. Canonical tie breaking here follows code-point order; it does not claim to infer a human language’s complete alphabet or collation rules.

```java
import java.util.List;
import topopatterns.TopologicalJava;

public class AlphabetExample {
    public static void main(String[] args) {
        var answer = TopologicalJava.alienOrder(List.of("wrt", "wrf", "er", "ett", "rftt"));
        if (!"wertf".equals(answer.order()) || !Boolean.TRUE.equals(answer.unique()))
            throw new AssertionError("The observed constraints force this alphabet");
        var unicode = TopologicalJava.alienOrder(List.of("\ue000", "😀"));
        if (!"\ue000😀".equals(unicode.order()))
            throw new AssertionError("Compare code points, not UTF-16 units");
        if (TopologicalJava.alienOrder(List.of()).order() == null)
            throw new AssertionError("An empty observed alphabet is valid");
    }
}
```

```python
from topological_models import Graph, all_orders, alien_order

assert len(all_orders(Graph(3, directed=True))) == 6
assert all_orders(Graph(0, directed=True)) == ((),)
assert alien_order(["az", "ba", "zb"]).order == "abz"
assert alien_order(["abc", "ab"]).error == "prefix"
assert alien_order(["z", "x", "z"]).error == "cycle"
assert alien_order([]).order == ""
assert alien_order(["cba"]).unique is False
```

## A build order is different from a running scheduler

The build adapter requires declared, distinct, nonempty string project identifiers. Every dependency endpoint must be declared; unknown projects are input errors, rather than accidental entries created midway through the graph. Independent projects remain in the result. Repeated dependencies are balanced through the shared multigraph representation. Cycles raise a `BuildCycle` derived from `ValueError`, carrying a processable prefix and blocked project identifiers; no projects have actually run.

Python’s `TopologicalSorter` accepts `node→predecessors` mappings. Its ready/done protocol separates permission to start from evidence that work finished. Calling `get_ready()` hands out eligible nodes; successors become eligible only after their predecessors are marked done. In a real worker system, call `done()` after successful task completion, not when dispatching the task. Failure handling, retries, resources and persistence belong to the surrounding scheduler. [The official graphlib documentation](https://docs.python.org/3/library/graphlib.html) specifies both the predecessor orientation and lifecycle.

```python
from graphlib import TopologicalSorter
from topological_models import find_build_order

assert find_build_order(["compile", "generate", "test"],
                        [("generate", "compile"), ("compile", "test")]) == ("generate", "compile", "test")
sorter = TopologicalSorter({"compile": {"generate"}, "test": {"compile"}, "docs": set()})
sorter.prepare()
assert set(sorter.get_ready()) == {"generate", "docs"}
assert sorter.get_ready() == ()  # Dispatch has not completed the work.
sorter.done("generate")         # Model a worker completion event.
assert sorter.get_ready() == ("compile",)
sorter.done("docs", "compile")
assert sorter.get_ready() == ("test",)
sorter.done("test")
assert not sorter.is_active()
```

Topological ordering also appears in build systems, spreadsheets and data pipelines, but it addresses only their precedence structure. Package-version selection, optional dependencies and external supplies require additional constraints. A recipe blocked by a missing ingredient need not lie downstream of a graph cycle unless the model represents every prerequisite as a closed task universe. Similarly, ordering operators of a query plan does not by itself choose the cheapest plan or estimate its cardinalities.

An agent’s repeated plan→tool→observe→plan loop is a cyclic state-machine definition. Topological sorting applies to acyclic stage dependencies or a finite unrolled execution trace; it does not directly schedule an unbounded feedback loop. See [[ai-agents-advanced]] for the workflow and state boundary.

## Dependency generations are longest prerequisite depth

If tasks all take one time unit, all are initially available except for prerequisites, and unlimited tasks can run in parallel, processing complete ready batches yields the minimum number of semesters or rounds. A vertex’s generation is zero at a source and one plus the **maximum** generation of its predecessors. Every predecessor must finish, so the longest dependency chain controls release. [NetworkX’s generation interface](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.dag.topological_generations.html) specifies the earliest possible generation.

```mermaid
flowchart LR
    A["0: generation 0"] --> B["1: generation 1"]
    B --> C["2: generation 2"]
    C --> D["3: generation 3"]
    A -->|"Hop shortcut does not remove the other prerequisites"| D
```

Vertex 3 has BFS hop distance one from 0, yet it cannot be scheduled before generation three because it also depends on the chain through 1 and 2. Kahn’s ready collection is therefore a dependency worklist, not an ordinary shortest-distance BFS queue. A fixed worker limit or unequal task durations changes the scheduling problem; counting these unit-task generations no longer gives a general minimum makespan.

## Weighted DAG paths and critical task timing

In a weighted DAG, a topological order makes all predecessor values final before a vertex is processed. For longest paths from a source, initialize that source to zero and other distances to absent, then relax `distance[v] = max(distance[v], distance[u]+weight(u,v))` for reachable predecessors. Signed weights are allowed because no path can loop back to revise an already processed vertex. The result retains parent edge identities, so parallel edges with different weights remain distinguishable in the route certificate. [Princeton’s longest-DAG-path implementation](https://algs4.cs.princeton.edu/44sp/AcyclicLP.java.html) states the signed-weight model and arithmetic requirements.

An absent distance is essential: initializing every vertex to zero would discard valid negative-cost paths and invent reachability for isolated vertices. The source-to-itself empty route has cost zero. A cyclic graph is outside this algorithm’s domain. In a general graph, a reachable positive-weight cycle that can lead to the target permits unbounded walk cost, while requiring simple paths defines a different problem. The topological recurrence’s proof depends on acyclicity.

For task durations stored on vertices, use `start[v] = max(finish[p])` over predecessors and `finish[v] = start[v]+duration[v]`, with sources starting at zero. Durations are nonnegative integers, precedence edges carry no extra lag, and resources are unlimited. Every source-to-sink chain gives a lower bound on project duration because its tasks must occur in sequence. The earliest-start construction satisfies every constraint and attains the maximum chain duration, the critical-path makespan. The helper returns starts, finishes and a source-to-sink witness even when some durations are zero. [Princeton’s critical-path program](https://algs4.cs.princeton.edu/44sp/CPM.java.html) expresses the scheduling problem through a longest-path reduction; the local code uses exact vertex-duration arithmetic directly.

```mermaid
flowchart LR
    A["Task 0: duration 3; finish 3"] --> B["Task 1: duration 2; finish 5"]
    A --> C["Task 2: duration 5; finish 8"]
    B --> D["Task 3: duration 4; start 8; finish 12"]
    C --> D
    classDef critical fill:#e6f2ff,stroke:#2878b5,stroke-width:3px,color:#132d3d
    class A,C,D critical
    linkStyle 1,3 stroke:#2878b5,stroke-width:3px
```

The highlighted critical chain is `0→2→3`, with duration `3+5+4=12`. Tasks 1 and 2 can both start at time 3; task 3 waits for the later finish at time 8. One worker would instead need all 14 units of task work, so the unlimited-resource result is a lower bound rather than an achievable one-worker schedule. The empty task graph has makespan zero. Negative or missing durations and cyclic prerequisites are rejected.

```kotlin
import graphintro.Graph
import graphintro.Edge
import topopatterns.*
import java.math.BigInteger

fun main() {
    val graph = Graph(4, listOf(Edge(0, 1), Edge(0, 2), Edge(1, 3), Edge(2, 3)), true)
    val plan = criticalPath(graph, listOf(3L, 2L, 5L, 4L).map { BigInteger.valueOf(it) })
    check(plan.starts.map { it.toInt() } == listOf(0, 3, 3, 8))
    check(plan.path == listOf(0, 2, 3) && plan.makespan == BigInteger.valueOf(12))
    val signed = Graph(2, listOf(Edge(0, 1, BigInteger.valueOf(-4))), true)
    check(longestRoute(signed, 0, 1)?.cost == BigInteger.valueOf(-4))
}
```

```python
from topological_models import Graph, generations, longest_route, critical_path

graph = Graph(4, [(0, 1), (0, 2), (1, 3), (2, 3)], directed=True)
plan = critical_path(graph, [3, 2, 5, 4])
assert plan.starts == (0, 3, 3, 8) and plan.finishes == (3, 5, 8, 12)
assert plan.path == (0, 2, 3) and plan.makespan == 12
assert generations(graph) == ((0,), (1, 2), (3,))
negative = Graph(3, [(0, 1, -4)], directed=True)
assert longest_route(negative, 0, 1).cost == -4
assert longest_route(negative, 0, 2) is None
```

## Complexity, validation and further study

For adjacency lists, FIFO Kahn, generations, framed DFS and each DAG relaxation take `O(V+E)` unit-cost work. A min-heap adds at most one insertion and removal per vertex, giving `O(E+V log V)` work with constant-time keys. String-key comparison, large integer arithmetic and output lengths have their own costs. The core queue/count state uses `O(V)` auxiliary storage. Python reads the shared immutable adjacency tuples; Kotlin’s adapters cache copies returned by the graph interface, adding `O(V+E)` reference storage beyond the graph itself. The input graph also occupies `O(V+E)` storage, and a returned order stores V vertex identifiers.

The alien model scans input text, stores U observed symbols and E distinct inferred constraints, then performs a heap-based order. Its expected work is `O(W+T+E+U log U)` for W input words and total code-point count T under unit-cost symbol operations; W matters when words can be empty. Java additionally materializes code-point arrays for adjacent comparisons. Every word is parsed only a constant number of times. All-orders enumeration has its own output-dependent cost: the reference scans candidate vertices at each prefix and materializes each full order, rather than claiming the linear bound of a single order.

The complete [Python module](../examples/topological_models.py), [Kotlin module](../examples/TopologicalAlgorithms.kt) and [Java alphabet module](../examples/TopologicalJava.java) preserve the original Kahn/course/DFS, build-order and alien-dictionary examples. They add residual and uniqueness results, canonical ordering, complete generations, a small all-orders reference, signed DAG routes and exact critical-path witnesses. Run individual Python fragments from the examples directory, or run `python3 100-foundations/cs-fundamentals/examples/check_topological.py` from the vault root. Small graphs are checked against every vertex permutation and every simple path; alien results against every observed-alphabet permutation; timing results against source-path duration sums. Native contracts, complete chapter programs, graphlib lifecycle behavior and unchanged dependency hashes are verified separately.

For further practice, reverse edges and peel zero-outdegree vertices to derive eventual-safe states: a vertex is safe when it cannot reach a directed cycle. Keep that reverse problem distinct from the forward blocked-descendant remainder. Minimum Height Trees uses leaf removal in an **undirected tree** to find its center or centers, which minimize maximum distance; a centroid instead balances component sizes after removal. Neither exercise makes ordinary topological ordering an algorithm for arbitrary undirected graphs. Recipe availability adds external supplies, and resource-limited parallel courses add capacity constraints. Each variation deserves a new state model and proof.

For the historical reference, see [Kahn’s 1962 paper, *Topological sorting of large networks*](https://api.crossref.org/works/10.1145/368996.369025). For textbook proofs and exercises, use *Introduction to Algorithms* by Cormen, Leiserson, Rivest and Stein; [Cormen’s author page](https://www.cs.dartmouth.edu/~thc/) links fourth-edition information and errata. The Princeton companion implementations linked above provide another route for comparing the invariants with working code. Continue with [[union-find-pattern]] for a different connectivity model, [[dp-patterns]] for state dependencies, and [[graph-advanced]] for strongly connected groups and related graph structure. Return to [[patterns-overview]] to compare these invariants in the broader learning route.
