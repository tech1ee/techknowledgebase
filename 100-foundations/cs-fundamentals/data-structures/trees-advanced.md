---
title: "Balanced Search Trees: AVL and Red-Black"
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
difficulty: advanced
prerequisites:
  - "[[trees-binary]]"
  - "[[big-o-complexity]]"
related:
  - "[[hash-tables]]"
  - "[[database-design-optimization]]"
  - "[[segment-tree]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/advanced
reading_time: 40
---

# Balanced Search Trees: AVL and Red-Black

A binary search tree preserves order but does not control the length of a search path. Insert increasing keys into the naive tree from [[trees-binary]] and it becomes a chain. Balancing adds a second invariant: updates must preserve both search order and a shape constraint that keeps height logarithmic.

AVL trees constrain subtree heights directly. Red-black trees encode a balance condition through colors and equal black counts. Both support logarithmic-height search, insertion and deletion when their respective algorithms maintain those invariants. Neither makes a full traversal logarithmic, nor determines a universal winner for every workload. This chapter explains the proofs, repairs and implementation boundaries before comparing practical choices.

## Rotations change shape while preserving order

Consider a subtree rooted at `y`, with left child `x`. Let `A` be `x`’s left subtree, `B` its right subtree and `C` `y`’s right subtree. The BST invariant gives the sequence `A < x < B < y < C`. A right rotation makes `x` the new root, puts `y` on its right, and transfers `B` to `y`’s left. That same inorder sequence survives.

```mermaid
block-beta
    columns 2
    block:Before
      columns 5
      BT["Before right rotation"]:5
      space:2 Y["y"] space:2
      space X["x"] space C["C"] space
      A["A"] space B["B"] space:2
      Y --> X
      Y --> C
      X --> A
      X --> B
    end
    block:After
      columns 5
      AT["After right rotation"]:5
      space:2 XX["x"] space:2
      space AA["A"] space YY["y"] space
      space:2 BB["B: transferred"] space CC["C"]
      XX --> AA
      XX --> YY
      YY --> BB
      YY --> CC
    end
```

A rotation changes a constant number of links. It does not sort the keys again or move every node in the affected subtrees. Its caller must reconnect the new subtree root to the parent, including the whole-tree root when necessary. A parent-linked implementation must repair parent links as well. An augmented implementation must update cached metadata in dependency order: the old root first, then the new root whose metadata depends on it.

The middle subtree `B` is the most revealing test. An implementation that simply links `x.right = y` without first preserving `x.right` loses `B`. A tiny three-key picture hides that bug because `B` is empty there. The model tests therefore rotate a tree with a nonempty middle region and compare the complete inorder sequence before and after.

A left rotation is the mirror operation. A double rotation composes two single rotations; it is not an unrelated primitive. The chosen invariant and the state of the affected children determine whether a rotation is needed, because an asymmetric-looking tree can already satisfy its balance rules while a superficially symmetric root hides a violation farther down.

## AVL: maintain a local height condition everywhere

For every node, AVL requires `abs(height(left) - height(right)) <= 1`. Define the balance factor as left height minus right height. This implementation uses **node-count heights**: empty zero, leaf one. The preceding chapter used edge heights; the balance difference is unchanged because shifting both child heights by the same constant cancels.

The condition applies at every node, not only the root. A root whose children have equal heights can still contain an invalid descendant. A validator should independently recompute child heights, compare their difference and check every cached height. Trusting the cached values while validating them defeats the point.

### Derive the height bound with a consistent index

For the proof, use **edge height** `h` and let `N(h)` be the minimum number of nodes in an AVL tree of that height. Set `N(-1) = 0` and `N(0) = 1`. The sparsest tree of height `h >= 1` has child heights `h - 1` and `h - 2`, so

$$
N(h)=1+N(h-1)+N(h-2).
$$

With Fibonacci numbers `F₀ = 0` and `F₁ = 1`, this yields `N(h) = F(h+3) - 1`. The first values for heights minus one through four are `0, 1, 2, 4, 7, 12`. Writing `F(h+2) - 1` with these same bases is an indexing error: it predicts zero nodes for a leaf.

