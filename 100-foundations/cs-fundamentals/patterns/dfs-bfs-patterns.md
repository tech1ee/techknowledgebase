---
title: "DFS and BFS Patterns"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - graph-traversal
  - shortest-path-unweighted
  - cycle-detection
  - connected-components
  - topological-ordering
  - level-order-processing
prerequisites:
  - "[[graphs]]"
  - "[[trees-binary]]"
  - "[[stacks-queues]]"
  - "[[recursion-fundamentals]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[topological-sort-pattern]]"
  - "[[union-find-pattern]]"
  - "[[backtracking]]"
reading_time: 40
---

# DFS & BFS Patterns

Depth-first search follows one unfinished branch before trying its alternatives. Breadth-first search processes vertices in increasing numbers of edges from its sources. These descriptions suggest a stack and a queue, but a useful implementation also defines when a vertex becomes discovered, which state belongs to the current path, and what an emitted distance counts. Those invariants determine whether the same traversal can answer a reachability question, certify an ordering, or reconstruct a shortest path.

Read [[graphs]], [[trees-binary]], [[stacks-queues]] and [[recursion-fundamentals]] first. The underlying [[graph-algorithms]] chapter establishes the graph model; this chapter develops the recurring application patterns. Its examples reuse the reviewed graph, tree and [[backtracking]] modules rather than introducing a second incompatible model. Start with tree events, add persistent graph discovery state, and then apply those ideas to grids, word transformations and object graphs.

## A traversal starts with a model

An adjacency list describes the outgoing neighbors of each vertex. In a directed graph, reaching `v` from `u` does not imply that `u` is reachable from `v`. In an undirected representation, one edge normally appears in both endpoint lists. The shared graph model also gives parallel edges their own identities and permits self-loops. A traversal from one start visits its reachable region; a traversal forest needs an outer loop over all still-unseen vertices.

The tree examples use integer payloads. A proper rooted binary tree has no cycles and no shared child objects, so each node has exactly one route from the root. Its traversals can omit a visited set when that precondition is established. Equal payload values do not make two nodes the same object. Conversely, two pointers to one child make a shared object graph, even if a drawing looks tree-shaped. The optional `require_tree`/`requireTree` validator checks identity in linear time and storage; that boundary cost is separate from the traversal itself.

## Three DFS events and one level-order grouping

Preorder processes a binary-tree node before its children; inorder processes it between the left and right child; postorder processes it after both. For the tree below, the respective sequences are `(1,2,4,5,3,6)`, `(4,2,5,1,3,6)` and `(4,5,2,6,3,1)`. Inorder is sorted only when the tree obeys the relevant binary-search-tree ordering, not merely because the traversal is named inorder.

```mermaid
flowchart TB
    N1["1"] --> N2["2"]
    N1 --> N3["3"]
    N2 --> N4["4"]
    N2 --> N5["5"]
    N3 --> N6["6: right child of 3"]
```

