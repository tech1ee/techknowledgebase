---
title: "Fast and Slow Pointers: Cycles, Positions and State"
created: 2026-02-08
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - cycle-detection
  - linked-list-traversal
  - number-theory-cycles
  - state-identity
  - mathematical-proof
  - space-optimization
prerequisites:
  - "[[linked-lists]]"
  - "[[big-o-complexity]]"
  - "[[two-pointers-pattern]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[two-pointers-pattern]]"
  - "[[linked-lists]]"
  - "[[hash-tables]]"
reading_time: 58
---

# Fast & Slow Pointers Pattern

Two references moving through the same successor relation can reveal structure without retaining every visited state. The speed ratio alone is insufficient because the proof also depends on the starting positions, comparison meaning and stopping rule. Cycle detection, middle selection and a fixed gap from the end share two cursors, while their invariants answer different questions.

Begin with [[linked-lists]], [[big-o-complexity]] and [[two-pointers-pattern]]. This chapter develops cycle detection and entry recovery, both even-length middle conventions, restoring palindrome checks, Happy Number and the duplicate-array reduction. Brent’s method then connects the same finite-state model to successor-evaluation cost.

## A successor relation must describe the whole state

Let `x[t+1] = f(x[t])`, where a stable deterministic function supplies exactly one next state. If the reachable state set is finite and the sequence never terminates, some state repeats; determinism then makes the following states repeat too. The trajectory consists of a tail of length $\mu$ followed by a cycle of least positive length $\lambda$. These lengths count successor edges and distinct cycle states, respectively.

A linked list also permits a terminating `null` successor, so an acyclic traversal can finish instead of repeating. An infinite sequence such as `0,1,2,…` has neither outcome because its state space is unbounded. A changing successor function or an equality check that ignores relevant state also breaks the finite-orbit proof. For example, repeated output bits do not establish that a generator’s complete internal state has repeated.

