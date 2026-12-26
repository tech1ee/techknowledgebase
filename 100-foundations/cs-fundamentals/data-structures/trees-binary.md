---
title: Binary Trees and Binary Search Trees
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
difficulty: intermediate
prerequisites:
  - "[[code-explained-from-zero]]"
  - "[[big-o-complexity]]"
  - "[[stacks-queues]]"
teaches:
  - binary-tree-structure
  - depth-first-and-breadth-first-traversal
  - bst-ordering-and-mutation
  - tree-reconstruction-and-serialization
unlocks:
  - "[[trees-advanced]]"
  - "[[graph-algorithms]]"
  - "[[dfs-bfs-patterns]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
related:
  - "[[recursion-fundamentals]]"
  - "[[hash-tables]]"
  - "[[dp-patterns]]"
reading_time: 48
---

# Binary Trees and Binary Search Trees

A binary tree describes how nodes are connected. A binary search tree adds an ordering rule that lets a search ignore one subtree. Keeping those two ideas separate prevents a common mistake: applying an efficient search to a structure that never promised the order it needs.

This chapter builds from structure to traversal, then to search and mutation, and finally to construction and serialization. Read [[stacks-queues]] first for the containers used by iterative traversals. The recursive examples also connect to [[code-explained-from-zero]]; [[recursion-fundamentals]] develops that technique further. None of these examples balances the tree automatically. Their search cost follows the actual height.

## Define the structure before using the picture

A finite nonempty tree, viewed as an undirected graph, is connected and acyclic. With `n` vertices it has `n - 1` edges. Choosing a root gives each other node one parent. A binary tree adds two distinguished child positions, **left** and **right**, each of which may be empty. A node with only a left child is structurally different from the same node with only a right child.