Fibonacci numbers grow exponentially with the golden ratio `φ`, so height grows as `logφ(n)` plus a constant, or approximately `1.44042 log₂(n)` plus a convention-dependent additive term. This is an asymptotic leading coefficient, not an exact finite bound obtained by dropping the additive term. [The executable models](../examples/balanced_tree_models.py) check the recurrence and enumerate small tree shapes. The recurrence argument supplies the general reasoning; finite enumeration illustrates it.

### Choose the repair from child balance

Insertion first follows the ordinary BST path. As recursive calls return, update each affected height and check its balance factor. When a node is too left-heavy, inspect the left child; when too right-heavy, inspect the right child.

| Imbalance | Child condition with left-minus-right factors | Repair |
|---|---|---|
| Left-left | Node factor above one; left-child factor nonnegative | Right rotation |
| Left-right | Node factor above one; left-child factor negative | Left rotation at child, then right at node |
| Right-right | Node factor below minus one; right-child factor nonpositive | Left rotation |
| Right-left | Node factor below minus one; right-child factor positive | Right rotation at child, then left at node |

The names describe the heavy path, not the direction of the final rotation. Inserting `[30, 20, 10]` produces a left-left case repaired by a right rotation; `[30, 10, 20]` needs the two-step left-right repair. The mirrored sequences test the other two cases. After each repair, inorder remains `[10, 20, 30]` and the new root is twenty.

For ordinary AVL insertion, repairing the first unbalanced ancestor with one or two single rotations restores that subtree’s previous height, so no further structural repair is needed above it. The search and metadata updates still take logarithmic time. A recursive implementation may continue checking ancestors; that does not imply logarithmically many insertion rotations.

### Deletion can propagate a height decrease

Deletion uses the BST cases from [[trees-binary]]: remove a leaf, promote a sole child, or replace a two-child key with its successor and delete that successor occurrence. Then update heights and rebalance on the return path. A repaired subtree may now be shorter, so another ancestor can need repair. Standard AVL deletion can require logarithmically many rotations in the worst case.

The zero child-balance case matters after deletion. For example, insert `[4, 2, 5, 1, 3]`, then delete five. Node four becomes left-heavy while child two has balance factor zero. A single right rotation is appropriate; using only strict positive/negative child tests can miss this case. The table therefore includes `>= 0` and `<= 0`.

```kotlin
import balancedtrees.AVLTree

fun main() {
    val tree = AVLTree()
    for (key in listOf(4, 2, 5, 1, 3)) tree.insert(key)
    tree.delete(5)
    check(tree.values() == listOf(1, 2, 3, 4))
    check(tree.root?.key == 2)
    tree.validate()
}
```

