---
title: Persistent Data Structures and Versioned State
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
difficulty: expert
prerequisites:
  - "[[trees-binary]]"
  - "[[segment-tree]]"
  - "[[recursion-fundamentals]]"
  - "[[big-o-complexity]]"
teaches:
  - partial-full-and-confluent-persistence
  - immutable-path-copying-and-sharing
  - version-retention-and-history-navigation
  - persistent-arrays-and-range-folds
  - prefix-frequency-order-statistics
related:
  - "[[trees-advanced]]"
  - "[[tries]]"
  - "[[functional-programming]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/expert
reading_time: 39
---

# Persistent Data Structures and Versioned State

A persistent data structure keeps earlier states accessible when an update produces a new state. If two scenarios start from the same state, each can evolve without changing the other. This is useful for undo histories, speculative calculations and queries about past prefixes.

The word *persistent* describes access to versions, not survival after a process crash. An in-memory tree can be persistent without ever reaching disk. Conversely, saving one mutable array to disk does not make its earlier versions accessible. Durability, transaction isolation and versioned structure are different design questions.

Start with [[trees-binary]] and [[segment-tree]]. The central technique here is **path copying**: rebuild the nodes that lead to a changed leaf and reuse untouched subtrees by reference. Understanding which objects are shared is as important as calculating the new values.

## Which versions can an operation use?

| Model | Reads | Updates |
|---|---|---|
| Ephemeral | Current state | Changes the current state |
| Partial persistence | Retained earlier states and current state | Starts only from the newest state |
| Full persistence | Any retained state | Can branch from any retained state |
| Confluent persistence | Retained states | Also combines information from multiple versions |

Updating an old version creates a child version; it does not rewrite the old version. Confluence additionally needs an operation that defines how two states combine, including conflict semantics where appropriate. A list of roots alone supplies no merge policy.

