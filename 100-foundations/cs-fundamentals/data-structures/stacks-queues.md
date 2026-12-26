---
title: "Stacks and queues: order, capacity and candidate invariants"
created: 2025-12-29
modified: 2026-10-31
type: deep-dive
status: published
confidence: high
cs-foundations:
  - lifo-data-structure
  - fifo-data-structure
  - abstract-data-type
  - monotonic-invariant
  - circular-buffer
  - amortized-analysis
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/beginner
  - interview
prerequisites:
  - "[[arrays-strings]]"
teaches:
  - stack-lifo
  - queue-fifo
  - deque
  - monotonic-stack
  - circular-queue
unlocks:
  - "[[graph-algorithms]]"
  - "[[dfs-bfs-patterns]]"
  - "[[monotonic-stack-pattern]]"
related:
  - "[[linked-lists]]"
  - "[[trees-binary]]"
reading_time: 40
difficulty: 3
---

# Stacks and queues: order, capacity and candidate invariants

A stack and a FIFO queue can contain the same values yet answer “which item comes out next?” differently. Push A, B and C onto a stack and C comes out first. Enqueue them into an initially empty FIFO queue and A comes out first. These order rules are the abstraction; storage layout, operation cost, capacity and behavior on failure need additional contracts.

The order is useful because it matches a problem's dependency. A closing bracket must match the most recent unmatched opening bracket. An unweighted breadth-first traversal processes earlier discovered layers before later ones. A fixed-capacity buffer must decide what to do when another item arrives while every slot is occupied. This chapter connects those requirements to runnable implementations and the invariants that justify their behavior.

Read [[arrays-strings]], [[linked-lists]] and [[big-o-complexity]] for the underlying representations and cost models. The complete [Kotlin module](../examples/StacksQueues.kt), [Java counterparts](../examples/StackQueueJava.java) and [Python counterparts](../examples/stacks_queues.py) accompany the examples. They cover ordinary end operations, bracket matching, repeated minima, two-stack FIFO order, a bounded ring and monotonic algorithms.

## Define operations separately from their implementation

An **abstract data type** describes observable operations and relationships between them. For a stack, `push(x)` adds a new top, `peek` observes the top and `pop` removes and returns it. Pushing x onto a valid stack and immediately popping must return x and restore the previous sequence. This statement assumes the push succeeded; a full bounded stack can reject it before any such guarantee applies.

For a FIFO queue, enqueue appends to the logical rear, peek observes the front and dequeue removes the front. If an existing queue contains `[A,B]`, enqueue C followed by dequeue returns A, leaving `[B,C]`. The new C does not jump ahead of existing items. A **deque**, pronounced “deck,” allows insertion and removal at both ends and can supply either stack or FIFO behavior through a restricted choice of operations.

```mermaid
flowchart TB
  Added["Insert A, then B, then C"] --> Stack["LIFO stack: top is C"]
  Added --> Queue["FIFO queue: front is A"]
  Stack --> Pop["Remove C; B is next"]
  Queue --> Take["Remove A; B is next"]
```

When a caller needs priority rather than arrival order, a priority queue supplies another rule. Its next item depends on priority, not necessarily insertion order. The [Java Queue interface](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Queue.html) explicitly includes priority and LIFO exceptions to ordinary FIFO behavior. When this chapter says “queue,” it means the FIFO abstraction unless a concrete API is named. An interface's name does not remove the need to check its implementation's ordering.

A printer, scheduler or message broker may implement additional priority, cancellation, partitioning or retry policies. FIFO dequeue order also does not imply FIFO completion: two workers can remove A then B while B finishes first. For system guarantees, identify the ordering scope and the event being ordered—admission, removal, start, completion or acknowledgement. [[event-driven-architecture]] develops the corresponding distributed-system distinctions.

## End operations become efficient through representation choices

A growable array can implement a stack by adding and removing at its logical end, while a singly linked chain can use its head for both push and pop. A FIFO queue can use a ring buffer or a linked chain with maintained head and tail. The same ADT can therefore have several physical representations, each with its own allocation and locality behavior.

Most end operations on [Java ArrayDeque](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/ArrayDeque.html) have amortized constant cost; growth can make a particular operation more expensive. Searching or removing a particular interior value is a different operation and can be linear. Calling every operation “O(1)” confuses the end-operation interface with the larger collection API.

