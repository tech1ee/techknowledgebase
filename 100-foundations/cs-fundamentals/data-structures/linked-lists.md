---
title: "Linked lists: node identity, invariants and safe relinking"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
cs-foundations:
  - pointers-and-references
  - dynamic-memory-allocation
  - sequential-access
  - cache-locality
  - space-time-tradeoff
  - recursion-data-structures
prerequisites:
  - "[[big-o-complexity]]"
  - "[[arrays-strings]]"
teaches:
  - nodes-and-pointers
  - singly-linked-list
  - doubly-linked-list
  - circular-linked-list
  - fast-slow-pointers
  - in-place-reversal
unlocks:
  - "[[stacks-queues]]"
  - "[[trees-binary]]"
  - "[[graphs]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/beginner
  - interview
related:
  - "[[stacks-queues]]"
  - "[[trees-binary]]"
  - "[[graphs]]"
reading_time: 38
difficulty: 3
---

# Linked lists: node identity, invariants and safe relinking

A linked list stores a sequence through relationships between nodes. Each node contains a value and a link to the next node; the list's head identifies where traversal starts. To reach the fifth node from the head, follow four links. Knowing an integer position is therefore different from already holding the node or predecessor needed for a local edit.

The central skill is to reason about **which objects remain reachable after each assignment**. A picture of the final chain is useful, but the implementation must preserve the needed references throughout the transition. This chapter develops that reasoning through a complete container, reversal, middle finding, cycle detection, shared-tail detection and destructive merging. Begin with [[arrays-strings]] and [[big-o-complexity]] if indexed storage or operation costs are unfamiliar.

## A node's value is different from its identity

Imagine a chain of notes: each note contains some information and directions to the next note. Copying the directions does not copy the next note. In a managed language, a reference identifies an object according to the language's rules; it should not be treated as a stable numerical memory address. C and C++ pointers add explicit lifetime and memory-access obligations that a JVM reference example does not establish.