A recursive implementation places the action at the corresponding point around the two child calls. An iterative preorder uses a stack: push the right child before the left child so that LIFO removal visits the left first. This reproduces preorder for a proper binary tree, but a graph needs further care about discovery and suspended neighbor iteration. Princeton’s authored DFS-order implementation makes the distinction between entry and finish events explicit. [Inspect the implementation](https://algs4.cs.princeton.edu/42digraph/DepthFirstOrder.java.html).

```python
from dfs_bfs_models import Node, recursive_orders, preorder_iterative, level_order

def preorder_example(root):
    output, stack = [], [root] if root is not None else []
    while stack:
        node = stack.pop()
        output.append(node.value)
        if node.right is not None:
            stack.append(node.right)
        if node.left is not None:
            stack.append(node.left)
    return tuple(output)

tree = Node(1, Node(2, Node(4), Node(5)), Node(3, None, Node(6)))
assert preorder_example(tree) == preorder_iterative(tree) == (1, 2, 4, 5, 3, 6)
assert recursive_orders(tree).postorder == (4, 5, 2, 6, 3, 1)
assert level_order(tree) == ((1,), (2, 3), (4, 5, 6))
```

Level order uses a FIFO queue. At each outer iteration, save the current queue length and remove exactly that many nodes. Their children belong to the next level even though they are appended during the loop. Reading a changing queue size as the stopping condition can mix levels. An empty tree has no levels. Zigzag output and right-side view can be derived from these groups without changing what a level means.

```java
import java.util.List;
import dfbpatterns.DFSBFSJava;

public class TraversalExample {
    public static void main(String[] args) {
        var root = new DFSBFSJava.Tree(1);
        root.left = new DFSBFSJava.Tree(2);
        root.right = new DFSBFSJava.Tree(3);
        if (!DFSBFSJava.levelOrder(root).equals(List.of(List.of(1), List.of(2, 3))))
            throw new AssertionError("Children belong to the next level");
        char[][] grid = {"10".toCharArray(), "01".toCharArray()};
        if (DFSBFSJava.numberIslands(grid) != 2 || grid[0][0] != '1')
            throw new AssertionError("Orthogonal islands preserve the input");
    }
}
```

A root-to-leaf path-sum search carries the accumulated sum with each pending node. Success requires both the target sum and a leaf: matching a prefix ending at an internal node is insufficient. Negative payloads also invalidate a prune such as “the current sum already exceeds the target.” The path `10 → −8` sums to 2. Python uses exact integers; Kotlin accumulates into `BigInteger` even though the shared tree payloads are `Int`, so two large node values do not silently wrap.

```kotlin
import binarytrees.Node
import dfbpatterns.*
import java.math.BigInteger

fun main() {
    val tree = Node(1, Node(2, Node(4), Node(5)), Node(3, null, Node(6)))
    check(requireTree(tree) == 6)
    check(preorderIterative(tree) == recursiveOrders(tree).preorder)
    check(levelOrder(tree) == listOf(listOf(1), listOf(2, 3), listOf(4, 5, 6)))
    check(hasPathSum(Node(10, Node(-8)), BigInteger.valueOf(2)))
    check(!hasPathSum(Node(5, Node(1)), BigInteger.valueOf(5)))
}
```

## BFS: first discovery fixes the minimum hop distance

Set a source’s distance to zero before enqueuing it. When removing a vertex `u`, inspect each outgoing neighbor `v`. If `v` is undiscovered, assign `distance[v] = distance[u]+1`, save `parent[v]=u`, and enqueue `v` immediately. The parent is a witness edge, and following parents backward reconstructs a route to a source. An unreachable vertex has no distance; the shared Python API uses `None`, while the Kotlin graph API uses `−1`.

Why is the first distance final? The queue starts with distance zero. If its front has assigned distance `d`, the remaining entries have assigned distances `d` or `d+1`, and processing that front appends only newly discovered neighbors at `d+1` behind all waiting vertices. This preserves nondecreasing removal order. If a newly discovered vertex had a shorter route, the preceding vertex on that route would already have been processed and would have discovered it earlier. This proves minimum edge count for finite unweighted graphs. [Princeton’s BFS implementation](https://algs4.cs.princeton.edu/41graph/BreadthFirstPaths.java.html) stores both edge counts and predecessor links.

```mermaid
sequenceDiagram
    participant Q as FIFO queue
    participant U as Current vertex
    participant M as Discovery map
    Q->>U: Remove 0
    U->>M: Discover 1 and 2 at distance 1
    U->>Q: Queue becomes 1, 2
    Q->>U: Remove 1
    U->>M: First discovery of 3 at distance 2
    U->>Q: Queue becomes 2, 3
    Q->>U: Remove 2
    U->>M: Is 3 undiscovered?
    M-->>U: No: retain its first parent
    Note over Q,M: Queue remains 3 without a duplicate append
```

The diamond explains why marking only after removal can create duplicate pending entries. A delayed-mark traversal can remain correct with a duplicate guard, but its queue costs and parent-update rules need their own analysis. The mark-on-enqueue version gives each vertex one queue entry and a stable first predecessor. Duplicate adjacency entries and multiple routes to the same vertex do not change its distance.

```python
from dfs_bfs_models import Graph, can_finish, course_order

graph = Graph(4, [(0, 1), (0, 2), (1, 3), (2, 3), (2, 3)], directed=True)
order, distance, parent = graph.bfs(0)
assert order == [0, 1, 2, 3]
assert distance == [0, 1, 1, 2]
assert graph.shortest_path(0, 3) == [0, 1, 3]
assert graph.dfs(0) == ([0, 1, 3, 2], [3, 1, 2, 0])
assert can_finish(3, [(1, 0), (2, 0), (1, 2)])
assert course_order(2, [(1, 0)]) == (0, 1)  # prerequisite 0 precedes course 1
assert not can_finish(2, [(1, 0), (0, 1)])
```

With directed edges `0→1`, `1→2`, `2→3`, `0→3` and neighbor 1 explored first, DFS first reaches 3 along `(0,1,2,3)`, while BFS finds `(0,3)`. A proper tree has only one root-to-node route, so this distinction requires alternative graph paths.

BFS still visits a graph whose edges carry weights, but the result minimizes the number of edges, not an arbitrary weight sum. A direct edge of weight 10 beats a two-edge route under hop count while losing to weights `1+1`. Equal positive edge costs make hop count equivalent to cost minimization. Zero/one weights admit the specialized deque relaxation in [[graph-algorithms]]; general nonnegative weights use Dijkstra, while negative weights require another applicable method such as Bellman–Ford. “Shortest” alone does not identify the state graph or the cost model.

## DFS frames distinguish ancestors from merely discovered vertices

A graph DFS marks a vertex when entering it and remembers which neighbor to inspect next. A frame `(vertex, next-neighbor position)` suspends a parent’s loop while one child is explored. Popping that frame emits the finish event. This reproduces recursive discovery and finish order for a fixed adjacency order without consuming a recursive call per vertex. [The basic DFS source](https://algs4.cs.princeton.edu/41graph/DepthFirstSearch.java.html) provides the recursive reference; the shared graph module implements explicit frames.

For directed cycle detection, use white for undiscovered, gray for active frames, and black for completed vertices. An edge to gray closes a directed route back to an active ancestor, so it certifies a cycle. An edge to black may simply join a previously explored branch. The graph `0→1`, `0→2`, `2→1` is acyclic even though 1 is reachable by two routes. Marking all pushed siblings gray would incorrectly turn this into a cycle claim: a pending sibling is not an ancestor in the active frame chain. [The directed-cycle implementation](https://algs4.cs.princeton.edu/42digraph/DirectedCycle.java.html) maintains exactly this active-path distinction.

```mermaid
flowchart LR
    N0["0: shared predecessor"] --> N1["1: may finish before 2 starts"]
    N0 --> N2["2: later branch"]
    N2 -->|"edge to completed 1 is not a back edge"| N1
```

Replacing queue removal with stack removal produces a LIFO worklist; it does not automatically preserve these recursive DFS events. Eagerly marking every pushed neighbor can assign different parents from recursive DFS, even if a tree example happens to have the same visit order. Algorithms using finishing times, low links or active-path colors need frames or another correct entry/exit representation. An explicit stack avoids a language’s recursive-call limit but still consumes finite heap memory; it has no unlimited-depth guarantee.

In an undirected graph, the reverse appearance of the edge used to enter a vertex is expected. Ignore that same **edge identity**, not every edge to the parent vertex: two parallel edges can form a two-edge multigraph cycle. A self-loop is already a cycle. For a simple undirected graph, the familiar parent-vertex shortcut works under its simpler model. Directed and undirected cycle rules are not interchangeable.

When no directed cycle exists, reverse DFS finish order is a topological order. For an edge `u→v`, either DFS explores `v` beneath `u` and finishes it first, or `v` has already finished before `u` completes. The prohibited remaining case is an active-ancestor edge. Thus reversing finishes places `u` before `v`. The course adapter reads each input pair as `(course, prerequisite)` and constructs `prerequisite→course`; reversing that direction changes the meaning of the result. [Princeton’s topological-order implementation](https://algs4.cs.princeton.edu/42digraph/Topological.java.html) checks acyclicity before returning an order. Continue with [[topological-sort-pattern]] for DFS and Kahn variants.

## Components and grids need explicit adjacency rules

For undirected connected components, start a traversal at each still-unseen vertex and give every newly reached vertex the same component label. Isolated vertices count too. Starting once discovers only one component. In a directed graph, this procedure is not a definition of strongly connected components: vertices must be mutually reachable, as explained in [[graph-advanced]]. [The authored connected-components implementation](https://algs4.cs.princeton.edu/41graph/CC.java.html) states the undirected model and uses a traversal forest.

A grid is an implicit graph. Number of Islands uses cells containing `'1'` as vertices and four orthogonal neighbors as edges. Diagonal land cells therefore remain separate unless the problem explicitly allows diagonal movement. The reviewed island helpers use persistent discovery state, preserve caller input and reject ragged or nonbinary rows. Java retains its original `char[][]` example scope with a separate visited grid, while Kotlin’s adapter converts string rows into the reviewed helper’s character-grid representation.

The binary-path example instead treats integer 0 as traversable and allows eight neighboring directions, including diagonal movement between two blocked orthogonal cells. It generalizes the square example to a rectangular grid and returns an actual route from the upper-left to the lower-right corner. The number of **edges** is one less than the number of **cells** in that route. An open single cell has edge distance zero but cell count one; a blocked endpoint or a grid with no cells has no route. The input is preserved, and shape and alphabet are validated before an early result.

## Multiple sources begin at the same time

To find the distance to the nearest source, enqueue every distinct source at distance zero before removing any vertex. The ordinary BFS proof then applies to the nearest-source distance. A conceptual super-source with zero-cost connections explains the objective, but inserting ordinary unit-cost edges to that source would shift every distance by one. Duplicate sources need only one queue entry. If sources tie for minimum distance, seed and adjacency order may select different equally valid owners. The local helper deliberately accepts an empty source list and returns all distances unreachable; Princeton’s companion API requires at least one source, so these interface contracts differ. [Inspect the multi-source implementation](https://algs4.cs.princeton.edu/42digraph/BreadthFirstDirectedPaths.java.html).

```mermaid
flowchart LR
    S1["Source 1: distance 0"] --- A["A: distance 1"]
    A --- B["B: distance 2"]
    B --- C["C: distance 2"]
    C --- D["D: distance 1"]
    D --- S2["Source 2: distance 0"]
```

Rotting Oranges starts from every cell marked 2. Fresh cells marked 1 become reachable through orthogonal orange cells; empty cells marked 0 block propagation. Each new fresh cell is removed from the fresh set when enqueued, so several rotten neighbors cannot schedule it twice. Its timestamp is one greater than its predecessor’s. The result is the largest reached fresh timestamp when all fresh cells are reached, `−1` otherwise, and zero when no fresh cells exist. This models simultaneous unit-time spread without requiring actual parallel threads or a mutable caller grid.

Walls and Gates uses the same nearest-source pattern. The example accepts `−1` for a wall, `0` for a gate and `None`/`null` for an empty room. Its returned grid contains wall markers, finite gate distances, and absent distances for unreachable rooms. Keeping unreachable state separate avoids treating a finite maximum integer as mathematical infinity. Kotlin uses `Long` distances rather than overflowing `Int` additions across a large grid. Existing finite distances are rejected as input under this deliberately small tile alphabet; a file-format adapter can translate a legacy infinity sentinel before calling it.

```python
from dfs_bfs_models import shortest_binary_path, oranges_rotting, walls_and_gates, multi_source, Graph

route = shortest_binary_path([[0, 1], [1, 0]])
assert route.cells == ((0, 0), (1, 1))
assert route.edge_distance == 1 and len(route.cells) == 2
assert oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]) == 4
assert walls_and_gates([[0, None, -1], [None, None, None]]) == ((0, 1, -1), (1, 2, 3))
graph = Graph(5, [(0, 1), (1, 2), (2, 3)])
distance, owner = multi_source(graph, [0, 3, 0])
assert distance == [0, 1, 1, 0, None]
assert owner[1] == 0 and owner[2] == 3
```

```kotlin
import dfbpatterns.*

fun main() {
    val route = checkNotNull(shortestBinaryPath(listOf(listOf(0, 1), listOf(1, 0))))
    check(route.edgeDistance == 1 && route.cells.size == 2)
    check(numberIslands(listOf("10", "01")) == 2)
    check(orangesRotting(listOf(listOf(2, 1, 1), listOf(1, 1, 0), listOf(0, 1, 1))) == 4L)
    check(wallsAndGates(listOf(listOf(0, null), listOf(null, -1))) ==
          listOf(listOf(0L, 1L), listOf(1L, -1L)))
    check(canFinish(3, listOf(1 to 0, 2 to 0, 1 to 2)))
    check(wordExists(listOf("😀#"), "😀#"))
}
```

## Word search and word transformations visit different states

A word-search state includes the current grid coordinate, the next target position and the cells already used by that candidate path. Permanently marking a cell after an unsuccessful path would discard alternatives that can use it legally. The reused [[backtracking]] implementation therefore removes path-local marks in `finally`, handles Unicode code points and permits an empty word on an empty grid. It uses a separate visited set rather than a character such as `#` that can collide with valid input. Its exhaustive path search can be exponential in word length; the linear graph-traversal bound does not apply to enumerating path-dependent states.

Word Ladder uses a different graph: each vertex is a word, and one-character substitutions are edges. The runnable model requires nonempty, equal-length lowercase ASCII words. The begin word need not be in the dictionary; every later word must be. If begin equals end, the route is that one word even without a dictionary entry. Otherwise the end word must be available in the dictionary. Duplicate dictionary entries collapse to one vertex, and the begin word is removed from the unseen set before BFS starts.

The helper generates neighbors by replacing each position with each of the other 25 letters. On discovering a dictionary word, remove it from unseen, save its parent and enqueue it. This returns a witness route; the compatibility length function returns the number of words, or zero for no route. Thus `hit→hot→dot→dog→cog` has five words and four substitutions. A Unicode or variable-length edit model needs different neighbor generation, not just another label type.

Let `N` count input dictionary entries, `D` their distinct words, `L` the word length and `A=26` the alphabet size. Validation takes `O(NL)` work and deduplicates directly into the unseen set without retaining a second entry list. Search generates at most `O((D+1)AL)` candidates, but constructing and hashing each new length-L string costs `O(L)` under the ordinary string model. A useful total upper bound is therefore `O(NL+(D+1)AL²)` time and `O((D+1)L)` retained word/parent storage. Pretending each newly constructed word is a constant-size graph vertex hides this work. Wildcard-bucket indexing is another design with its own construction and bucket-scanning costs; the present code uses direct substitutions.

## Clone objects by identity, preserving graph structure

To copy a reachable object graph, map each original object to one new object and register that pair **before** following its neighbors. Otherwise a self-loop or `A→B→A` asks for an original whose copy is not yet known and can recurse indefinitely. The iterative clone uses a queue, preserves adjacency order and repeated references, and gives the copy its own neighbor lists. Two different nodes carrying 7 remain different nodes; two references to one node remain aliases to one copied node.

```mermaid
flowchart LR
    subgraph Original["Original objects"]
        A["A: value 7"] -->|"slot 0: self"| A
        A -->|"slots 1 and 2"| B["B: value 7"]
        A -->|"slot 3"| C["C: value 7"]
    end
    subgraph Copy["Copied objects"]
        AC["A copy: value 7"] -->|"slot 0: self"| AC
        AC -->|"slots 1 and 2"| BC["B copy: value 7"]
        AC -->|"slot 3"| CC["C copy: value 7"]
    end
    A -.->|"identity map"| AC
    B -.->|"identity map"| BC
    C -.->|"identity map"| CC
```

Python’s node type uses identity equality, and Kotlin uses `IdentityHashMap`. Ordinary payload-keyed maps would merge distinct equal-valued nodes. The example also preserves optional absent neighbor slots as `None`/`null` in their original positions, rather than silently dropping them. Payloads are integers; copying arbitrary mutable payload objects would require another explicit policy. [The official identity-map documentation](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/IdentityHashMap.html) explains reference equality, while [Python’s copy documentation](https://docs.python.org/3/library/copy.html) explains memoization for recursive and shared compound objects.

```python
from dfs_bfs_models import Link, clone_graph, word_ladder

left, right = Link(7), Link(7)
left.neighbors = [left, right, right, None]
copy = clone_graph(left)
assert copy is not left and copy.neighbors[0] is copy
assert copy.neighbors[1] is copy.neighbors[2]
assert copy.neighbors[1] is not right and copy.neighbors[3] is None
route = word_ladder("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"])
assert route[0] == "hit" and route[-1] == "cog" and len(route) == 5
```

```kotlin
import dfbpatterns.*

fun main() {
    val a = Link(7)
    val b = Link(7)
    a.neighbors.addAll(listOf(a, b, b, null))
    val copy = checkNotNull(cloneGraph(a))
    check(copy !== a && copy.neighbors[0] === copy)
    check(copy.neighbors[1] === copy.neighbors[2] && copy.neighbors[1] !== b)
    check(copy.neighbors[3] == null)
    check(ladderLength("hit", "cog", listOf("hot", "dot", "dog", "cog")) == 5)
}
```

## Costs follow representations and required outputs

With adjacency lists, a full traversal forest takes `O(V+E)` work: every vertex is discovered once and every stored adjacency entry is examined once. An undirected edge contributes two entries. A single-source scan examines only reachable vertices and their outgoing entries, but the shared distance/color arrays are still initialized for all `V` vertices. Adjacency matrices can require `O(V²)` scanning instead. Constructing, copying or validating the representation is separate preprocessing, not free work hidden behind the traversal bound.

For a proper binary tree, a recursive or correctly framed DFS has `O(h)` live traversal state; binary-tree preorder’s pending siblings also fit that bound. Level-order processing has `O(w)` frontier state up to a constant factor because the queue can temporarily contain parts of two levels, where `w` is maximum level width. Both materialized traversal outputs take `O(n)` storage, and optional identity validation adds another `O(n)`. On general graphs, visited arrays, parent tables, frames and queues can require `O(V)` auxiliary storage. Neither traversal always uses less memory: a wide shallow tree and a narrow deep tree give different comparisons.

A rectangular grid has at most a constant number of candidate neighbors per cell, so island scans, binary-path BFS, orange propagation and gate-distance BFS take `O(RC)` work under unit-cost indexing. Their outputs, visited/parent structures, queues and validation copies use `O(RC)` space. Python snapshots the numeric grid’s rows; Kotlin’s island adapter additionally materializes character arrays before the reviewed helper copies them. The reused word search instead keeps `O(L)` path state, plus Python’s `O(R)` row-reference snapshot or Kotlin’s `O(RC)` code-point representation. These are implementation costs, not properties inferred from the letters DFS or BFS.

Cloning `Vᵣ` reachable objects with `Sᵣ` neighbor slots takes `O(Vᵣ+Sᵣ)` expected map/list work and output storage, plus an `O(Vᵣ)` identity map and frontier. This counts absent and repeated slots too. Hash-table costs are expected/amortized under the usual model; numeric payload bit size and string construction can add work beyond a unit-cost analysis. Queue choice matters as well: Python’s deque supports end operations without repeatedly shifting the remaining list, and Kotlin supplies a resizable array deque. [Read the deque API](https://docs.python.org/3/library/collections.html) and [Kotlin’s ArrayDeque API](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/-array-deque/).

## Run the patterns and extend their contracts

The complete [Python adapters and implementations](../examples/dfs_bfs_models.py), [Kotlin module](../examples/DFSBFSAlgorithms.kt) and [Java tree/island module](../examples/DFSBFSJava.java) retain every original implementation family. The reviewed graph, graph-application, binary-tree and backtracking modules remain unchanged dependencies. Their use here demonstrates composition and keeps graph identity, edge direction and word-search behavior consistent across chapters.

Run `python3 100-foundations/cs-fundamentals/examples/check_dfs_bfs.py` from the vault root. Independent checks use all-pairs relaxation for hop distances, all vertex orders for small DAGs, synchronous orange rounds, explicit pairwise Hamming graphs for word transformations, and reference recursive entry/finish events for framed DFS. Route witnesses, input ownership, shape validation and clone alias structure are checked directly. Deep iterative fixtures exercise finite chains without changing global recursion limits. Complete Python fragments and native chapter programs are executed; reuse does not count earlier tests or chapters as newly reviewed.

Practice by deriving minimum tree depth from the first BFS leaf, then explaining why maximum depth needs a different stopping condition. Compute maximum island area while preserving the chosen adjacency rule. For Pacific Atlantic, reverse the reachability relation and start from both boundary sets; check why a reversed edge matches the water-flow constraint. Build a topological order with Kahn’s indegree method, and compare cycle evidence with DFS colors. For a weighted route or a path-dependent word search, identify exactly which part of the ordinary BFS/DFS state must change before choosing a template.

Tarjan’s 1972 *Depth-first search and linear graph algorithms* is a foundational reference for DFS-based graph analysis; [its exact bibliographic record](https://api.crossref.org/works/10.1137/0201010) verifies attribution without a full-paper-reading claim. Continue through [[topological-sort-pattern]], [[union-find-pattern]] and [[shortest-paths]], and return to [[patterns-overview]] to compare the state invariants rather than memorizing an interview-percentage slogan.
