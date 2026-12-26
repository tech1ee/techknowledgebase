---
title: Network Flow
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/expert
related:
  - "[[graph-algorithms]]"
  - "[[graph-advanced]]"
  - "[[shortest-paths]]"
  - "[[dfs-bfs-patterns]]"
prerequisites:
  - "[[graphs]]"
  - "[[graph-algorithms]]"
  - "[[shortest-paths]]"
aliases:
  - Сетевые потоки (Network Flow)
reading_time: 40
difficulty: 8
---

# Network Flow

A flow network models limited throughput through directed connections. It can answer how many compatible worker–job assignments can be made, how much traffic can pass between two terminals, or which profitable projects should be selected together. The difficult part is usually defining the capacities and conservation rules that make a feasible flow correspond to a feasible application solution.

Read [[graphs]] and [[graph-algorithms]] for directed edges, BFS and explicit traversal state; [[shortest-paths]] supplies useful optimization context. The application patterns in [[dfs-bfs-patterns]] provide further practice. Complete [Python](../examples/flow_models.py) and [Kotlin](../examples/FlowAlgorithms.kt) companions implement arbitrary-path augmentation, Edmonds–Karp, iterative Dinic, flow/cut verification, bipartite matching with a vertex cover, and project selection.

## A feasible flow obeys capacity and balance

Let a finite directed network have distinct terminals `s` and `t`. Each original edge `e` has capacity `c(e) >= 0` and flow `0 <= f(e) <= c(e)`. At every other vertex, total incoming flow equals total outgoing flow. The objective is the **net** flow leaving the source, equal to net flow entering the sink.

Incoming edges at the source and outgoing edges at the sink are allowed by this definition. Subtract them when calculating the value; a convention that forbids such edges is a special input model. Self-loops add equally to incoming and outgoing totals and cannot increase terminal throughput. Parallel edges and real edges in opposite directions remain separate original records.

Capacities are exact integers. Python uses its growing integer type and Kotlin uses `BigInteger`; the companions validate nonnegativity and require two valid, distinct terminals.

Every solve starts fresh. The network is copied at construction, and each query builds its own residual state, so repeating the same query returns the complete maximum flow from zero instead of only an increment left over from an earlier mutation.

Capacity is a limit, not a cost. A maximum flow can use a longer route than another solution with the same value. Physical pipe pressure, queueing delay, uncertain service rates and simultaneous competing commodities need additional models; conservation and fixed capacities alone do not describe them.

## Residual edges represent both unused capacity and cancellation

For an original edge `u→v` with capacity `c` and current flow `f`, the residual network offers a forward move with capacity `c - f` and a backward move with capacity `f`. A backward move cancels previously assigned flow on that original edge. It does not create a physical reverse connection in the application.

Real antiparallel edges make identity essential. Suppose original edge 0 is `A→B` with capacity five and flow two, while original edge 1 is `B→A` with capacity seven and flow zero. Two different residual records then lead from `B` to `A`: one cancels edge 0 and the other uses edge 1.

```mermaid
block-beta
  columns 4
  h0["Residual ID"] h1["Direction"] h2["Role"] h3["Remaining"]
  i0["0"] d0["A to B"] r0["Original 0: forward"] c0["3 = 5 - 2"]
  i1["1"] d1["B to A"] r1["Original 0: cancel"] c1["2"]
  i2["2"] d2["B to A"] r2["Original 1: forward"] c2["7"]
  i3["3"] d3["A to B"] r3["Original 1: cancel"] c3["0"]
  style r1 fill:#dbeafe,stroke:#1d4ed8
  style r3 fill:#dbeafe,stroke:#1d4ed8
```

The implementations store each original edge’s forward and cancellation records consecutively, so residual record `i` is paired with `i xor 1`. Augmenting by `delta` subtracts it from the chosen residual record and adds it to its pair. This works for self-loops too, because the pair identity does not depend on two different adjacency-list lengths.

A matrix indexed only by endpoints needs an aggregation policy for parallel and antiparallel edges. Overwriting `capacity[u][v]` loses parallel capacity; adding capacities can preserve the maximum value for some models but loses per-edge identity unless separately tracked. The companion retains original edge IDs and returns one flow value per original input record.