[NIST defines a linked list](https://xlinux.nist.gov/dads/HTML/linkedList.html) through each item's link to the next item. For a finite acyclic singly linked chain, the final link is null. A node is not identified by its stored number: two different nodes can both contain seven. If two heads eventually reach the **same node object**, their remaining suffix is shared, even if the prefixes differ.

The [Kotlin module](../examples/LinkedLists.kt) uses an ordinary `Node<T>` class. Graph algorithms compare nodes with `===`, while a container's value-search operation compares payloads with `==`. A generated structural equality method that recursively follows `next` can be expensive or fail to terminate on a cycle; equal payloads do not establish that a traversal has revisited an object.

```kotlin
import linkedlists.*

fun main() {
    val first = Node(7)
    val second = Node(7)
    check(first !== second)
    check(firstSharedNode(first, second) == null)

    val shared = Node(3, Node(4))
    val left = Node(1, shared)
    val right = Node(2, shared)
    check(firstSharedNode(left, right) === shared)
}
```

Assignment of `left` to another variable creates an alias to the same starting node. Copying a chain requires allocating new nodes and copying payloads according to an explicit policy. Even a new chain of nodes can still share mutable payload objects. The distinction between outer structure and referenced data is the same one developed for nested arrays in [[arrays-strings]].

## Define the list's shape before defining its operations

A singly linked node has a next link. A [doubly linked node](https://xlinux.nist.gov/dads/HTML/doublyLinkedList.html) also has a previous link, so its neighbors can be reached in both directions. [Circularity](https://xlinux.nist.gov/dads/HTML/circularlist.html) is a separate property: a list can be singly or doubly linked and have its last link return to its first node or to a sentinel. “Singly, doubly, circular” are not three mutually exclusive categories.

An acyclic container with stored head, tail and size needs a representation invariant. Empty means head and tail are null and size is zero. Otherwise, following next from head reaches exactly size nodes, the last is tail, and `tail.next` is null. No node is encountered twice. A cached tail or size saves repeated work only if every mutation maintains those relationships.

| Operation and starting information | Singly linked chain | Doubly linked chain with endpoints |
|---|---|---|
| Access position `i` from the head | `O(i+1)` link/node work | Can start from the nearer endpoint if size is known |
| Search for a payload | Worst-case `O(n)` comparisons | Worst-case `O(n)` comparisons |
| Insert at head | Constant link changes | Constant link changes |
| Append with a maintained tail | Constant link changes | Constant link changes |
| Remove head | Constant link changes | Constant link changes |
| Remove tail with only head/tail | Linear traversal to its predecessor in general | Constant link changes through `tail.prev` |
| Remove a known interior node | Its predecessor is still needed | Its previous and next links can supply neighbors |
| Find a position, then edit | Include traversal plus relinking | Include traversal plus relinking |

These bounds concern bounded-cost links and values, not allocator latency or physical bytes. A tail reference adds constant container metadata; it does not turn a singly linked node into a doubly linked one. In particular, it makes append convenient but does not provide the predecessor of the tail for constant-time tail removal.

A doubly linked invariant also requires reciprocal links: if `a.next` is `b`, then `b.prev` is `a`, and conversely within the valid chain. An insertion between `a` and `b` updates both directions, plus the relevant endpoint if either neighbor is absent. A deletion must restore both neighbors' links and invalidate or detach the removed node according to the API's ownership policy.

## Preserve the old suffix before publishing a new link

Suppose `a.next` refers to `b`, and a newly allocated node `x` should appear between them. First set `x.next=a.next`; then set `a.next=x`. The first assignment preserves the old suffix through x before the second redirects the earlier link. If instead `a.next=x` comes first and the next line reads `a.next` as though it still meant b, the program has changed the information it depends on.

```mermaid
sequenceDiagram
  participant A as Node a
  participant X as New node x
  participant B as Old suffix b
  Note over A,B: Initially a.next refers to b
  X->>B: Save old a.next as x.next
  A->>X: Publish x as a.next
  Note over A,B: Result a to x to b, old suffix remains reachable
```

The order matters because of the particular expressions being evaluated. If a separate variable already saves b, an alternative order can be valid. “Always make assignment X before assignment Y” is less general than the underlying rule: preserve every reference that later steps still need, and check intermediate states against that plan.

Removing the node after a known predecessor can redirect `previous.next` to `removed.next`. Preserve the removed node if its value, cleanup or detachment is still needed; then detach or release it under the ownership contract. In a managed language, dropping a reference does not itself mean the object is immediately reclaimed. Another alias may still reach it.

Knowing only a singly linked node is not enough to remove that exact object in general. A common interview trick copies the next node's payload into it and bypasses that next node. That changes which object's identity survives, does not handle the tail and can violate aliases' expectations. It solves a different constrained operation; it is not a universal constant-time node deletion method.

## Make empty state different from an empty-looking payload

The complete [Kotlin container](../examples/LinkedLists.kt) stores its node links privately and exposes values. It supports nullable payload types such as `LinkedChain<Int?>`. Removing a node whose value is null still removes one node and decrements size. The existence of a node, rather than whether its payload is non-null, determines whether removal occurred.

```kotlin
import linkedlists.*

fun main() {
    val values = LinkedChain<Int?>()
    values.addLast(null)
    check(values.removeFirst() == null)
    check(values.size == 0)
    values.validate()

    values.addLast(2)
    values.addFirst(1)
    values.reverse()
    values.addLast(0)
    check(values.snapshot() == listOf(2, 1, 0))
    values.validate()
}
```

The original `if (removed != null) size--` logic confused these two states and left the cached size incorrect. The revised API throws on removal from an empty list, but can legitimately return null from a present node. Similarly, an invalid index throws rather than returning the same null value that valid data may contain. Different APIs can use a tagged result instead; the key is to keep absence distinguishable from payload. Java LinkedList permits null elements, so its null-returning `pollFirst()` can return the same value after removing a present null and when already empty. The Java fixture checks both states; an adapter that needs to distinguish them must use an appropriate API or explicit state.

`addFirst` places a new node before the current sequence, whereas `addLast` attaches one after the existing tail. Both initialize the other endpoint when insertion changes an empty list into a singleton. `removeFirst` advances head, decrements size, clears the removed link and clears tail when the last node leaves. `removeFirstValue` searches by payload, unlinks the first match and updates tail if that match was last.

The container checks its Int size limit before insertion. Its `validate()` routine separately traverses and checks acyclicity, reachable node count, final-node identity, endpoint consistency and the final null link. Validation is linear work and is explicit; it is not silently included in the constant-link-change append claim. Tests call it after mutation sequences to catch stale metadata.

The [Java](../examples/LinkedListJava.java) and [Python](../examples/linked_lists.py) counterparts implement the same empty-versus-null-data policy with their declared exception types. The Python example deliberately rejects negative indices for this educational container; unlike a built-in Python list, its API is not presented as a complete implementation of Python's sequence protocol.

## Reverse a chain by maintaining two regions

Iterative reversal maintains a reversed prefix headed by `previous` and an untouched suffix headed by `current`. Initially the prefix is empty and the suffix is the whole input. Before reversing the current node's link, save `following=current.next`. Then point current to previous, move previous to current and move current to the saved following node.

For `1→2→3→null`, the first transition gives `1→null` and untouched suffix `2→3→null`. The next gives `2→1→null` and suffix `3→null`. The final transition leaves `3→2→1→null` and an empty suffix, so previous is the new head. Each transition moves exactly one node between the regions without allocating a replacement for it.

```mermaid
flowchart TB
  Begin["previous is null; current is old head"] --> Check{"current exists?"}
  Check -->|Yes| Save["Save following as current.next"]
  Save --> Flip["Set current.next to previous"]
  Flip --> Move["Move previous to current; current to following"]
  Move --> Check
  Check -->|No| Return["previous is the new head; old head is the new tail"]
```

Reading `current.next` after changing it would read the new backward link, not the untouched suffix. Depending on the surrounding updates, that can terminate too early, lose nodes or create a cycle; it is not invariably the same infinite-loop symptom. A minimal trace identifies the actual failure rather than relying on a slogan.

The public raw-node `reverse` checks for a cycle before mutation and rejects cyclic input. That adds a linear validation pass but keeps linear total time and constant auxiliary links. It also requires the caller to have authority to relink the chain: checking acyclicity cannot reveal another root elsewhere that shares its tail. Reversing through one root can change what another root observes.

The encapsulated container can rely on its own acyclic invariant. Its reversal updates both head and tail; forgetting the tail can make a later append attach at the wrong location. The raw function returns a new head without changing an unrelated caller variable, so the caller must keep the return value. Recursive reversal is another expression of the idea, but without a specific tail-call guarantee it retains linear stack depth and may exhaust the runtime's stack.

A list snapshot copies the sequence of payload references into separate outer storage. Later container appends do not change the snapshot's length, but mutating a shared payload object can still be visible there. The raw node algorithms intentionally expose topology for learning; the container intentionally hides it so callers cannot invalidate cached size and tail through an exposed node link.

## Find a middle with a declared even-length rule

For an acyclic chain, advance slow by one link and fast by two while fast has a next node. When fast reaches the end, slow is at index `floor(n/2)`. This returns the **second** of the two central nodes for even `n`: a four-node chain returns the third node. Empty input returns null, and a singleton returns its only node.

The choice of loop condition determines that tie policy. An algorithm that stops before fast's second step would select a different middle on even input. State which node the client needs before labeling either result correct. The checked `middle` function rejects cycles first, because an end-based loop would otherwise lack its termination argument.

Counting one slow and two fast moves is useful only while the chain remains stable. Repeated concurrent changes to next links define a different problem and require a synchronization or snapshot protocol. The sequential proof here assumes the same successor relation throughout its traversal; it does not establish a concurrent list algorithm.

## Detect a cycle by identity and find its entry

A single-successor chain starting at head either reaches null or eventually repeats a node. In the latter case, let `μ` be the number of edges before the cycle and `λ>0` its length. Floyd's method starts slow and fast at head, advances them by one and two links respectively, and compares their identities **after** moving. Equal starting references alone are not evidence of a cycle.

Once both pointers are inside the cycle, each iteration changes their relative offset by one modulo `λ`. They must therefore meet within a cycle's worth of additional iterations. If the fast traversal reaches null instead, the reachable chain is acyclic. The algorithm takes `O(μ+λ)` work for a cyclic chain and `O(n)` for a terminating chain, with a constant number of references.

At a meeting after `t` slow steps, slow has traveled `t` and fast `2t`, so their distance difference `t` is a multiple of `λ`. Reset one pointer to head and move both one step per iteration. After `μ` steps, the head pointer reaches the entry; the meeting pointer's cycle position advances from `(t−μ) mod λ` to `t mod λ=0`, also the entry. This modular argument handles whole extra laps; the distance before the cycle need not literally equal one remaining partial lap.

The second phase returns immediately if head is already the entry and the meeting position is head. A one-node self-loop is therefore valid input for cycle detection, not a null special case. The checks also construct many different `(μ,λ)` pairs with identical payload values, so a mistaken value-equality comparison cannot pass as identity-based detection.

```kotlin
import linkedlists.*

fun main() {
    val a = Node(1)
    val b = Node(2)
    val c = Node(3)
    a.next = b
    b.next = c
    c.next = b
    check(cycleEntry(a) === b)
    check(boundedWalk(a, 6) == listOf(1, 2, 3, 2, 3, 2))
}
```

The bounded walk stops after a stated number of visits even on a ring. An intentional circular list instead commonly stops when it returns to its starting sentinel or node, with a separate empty-state representation. A null-terminated traversal cannot be reused unchanged for a ring. Circularity is a useful representation for round-robin designs when the termination and mutation rules are explicit.

## Shared tails require an ownership decision

Two acyclic singly linked chains intersect when they share an actual node object. Because each node has only one next link, the entire suffix after that point is shared. Equal value sequences in separate nodes do not count as intersection. A read-only detection algorithm can compare lengths, advance the longer prefix by the difference and then move both references together until their identities agree or both reach null.

`firstSharedNode` implements that method after rejecting cycles. Its time is linear in the two chain lengths and it uses constant auxiliary references. It leaves all links unchanged. A cyclic-graph intersection problem needs additional cases and is not silently handled by an algorithm whose length calculation expects null termination.

A destructive merge illustrates why this matters. To merge two sorted, disjoint chains, keep a dummy predecessor and a tail for the result. Repeatedly link the smaller available node after tail, advance that input, then advance tail. The result prefix is sorted and contains exactly the consumed nodes; the unconsumed input suffixes remain available. Choosing the first input on equal keys preserves the relative order of equal keys under the declared merge order.

```kotlin
import linkedlists.*

fun main() {
    val first = Node(1, Node(3, Node(5)))
    val second = Node(2, Node(4, Node(6)))
    val merged = mergeSortedOwned(first, second)
    check(boundedWalk(merged, 7) == listOf(1, 2, 3, 4, 5, 6))
    check(cycleEntry(merged) == null)
}
```

The dummy's value is irrelevant; the real head is `dummy.next`. It simplifies choosing the first output node, but it does not eliminate all empty-input or ownership conditions. A sentinel is a structural convenience, not a magic guarantee that every next link is non-null.

If two inputs share a tail, independently appending their apparent nodes can duplicate ownership, reuse a node already in the result or create a cycle. The checked `mergeSortedOwned` validates both inputs' acyclicity and ordering, then rejects equal non-null tail identities. For two acyclic single-successor chains, equal final-node identity is equivalent to sharing some suffix. These validation scans still take `O(n+m)` time and constant auxiliary storage.

Successful merge **consumes the original chain structures** by relinking their nodes. Old head variables still refer to node objects, but they no longer name two independent unchanged lists. A copying merge can preserve both inputs by allocating new result nodes; include that output storage and decide separately whether payloads should be copied. The fixture verifies the destructive result's exact node set as well as its values and acyclicity.

## Doubly linked handles are useful when they are already available

A doubly linked node can be removed locally by connecting its previous and next neighbors and updating head or tail if needed. That constant link work assumes a valid node owned by this list and consistent reciprocal links. Accepting a foreign, stale or already removed handle requires a defined rejection or lifetime policy; a container cannot infer membership from the payload value.

The [Java `LinkedList` contract](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/LinkedList.html) describes a doubly linked implementation of both List and Deque. Indexed operations traverse from the nearer end. A [ListIterator](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/ListIterator.html) represents a cursor between elements; its remove operation acts on the last element returned by next or previous, with explicit state restrictions. The interface alone does not promise identical mutation costs for every list implementation.

The Java fixture uses an actual LinkedList iterator: start at position one, visit the second element, remove it, insert another element, move backwards to it and remove it again. A repeated remove without a new eligible traversal is rejected. This demonstrates cursor semantics without pretending that `remove(index)` already holds an interior node handle or avoids the initial traversal.

A map plus a doubly linked order is one possible LRU cache design: key lookup supplies a node handle, while unlinking and moving that node updates recency without searching the order. The map is what supplies the missing location efficiently. Cache expiry, weight, concurrency and admission are additional policies; [[caching-strategies]] develops the system-level contract rather than treating list rewiring as a complete cache.

## Real representations and workloads change the tradeoff

An array-backed sequence stores neighboring slots together, while a linked traversal follows references that may lead to distant allocations. Dependent loads and locality can matter more than a count of two versus three link writes. Nodes can also come from an arena or pool, or be embedded in larger records, so “every node is a separate heap allocation” is not a defining property of linked lists.

[Linux's linked-list documentation](https://docs.kernel.org/core-api/list.html) describes its circular doubly linked representation, links embedded in containing structures, iteration and mutation rules. This is a concrete systems design, not evidence that a particular music service, browser or streaming application's UI uses linked lists. The documentation itself cautions about locality and choosing appropriate alternatives. No kernel code is executed by this chapter's JVM examples.

Per-node storage includes more than a payload plus one or two mathematical arrows. Object headers, alignment, reference width, boxing, allocator metadata and the payload's own representation affect bytes. A 64-bit process does not imply every managed reference occupies eight bytes, and a doubly linked node does not necessarily make the whole structure twice as large. Measure the concrete runtime rather than quoting a universal memory multiplier or cache-miss latency.

Similarly, arbitrary middle editing is not automatically a reason to select a linked list. If clients name positions by integer index, locating those positions may dominate. If clients already own valid node handles, local relinking can be useful. An array deque can implement a stack or queue without per-node links; an unknown final size alone does not rule out a growable array. Text editors may need gap buffers, ropes or piece tables rather than a simplistic array-versus-list choice.

Even binary search has a more precise answer than “impossible” or “always `O(n log n)`.” A traversal-aware implementation on a sorted sequential list can use `O(log n)` comparisons but `O(n)` total link traversal by retaining range positions and halving the remaining segment. Repeated independent indexed accesses can do more work. [Java's Collections documentation](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Collections.html) explicitly distinguishes link traversals from comparisons for non-random-access binary search. Expensive key comparisons can make that distinction relevant, despite the absence of logarithmic total traversal.

## Reachability, lifetime and correctness are separate questions

In the managed examples, unlinking changes reachability from a particular head. An externally retained node or payload may keep objects alive. The original claim that assigning `current=current.next` after unlinking necessarily causes a memory leak was incorrect: reclamation depends on remaining references and the runtime, while manual-memory languages require a separate release protocol.

Python's [garbage-collection documentation](https://docs.python.org/3/library/gc.html) describes the cyclic collector as supplementing reference counting. That does not give an exact reclamation time, and it does not justify changing a shared machine's collector configuration to teach a list. A reachable ring is intentionally live; an unreachable cycle and a dangling pointer are different conditions.

For C or C++, read a removed node's required links before freeing its storage, prevent later dereferences through aliases and obey the allocator's rules. For Rust, ownership and borrowing affect how nodes and shared structure can be expressed. [[memory-safety-ownership]], [[reference-counting-arc]] and [[garbage-collection-explained]] explain those lifetime models. A JVM relinking example demonstrates topology changes, not correctness of a manual allocator or concurrent reclamation scheme.

A chain can also be viewed as a graph with at most one outgoing next edge per node. A finite acyclic chain is a path, a ring contains a cycle, and two roots can share a suffix. Trees and general graphs require their own structural invariants; an adjacency list need not be implemented with linked nodes. [[trees-binary]] and [[graphs]] extend the identity and traversal ideas without inheriting a particular physical representation.

## Practice the invariant, not a diagram alone

Begin by predicting head, tail, size and every changed next link for an empty insertion, a singleton removal and a reversal. Then distinguish two equal-valued nodes from one shared node, trace an even-length middle and construct a self-cycle. A useful counterexample exposes an assumption: a null payload breaks payload-based size accounting, a shared tail breaks a destructive merge's disjointness, and a ring breaks an end-based traversal.

Next combine techniques deliberately: remove the nth node from the end with a declared gap and invalid-n policy; split, reverse and interleave for reordering; compare halves for a palindrome while deciding whether the original chain must be restored; add digit lists with explicit carry and digit-order contracts; merge many sorted lists through a heap or divide-and-conquer. Group reversal must specify what happens to a final short group. These are further derivations, not consequences of memorizing the elementary reverse loop.

The [Kotlin fixture](../examples/LinkedListChecks.kt) has **48 named conditions**, including all length-five traces over six container operations within one bounded oracle case. It validates every resulting state against an independent array-backed sequence. Other cases check exact node identities, second-middle selection, `(μ,λ)` cycle constructions, shared-tail effects, cycle refusals and destructive-merge node sets and ordering. Many samples remain inside a named case.

The [Python suite](../examples/test_linked_lists.py) contains **23 named cases** and the [Java fixture](../examples/LinkedListJava.java) checks **eighteen conditions**. Complete chapter mains repeat selected examples. The [combined runner](../examples/check_linked_lists.py) binds those executions to final source hashes, and the [evidence record](../../../900-system/_audits/linked-list-checks-2026-10-31.json) separates finite checks, mathematical arguments, source inspection and visual inspection.

```bash
cd 100-foundations/cs-fundamentals/examples
python3 -m unittest -v test_linked_lists.py
python3 linked_lists.py
```

For sustained study, [Sedgewick and Wayne's stacks-and-queues chapter](https://algs4.cs.princeton.edu/13stacks/) supplies authored implementations and invariant checks, including [LinkedStack](https://algs4.cs.princeton.edu/13stacks/LinkedStack.java.html) and [LinkedQueue](https://algs4.cs.princeton.edu/13stacks/LinkedQueue.java.html). Their queue explicitly clears its last reference after the final dequeue. Read the code's preconditions and checking mode alongside its cost claims. [[cs-fundamentals-overview]] points to further textbooks and the broader learning route.

> [!question]- Does a stored tail make singly linked tail deletion constant-time?
> No. It identifies the last node but not its predecessor. Finding that predecessor still generally requires traversal unless more information is maintained.

> [!question]- Why can null be valid data without meaning that removal failed?
> A node's existence and its payload are different properties. This container throws on empty removal and decrements size whenever a node is removed, even when its value is null.

> [!question]- Why compare node identity during cycle detection?
> A cycle repeats an object along next links. Equal payloads can occur in a perfectly acyclic chain, and recursive structural equality is a different operation.

> [!question]- Why does the cycle-entry proof use modular distances?
> The fast pointer can complete extra laps. At the meeting, the distance difference is a multiple of the cycle length; moving both references μ more steps aligns them at the entry.

> [!question]- Why reject shared nodes before a destructive merge?
> The algorithm consumes two disjoint chains. Reusing a shared node from both inputs can break ownership and create repeated links or a cycle, even though both inputs separately look sorted.

Continue with [[stacks-queues]] for restricted end operations, [[fast-slow-pointers-pattern]] for further successor-chain reasoning, [[trees-binary]] and [[graphs]] for richer topology, and [[caching-strategies]] for a system in which lookup and recency order interact.

[[arrays-strings|← Arrays and strings]] | [[stacks-queues|Stacks and queues →]]