[AVLTree.kt](../examples/AVLTree.kt) contains complete strict-integer-set insertion, deletion, traversal and validation. Duplicates leave the set unchanged; deleting an absent key is harmless. A root-return pattern reconnects every repaired subtree. [Princeton’s authored AVL implementation](https://algs4.cs.princeton.edu/99misc/AVLTreeST.java.html) is a fuller symbol-table reference, including ordered operations and metadata. Read its value/null conventions separately rather than assuming they match every map API.

## Red-black: equal black counts constrain path length

Use the following conventional red-black conditions:

1. Each internal node is red or black, and the whole-tree root is black.
2. Missing child positions count as black NIL leaves.
3. A red internal node has no red child.
4. Every path from a node to a descendant NIL has the same number of black nodes under a consistent counting convention.

The root-normalization rule is convenient because changing a red root to black adds the same black contribution to every path. A NIL leaf is not an ordinary data-bearing leaf. In the supplied code, null represents NIL and is treated as black; the implementation needs no separate sentinel object for missing children.

To make the proof and validator agree, let `b` count black **internal** nodes on a root-to-null path, including the root if it is black and excluding null. Equal path counts and the absence of adjacent red nodes bound the number of internal nodes on any path by `2b` when the root is black. A subtree with black count `b` contains at least `2^b - 1` internal nodes, by induction over its two child regions. Therefore `b <= log₂(n + 1)` and height is `O(log n)`; the familiar safe bound is `h <= 2 log₂(n + 1)`.

This does not require an actual shortest path to contain only black nodes or an actual longest path to alternate perfectly. Those are extremal possibilities used to bound lengths, not observations true of every valid tree. The finite colored-shape tests enumerate small valid layouts and check their black counts and height bounds independently of the mutable implementation.

### Compress red links to see a multiway tree

Interpret a red link as joining a child’s key to its black parent’s multi-key node. A black node alone encodes a 2-node with one key. One red child produces a 3-node with two keys, and two red children produce a 4-node with three keys. Inorder order determines the regions between those keys. Equal black counts become equal depth in the compressed multiway tree.

```mermaid
block-beta
    columns 2
    block:Binary
      columns 5
      BT["Binary encoding"]:5
      space:2 R["20: black"] space:2
      space L["10: red"] space C["C: above 20"] space
      A["A: below 10"] space B["B: between 10 and 20"] space:2
      R --> L
      R --> C
      L --> A
      L --> B
    end
    block:Compressed
      columns 5
      CT["Compressed multi-key node"]:5
      space:2 K["10 | 20"] space:2
      AA["A: below 10"] space BB["B: between 10 and 20"] space CC["C: above 20"]
      K --> AA
      K --> BB
      K --> CC
    end
```

This is a representation relationship under the stated invariants, not a claim that a red-black node is physically a database page. The general conventional representation can encode 2-3-4 nodes. [Princeton’s presentation](https://algs4.cs.princeton.edu/33balanced/) develops a **left-leaning** representation of 2-3 trees with additional restrictions. Distinguish that variant before copying its repair rules into conventional parent-linked code.

## Conventional red-black insertion repairs one possible defect

Insert a new distinct key at a BST leaf position and initially color it red. Replacing a null position with a red node preserves black counts on the new paths. If the parent is black, the insertion is already valid apart from possible root normalization. A red parent creates a red-red adjacency to repair.

The **uncle** is the parent’s sibling. For a red parent, a valid pre-insertion tree gives a grandparent to reason about. The following cases describe a left-side parent; the right-side cases mirror them.

| Situation | Action | Why it helps |
|---|---|---|
| Uncle red | Make parent and uncle black; grandparent red; continue from grandparent | Preserve the total black contribution while moving a possible red-red defect upward |
| Uncle black or NIL, inserted path bends inward | Rotate at the parent | Convert the shape to the outward case |
| Uncle black or NIL, outward path | Rotate at grandparent and exchange the relevant colors | Restore local black counts and separate the red pair |

For `[10, 20, 30]`, the mirrored outward case makes twenty the black root with red children ten and thirty. Insert fifteen next: parent ten and uncle thirty are red, so recoloring makes them black and briefly makes twenty red before root normalization. Inserting twenty-five then attaches beneath black thirty without a red-parent defect. The native fixture validates ordering, parent links, root color, red adjacency and every black count after each step.

```kotlin
import balancedtrees.RedBlackTree

fun main() {
    val tree = RedBlackTree()
    for (key in listOf(10, 20, 30, 15, 25)) {
        tree.insert(key)
        tree.validate()
    }
    check(tree.values() == listOf(10, 15, 20, 25, 30))
    check(tree.root?.key == 20)
}
```

[RedBlackTree.kt](../examples/RedBlackTree.kt) implements this conventional insertion algorithm, not red-black deletion. Its nodes use identity equality. A Kotlin `data class` whose fields include children and parent can recursively compare a cyclic object graph when structural equality is invoked; plain node identity is the appropriate relationship for link repair here. Parent fields are useful for this upward fix-up, but not mathematically mandatory: recursive variants or explicit ancestor stacks supply the path differently.

The validator checks parent-child consistency, strict global key bounds, absence of repeated node identities, a black root, no red-red adjacency and equal child black counts. A sorted output alone cannot certify those properties. Tests deliberately corrupt a parent link or the root color to confirm that the checker rejects a tree whose keys can still appear ordered.

### Rotation ceilings belong to a specific algorithm

The conventional bottom-up red-black algorithms commonly taught with parent links use at most two insertion rotations and at most three deletion rotations. [Linux’s rbtree documentation](https://docs.kernel.org/core-api/rbtree.html) states those ceilings for its discussion. They do not make an update constant time: search, recoloring and ancestor processing can still take logarithmic work. The supplied insertion fixture tests correctness but does not instrument or claim to measure those rotation maxima.

Deletion requires its own fix-up when removing a black contribution from one path. A red replacement can sometimes be recolored; otherwise a sibling’s color and the colors of its near and far children determine rotations, recoloring or upward propagation. This is not handled by reusing insertion fix-up. For executable full deletion in a different variant, [Princeton’s RedBlackBST source](https://algs4.cs.princeton.edu/33balanced/RedBlackBST.java.html) supplies a left-leaning implementation with `moveRedLeft`, `moveRedRight` and balancing helpers. Its source was read here; this chapter’s native code does not execute that deletion implementation.

Left-leaning repair rules, conventional parent-linked rules and their rotation counts are not interchangeable. In the linked 2-3 variant, right-leaning red links are corrected and color flips split temporary multi-key configurations. Recursive methods return repaired roots, so the node type does not need a parent field. A compact insertion routine is useful evidence that parent pointers are optional, not proof that every operation is equally short or that deletion can be omitted from a production container.

## Compare costs without inventing a benchmark

| Property | AVL | Conventional red-black |
|---|---|---|
| Maintained balance evidence | Child heights or balance factors | Color and equal black counts |
| Worst-case height | About `1.44042 log₂(n)` plus a constant | At most `2 log₂(n + 1)` under the usual bound |
| Basic ordered search/update | Logarithmic with a correct implementation | Logarithmic with a correct implementation |
| Insertion structural repair | At most two single rotations in the standard algorithm | At most two in the conventional algorithm |
| Deletion structural repair | Can propagate through logarithmically many ancestors | At most three rotations in the conventional algorithm, with potentially logarithmic other work |
| Complete ordered output | Linear output work | Linear output work |

A tighter worst-height bound does not establish faster lookup for every realized tree or workload. Comparison cost, allocation, cache behavior, key size, pointer layout and the distribution of accesses affect measured results. Nor does a smaller rotation ceiling by itself establish greater throughput: recoloring and metadata work also matter. Treat “AVL for reads, red-black for writes” as a hypothesis to test for a concrete workload, not a universal selection rule.

Space comparisons also need an actual layout. AVL can store a small balance factor instead of a full height. Red-black can encode color compactly and can omit parent pointers in a recursive design. Object headers, alignment, child links and allocator overhead can dominate a one-bit-versus-integer comparison. The teaching nodes expose mutable fields for inspection and deliberate corruption tests; they do not provide production encapsulation or stable-handle guarantees.

For a read-only set, a sorted array may avoid pointer overhead altogether. For equality lookup, a suitable hash table offers different expected costs. For ordered ranges and predecessor/successor operations, a balanced search tree provides useful structure. Maintaining subtree counts adds rank/select support, but every update and rotation must preserve that augmentation. Cached counts are part of correctness, not a free consequence of balancing.

## Verify platform claims against the actual contract

The current [Java TreeMap API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/TreeMap.html) explicitly describes a red-black-based navigable map and logarithmic `containsKey`, `get`, `put` and `remove`. That does not turn a range view’s full iteration into logarithmic output time. Comparator consistency and null policy still follow the map’s own contract, as discussed in [[hash-tables]]. The examples here do not execute Java 27 internals.

The [C++ associative-container requirements](https://eel.is/c++draft/associative.reqmts) specify ordering, behavior and operation-specific complexity, rather than mandating a red-black representation. Even the complexity summary needs care: erasing by an already known iterator has an amortized constant requirement, while key lookup and key-based removal have different bounds. Do not replace this contract with “every `std::map` operation is logarithmic” or assume that standard text promises one particular implementation.

Linux supplies an intrusive rbtree API: a node is embedded in the caller’s object, and comparison and locking policy belong to the user of the structure. Its older rbtree document lists historical subsystem examples. Current [process-address-space documentation](https://docs.kernel.org/mm/process_addrs.html) instead describes VMAs through a maple tree, and the [retrieved current `mm_struct` source](https://raw.githubusercontent.com/torvalds/linux/master/include/linux/mm_types.h) contains `struct maple_tree mm_mt`. The [Maple Tree documentation](https://docs.kernel.org/core-api/maple_tree.html) explains a B-tree-style structure optimized for nonoverlapping ranges. This conflict illustrates why a general overview’s examples cannot certify current subsystem architecture.

Similarly, [the EEVDF scheduler documentation](https://docs.kernel.org/scheduler/sched-eevdf.html) describes a transition away from earlier CFS behavior and selection by eligibility and virtual deadline. “Always run the leftmost minimum-vruntime CFS node” is not an adequate current scheduler explanation. Keep the data structure, augmentation and scheduling policy separate, and check the target kernel version before turning an old example into deployment advice.

## Connect balancing to multiway indexes and range structures

For a B-tree specified by minimum degree `t`, the common convention gives nonroot nodes between `t - 1` and `2t - 1` keys, with one more child than keys for internal nodes; the root has exceptions. Other sources parameterize by a maximum branching factor instead. State the convention before quoting a height or occupancy formula. A “between `t` and `2t` keys” rule would mix these definitions under the minimum-degree convention.

B-trees use larger branching factors and node layouts suited to block transfers. [Pat Morin’s Open Data Structures treatment](https://opendatastructures.org/ods-java/14_2_B_Trees.html) analyzes them in an external-memory model. Its formulas are typeset partly as images in the retrieved HTML, so do not infer a different parameter definition from missing extracted symbols. The compressed red-black picture helps with multi-key ordering and splitting, but does not certify the I/O cost or page layout of a database index. Continue through [[database-design-optimization]] for those choices.

A segment tree partitions an index domain to summarize intervals; it is not an ordinary search tree whose keys are rearranged by AVL rotations. [[segment-tree]] and [[dp-patterns]] reuse recursive combination and metadata reasoning under different invariants. Likewise, [[graphs]] and LCA problems can use tree structure without requiring an AVL or red-black representation. Kruskal’s connectivity step usually concerns disjoint sets, not a requirement to maintain an AVL tree.

For a historical route, AVL refers to Adelson-Velsky and Landis, while Guibas and Sedgewick’s *A Dichromatic Framework for Balanced Trees* connects balancing schemes through a common representation. The [retrieved bibliographic record](https://api.crossref.org/works/10.1109/SFCS.1978.3) verifies that paper’s title and authors; its full text was not retrieved for this review. Cormen, Leiserson, Rivest and Stein’s *Introduction to Algorithms* provides the conventional red-black treatment; Sedgewick and Wayne’s *Algorithms* provides the linked left-leaning implementation. Variant and edition matter when comparing cases or theorem numbering.

## Practice the invariant, then the repair

Run `python3 check_balanced_trees.py` in the [examples directory](../examples/check_balanced_trees.py). The checks combine independent small-shape models with actual Kotlin implementations. The [verification receipt](../../../900-system/_audits/balanced-tree-checks-2026-10-31.json) records exact versions, hashes, source scope and inspected diagrams.

Start by rotating a tree with a nonempty transferred middle subtree, then prove inorder preservation. For AVL, trace all four insertion shapes and the zero-child-factor deletion example before adding long update sequences. For red-black insertion, identify the parent, uncle and grandparent after each recoloring or rotation; validate every intermediate **completed insertion**, rather than requiring every transient repair state to satisfy the final invariants.

An ordered-list oracle checks set contents independently of shape. A second checker must recompute heights or black counts, verify ancestor bounds and inspect parent links where present. The native tests do both, including sorted and reversed workloads, all small insertion permutations and bounded mixed AVL updates. Those samples expose many defects but do not replace the height proofs or establish production readiness.

To extend the exercise, add a subtree-size field and rank query, then deliberately omit one rotation update to see which invariant catches it. Merging two trees can instead begin by merging their sorted traversals and building a balanced shape, with explicit ownership and duplicate policies. These exercises connect the mechanism to a useful operation while keeping the evidence for correctness visible.