Driscoll, Sarnak, Sleator and Tarjan’s [*Making Data Structures Persistent*](https://www.cs.cmu.edu/~sleator/papers/making-data-structures-persistent.pdf) develops partial and full persistence and transformation techniques under explicit structural assumptions. Its bounds distinguish an **elementary field-update step** from an entire search-tree operation. Calling every method “constant-space per update” discards that distinction.

The implementations below support full branching from retained roots. They also expose explicit root release in the generic teaching API: once released, a version is unavailable. That is a retention policy layered over the persistent representation, not a promise that every state remains forever.

## Path copying preserves values and object identity

For `[1,2,3,4]`, a sum tree has root total ten. Replacing index one with nine changes its leaf, the summary over `[0,2)`, and the root over `[0,4)`. The leaf at index zero and the entire `[2,4)` subtree are unchanged, so both roots point to the same old objects there.

```mermaid
flowchart TB
    V0["Version 0 root: [0,4), sum 10"] --> O["Old [0,2), sum 3"]
    V0 --> S["Shared [2,4), sum 7; leaves 3 and 4"]
    V1["Version 1 root: [0,4), sum 17"] --> N["New [0,2), sum 10"]
    V1 --> S
    O --> A["Shared index 0: value 1"]
    O --> B["Old index 1: value 2"]
    N --> A
    N --> C["New index 1: value 9"]
```

This four-element example allocates three new nodes and shares four of the original seven. The compressed diagram draws the shared right subtree as one box, but that box represents three objects. In an eight-element complete tree, changing one leaf allocates four nodes and shares eleven of the fifteen old nodes. The companion checks count **object identities**, not equal aggregate values.

The argument generalizes to a tree of height `h`: a point update copies `O(h)` nodes when each copied node has bounded-size fields and the operation changes one root-to-leaf path. For this balanced array decomposition, `h=O(log n)`. An unbalanced BST can have linear height, and an update that repairs many fields or touches several paths needs its own analysis. Persistence does not automatically balance a search tree.

Mutating a shared node would corrupt every version that reaches it. Replacing only the root while mutating descendants is therefore insufficient. The [Kotlin module](../examples/PersistentAlgorithms.kt) uses immutable node fields, the [Java implementation](../examples/PersistentJava.java) uses final fields, and the [Python model](../examples/persistent_models.py) uses frozen nodes. Their mutable root registries are deliberately separate from those nodes.

## A versioned array and a versioned range fold share one skeleton

Each leaf stores an array value. Internal nodes combine their children’s summaries in order. A point lookup follows an index to a leaf; replacement copies that path; a range fold follows the same decomposition as an ordinary segment tree. The public interface validates version handles, point indices and half-open ranges `[left,right)` before operating.

The generic range fold requires an associative operation and a two-sided identity for empty or disjoint pieces. Concatenation with the empty string preserves order. Exact sum uses zero. An array view can simply retrieve leaves and traverse them without depending on a useful aggregate. Legitimate nullable values must remain distinguishable from missing child pointers; the Kotlin implementation returns a leaf’s typed aggregate without applying `!!` to its payload.

```kotlin
import persistents.PersistentTree
import java.math.BigInteger

fun main() {
    val tree = PersistentTree(listOf(1, 2, 3, 4).map { BigInteger.valueOf(it.toLong()) }, BigInteger.ZERO) { a, b -> a + b }
    val first = tree.set(0, 1, BigInteger.valueOf(9))
    val branch = tree.set(0, 3, BigInteger.valueOf(-4))
    check(tree.fold(0, 0, 4) == BigInteger.TEN)
    check(tree.fold(first, 0, 4) == BigInteger.valueOf(17))
    check(tree.fold(branch, 0, 4) == BigInteger.valueOf(2))
    check(tree.toList(0) == listOf(1, 2, 3, 4).map { BigInteger.valueOf(it.toLong()) })
}
```

The two updates above start from version zero, so the second update does not inherit the first. Version IDs are append-only handles, not timestamps with meaningful arithmetic ancestry. Even setting an existing value to itself creates a registered version in this implementation. Reusing an unchanged node or returning the same handle could be another valid policy, but callers would need that policy documented.

An empty initial sequence has a live empty root, permits the empty sum and traversal, and rejects point access or replacement. A released root is different from a live empty root. Invalid updates append no version. Input sequences are copied during construction; a later source-array edit cannot change stored scalar leaves.

### State the resource being counted

For scalar summaries, initial construction allocates `2n-1` nodes when `n>0`, and takes linear work. Each point replacement allocates `O(log(n+1))` nodes, while a range fold or point lookup takes logarithmic work. Selecting a root from an indexed registry takes constant work; reading an arbitrary array element through that root does not.

Keeping `m` new versions uses `O(n + m log(n+1) + m)` storage including their root handles. Empty construction and singleton trees explain the `+1` conventions. Recursive range queries use logarithmic call-stack space even though they allocate no persistent nodes. An iterative leaf traversal emits the entire array in linear time; calling logarithmic `get` once per element instead costs `O(n log n)`.

These are node and operation counts. Large `BigInteger` sums and growing concatenated strings add payload and arithmetic costs. Kotlin examples use exact `BigInteger` sums; Python integers are exact. The primitive Java version restricts leaves and replacements to `int`, whose sums across an `int`-sized array fit `long`. Extending it to arbitrary `long` leaves would require a new bound or overflow policy.

## Undo and redo need a history cursor

The tree answers “what state does this handle denote?” An editor additionally asks “where am I on the currently selected history path?” Keep those responsibilities separate. A history list stores visited handles, and a cursor selects one position. Undo decrements the cursor; redo increments it if a later entry exists.

```mermaid
flowchart LR
    V0["Handle 0: initial"] --> V1["Handle 1: first edit"]
    V1 --> V2["Handle 2: second edit"]
    V1 --> V3["Handle 3: edit after undo"]
    V2 --> D["Discarded redo path in this UI policy"]
    V3 --> H["Selected history: handles 0, 1, 3; cursor 2"]
```

After undoing from handle two to handle one, a new edit can create handle three. Its history predecessor is handle one, **not** handle two. Code that searches for `newVersion-1` when trimming history can delete the wrong entries or empty the history completely.

```kotlin
import persistents.UndoArray

fun main() {
    val editor = UndoArray(listOf(0, 0))
    editor.set(0, 1)
    editor.set(1, 2)
    check(editor.undo())
    editor.set(1, 9)
    check(editor.values() == listOf(1, 9))
    check(!editor.redo())
    check(editor.undo() && editor.values() == listOf(1, 0))
    check(editor.undo() && editor.values() == listOf(0, 0))
    check(editor.redo() && editor.values() == listOf(1, 0))
}
```

This editor chooses the familiar policy that a new edit discards its redo suffix. Its private tree releases the discarded root handles after a successful edit, while shared nodes needed by retained states remain reachable. A branching editor could keep several named futures instead. Invalid edits leave both cursor and redo path intact.

Releasing a root removes one strong entry point; it does not instantly reclaim every node once reachable from it. Other roots, iterators or application references can still own those nodes. Keeping an unbounded root list necessarily retains history, even if the visible UI history becomes shorter.

## Prefix frequency versions answer kth-in-range queries

For a fixed input sequence, build a frequency tree over **compressed values**, not original positions. Root `r` records the first `r` input elements. To answer a query over `[left,right)`, subtract corresponding counts in roots `right` and `left`. This conceptual difference is a histogram of exactly that subarray, with duplicates counted separately.

At each value-domain node, subtract the two left-child counts. If the requested one-based rank is no larger than this count, descend left in both roots. Otherwise subtract that count from the rank and descend right. Once a value-domain leaf is reached, decode its compressed coordinate.

```kotlin
import persistents.KthSmallest

fun main() {
    val queries = KthSmallest(intArrayOf(3, 1, 4, 1, 5))
    check(queries.query(1, 4, 1) == 1)
    check(queries.query(1, 4, 2) == 1)
    check(queries.query(1, 4, 3) == 4)
}
```

The API rejects empty ranges and ranks outside `1..right-left`. Empty input can be constructed, but has no valid rank query. Prefix insertions keep counts nonnegative and ordered by containment, which makes every subarray count difference nonnegative. Arbitrary unrelated branch roots do not provide that guarantee: subtracting any two persistent states does not automatically yield a valid distribution.

With `sigma` distinct values, compression costs sorting work and construction takes `O(n log(sigma+1))` node work after the zero frequency tree. A query takes `O(log(sigma+1))` work. The [authored persistent-segment-tree explanation](https://cp-algorithms.com/data_structures/segment_tree.html) develops both path copying and prefix-histogram selection. Smaller-after-self, reverse-pair and insertion-cost tasks can reuse related counting ideas, but each needs its own inequality boundaries and numeric domain; ordinary [[fenwick-tree]] counting may be simpler when historical roots are unnecessary.

## Column-prefix versions form a static 2D sum index

Another application accumulates columns of a fixed matrix. Root zero represents zero row totals; root `c` represents the sum of columns `[0,c)` at every row position. A rectangle `[top,bottom) × [left,right)` is the row-range sum in root `right` minus the same sum in root `left`.

```python
from persistent_models import Persistent2DSum

matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
index = Persistent2DSum(matrix)
assert index.query(0, 1, 3, 3) == 33
assert index.query(1, 0, 3, 2) == 24
```

The supplied Kotlin version converts matrix `Long` values to `BigInteger` before accumulating. It never narrows a running sum back to `Int`. Empty dimensions and empty rectangles are valid; ragged matrices and invalid endpoints are rejected. The matrix is consumed into immutable summaries, so later external edits do not update the index.

This is a **static preprocessed matrix**, even though later rectangle queries can arrive in any order. The column roots do not provide efficient arbitrary online matrix updates. The straightforward construction performs one point replacement per matrix cell and costs `O(RC log(R+1))` node work plus initial storage. The teaching registry retains intermediate roots too; a production design can discard those that no query needs. Ordinary 2D prefix sums use less storage and constant query work for the same static sum workload. The persistent version demonstrates historical prefixes and generalizes toward sweep-based spatial indexes rather than winning that baseline automatically.

## Fat nodes store changes instead of copying paths

A fat node records field values with version information. In a linear partial-persistence history, a read can find the latest field change at or before the requested version. An ordered searchable change history adds logarithmic lookup overhead; appending one field-change record uses constant additional record space. An entire operation may change many fields, so its total cost is not necessarily constant.

For branching full persistence, a timestamp order alone is insufficient. Suppose versions one and two both branch from zero. Version one changes field `A`; version two changes only `B`. Reading `A` in version two must return its value from zero, even though version one’s timestamp is smaller. Correct version ancestry must be represented and consulted, or another persistence transformation must handle it.

The DSST paper also develops bounded-in-degree node-copying transformations with more sophisticated amortized guarantees. These are different from the simple immutable root-to-leaf copying shown here. A wide tree, multiple incoming references, parent pointers, balancing repairs and version branching all affect which transformation applies. Avoid transferring one theorem’s assumptions to a different representation.

## Immutability helps concurrency but does not supply a publication protocol

Readers of a fully constructed immutable node graph can share it without racing to mutate those nodes. The root registry, current-root pointer and retained-history policy may still be mutable. Concurrent writers need a way to publish a root, resolve competing updates and coordinate reclamation. Two individually correct new roots do not decide which one becomes the application’s current state.

Java’s [final-field semantics](https://docs.oracle.com/javase/specs/jls/se27/html/jls-17.html#jls-17.5) explain the guarantees for correctly constructed immutable objects. They do not make an ordinary mutable list of version handles safe for concurrent access. The companion registries are single-owner teaching APIs, and their tests make no concurrent-publication claim.

Payloads matter too. A node with a `val` reference to a mutable list can still expose changing contents. Copying the outer input list does not freeze nested objects. Use immutable values, ownership rules or deliberate deep copies where the application needs stable deep snapshots.

### Reclamation follows reachability

On a tracing JVM collector, an unreachable reference cycle is not automatically a leak; [the GC description](https://docs.oracle.com/en/java/javase/27/gctuning/garbage-collector-implementation.html) defines garbage through reachability from live objects. Python’s [cyclic collector](https://docs.python.org/3/library/gc.html) supplements reference counting. Parent pointers can still complicate persistent ownership: one shared child cannot carry one mutable parent pointer that is correct for several version paths.

Replacing retained roots with [weak references](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/ref/WeakReference.html) is not a transparent optimization. Weak roots can disappear when no strong owner retains them, so promised historical reads may fail. Prefer a clear policy: retain named checkpoints, bound undo history, explicitly release versions, or use an appropriate ownership/reclamation scheme. No example here claims deterministic collection timing or a measured cache-miss ratio.

## Connections to languages and systems

Persistent collections implement immutability efficiently through sharing, but their exact shapes differ. A cons list prepends one immutable cell in constant time; its old tail remains shared. A balanced tree copies a logarithmic path. A wide persistent vector or hash trie reduces height, while hash collisions and payload costs still need analysis. Wider branching is compatible with path copying rather than an alternative to it.

[Clojure’s collection documentation](https://clojure.org/reference/data_structures) describes persistent manipulation and vector access in `log32 N` hops. That is not a blanket worst-case constant-time guarantee for every collection or arbitrary colliding keys. Its [transient API](https://clojure.org/reference/transients) provides a controlled building phase with single-path use and ownership constraints; intermediate transient states are not persistent snapshots.

Bagwell’s [*Ideal Hash Trees*](https://infoscience.epfl.ch/record/64398/files/idealhashtrees.pdf) develops array-mapped hash tries and their cost model. Chris Okasaki’s [1996 dissertation, *Purely Functional Data Structures*](https://www.cs.cmu.edu/~rwh/students/okasaki.pdf), studies functional lists, queues, heaps and the interaction between laziness, amortization and persistent reuse; it underlies the later book of the same name. Its abstract explicitly warns that ordinary ephemeral amortization arguments can break when old versions are reused. “Functional” is not another persistence level that grants constant amortized costs to every operation.

[Redux’s immutable-update guidance](https://redux.js.org/usage/structuring-reducers/immutable-update-patterns) explains copying every changed nesting level. [Immer](https://immerjs.github.io/immer/) offers draft-based updates and structural sharing of unchanged parts. Ordinary JavaScript objects and arrays are not automatically HAMTs, and a state-management API does not retain unlimited time-travel history without a history mechanism.

[Git’s object model](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) stores content-addressed blobs and trees, with commits identifying snapshots and parents. Unchanged objects can be reused across snapshots. The commit-history graph and a snapshot’s directory tree are distinct structures, and a Git merge requires application-specific combination semantics; it is not a generic persistent-tree operation or merely a patch chain.

[PostgreSQL’s MVCC overview](https://www.postgresql.org/docs/current/mvcc-intro.html) connects historical visibility to transaction snapshots. That is a useful conceptual connection, not an identical implementation to path-copied segment trees. Visibility rules, transaction conflicts, locks, vacuum/reclamation and crash recovery remain database concerns. “Readers do not block writers” in the ordinary MVCC visibility discussion does not mean PostgreSQL has no locking conflicts of any kind.

## Verify versions rather than only the newest answer

Run `python3 check_persistent.py` in the [examples directory](../examples/check_persistent.py). The [verification receipt](../../../900-system/_audits/persistent-checks-2026-10-31.json) records executable modules, native language checks, chapter snippets and inspected diagrams separately.

Maintain an independent fully copied array for each generated version. After every update from an older root, compare all retained versions and small ranges, not just the newest sum. Check that untouched subtrees share identities, changed ancestors are new, and releasing one handle leaves other branches usable. Include empty structures, nullable leaves, extreme sums, invalid handles and mutation of the original input.

For undo/redo, compare all small action histories with a plain list of snapshots plus a cursor. Include an edit after undo and an invalid edit while redo is available. For kth-in-range, compare every valid rank with a sorted subarray, including duplicates. For 2D queries, compare every small rectangle with a direct nested sum. These references expose defects while the sharing and count-difference invariants explain the construction beyond the sampled inputs.

Continue with [[divide-and-conquer]] to connect tree decompositions to wider algorithm design, and return to [[cs-fundamentals-overview]] for the remaining learning path.