[Kotlin ArrayDeque](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/-array-deque/) is a resizable deque that also implements MutableList. That extra interface does not mean arbitrary interior editing has the same cost as an end operation. The examples choose one end consistently for a stack and opposite ends for a FIFO queue:

```kotlin
fun main() {
    val stack = ArrayDeque<Int>()
    stack.addLast(1)
    stack.addLast(2)
    stack.addLast(3)
    check(stack.removeLast() == 3)
    check(stack.last() == 2)

    val queue = ArrayDeque<Int>()
    queue.addLast(1)
    queue.addLast(2)
    queue.addLast(3)
    check(queue.removeFirst() == 1)
    check(queue.first() == 2)
}
```

Java's `Deque.push`, `pop` and `peek` use the first end. That is equally valid: what matters for LIFO is that insertion and removal use the **same** end. Mixing Java `push` with a tail removal can silently create a different ordering. Use the [Deque method mapping](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Deque.html) to identify which end each named operation edits; the API choice also has compatibility implications.

For new LIFO code, the [Java 27 Stack API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/Stack.html) recommends Deque, while the [current deprecation list](https://docs.oracle.com/en/java/javase/27/docs/api/deprecated-list.html) does not list Stack. The recommendation concerns a legacy API; it does not mean the class is annotated deprecated. The fixture checks the actual Java 17 annotation state rather than treating “old” and “deprecated” as synonyms. Nor does choosing an unsynchronized ArrayDeque automatically reproduce any synchronization behavior a caller previously relied upon.

### Use Python's appropriate ends without hiding movement costs

Python lists provide convenient stack operations through `append`, `pop` and `[-1]`. For a FIFO queue, `collections.deque.append` and `popleft` operate at opposite ends without shifting the entire remaining list. The [deque documentation](https://docs.python.org/3/library/collections.html#collections.deque) distinguishes those costs from a list's front insertion and removal.

```python
from collections import deque

stack = [1, 2, 3]
assert stack.pop() == 3
assert stack[-1] == 2

queue = deque([1, 2, 3])
assert queue.popleft() == 1
assert queue[0] == 2
```

Repeatedly removing the first entry of a contiguous list can move a total of `(n-1)+(n-2)+…+1` entries. That is a representation cost, not a failure of FIFO correctness. [ECMAScript's generic `shift` algorithm](https://tc39.es/ecma262/multipage/indexed-collections.html#sec-array.prototype.shift) also describes index movement and observable property operations; an engine may optimize particular array representations, so a language-level specification is not a universal timing guarantee for every JavaScript array.

## Specify empty, full and nullable states

A removal can throw, return a tagged result or return a sentinel. Java Queue supplies paired forms such as `remove` versus `poll`, `element` versus `peek`, and `add` versus `offer`. Inspect their failure behavior rather than selecting a short method name and assuming it succeeds. Unboxing a null result into an Int can turn an expected empty state into an unexpected null-pointer failure.

When null is valid data, it complicates an API that also uses null to report absence. Java ArrayDeque forbids null entries; Kotlin's deque can contain null when its element type permits it. A Kotlin `removeFirstOrNull()` result alone cannot distinguish an empty deque from removing a present null. A throwing removal with a separately known state or an explicit result wrapper can provide the needed distinction. The raw sequential examples do not claim an atomic check-then-remove operation for concurrent use.

When capacity is bounded, a second failure condition appears: insertion may have no available slot even though the queue is otherwise valid. A full buffer may reject the new item, block until space is available, drop the oldest item, drop the newest item or grow. These are different contracts, not interchangeable implementations of “bounded queue.” Python's `deque(maxlen=2)` discards from the opposite end when appending to a full deque. Its [queue.Queue](https://docs.python.org/3/library/queue.html) instead supports bounded admission with blocking or `Full` for a nonblocking attempt.

```python
from collections import deque
from queue import Queue, Full

recent = deque([1, 2], maxlen=2)
recent.append(3)
assert list(recent) == [2, 3]

pending = Queue(maxsize=2)
pending.put_nowait(1)
pending.put_nowait(2)
try:
    pending.put_nowait(3)
except Full:
    pass
else:
    raise AssertionError("full admission should be rejected")
assert [pending.get_nowait(), pending.get_nowait()] == [1, 2]
pending.task_done()
pending.task_done()
pending.join()
```

The example uses no worker threads because it checks two concrete admission policies on the same small capacity rather than fairness or scheduling latency. The Java fixture similarly checks a bounded [ArrayBlockingQueue](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/concurrent/ArrayBlockingQueue.html) with nonblocking offers. A producer must react to rejected admission for it to influence an upstream pipeline; ignoring a false result does not create useful backpressure.

## A circular buffer reuses slots with an explicit invariant

A fixed ring stores entries in an array and advances indices with wraparound. A naive array queue whose rear can only move forwards can leave reusable slots stranded at the beginning. A ring fixes that particular representation problem; it is not inherently “better than every linear queue,” because a linked or growable queue already has different reuse rules.

The checked `RingQueue<T>` stores capacity `C>0`, a head index and a logical size. Its live entry at logical offset `i` is in slot `(head+i) mod C` for `0≤i<size`. The next insertion slot is `(head+size) mod C`. Empty means size zero and full means size equals C, so all C slots are available without confusing the two states.

For capacity three, offer 1, 2 and 3, remove 1, then offer 4. The physical slots can be `[4,2,3]` with head at one, while the logical sequence is `[2,3,4]`. Reading physical array order as logical FIFO order would be wrong. The implementation computes index addition in Long before reducing it, so two large valid Int positions cannot overflow during the intermediate sum.

```kotlin
import stacksqueues.*

fun main() {
    val ring = RingQueue<Int?>(3)
    check(ring.offer(1) && ring.offer(2) && ring.offer(3))
    check(!ring.offer(4))
    check(ring.remove() == 1)
    check(ring.offer(4))
    check(ring.snapshot() == listOf(2, 3, 4))

    val one = RingQueue<Int?>(1)
    check(one.offer(null))
    check(one.remove() == null && one.size == 0)
}
```

When a full offer fails, it leaves the buffer unchanged. Removing or peeking at an empty buffer throws, so a present null remains valid data. Removal clears the vacated slot to avoid retaining a removed referent through that slot. The snapshot is separate outer storage and costs linear work; ordinary offers and removals perform constant bounded-index work without resizing this fixed buffer.

Another ring design leaves one slot unused so equal indices mean empty and the next producer index reaching the consumer index means full. That design stores at most `C-1` entries unless further state distinguishes the cases. [Linux's circular-buffer documentation](https://docs.kernel.org/core-api/circular-buffers.html) discusses such conventions and specific single-producer/single-consumer memory-ordering requirements. Its power-of-two helpers and concurrency rules are not properties automatically inherited by this sequential counted-size implementation.

## Recover the previous minimum with a second stack

A single variable can record the current minimum until that value is popped, but it cannot recover the previous minimum without additional history or a new search. A minimum stack records that history alongside the ordinary value stack. On push, append the new value to the auxiliary stack whenever it is no greater than the current recorded minimum.

Because equal minima can coexist, the comparison must include equality. Push `[2,1,1]`: both copies of one need representation in the minima history. After one pop, the remaining one is still the minimum; after the second, the minimum is two. Using `<` instead of `<=` in this particular design can discard the only minimum record while an equal-valued minimum remains in the value stack.

```kotlin
import stacksqueues.*

fun main() {
    val values = MinStack()
    listOf(2, 1, 1).forEach(values::push)
    check(values.minimum() == 1)
    check(values.pop() == 1 && values.minimum() == 1)
    check(values.pop() == 1 && values.minimum() == 2)
}
```

The invariant requires the auxiliary top to equal the minimum of the current value stack, while retaining enough duplicate history that removals preserve that relationship. Pop removes from the auxiliary stack only when the popped value equals its top. Empty operations throw in the supplied implementations. Queries read a top entry in constant time; pushes and pops inherit the backing containers' amortized end-operation costs, while worst-case storage is linear in stack depth.

An alternative stores a minimum alongside every value, trading more regular storage for a simpler update rule. Arithmetic-encoding tricks require their own overflow and restoration argument. The complete ordinary two-stack version is easier to inspect and does not rely on an encoded sentinel within the Int domain.

## Build FIFO order from two LIFO stacks

Use `incoming` for newly added entries and `outgoing` for entries ready to remove. With both stacks written bottom to top, the logical queue is `reverse(outgoing) + incoming`. When outgoing is nonempty, its top is the oldest entry. Only when it is empty may all incoming entries be transferred by repeated pop and push, reversing their order.

For additions 1, 2 and 3, incoming is `[1,2,3]`. Transferring produces outgoing `[3,2,1]`, whose top is one. After removing one, a new four belongs in incoming; it must not be poured onto the still-nonempty outgoing stack ahead of two and three. The “transfer only when empty” condition preserves the global ordering invariant.

```mermaid
flowchart TB
  Start["Need peek or remove"] --> Ready{"outgoing has entries?"}
  Ready -->|Yes| Use["Use the top of outgoing"]
  Ready -->|No| Transfer["Move all incoming entries into outgoing"]
  Transfer --> Check{"outgoing now has entries?"}
  Check -->|Yes| Use
  Check -->|No| Empty["Report empty according to the API"]
```

Each accepted item is pushed into incoming once, transferred at most once and eventually removed at most once. Aggregate stack work over a sequence is linear in the number of operations and admitted items, giving amortized constant queue work when the backing end operations have that bound. A particular peek or removal can still transfer many items and take linear time; it does not have a worst-case constant latency guarantee.

The Kotlin and Python implementations expose a teaching counter for **moved elements**, separate from all stack instructions and allocation costs. The fixtures interleave adds, peeks and removals and check that moved elements never exceed admitted elements. Repeated peeks with outgoing populated do not transfer again. These are deterministic amortized arguments, not averages over a lucky distribution of calls.

Reversing the simulation direction gives a stack implemented with FIFO queues: make each push rotate existing entries behind the new one, or defer that rotation to pop. One direction pays linear work on push; the other pays it on pop. This exercise demonstrates that an ADT's order law does not prescribe an implementation's cost. A deque is often a simpler direct implementation when the problem does not restrict available operations.

## Brackets expose the value of LIFO dependencies

For balanced `()`, `[]` and `{}`, each closer must match the most recent unmatched opener. Push openers; on a closer, compare and remove the top opener; fail on mismatch or absence. Finish successfully only when the stack is empty. The string `([)]` fails because its first closer cannot skip the later `[` to reach the earlier `(`.

The supplied matcher has a declared input policy: by default any nonbracket character makes the string invalid. An optional `ignoreOther` mode preserves the common exercise variant that ignores all other units. Neither mode is a programming-language lexer: brackets inside quoted strings, escapes and comments need tokenization before structural matching. Silently ignoring other text does not implement a complete source-code parser.

An empty bracket string is balanced under this definition. An unmatched closer fails immediately, and unmatched openers remain on the stack at exit. With a fixed six-symbol alphabet, each input unit performs bounded work and the worst-case stack holds a linear number of openers. The Python tests use repeated adjacent-pair reduction as a differently structured bounded oracle, rather than duplicating the same stack loop.

## A monotonic stack represents unresolved candidates

A monotonic stack maintains an order among candidate values. Strictness depends on the query: equal values may remain, so “monotonic” does not always mean strictly increasing or decreasing. The useful invariant explains both why an item is still a candidate and why a popped item will never be needed in that role again.

For the first **strictly greater** item to the right, scan left to right and store unresolved indices. Their values are non-increasing from bottom to top. When the current value exceeds the top candidate's value, it resolves that candidate; continue popping smaller candidates. Then push the current index as a new unresolved item.

For `[4,5,2,10,8]`, the next-greater indices are `[1,3,3,-1,-1]`, corresponding to values `[5,10,10,None,None]`. Index storage tells the algorithm where to write each answer and preserves duplicate positions. A value-only `-1` sentinel is ambiguous on unrestricted signed values: `[-2,-1]` has a real next-greater value of minus one for its first entry. Returning an index with `-1` for absence avoids that ambiguity.

```kotlin
import stacksqueues.*

fun main() {
    val values = intArrayOf(4, 5, 2, 10, 8)
    val next = nextGreaterIndices(values)
    check(next.contentEquals(intArrayOf(1, 3, 3, -1, -1)))
    check(next.map { if (it == -1) null else values[it] } == listOf(5, 10, 10, null, null))
    check(nextGreaterIndices(intArrayOf(-2, -1)).contentEquals(intArrayOf(1, -1)))
    check(dailyTemperatures(intArrayOf(73,74,75,71,69,72,76,73))
        .contentEquals(intArrayOf(1,1,4,2,1,1,0,0)))
}
```

Why is the current value the **first** greater one for each popped position? Every earlier intervening value was already scanned, and none resolved that still-pending position. The current value finally satisfies the strict comparison. Equal values must not resolve one another for this query; changing `<` to `<=` changes the problem to greater-or-equal.

Every index is pushed once and popped at most once. The nested while loop therefore has linear total progress, with linear candidate/output storage. Daily temperatures uses the same resolved positions but returns `nextIndex-currentIndex`, or zero when no later warmer value exists. An actual answer distance is positive, so zero is unambiguous there. The distances are not the future temperatures themselves.

Scanning in the opposite direction or changing strictness gives different candidate invariants for previous-greater, next-smaller and related queries. Do not reuse a comparison merely because a template says “decreasing stack.” [[monotonic-stack-pattern]] develops those variants and the equality choices they require.

## Finish histogram candidates at the right boundary

For nonnegative unit-width histogram bars, ask for the largest axis-aligned rectangle under consecutive bars. If a bar of height h spans indices `[left,right)`, its area is `h*(right-left)`. A candidate stack can store indices with nondecreasing heights. A newly shorter bar establishes a right boundary for taller candidates that can no longer extend further.

When popping index p at current position r, the remaining stack top l is the boundary used by this tie convention; if absent, take `l=-1`. The candidate width is `r-l-1`. Equal-height bars may remain with a strict `>` pop condition, so one popped equal-height candidate may initially get a narrower width; the appropriate earlier equal candidate later obtains the wider span. The maximum across completed candidates captures the full rectangle.

If the input ends in increasing heights, some candidates never see a shorter real bar, but they still need a right boundary at n. The Kotlin and Java implementations explicitly flush the stack after the scan. The Python implementation uses a conceptual final height minus one, after validating all real heights nonnegative, and does not push an out-of-range index. Both approaches handle the end condition without reading a nonexistent element.

A conceptual zero can flush positive heights, but with a strict `>` comparison it does **not** pop zero-height bars. Those bars contribute zero area, so leaving them is harmless if nothing else dereferences a virtual end index. That is more precise than promising that a zero sentinel always empties the stack. The explicit-flush version is straightforward to inspect and avoids that bookkeeping issue.

For `[2,1,5,6,2,3]`, the maximum area is ten. For `[1,2,3]`, it is four, which requires considering the unfinished end candidates. For two bars of height `Int.MAX_VALUE`, the answer is `4,294,967,294`; Kotlin and Java compute height and width as Long **before multiplication**. A later cast cannot repair an overflowing Int product. Empty input returns zero, and negative heights are rejected.

Each bar enters and leaves the candidate stack at most once, so the procedure takes linear stack work and linear auxiliary indices. The largest possible nonnegative Int height times an IntArray length fits in Long, which justifies this particular arithmetic domain. It is not a bound for arbitrary BigInteger heights or physical widths supplied by another interface.

## A monotonic deque keeps window maxima alive

When the outgoing item was the maximum, subtracting it does not identify the next-largest remaining value, so a maximum needs a different maintained state from a sum. Instead, store candidate indices in a deque. Remove expired indices from the front; remove candidates no greater than the new value from the back; append the new index. The remaining values decrease from front to back, and the front identifies the maximum of the current window.

Because a newer value remains available at least as long, an older candidate no greater than it is dominated: wherever both are in a future window, the new value is at least as good and expires later. Removing the older equal candidate is safe when the result is only the maximum value; an API returning the earliest maximizing index would need a different equality policy. Indices are also essential for determining whether a candidate has expired.

The complete `slidingMaximum` requires a valid nonempty width, returns `[3,3,5,5,6,7]` for the standard width-three example `[1,3,-1,-3,5,3,6,7]`, and supports negative values. Total deque work is linear because each index is inserted and removed at most once. Candidate storage is bounded by the window width; the separate output has `n-width+1` entries.

## Logical order does not supply concurrency or processing guarantees

The examples are sequential data structures. Java ArrayDeque requires external synchronization for concurrent access. Python's documented deque end operations have their own thread-safety guarantees, but a compound “if nonempty, then remove” still needs the coordination required by its full contract. A method-level guarantee does not make every multi-operation protocol atomic.

For worker pipelines, admission, retrieval and completion accounting are distinct. Python Queue's `task_done()` reports completion for an earlier retrieval, and `join()` waits for outstanding task accounting to reach zero. Removing an item does not itself mean the work succeeded. Acknowledgement, retries and exactly-once external effects require further system design beyond an in-memory FIFO sequence.

The actual Python fixture also checks graceful `Queue.shutdown(immediate=False)` on the installed runtime: new puts fail, admitted entries can be retrieved and accounted for, then later gets report shutdown. Current documentation and executed runtime versions are recorded separately. This is a local library lifecycle check, not a complete concurrent producer/consumer or broker validation. [[synchronization-primitives]] and [[architecture-resilience-patterns]] connect the structure to coordination and failure handling.

A runtime call stack likewise supplies a logical nesting discipline rather than a universal physical-layout promise. The [JVM specification](https://docs.oracle.com/javase/specs/jvms/se17/html/jvms-2.html) allows frames to be heap allocated and a JVM stack's memory to be noncontiguous. Deep recursion can exhaust a resource, while an explicit heap-backed work stack has its own memory limits. Compiler inlining and tail-call behavior need specific implementation evidence; “recursion equals one hardware stack frame per source call” is too broad.

## Learn the abstraction by changing its requirements

Begin with order traces and explicit empty behavior, then implement repeated-minimum history and a two-stack queue. Next derive the ring's live interval and full state, followed by unresolved next-greater candidates, histogram boundaries and expiring maximum candidates. For each, state which values or indices are stored, why an entry may leave, and what a failure returns without changing.

Further exercises combine these invariants: postfix expression evaluation pops the right operand before the left, division needs a declared rounding and zero-divisor policy, a stack built from queues trades work between operations, a circular next-greater scan needs a bound on how often indices are inserted, and rainwater trapping needs a volume/height argument rather than the histogram area formula. Undo/redo needs action reversal and branching-history policies as well as LIFO storage; a stack alone does not implement a correct editor.

The [44 named Kotlin conditions](../examples/StackQueueChecks.kt) compare minimum and queue state with independent bounded sequence models, brackets with pair reduction, next-greater positions with direct scans, histograms with interval enumeration and window maxima with direct windows. Ring capacity, wraparound, nullable entries, rejection and empty-state errors have their own checks. All oracle samples remain inside named conditions.

The [Python suite](../examples/test_stacks_queues.py) has **32 named cases** covering algorithms and actual deque/Queue policies and shutdown. The [Java fixture](../examples/StackQueueJava.java) checks **22 actual conditions**, including Stack annotation state, deque behavior, duplicates, two-stack ordering, overflow-safe histogram area and bounded offers. The [combined runner](../examples/check_stacks_queues.py) executes complete chapter examples and records final hashes. The [evidence record](../../../900-system/_audits/stacks-queues-checks-2026-10-31.json) separates model cases, native conditions, repeated examples and source/visual inspection.

```bash
cd 100-foundations/cs-fundamentals/examples
python3 -m unittest -v test_stacks_queues.py
python3 stacks_queues.py
```

For further study, [Sedgewick and Wayne's treatment](https://algs4.cs.princeton.edu/13stacks/) develops these ADTs and their implementations. Its [resizing-array queue](https://algs4.cs.princeton.edu/13stacks/ResizingArrayQueue.java.html) is a concrete circular-storage variant with its own growth and invariant checks. Read implementation details alongside the abstraction and retain their cost conditions. [[cs-fundamentals-overview]] supplies the broader textbook route.

> [!question]- Why is FIFO not enough to promise FIFO completion?
> Removal order and processing duration are different. Multiple workers can remove A before B and still complete B first. Name the ordered event and processing model.

> [!question]- Why does the minimum history include duplicate minima?
> Popping one occurrence must leave a record for another equal minimum still present. This design records pushes that are less than or equal to the current minimum.

> [!question]- Why does the two-stack queue transfer only when outgoing is empty?
> Its existing top already represents the oldest admitted item. Moving newer incoming items onto it would place them ahead of older queued entries.

> [!question]- Why return next-greater indices instead of minus-one-valued answers?
> Minus one can be a real greater value for signed inputs. An index sentinel is distinct from every valid position, and an optional derived value preserves absence explicitly.

> [!question]- Why might a full bounded deque be unsuitable for pending tasks?
> Its configured append policy may discard the oldest task. Rejection, blocking and retention policies need to match the application's delivery contract.

Continue with [[hash-tables]] for lookup assumptions, [[monotonic-stack-pattern]] for candidate proofs, [[graph-algorithms]] and [[dfs-bfs-patterns]] for traversal, and [[trees-binary]] for recursive and iterative work orders.

[[linked-lists|← Linked lists]] | [[hash-tables|Hash tables →]]