[Princeton’s flow-edge implementation](https://algs4.cs.princeton.edu/64maxflow/FlowEdge.java.html) exposes forward and backward residual updates using a different edge-object interface. Its [network type](https://algs4.cs.princeton.edu/64maxflow/FlowNetwork.java.html) separates original connections from traversal through their endpoints. Inspect the actual state conventions before adapting a source implementation.

### An augmenting path can revise an earlier decision

Consider unit-capacity original edges `s→A`, `A→B`, `B→t`, `s→B` and `A→t`, in that input order. A depth-first search may first choose `s→A→B→t`, sending one unit. A forward-only algorithm would then get stuck, although a flow of two exists.

The residual path `s→B→A→t` sends a second unit and cancels the first path’s `A→B` assignment. The final original flows use `s→A→t` and `s→B→t`, with zero remaining flow on `A→B`.

```mermaid
flowchart TB
  subgraph P1["First augmentation: one unit"]
    direction LR
    S1["s"] --> A1["A"] --> B1["B"] --> T1["t"]
  end
  subgraph P2["Second residual augmentation: one unit"]
    direction LR
    S2["s"] --> B2["B"] -->|"cancel A to B"| A2["A"] --> T2["t"]
  end
  P1 ~~~ P2
```

```python
from flow_models import FlowNetwork, verify

network = FlowNetwork(4, [(0,1,1), (1,2,1), (2,3,1), (0,2,1), (1,3,1)])
result = network.solve(0, 3, 'dfs')
assert result.value == 2 and result.cancellation_arcs > 0
assert result.flows == (1, 0, 1, 1, 1)
assert verify(network, 0, 3, result)
assert network.solve(0, 3).value == network.solve(0, 3).value == 2
```

Every path must use strictly positive residual capacity. Its bottleneck is the minimum residual capacity along the path, so augmentation cannot violate an original capacity. Internal path vertices gain and lose the same amount; terminal net value increases by the bottleneck. Reverse moves obey the same balance argument because they subtract from an earlier original-edge assignment.

## Why maximum flow equals minimum cut

An `s–t` cut partitions vertices into `S` containing `s` and its complement containing `t`. Its capacity sums original capacities directed **from** `S` **to** the complement. Edges in the opposite direction do not contribute to that cut’s capacity.

When conservation is summed over the source-side vertices, every internal edge appears once as an outgoing term and once as an incoming term, so those terms cancel and only flow crossing the cut contributes to the net source value. Hence `value = f(S, outside) - f(outside, S)`, which cannot exceed the outgoing cut capacity because forward flow is capacity-bounded and incoming flow is nonnegative.

The bounds meet at optimality. A feasible flow supplies a lower-bound witness and a cut supplies an upper-bound witness; equal values certify a maximum flow and a minimum cut, connecting this construction to linear programming duality.

When no positive-residual path reaches `t`, let `S` be the residual vertices reachable from `s`. Every original edge leaving `S` is saturated, or its remaining forward capacity would reach another vertex. Every original edge entering `S` has zero flow, or its cancellation record would leave `S`. Therefore the feasible flow attains the cut capacity. The matching lower and upper witnesses prove optimality.

```mermaid
flowchart LR
  subgraph S["Residual source side S"]
    O["s"] -->|"capacity 10"| A["A"]
    O -->|"capacity 10"| B["B"]
  end
  T["t: outside S"]
  A -->|"cut edge: capacity 5"| T
  B -->|"cut edge: capacity 8"| T
  linkStyle 2,3 stroke:#b91c1c,stroke-width:4px
```

The only edges entering the sink have capacities five and eight, so no trace can deliver more than thirteen. Additional edges between `A` and `B` do not change that bound. A claimed augmenting path through an already saturated sink edge has bottleneck zero and cannot increase the flow.

```python
from flow_models import FlowNetwork, verify

network = FlowNetwork(4, [(0,1,10), (0,2,10), (1,3,5), (2,3,8), (1,2,2), (2,1,5)])
for algorithm in ['dfs', 'edmonds_karp', 'dinic']:
    result = network.solve(0, 3, algorithm)
    assert result.value == 13 and verify(network, 0, 3, result)
    assert sum(network.edges[i][2] for i in result.cut_edges) == 13
parallel = FlowNetwork(2, [(0,1,2**100), (0,1,2**100)])
assert parallel.solve(0, 1).value == 2**101
```

The cut witness must refer to original edges crossing the partition. Scanning every zero-capacity residual record can incorrectly include dummy cancellation records or omit original identity. A zero-capacity original edge may legitimately appear in the cut list while contributing zero to its total.

Residual reachability identifies this cut after a complete solve; an arbitrary early stop may still leave the sink reachable. Minimum cuts can also be found by other methods, so the issue is the certificate’s precondition rather than a universal claim that cuts cannot be considered before computing flow. [The authored Edmonds–Karp treatment](https://cp-algorithms.com/graph/edmonds_karp.html) develops residual augmentation, integrality and the max-flow/min-cut connection.

### Verify feasibility as well as the value

A result with the right total can still contain impossible per-edge flows. The companion verifier independently checks each capacity bound, conservation at internal vertices, terminal net values, residual source reachability, original cut-edge identities and equality of flow value with cut capacity. It reconstructs residual reachability from the returned original flow vector rather than trusting the solver’s mutable state.

That certificate proves optimality without replaying every augmentation. The tests additionally enumerate all vertex cuts on small networks, so the solver and verifier are compared with an independent objective reference. A feasible circulation through a self-loop is permitted by the verifier even though the solvers, starting from zero and using simple augmenting paths, leave such loop flow at zero.

## Three augmentation policies

### Ford–Fulkerson is a method, not a prescribed search order

The Ford–Fulkerson method repeatedly chooses any residual augmenting path. The companion’s `dfs` policy uses explicit iterator frames, so it can follow a deep path without recursive call-stack dependence. BFS is another valid policy and gives the specific Edmonds–Karp algorithm.

With integer capacities, each augmentation increases the integer value by at least one. The familiar `O(E F)` bound depends on the maximum flow value `F`, which may be exponentially large relative to its binary representation. It is therefore a pseudo-polynomial bound, not a capacity-independent polynomial guarantee. A single augmentation can also push an enormous bottleneck, so augmentation count is not the number of flow units.

Arbitrary path choices with irrational capacities need not terminate or converge to the maximum value. The companion deliberately accepts exact nonnegative integers; it does not claim to solve that numeric setting. The method remains useful for understanding residual revisions, while the instance structure and path policy determine practical behavior.

### Edmonds–Karp uses shortest residual paths

BFS finds an augmenting path with the fewest residual edges. The relevant distances do not decrease as augmentation proceeds; when an edge becomes a bottleneck again after reverse use, its distance position has advanced. This bounds the number of augmentations and yields `O(V E²)` main graph work, independent of the numerical flow value.

A class named Ford–Fulkerson may already use BFS internally. Read the search policy rather than assigning complexity from the class name. [Princeton’s implementation](https://algs4.cs.princeton.edu/64maxflow/FordFulkerson.java.html) is an example of this naming convention and rejects equal source and sink; it also documents its floating-point domain. Our implementation uses exact integer arithmetic and fresh state.

### Dinic blocks an entire level phase

Dinic first runs BFS over positive residual records and assigns each reachable vertex a level. During the phase, admissible records move from level `d` to exactly level `d + 1`. A blocking flow leaves no forward level-graph `s–t` path; each such path has at least one saturated record. It does not require every edge to become saturated.

A current-arc cursor at each vertex skips records that cannot lead to another successful admissible path in that phase. A vertex exhausted by the cursor cannot acquire a new forward-level continuation during the same phase, because every augmentation creates reverse residual capacity only toward a lower level; this is why discarded candidates can stay discarded until the next BFS. The complete companion uses explicit vertex and path stacks: descend through admissible records, backtrack from a dead end, and augment at the sink. This retains the level invariant without relying on recursion depth.

After a blocking phase, the next successful BFS reaches the sink at a strictly larger distance. General networks need fewer than `V` successful phases, with `O(VE)` blocking work per phase for the standard current-arc approach, giving `O(V²E)` main work. The tests include a network whose phase distances are exactly `1, 2, 3`.

```kotlin
import flowstudy.*
import java.math.BigInteger

fun main() {
    fun e(u: Int, v: Int, c: Long) = Edge(u, v, BigInteger.valueOf(c))
    val network = FlowNetwork(4, listOf(e(0,3,1), e(0,1,2), e(1,3,1), e(1,2,1), e(2,3,1)))
    val result = network.solve(0, 3)
    check(result.value == BigInteger.valueOf(3))
    check(result.phaseLevels == listOf(1, 2, 3))
    check(verify(network, 0, 3, result))
}
```

Do not confuse a **unit network** with an arbitrary network whose edges all have capacity one. Unit networks have an additional restricted incoming or outgoing unit edge at every nonterminal vertex, as in the bipartite matching reduction. They support the `O(E sqrt(V))` Dinic analysis. General unit-capacity networks instead have bounds such as `O(E sqrt(E))`; the stronger vertex-based bound does not follow merely from writing capacity one everywhere. [The authored Dinic analysis](https://cp-algorithms.com/graph/dinic.html) distinguishes these cases.

| Policy | Main graph-work bound | Assumption or interpretation |
| --- | --- | --- |
| Arbitrary-path Ford–Fulkerson | `O(E F)` textbook form | Integral capacities; value-dependent augmentation bound |
| Edmonds–Karp | `O(V E²)` | BFS residual paths; capacity-independent iteration bound |
| Standard Dinic | `O(V² E)` | BFS levels, current arcs and blocking phases |
| Dinic on unit networks | `O(E sqrt(V))` textbook form | Additional vertex structure, including matching networks |
| Hopcroft–Karp | `O((V + E) sqrt(V))` | Specialized bipartite matching, not arbitrary max flow |

Include network construction, per-phase vertex-array initialization, output and certificate work when estimating a concrete run, especially with many isolated vertices. The companions store `O(V + E)` residual/flow state, and exact integer arithmetic has a bit cost beyond these operation counts. They contain no recursive path traversal or arbitrary numeric infinity sentinel.

Push–relabel takes a different route: it maintains a preflow with excess at intermediate vertices and height labels, then pushes excess or relabels vertices until a feasible optimum is obtained. Its variants have different bounds; [the authored treatment](https://cp-algorithms.com/graph/push-relabel.html) explains the generic method. It is background here, not a hidden implementation behind the Dinic name.

## Reduce bipartite matching with explicit partitions

Let left vertices be `0 .. L-1` and right vertices be `0 .. R-1`, each in its own namespace. An input pair `(left_id, right_id)` describes an allowed assignment. Add a new source to every left vertex, each left-to-right allowed edge, and every right vertex to a new sink, all with capacity one.

The source edges limit each left vertex to one assignment, while sink edges limit each right vertex. Integral augmentation gives zero/one flows on the assignment edges, so the selected original edges form a matching. Conversely every matching defines a feasible flow of the same size, proving equality of the two optima. Capacities greater than one would describe a different assignment limit.

The internal right-vertex offset is a representation detail: the public API remains zero-based independently on each side. Duplicate allowed pairs do not permit a vertex to be matched twice because terminal capacities still enforce its limit.

```python
from flow_models import bipartite_matching

allowed = [(0,0), (0,1), (1,0)]
result = bipartite_matching(2, 2, allowed)
assert result.size == 2 and set(result.pairs) == {(0,1), (1,0)}
assert len(result.left_cover) + len(result.right_cover) == 2
assert all(left in result.left_cover or right in result.right_cover for left, right in allowed)
assert bipartite_matching(0, 3, []).size == 0
```

For a maximum matching, residual reachability from unmatched left vertices corresponds to alternating unmatched/matched traversal. If `S` is the residual source side, take the left vertices outside `S` and the right vertices inside `S`. They cover every original bipartite edge, and their count equals the matching size. This is Kőnig’s theorem; it does not claim that minimum vertex cover in every graph is solved by the same reduction.

The companion returns both the pairs and this cover certificate. [Princeton’s Hopcroft–Karp source](https://algs4.cs.princeton.edu/65reductions/HopcroftKarp.java.html) develops the specialized matching/cover contract. [NetworkX’s cover API](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.bipartite.matching.to_vertex_cover.html) requires a maximum matching and may need an explicit bipartition when disconnected input makes inference ambiguous. Verifying a matching’s size alone would miss these constraints.

```kotlin
import flowstudy.*

fun main() {
    val allowed = listOf(0 to 0, 0 to 1, 1 to 0)
    val result = bipartiteMatching(2, 2, allowed)
    check(result.pairs.toSet() == setOf(0 to 1, 1 to 0))
    check(result.leftCover.size + result.rightCover.size == result.size)
    check(allowed.all { it.first in result.leftCover || it.second in result.rightCover })
}
```

## Project selection turns a cut into a closed decision set

Suppose selecting project `i` earns signed profit `p[i]`, and selecting `u` requires selecting `v`. Connect the source to positive-profit projects with capacity `p[i]`, and negative-profit projects to the sink with capacity `-p[i]`. A project on the source side is selected.

No literal infinity is needed. For each dependency `u requires v`, add `u→v` with the finite capacity `M = sumPositive + 1`. Any cut violating that dependency would cost more than excluding every project, a feasible choice whose cut costs exactly the sum of positive profits, so such a violating cut cannot be minimum.

```mermaid
flowchart LR
  S["Source"] -->|"10"| A["Project 0: profit +10"]
  A -->|"requires project 1; capacity 13"| B["Project 1: profit -7"]
  B -->|"cut capacity 7"| T["Sink"]
  S -->|"2"| C["Project 2: profit +2"]
```

Selecting all three projects earns `10 - 7 + 2 = 5`. The minimum cut costs seven, and the total positive profit is twelve, so `bestProfit = sumPositive - minCut = 5`. Reversing the dependency edge would enforce a different implication and solve a different selection problem.

```python
from flow_models import project_selection

result = project_selection([10, -7, 2], [(0,1)])
assert (result.profit, result.chosen, result.cut_value) == (5, frozenset({0,1,2}), 7)
assert project_selection([10, -100], [(0,1)]).profit == 0
assert project_selection([], []).profit == 0
assert project_selection([2**100, -1], [(0,1), (1,0)]).profit == 2**100 - 1
```

Dependency cycles are allowed: they require the projects to be selected together or excluded together. Empty input and all-negative profits have an empty optimal selection. Zero-profit projects can create several equally good closed sets, so do not insist on one arbitrary set when only the profit and closure constraints matter.

```kotlin
import flowstudy.*
import java.math.BigInteger

fun main() {
    val result = projectSelection(listOf(10L, -7L, 2L).map { BigInteger.valueOf(it) }, listOf(0 to 1))
    check(result.profit == BigInteger.valueOf(5) && result.chosen == setOf(0,1,2))
    val huge = BigInteger.ONE.shiftLeft(100)
    check(projectSelection(listOf(huge, -BigInteger.ONE), listOf(0 to 1)).profit == huge - BigInteger.ONE)
}
```

The reduction models additive profits and logical prerequisites. It does not automatically enforce a separate budget, task durations, shared staffing or uncertain returns. Those constraints need their own justified model rather than being inferred from a dependency arrow.

## Extend the model deliberately

Unit-capacity edges reduce maximum edge-disjoint path count to flow. Vertex-disjoint variants split each intermediate vertex into an input and output joined by a capacity-one edge. Do not add that same restriction blindly to the terminals, which may need to support several paths. [Princeton’s max-flow exercises](https://algs4.cs.princeton.edu/64maxflow/) explore these transformations.

Minimum-cost flow adds per-unit edge costs to the capacity model and needs an objective beyond maximum throughput; [[shortest-paths]] explains relaxation and potentials used in some methods. Lower-bound circulations add minimum required flows and balance demands. Multiple commodities or an unsplittable demand may invalidate a single-commodity flow reduction even though each individual edge has a capacity.

Library contracts matter too. [NetworkX maximum_flow](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.flow.maximum_flow.html) treats a missing capacity as infinite, rejects MultiGraph/MultiDiGraph inputs, and has its own residual conventions and default algorithm policy. Our finite-capacity per-edge network accepts parallel and antiparallel records explicitly. Choosing a library wrapper does not erase these semantic differences.

## Practice and deeper reading

Start by proving a small flow’s capacity and conservation constraints by hand. Then force the unit cancellation example, verify the cut-thirteen bound, and add parallel edges, actual reverse edges, self-loops and zero capacities. Derive original-edge flows from residual pairs and confirm that repeated queries rebuild state.

For matching, check that every returned pair exists and that no vertex occurs twice; then check every allowed edge against the cover. For project selection, enumerate small closed subsets, compare their profit, and verify dependency direction. A result with the correct total but invalid assignments or dependencies is still wrong.

Run `python3 100-foundations/cs-fundamentals/examples/check_flow.py` from the vault root for the [complete checks](../examples/check_flow.py). Individual Python fragments import the examples directory’s modules; Kotlin mains compile with the flow companion. Tests compare all three solvers against exhaustive cuts, verify full certificates, enumerate matching/cover and project-selection cases, and exercise deep iterative paths and values beyond `Long`. They do not execute Hopcroft–Karp, push–relabel, min-cost flow or a production routing service.

For foundational study, read Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* alongside the authored sources. The publisher record identifies [Ford and Fulkerson’s 1956 paper](https://doi.org/10.4153/CJM-1956-045-5), while records identify [Edmonds and Karp’s 1972 analysis](https://api.crossref.org/works/10.1145/321694.321699), [Hopcroft and Karp’s 1973 matching paper](https://api.crossref.org/works/10.1137/0202019), and [Goldberg and Tarjan’s 1988 preflow work](https://api.crossref.org/works/10.1145/48014.61051). Bibliographic pages establish authors, titles and print dates rather than full-paper reading. Continue with [[graph-advanced]] for further graph structure or [[string-algorithms]] for the next major algorithm family.