For nodes, repetition means the same object, even when many objects carry the same value. Python’s [`is`](https://docs.python.org/3/reference/expressions.html#is-not) tests identity, while `==` can invoke user-defined equality. Kotlin’s [`===`](https://kotlinlang.org/docs/equality.html) states identity explicitly, whereas `==` can use an overridden `equals`. Default object equality may happen to agree with identity; the algorithm should still declare the intended relation. Python also uses `is not None` rather than a node’s truth value, because a valid node may define itself as falsey.

The [authored cycle-finding exposition](https://cp-algorithms.com/others/tortoise_and_hare.html) develops the one-successor setting. A branching wait-for, object-reference or dependency graph requires a graph algorithm that examines its relevant edges; following one selected path can miss another branch’s cycle. See [[graphs]] for that distinction. [[shortest-paths]] covers Floyd–Warshall, whose intermediate-vertex dynamic programming is a separate algorithm.

```mermaid
flowchart LR
 A["x0: value 1"] --> B["x1: value 2"] --> C["x2: value 3; entry"]
 C --> D["x3: value 4"] --> E["x4: value 5"] --> C
 F["Tail: mu = 2 edges"] -.-> C
 G["Cycle: lambda = 3 states"] -.-> D
```

## Detection compares after movement; recovery compares before movement

Start both cursors at `head`, then repeatedly move slow once and fast twice. Compare their identities after those moves because initial equality at the head says nothing about a cycle. Before a two-step move, ensure that both fast and its first successor exist. Kotlin’s [null-safety rules](https://kotlinlang.org/docs/null-safety.html) describe the access operators, while the algorithm’s stable-list premise ensures that the links do not change between reads.

Writing `a ≡ b (mod lambda)` means that `a-b` is a multiple of `lambda`: whole turns do not change a cycle position.

After $t$ iterations, slow has advanced $t$ edges and fast $2t$ edges. Once both are in the cycle, equality means $t\equiv0\pmod\lambda$. The first positive multiple of $\lambda$ at least $\mu$ therefore supplies a meeting, so $t\leq\mu+\lambda$. For a pure cycle, $\mu=0$ and the first positive meeting takes $\lambda$ iterations; the shared starting position is deliberately excluded.

If the meeting lies $b$ edges after the cycle entry, then $b\equiv t-\mu\pmod\lambda$, and hence $\mu+b\equiv0\pmod\lambda$. This is a modular relation, not a claim that the shortest return distance equals the entire tail length. A tail can be longer than the cycle, so recovery may make several turns.

Reset one cursor to the original head and leave the other at the meeting. Move both one step at a time until their identities agree. After exactly $\mu$ moves, the head cursor reaches the entry and the meeting cursor has cycle offset $b+\mu\equiv0$. Before then, one cursor lies in the noncyclic tail while the other stays in the cycle, so they cannot agree earlier. If $\mu=0$, the reset cursors already agree and recovery must return before making another move.

| Iteration | Slow value | Fast value |
|---|---:|---:|
| Initial, without detection | 1 | 1 |
| 1 | 2 | 3 |
| 2 | 3 | 5 |
| 3 | 4 | 4 |

In this original five-node example, the entry has value 3 and the meeting value is 4. Reset pairs are `(1,4)`, `(2,5)` and `(3,3)`, which require two recovery moves. Walking once around the cycle measures its period independently of the meeting iteration.

```mermaid
flowchart LR
 A["Canonical meeting: t=3; mu=2; lambda=3; b=1"] --> B["mu+b=3 is divisible by lambda"]
 B --> C["Reset: values 1 and 4"] --> D["One move: 2 and 5"] --> E["Two moves: both entry 3"]
```

```python
from fast_slow_models import floyd, brent
successors = [1, 2, 3, 4, 2]
a, b = floyd(successors), brent(successors)
assert (a.entry, a.tail, a.period) == (2, 2, 3)
assert (b.entry, b.tail, b.period) == (2, 2, 3)
assert a.meeting == 3  # State index 3 carries value 4 in the linked example.
```

## Different speeds and offsets need their own proof

For speeds one and $r$, the same-origin distance difference is $(r-1)t$. A meeting therefore gives $(r-1)t\equiv0\pmod\lambda$, which need not imply $t\equiv0$. On a two-state cycle, speeds one and three meet at the second state after one iteration, but resetting a cursor to the first state leaves two unit-speed cursors permanently opposite. Detection succeeds while the usual recovery recipe fails.

Starting fast one step ahead can also detect a cycle, so unequal initialization is not inherently invalid. Its meeting equation contains that initial offset, however, and resetting as though both began together is unjustified. Keep initialization, movement and recovery as one proven construction. Alternatively, measure the period first, place two cursors at the same origin, advance one by that period and move both together; their first agreement is the entry regardless of the earlier meeting’s offset.

```mermaid
flowchart LR
 A["Two-state cycle: 0 -> 1 -> 0"] --> B["Speed 1 versus 3: after one iteration both are at 1"]
 B --> C["Reset only one to 0"] --> D["Unit-speed pairs alternate: (0,1), (1,0)"]
 D --> E["They never agree; detection alone did not prove phase alignment"]
```

A visited-state table is another valid design: retain the first visit position and stop when a state repeats. The table directly exposes the trace, tail and period, while using storage proportional to visited states. Hashing and equality need their own cost assumptions. Choosing that design is a memory and observability tradeoff, rather than a measure of programmer expertise; fixed byte estimates depend on the actual representation and runtime.

## Middle selection is an index contract

For a finite acyclic list of length `n`, initialize both cursors at the head and continue while fast and fast.next exist. Slow finishes at index `n//2`, which is the second middle when `n` is even. Stopping before a move whose second successor is absent instead gives index `(n-1)//2`, the first middle. Both conventions return the unique middle on odd lengths, while an empty list returns no node.

On five nodes, slow moves twice from the first node to the third; fast also makes two iterations and advances four edges to the fifth node. Counting visited nodes as moves would overstate those distances. For a two-node list, the first middle is the head and the second is the tail, so the choice becomes observable immediately.

```mermaid
flowchart LR
 A["index 0: value 1"] --> B["index 1: value 2; first middle"] --> C["index 2: value 3; second middle"] --> D["index 3: value 4"] --> E["null"]
 F["First middle: floor((n-1)/2)"] -.-> B
 G["Second middle: floor(n/2)"] -.-> C
```

The cut convention matters for linked merge sort: splitting *after* the first middle gives two smaller nonempty pieces whenever `n>=2`. Splitting after the second middle on two nodes leaves the original two-node left piece intact, so naïve recursion fails to shrink. A fixed-gap traversal for the `k`th node from the end has another invariant: once the gap is established, both cursors move at the same speed. It does not use the cycle-meeting congruence.

The executable middle APIs reject a cycle before entering an otherwise nonterminating middle scan. That preflight is an additional linear traversal, so the public function should not be described as literally one pass. Its total time remains linear and its auxiliary state remains constant in machine words.

## Palindrome comparison must restore borrowed topology

Find the first middle, reverse the suffix after it and compare paired values. On odd lengths, the unpaired centre stays in the first portion while the shorter reversed suffix determines how many comparisons are needed. Reversal changes actual links, so aliases require exclusive access throughout the operation even if the final topology will be restored.

Save the reversed suffix head and use a `finally` clause to restore it and reconnect the split node after success, mismatch or a value-comparison exception. Python’s [finally semantics](https://docs.python.org/3/reference/compound_stmts.html#finally) make that control flow explicit. Restoring only on the successful path would leave a failed query capable of changing its caller’s list. The Python helper implements that policy, and the complete Kotlin program below supplies the native implementation.

```mermaid
flowchart LR
 subgraph original["Original nodes: identity and value"]
  direction TB
  A["a:1"] --> B["b:2"] --> C["c:2"] --> D["d:1"]
 end
 subgraph temporary["Temporary reverse and reattach"]
  direction TB
  E["a:1"] --> F["b:2"] --> G["d:1"] --> H["c:2"]
 end
 subgraph restored["Finally restores every next reference"]
  direction TB
  I["a:1"] --> J["b:2"] --> K["c:2"] --> L["d:1"]
 end
 original --> temporary --> restored
```

```python
from fast_slow_models import Node, middle, palindrome_list
nodes = [Node(value) for value in [1, 2, 3, 2, 1]]
for a, b in zip(nodes, nodes[1:]):
    a.next = b
saved = [node.next for node in nodes]
assert middle(nodes[0]) is nodes[2]
assert palindrome_list(nodes[0])
assert all(node.next is before for node, before in zip(nodes, saved))
assert middle(nodes[0], 'first') is nodes[2]
```

## Happy Number supplies an implicit finite orbit

For a positive decimal integer, repeatedly replace the number with the sum of its squared digits. The example `19 -> 82 -> 68 -> 100 -> 1` reaches the fixed point 1, whereas `2 -> 4 -> 16 -> 37 -> 58 -> 89 -> 145 -> 42 -> 20 -> 4` enters a different cycle. Comparing integer values is correct here because the entire state is that integer, unlike a node whose value is merely a payload.

A `d`-digit value maps to at most `81*d`. For `d>=4`, that bound is below the smallest `d`-digit value, so sufficiently large states decrease. Once a state has at most three digits, the next value lies in `1..243`, and this finite set is closed under the transition. Thus every positive orbit eventually repeats. After a positive-step meeting, it is happy exactly when the meeting state is 1, since 1 maps to itself.

```python
from fast_slow_models import digit_squares, is_happy
assert digit_squares(82) == 68
assert is_happy(19) and is_happy(1)
assert not is_happy(2)
assert digit_squares(10**1000 + 1) == 2
```

The API rejects zero, negatives, booleans and nonintegers before traversal. For native positive `Int` inputs, at most ten digits contribute at most 810 in the first sum, so that sum cannot overflow `Int`. With arbitrary Python integers, the input and intermediate integers occupy space proportional to their bit lengths. A digit-count description of the algorithm also needs to account for the cost of repeated integer division; constant reference count does not establish constant bytes or constant-cost arithmetic.

## A bounded array can encode successors without being sorted

For `n+1` positions containing only values in `1..n`, define the successor of index `i` as `values[i]`. Index 0 has no incoming edge because zero never appears as a target. Its path must enter a cycle after a nonempty tail. The entry therefore has distinct incoming predecessors from the tail and the cycle, so its index appears at least twice as an array value.

```mermaid
flowchart LR
 A["index 0: value 1"] --> B["index 1: value 3"] --> C["index 3: value 2"] --> D["index 2: value 4; entry index 2"]
 D --> E["index 4: value 2"] --> D
 F["Positions 3 and 4 both contain value 2"] -.-> D
```

Here the entry is index 2, which stores value 4; the duplicate is 2 because positions 3 and 4 both point to that index.

The implementation starts both cursors at index 0 and resets recovery to index 0. Starting both at `values[0]` and resetting to `values[0]` is another consistent convention; mixing the two is the error. No sorting or input mutation is needed, and random access makes each table transition cheap under the usual word model.

```python
from fast_slow_models import find_duplicate
values = [1, 3, 4, 2, 2]
saved = values[:]
assert find_duplicate(values) == 2
assert values == saved
assert find_duplicate([2, 2, 2, 2, 2]) == 2
assert find_duplicate([3, 1, 3, 4, 2]) == 3
```

If exactly one value is repeated, this entry is that value even when it occurs more than twice. The supplied function also accepts several repeated values and returns one reachable duplicate, rather than claiming to enumerate all duplicates. It validates the range and length contract in linear time without constructing a set. A promise that exactly one *distinct* value repeats is stronger than those range checks, so it must not be advertised as a fully validated extra guarantee. [[cyclic-sort-pattern]] develops a different placement-based approach with its own mutation contract.

For circular-array-loop practice, wrapping indices creates a finite successor graph but does not settle the problem’s additional rules. The two-state path from jumps `[1,-1]` changes direction, while a single position with jump `[2]` is a self-loop. Such examples must be rejected when a task requires one direction and a cycle longer than one; an unqualified finite-orbit detector would accept both.

## Brent changes the evaluation schedule

Brent’s method holds an anchor while one cursor advances. When a block ends, the cursor’s current state becomes the next anchor and the comparison capacity doubles. Once an anchor lies in the cycle and the block is long enough, the cursor’s first return to that anchor measures exactly $\lambda$. Geometrically increasing block sizes keep the total number of advances linear in $\mu+\lambda$. After finding the period, the period-gap construction recovers the entry and tail.

```mermaid
flowchart LR
 A["Pure cycle: 0 -> 1 -> 2 -> 0"] --> B["Anchor x0=0; compare x1=1"]
 B --> C["Anchor x1=1; compare x2=2, x3=0"]
 C --> D["Anchor x3=0; compare x4=1, x5=2, x6=0"]
 D --> E["Return after 3: period=3; capacity was 4"]
```

Richard Brent’s [publication page](https://maths-people.anu.edu.au/~brent/pub/pub051.html) leads to the [original paper](https://maths-people.anu.edu.au/~brent/pd/rpb051i.pdf), whose first sections state the finite-state model, Floyd attribution and cycle-finding cost assumptions. For the pure three-state cycle, the supplied complete profiles count 12 successor evaluations for Floyd and 9 for Brent, including their period and entry phases. These are declared operation counts, while actual runtime also includes comparisons, validation, counters and representation costs.

The table APIs validate all `N` supplied successors before the `O(mu + lambda)` core, so their complete public cost is `O(N)` under the word model even when the chosen orbit visits only a small component. Their core scans keep a constant number of state references and counters without copying the table. Counts labelled `successor_calls` exclude validation reads, and this word-model accounting does not turn large Python counters into fixed-size byte objects.

Brent’s paper also connects cycle finding to Pollard’s rho factorization. That application examines divisibility of differences, so a useful collision modulo an unknown factor can precede equality modulo the entire composite number. It needs its own arithmetic and factor-recovery argument; the present examples execute cycle finding. [[number-theory]] supplies the related divisibility concepts.

## Complete native program and learning routes

Save the following as `FastSlow.kt`, compile with `kotlinc FastSlow.kt -include-runtime -d fastslow.jar`, then run `java -jar fastslow.jar`. The program includes cycle detection, entry recovery, both middles, Happy Number and a restoring palindrome check.

```kotlin
package fastslow

class ListNode(val value: Int, var next: ListNode? = null)

fun meetingNode(head: ListNode?): ListNode? {
    var slow = head
    var fast = head
    while (fast != null && fast.next != null) {
        slow = slow?.next
        fast = fast.next?.next
        if (slow === fast) return slow
    }
    return null
}

fun hasCycle(head: ListNode?): Boolean = meetingNode(head) != null

fun detectCycle(head: ListNode?): ListNode? {
    var meeting = meetingNode(head) ?: return null
    var cursor = head
    while (cursor !== meeting) {
        cursor = cursor?.next
        meeting = meeting.next!!
    }
    return cursor
}

// Empty -> null; an even list returns its second middle by default.
fun middleNode(head: ListNode?, first: Boolean = false): ListNode? {
    require(!hasCycle(head)) { "finite acyclic list required" }
    var slow = head
    var fast = head
    while (fast != null && fast.next != null) {
        if (first && fast.next?.next == null) break
        slow = slow?.next
        fast = fast.next?.next
    }
    return slow
}

private fun digitSquares(n: Int): Int {
    var number = n
    var sum = 0
    while (number > 0) {
        val digit = number % 10
        sum += digit * digit
        number /= 10
    }
    return sum
}

fun isHappy(n: Int): Boolean {
    require(n > 0) { "positive decimal integer required" }
    var slow = n
    var fast = n
    do {
        slow = digitSquares(slow)
        fast = digitSquares(digitSquares(fast))
    } while (slow != fast)
    return slow == 1
}

private fun reverse(head: ListNode?): ListNode? {
    var previous: ListNode? = null
    var current = head
    while (current != null) {
        val following = current.next
        current.next = previous
        previous = current
        current = following
    }
    return previous
}

// Temporary mutation requires exclusive access, including through aliases.
fun isPalindrome(head: ListNode?): Boolean {
    val split = middleNode(head, first = true) ?: return true
    val second = reverse(split.next)
    split.next = second
    try {
        var left = head
        var right = second
        while (right != null) {
            if (left?.value != right.value) return false
            left = left.next
            right = right.next
        }
        return true
    } finally {
        split.next = reverse(second)
    }
}

fun main() {
    val nodes = (1..5).map { ListNode(it) }
    for (i in 0 until nodes.lastIndex) nodes[i].next = nodes[i + 1]
    check(!hasCycle(nodes[0]))
    check(middleNode(nodes[0]) === nodes[2])
    nodes.last().next = nodes[2]
    check(hasCycle(nodes[0]))
    check(detectCycle(nodes[0]) === nodes[2])
    check(isHappy(19) && !isHappy(2))
    check(middleNode(ListNode(1, ListNode(2)))?.value == 2)
    val a = ListNode(1, ListNode(2, ListNode(2, ListNode(1))))
    val oldSecond = a.next
    check(isPalindrome(a))
    check(a.next === oldSecond && a.next?.next?.next?.value == 1)
    println("8 Kotlin fast-slow main assertions passed")
}
```

Use Donald Knuth’s [current volume and errata routes](https://www-cs-faculty.stanford.edu/~knuth/taocp.html) for *The Art of Computer Programming*, including *Seminumerical Algorithms*. Thomas Cormen’s [book route](https://www.cs.dartmouth.edu/~thc/) and Sedgewick–Wayne’s [linked-structure material](https://algs4.cs.princeton.edu/13stacks/) connect the examples to data structures and analysis.

Practise these problems by their actual contracts; the links provide navigation while the table names each learning objective:

| Problem | Contract to explain |
|---|---|
| [141: Linked List Cycle](https://leetcode.com/problems/linked-list-cycle/) | Compare node identities after positive movement. |
| [142: Linked List Cycle II](https://leetcode.com/problems/linked-list-cycle-ii/) | Recover the first reachable cycle node. |
| [876: Middle of the Linked List](https://leetcode.com/problems/middle-of-the-linked-list/) | Choose the second even-length middle. |
| [202: Happy Number](https://leetcode.com/problems/happy-number/) | Declare a positive decimal state transition. |
| [287: Find the Duplicate Number](https://leetcode.com/problems/find-the-duplicate-number/) | Preserve the bounded-index input and its values. |
| [234: Palindrome Linked List](https://leetcode.com/problems/palindrome-linked-list/) | Explain value comparison and topology restoration. |
| [143: Reorder List](https://leetcode.com/problems/reorder-list/) | Split, reverse and merge with an explicit mutation contract. |
| [148: Sort List](https://leetcode.com/problems/sort-list/) | Ensure recursive pieces strictly shrink. |
| [457: Circular Array Loop](https://leetcode.com/problems/circular-array-loop/) | Enforce direction and exclude one-position loops. |
| [708: Insert into a Sorted Circular Linked List](https://leetcode.com/problems/insert-into-a-sorted-circular-linked-list/) | Handle cyclic ordering and the wraparound edge. |

> [!question]- Why can detection succeed while entry recovery fails?
> A meeting proves a congruence determined by both speeds and the initial offset, so a reset recipe needs the corresponding phase alignment. On a two-state cycle, speeds one and three already supply a counterexample to blindly reusing the one-and-two recovery rule.

The [[../examples/fast_slow_models.py|complete Python models]] include Floyd, Brent, node profiles, both middles, Happy Number and duplicate reduction; the restoring palindrome helper is implemented in [[../examples/two_pointer_models.py|the two-pointer module]]. Run `python3 check_fast_slow.py` from the examples directory for the chapter fragments, model suite and standalone Kotlin execution. Then continue to [[cyclic-sort-pattern]] and return to [[patterns-overview|the pattern map]] when comparing their input and mutation assumptions.