The recursive definition is useful for programs: a binary tree is empty, or consists of a root and two binary subtrees. [NIST’s definition](https://xlinux.nist.gov/dads/HTML/binarytree.html) expresses both the at-most-two-children condition and this recursive form. Left and right are positions, not an instruction to compare payloads. An expression tree or a decision tree can use them without storing a search order.

The code here assumes a **proper finite tree**: no cycle and no node reachable by two different child paths. Here “proper” describes ownership/topology, not the separate shape term “full binary tree” below. Two distinct nodes may carry the same payload. Sharing the same node under two parents produces a directed acyclic graph, not this representation of a tree. A cycle can make an ordinary traversal run forever.

[The Python module](../examples/binary_trees.py) includes an optional `require_tree` boundary check that remembers node identities and rejects both sharing and cycles. It costs linear retained state and is not silently included in every operation’s smaller workspace bound. Internal algorithms then assume the validated structure remains unchanged while they run. A concurrent mutation protocol would require additional design.

Family relationships and directories are useful first analogies but have limits. Real genealogies can share ancestors; directories can have links; a directory can contain more than two children. Those systems must define how a traversal treats sharing, links and cycles before the simple tree algorithms apply.

### Height, depth and shape

A node’s **depth** is its distance from the root; the root has depth zero. In this chapter, **height counts edges** on the longest downward path to a leaf. A leaf has height zero, and the empty subtree uses height minus one so that the recursive formula remains uniform. Some APIs count nodes instead: empty height zero and leaf height one. That convention is also consistent. Name the unit instead of calling one base case universally wrong. [NIST’s height entry](https://xlinux.nist.gov/dads/HTML/height.html) uses the edge-based convention for a tree.

For any nonempty tree, node-count maximum depth is edge-height plus one. An `n`-node chain has edge-height `n - 1`; a perfect tree of edge-height `h` has `2^(h+1) - 1` nodes. These are counts, not timing predictions. “Twenty comparisons” does not imply a measured number of microseconds.

| Shape | Condition | A useful distinction |
|---|---|---|
| Full | Every node has zero or two children | Leaves need not be at the same depth |
| Complete | Every level except possibly the last is full; last-level positions fill from the left | Useful for array-backed heaps |
| Perfect | Every internal node has two children and every leaf has the same depth | Both full and complete |
| Skewed | Nodes form a chain through one child at a time | Height can be linear in size |
| Height-balanced, in the AVL sense | At every node, child-subtree heights differ by at most one | This is stronger than comparing only the root’s two heights |

Terminology can vary between sources, so check definitions when switching texts. The [NIST full-tree](https://xlinux.nist.gov/dads/HTML/fullBinaryTree.html) and [complete-tree](https://xlinux.nist.gov/dads/HTML/completeBinaryTree.html) entries use the distinctions in the table. Neither shape condition alone imposes an ordering on payloads.

## Four traversals, one shared structure

Use this small tree while tracing the algorithms. It happens to satisfy search ordering, but traversal itself does not need that property.

```mermaid
flowchart TD
    A["4: root, depth 0"] -->|"left"| B["2: depth 1"]
    A -->|"right"| C["6: depth 1"]
    B -->|"left"| D["1: leaf, depth 2"]
    B -->|"right"| E["3: leaf, depth 2"]
```

A depth-first traversal follows a subtree before moving to its sibling. The three common orders differ only in when the current node is processed relative to those subtrees:

| Order | Processing rule | Values for the pictured tree | Why that position helps |
|---|---|---|---|
| Preorder | Root, left, right | `4, 2, 1, 3, 6` | Record a node before its descendants |
| Inorder | Left, root, right | `1, 2, 3, 4, 6` | Visit an ordered BST in increasing order |
| Postorder | Left, right, root | `1, 3, 2, 6, 4` | Combine child results before the parent |
| Level order | Increasing depth, left to right | `4, 2, 6, 1, 3` | Process all current-level nodes before the next level |

Inorder is sorted because the pictured tree is a BST. On the ordinary binary tree with root five, left child seven and right child three, inorder is `7, 5, 3`. The traversal is still correct; the sorted-output expectation is not. A shape-preserving copy also needs to create corresponding child links, and a serialization needs shape information. Preorder values alone do not accomplish either task.

### Recursion is a contract about a smaller subtree

For height, the base case returns minus one for an empty subtree. A nonempty node returns one plus the larger child height. The recursive argument shrinks from a node to one of its subtrees, so a finite acyclic structure supplies the termination measure.

```kotlin
import binarytrees.Node
import binarytrees.height
import binarytrees.preorder
import binarytrees.postorder

fun main() {
    val root = Node(4, Node(2, Node(1), Node(3)), Node(6))
    check(height(root) == 2)
    check(preorder(root) == listOf(4, 2, 1, 3, 6))
    check(postorder(root) == listOf(1, 3, 2, 6, 4))
}
```

The complete definitions are in [BinaryTrees.kt](../examples/BinaryTrees.kt). Notice that each recursive search or aggregation must use its returned results. Calling `find(left)` and then discarding its answer does not communicate success to the caller. For insertion, creating a new node in the base case is insufficient unless the caller attaches the returned node to a child link or the root.

Nullable types matter independently of algorithmic reasoning. A Kotlin function accepting a non-null `Node` cannot simply be called with a nullable child: that example should fail type checking. It is misleading to label every such fragment as a runtime null-pointer failure. The [Kotlin null-safety documentation](https://kotlinlang.org/docs/null-safety.html) distinguishes nullable references, safe access and forced assertions. Correct tutorial code should compile before its runtime behavior is discussed.

Recursive DFS visits every node once, taking linear time for constant-cost processing and `O(h + 1)` call-stack depth. A balanced tree makes that depth logarithmic; a chain makes it linear. Returning a list of every value adds `O(n)` output storage. A traversal that repeatedly concatenates entire child lists can also copy data repeatedly; the examples append into one result list.

### Replace the call stack with an explicit stack

Iterative inorder maintains a path of nodes whose left side is being explored. Push nodes while moving left. When left becomes empty, pop the nearest pending node, process it, and move into its right subtree. Each node is pushed and popped once. This preserves linear total work with `O(h + 1)` pending-path storage, plus the output.

```python
from binary_trees import Node, inorder

root = Node(4, Node(2, Node(1), Node(3)), Node(6))
assert inorder(root) == [1, 2, 3, 4, 6]
```

[The Java implementation](../examples/BinaryTreeJava.java) uses `Deque<Node>` backed by `ArrayDeque`, and the Kotlin implementation uses `ArrayDeque<Node>`. Only actual nodes enter these containers; absent children are handled by control flow. Iteration avoids recursive call depth for this algorithm, not every kind of memory growth. The deep-chain Python test uses iterative insertion, search and inorder while leaving recursive height out of that particular fixture.

Python’s recursive examples also need explicit `None` handling. Dynamic typing does not remove the base case or make `None.left` valid. The [recursion-limit documentation](https://docs.python.org/3/library/sys.html#sys.getrecursionlimit) explains the interpreter’s protection; its current configured limit is an environment property, not a universal constant of 1,000. Increasing it is not a substitute for a suitable algorithm and input budget.

### A queue preserves the frontier

Level-order traversal starts with the root in a FIFO queue. Remove a node, process it, and append its left and right children in that order. To return separate levels, snapshot the queue size **before** processing that level. Children added during those removals belong to the next level and must not extend the current loop.

```kotlin
import binarytrees.Node
import binarytrees.levels

fun main() {
    val root = Node(4, Node(2, Node(1), Node(3)), Node(6))
    check(levels(root) == listOf(listOf(4), listOf(2, 6), listOf(1, 3)))
}
```

The maximum queue occupancy is `O(w)`, where `w` is the largest level width; it may contain parts of two adjacent levels, so it need not equal exactly `w`. The returned level lists still contain `n` values. DFS is not universally more space-efficient: a chain has tiny breadth but large recursive depth, while a broad balanced tree has a large frontier and short paths.

BFS finds a nearest qualifying node by edge distance when each edge has equal cost. For minimum depth, a leaf means **both children are absent**. Applying `1 + min(depth(left), depth(right))` with empty depth zero incorrectly treats a missing side as a leaf path. A root with one child and a grandchild has minimum node-depth three, not one. Weighted shortest paths require a different argument; see [[graph-algorithms]].

## The BST invariant controls an entire region

This chapter’s BST stores distinct integer values. For every node, **all** keys in the left subtree are smaller and **all** keys in the right subtree are larger. Duplicate insertion is ignored, giving set-like behavior. A map could instead replace the value for an equal key; a multiset could store a count. Those are policy choices, not a rule that “BSTs cannot store duplicates.”

At a node with value eight, a search for six can ignore the entire right subtree because that subtree contains only values greater than eight. It follows comparisons until finding six or an empty child position. This selects one path of length bounded by height. It does not necessarily discard half the remaining nodes: an unbalanced root may have one enormous child and no other child.

```kotlin
import binarytrees.BST

fun main() {
    val tree = BST()
    for (value in listOf(8, 3, 10, 1, 6, 14, 4, 7, 13)) tree.insert(value)
    check(tree.contains(6) && !tree.contains(2))
    check(tree.values() == listOf(1, 3, 4, 6, 7, 8, 10, 13, 14))
    tree.delete(3)
    check(tree.values() == listOf(1, 4, 6, 7, 8, 10, 13, 14))
}
```

For a general comparator, “equal” for search means comparison returns zero. The comparator must be consistent and the ordering fields must stay stable while stored, just as [[hash-tables]] requires stable hash/equality behavior. A tree map’s comparison semantics also need to align with the intended map equality contract. Storing a mutable key and then changing its sort position can invalidate navigation without moving a single link.

### Validate ancestor bounds, not just child comparisons

Consider root ten with right child fifteen, whose left child is three. Each parent-child comparison looks locally correct: fifteen exceeds ten, and three is smaller than fifteen. Yet three is in ten’s right subtree and violates the inherited lower bound.

```mermaid
flowchart TD
    R["10: allowed interval unbounded"] -->|"left interval below 10"| L["5: valid"]
    R -->|"right interval above 10"| A["15: valid so far"]
    A -->|"inherited interval between 10 and 15"| X["3: invalid despite being below 15"]
```

A range validator passes a lower and upper bound through the traversal. Going left tightens the upper bound to the current key; going right tightens the lower bound. Empty subtrees satisfy the invariant. Use open bounds for the strict distinct-key policy. Nullable bounds avoid taking `key - 1` or `key + 1`, which can overflow at integer extremes. A wider bound type also works when its range truly contains the entire key domain.

The Kotlin validator accepts nullable `Int` bounds, so both `Int.MIN_VALUE` and `Int.MAX_VALUE` remain valid keys. Python uses absent bounds instead of a fabricated finite sentinel. An inorder validator can instead check that consecutive values strictly increase; retaining only the previous value suffices if traversal state is otherwise managed correctly. Both techniques must obey the same duplicate policy.

## Mutation must preserve links and ownership

### Insertion attaches a returned subtree

Recursive insertion descends until an empty position returns a new node. Each caller assigns the returned subtree to `left` or `right` and returns its own root. The wrapper finally assigns the top-level return to `root`. This pattern handles insertion into an empty whole tree and into an empty child uniformly.

Insertion into a sorted array often needs shifts after locating the position. A pointer-based BST changes a small number of links after following its search path. That is a useful difference, but neither big-O notation nor the number of links predicts absolute elapsed time. Allocation and locality can make a sorted array attractive for small or mostly static data.

### Deletion has three structural cases

Deleting a leaf replaces its parent’s link with empty. Deleting a node with one child promotes that child. Deleting a node with two children needs a replacement that preserves the ordering of both regions. In the successor method, choose the smallest key in the right subtree, use it at the current position, then remove that successor occurrence from the right subtree.

Why is the successor removable without another two-child case? It is the leftmost node in that subtree, so it has no left child. It may have a right child, and deletion must preserve that child. Removing only a leaf assumption would silently lose data. The [Princeton BST explanation](https://algs4.cs.princeton.edu/32bst/) and its [authored implementation](https://algs4.cs.princeton.edu/32bst/BST.java.html) show ordered operations and successor-based deletion.

Our implementations copy the successor’s integer payload into the target node. The object at the target position survives with a different value. A caller holding an alias to that object observes the change. A design promising stable entry identity needs a different transplant or handle contract. Root removal also changes the root reference in the zero- or one-child case; calling `delete(root, key)` and discarding its return does not update the owner’s root.

Garbage-collected languages add another distinction. Returning null from `deleteTree(node)` does not clear the caller’s variable or recursively destroy the reachable objects. Even `root = null` only drops that reference; another alias can retain the structure. Postorder is useful for explicit child-before-parent resource cleanup, but it does not force a garbage collection. [The Java GC documentation](https://docs.oracle.com/en/java/javase/27/gctuning/garbage-collector-implementation.html) explains reachability and reclamation. Deterministic external-resource release requires its own lifecycle protocol.

## Derive cost from height and required output

| Operation on these unbalanced BSTs | Time | Additional workspace, excluding output |
|---|---|---|
| Iterative search | `O(h + 1)` | `O(1)` |
| Recursive insertion or deletion | `O(h + 1)` | `O(h + 1)` |
| Minimum/maximum by an extreme path | `O(h + 1)` | `O(1)` if iterative |
| DFS traversal | `O(n)` | `O(h + 1)` |
| Level-order traversal | `O(n)` | `O(w)` for a nonempty tree |
| Global BST validation | `O(n)` | Depends on the traversal; recursive depth `O(h + 1)` |
| Return every key in order | `O(n)` | `O(n)` result plus traversal workspace |

Sorted insertion into a naive BST produces a chain and linear-height searches. A random-insertion analysis needs a stated random-order model, not an unsupported average over every application workload. Princeton’s analysis uses uniformly random insertion order to derive expected logarithmic comparison counts. Repeated updates and a particular deletion policy do not automatically preserve that distribution.

AVL and red-black structures maintain balance invariants to guarantee logarithmic height through changes; [[trees-advanced]] develops them. They do not make **all** operations logarithmic: outputting `n` keys still takes linear output work. A rotation is a local structural change that preserves inorder order; its balancing role depends on the chosen invariant. [Princeton’s balanced-tree chapter](https://algs4.cs.princeton.edu/33balanced/) gives the corresponding representation and bounds.

A range query can use order to skip irrelevant subtrees and report `k` keys in `O(h + k)` under a suitable traversal. Floor and ceiling each follow a search path while retaining a best candidate. Rank and selection can be accelerated by maintaining subtree sizes; updating those sizes then becomes part of insertion, deletion and rotation correctness. The simple `kth` implementation here performs an inorder walk, uses one-based ranks and may visit up to `n` nodes. It is not assigned a logarithmic bound without augmentation.

## Construction: identify what the traversals determine

With **distinct node labels**, preorder plus inorder uniquely determines an ordered binary tree when the sequences are consistent. The first preorder value is the root. Its position in inorder splits the remaining values into the left and right regions. Recursively apply the same argument to each region. Inorder plus postorder works similarly using the final postorder value as root.

Distinctness is essential. A root labeled one with a left child labeled one and a root labeled one with a right child labeled one have identical preorder and inorder value sequences. If labels repeat, supply unique node identities or additional structure; do not promise uniqueness from values alone. Preorder plus postorder is ambiguous even with distinct labels when a node has a single child, because those sequences do not identify the child’s side.

The Python `reconstruct` function validates matching distinct label sets and lengths, then uses an inorder-position map and half-open intervals. A shared preorder cursor avoids repeatedly slicing lists. A root position outside the current interval rejects inconsistent sequences rather than building an unrelated tree. Expected map work is linear under the hashing assumptions already discussed, with linear map storage and `O(h + 1)` recursive depth. A repeated linear search through inorder can turn a skewed reconstruction quadratic.

```python
from binary_trees import reconstruct, inorder, dfs, serialize

root = reconstruct([4, 2, 1, 3, 6], [1, 2, 3, 4, 6])
assert inorder(root) == [1, 2, 3, 4, 6]
assert dfs(root, "post") == [1, 3, 2, 6, 4]
assert serialize(root) == "4,2,1,#,#,3,#,#,6,#,#"
```

The reconstruction routine is a teaching algorithm for bounded trusted inputs. A highly skewed traversal can exceed recursive call capacity. A production input format also needs byte, node and depth budgets, stable identities if applicable, and an iterative or otherwise bounded implementation where required. The serializer/parser below demonstrates explicit limits rather than assuming that mathematically finite means operationally safe.

## Serialization must preserve missing children

Preorder **with null markers** records enough shape information for an arbitrary binary tree with integer payloads because each missing child position becomes an explicit token. With `#` for empty and commas between tokens, the pictured root four becomes `4,2,1,#,#,3,#,#,6,#,#`. A one-node tree becomes `value,#,#`, while an empty tree is `#`; the markers also distinguish a left-only child from a right-only child.

The token grammar, `Tree := # | Integer , Tree , Tree`, lets the parser consume exactly one tree before requiring end of input. Reject truncated child sequences, trailing tokens, empty tokens and noncanonical integers so that a valid prefix cannot silently hide ignored data. This example uses canonical signed decimal tokens with at most 19 digits; it is not a general object serializer or a format for arbitrary strings containing delimiters.

[The Python implementation](../examples/binary_trees.py) serializes iteratively and parses recursively with default node and depth budgets, as well as a character budget before tokenization. The caller can select budgets, but raising the depth setting beyond the runtime’s recursion capacity does not make recursion safe. For external untrusted input, keep the budget within the actual runtime limit or use an iterative parser and a byte-level transport limit. Tests cover malformed, extra, oversized and depth-limited inputs separately from successful round trips.

A serializer assumes a proper tree. Shared references require an identity/reference format if sharing must survive; cycles require explicit graph handling. Naively serializing a shared subtree twice changes identity semantics, and following a cycle can fail to terminate. These are format decisions that belong next to the data model, not hidden in a decoder implementation.

## Solve related problems by naming the returned state

For a height-balance check, compute child heights and return either a height or a failure signal. Each node combines two child results once. Recomputing every subtree’s height inside a separate balance traversal can take quadratic time on an unfortunate shape. Check the invariant at every node; equal heights at the root alone do not establish balance below it.

Inversion swaps left and right recursively. Applying it twice restores structure, making that a useful property check. Inverting a BST normally destroys its ascending-order invariant even though the result remains a binary tree. Comparing two trees similarly needs both payload equality and corresponding child structure. Finding a matching subtree combines that structural comparison with candidate-root search; repeated naive comparisons can cost more than a single traversal.

The lowest common ancestor problem is about **nodes**, not necessarily values. In a general tree, build parent relationships or combine recursive evidence, and specify what happens if one target is absent. The supplied identity-based Python function returns no answer unless both target objects are reachable. Two different nodes carrying the same value remain distinct. A BST can navigate to the split between two keys efficiently only under its ordering, membership and duplicate assumptions.

For maximum path sum, distinguish the value returned to the parent from the best complete path found so far. A parent can extend only one downward branch; a path whose highest node is current can join both child branches. With signed values, the all-negative case prevents initializing the best answer blindly to zero. This is a natural next problem for [[dp-patterns]], where the meaning of every returned field is more important than a memorized recursion template.

Right-side view can choose the last node at each BFS level, or the first node at each depth in a right-first DFS. Neither requires BST ordering. Recovering two swapped BST keys uses inorder violations under a specific “exactly two values swapped” premise; it is not a general repair for arbitrary invalid trees. These premise checks are part of the solution.

## Choose a representation for the required operations

A sorted array supports logarithmic binary search and compact ordered traversal. Insertion or deletion at arbitrary positions usually shifts entries. A balanced BST supports ordered mutation and navigation with logarithmic height, while a hash table usually favors equality lookup under different expected-cost assumptions. See [[hash-tables]] for key contracts and collision costs. None is an automatic winner without workload and memory constraints.

A heap is a tree with a parent-child priority invariant, not the BST’s whole-subtree ordering. It finds an extreme element efficiently but cannot use BST navigation for an arbitrary key. A complete heap shape also maps naturally into an array; a pointer-based BST need not have that shape. [[heaps-priority-queues]] develops those consequences.

Database B-trees and B+ trees use multiple keys and children per node, with layout choices tied to pages and ordered access. They should not be described as ordinary binary trees. File-system indexes and spatial structures also vary; a spatial partition tree does not necessarily use a single scalar BST order. Connect these topics through their invariants and access patterns, not a blanket claim that every engine or filesystem uses the same tree.

Trees are a useful starting point for [[graph-algorithms]] and [[dfs-bfs-patterns]]. General graphs need explicit policies for revisits, cycles and shared vertices. A reverse postorder relates to topological sorting only under the directed-acyclic assumptions and appropriate edge handling. Minimum spanning-tree algorithms produce a tree from a graph but solve a different optimization problem from traversing an existing tree.

## Practice with a testable question

Begin with height, same-tree comparison and inversion. Then implement iterative inorder and level order while tracing their pending containers. Add BST insertion, global validation and all three deletion cases. Finally reconstruct a tree and round-trip a serialization, making invalid-input behavior explicit. This order adds one new dependency at a time.

| Exercise family | Required reasoning | A revealing counterexample |
|---|---|---|
| Maximum depth and balance | Return a defined height unit and combine child state | A chain; a root whose equal-height children hide an imbalance |
| Search and insertion | Whole-subtree order and replaced root links | A non-BST with the target on the “wrong” side |
| BST validation | Inherited open bounds | Ten, right child fifteen, grandchild three |
| Deletion | Promote a child or remove the successor while preserving its child | Successor with a right child; deletion of the whole root |
| Construction | Distinct identities, consistent regions and cursor state | Duplicate labels; inconsistent preorder/inorder |
| Serialization | Shape markers, complete consumption and budgets | Left-only versus right-only; trailing tokens |
| LCA and rank | Target identity/membership; rank convention | Equal payloads on different nodes; an absent target |

These families cover the original practice route: maximum depth, inversion, same tree, subtree matching, BST search/insertion/validation, level order, reconstruction, LCA in both tree types, kth-smallest, right-side view, serialization, maximum path sum and swapped-key recovery. Problem-site difficulty labels are omitted because the learning dependency is more useful than a shifting label.

Run `python3 check_binary_trees.py` in the [examples directory](../examples/check_binary_trees.py). It executes Python models, complete Kotlin and Java modules, and the chapter snippets. The [verification receipt](../../../900-system/_audits/binary-tree-checks-2026-10-31.json) separates finite oracle cases, native conditions, repeated main assertions and source-only claims. Tests do not turn a finite experiment into an asymptotic proof.

Sedgewick and Wayne’s *Algorithms*, section 3.2, provides the linked BST analysis and authored Java implementation; section 3.3 continues into balancing. Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* develops search-tree invariants and proofs; Skiena’s *The Algorithm Design Manual* offers a practical selection perspective. Use the source’s stated edition and definitions when comparing chapter numbering or height conventions. Continue with [[trees-advanced]] after you can explain why the simple BST here preserves order but cannot promise logarithmic height.
