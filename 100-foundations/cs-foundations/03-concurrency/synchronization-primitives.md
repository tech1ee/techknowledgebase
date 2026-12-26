---
title: "Synchronization primitives: invariants, ownership and progress"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 36
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[os-synchronization]]"
  - "[[processes-threads-fundamentals]]"
  - "[[async-models-overview]]"
prerequisites:
  - "[[processes-threads-fundamentals]]"
  - "[[concurrency-vs-parallelism]]"
  - "[[memory-model-fundamentals]]"
---

# Synchronization primitives: invariants, ownership and progress

A synchronization primitive makes a particular coordination promise. A mutex excludes competing critical sections. A semaphore accounts for permits. An atomic operation changes one abstract value indivisibly. A condition wait coordinates a predicate with a lock, while a channel combines a message protocol with waiting and buffering. None can choose the right application invariant for you.

Start with a transfer between two in-memory balances. If their sum must stay constant, protecting each integer independently does not make the transfer atomic. If cancellation arrives after the debit but before the credit, releasing a lock makes the data accessible again without repairing the sum. Correctness requires defining the transaction boundary, the failure policy and every reader's access protocol together.

[[os-synchronization]] develops OS locks, condition predicates, publication, bounded queues and shutdown. This chapter follows those contracts into Kotlin coroutines and JVM atomics, with links to [[jvm-memory-model]] for Java ordering. Read [[concurrency-vs-parallelism]] first: a logical race can occur through suspension on one carrier, even without simultaneous machine instructions.

The [complete Kotlin lab](examples/SynchronizationContracts.kt) and [local runner](examples/check_runtime_sync.py) make the counterexamples observable with gates and owned workers. They use Kotlin 2.4.21, kotlinx.coroutines 1.11.0 and Java 17. Current Java 27 documentation is cited for API semantics; this is not a claim that Java 27 was executed.

## Define the invariant before choosing the primitive

An **invariant** states what must hold whenever another participant is allowed to observe a protected object. During an update, internal fields can temporarily violate it if the access protocol prevents observers from entering and the operation restores the invariant before release. A public method that reads without participating in that protocol breaks the reasoning, even if all writers lock correctly.

A **data race** has a language-specific definition involving conflicting accesses and missing required synchronization. A **logical race** is broader: the result violates a requirement because independently valid steps interleave. Java atomic reads and writes can be individually well-defined while a read–compute–write sequence loses an update. Database check-then-write and duplicate-request races have the same shape across different boundaries.

Suppose two operations each increment an `AtomicInteger` by reading it and later setting the old value plus one. Both operations can read zero before either writes, so each later stores one and loses the other operation's increment. The lab forces both reads to finish before either write, making the final value of one reproducible. Each access is atomic, but only `incrementAndGet()` supplies the needed indivisible read–modify–write operation in this example, as specified by the [AtomicInteger contract](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/concurrent/atomic/AtomicInteger.html).

```mermaid
sequenceDiagram
    participant A as Operation A
    participant X as Atomic counter
    participant B as Operation B
    A->>X: get returns 0
    B->>X: get returns 0
    Note over A,B: Owned gate holds both operations after reading
    A->>X: set 1
    B->>X: set 1
    Note over X: Final value 1 loses one logical increment
```

Two atomic balances still do not form one atomic pair. After a debit from 100 to 70 and before a credit from 100 to 130, an observer can see a total of 170. A mutex around the full operation and all observations is one solution. Another is publishing an immutable pair through one atomic reference, provided the update, validation and retries all operate on that single snapshot. This does not make a separate database write or payment atomic with the snapshot.

**Safety** means a prohibited event does not occur, such as two owners entering the same critical section. **Progress** concerns completion under stated scheduling and failure assumptions. **Starvation freedom** requires that an eligible participant eventually succeeds; **bounded waiting** imposes a stronger bound in the chosen model. Mutual exclusion alone provides neither. A permanently suspended lock holder can satisfy exclusion while preventing everyone else from progressing.

## A mutex protects a protocol, not merely a line of code

A mutex is effective when all accesses that must agree use the same lock, the protected storage remains alive, and the owner releases it only after restoring the invariant. A private lock reduces interference from unrelated callers. One coarse lock can be a clear and correct starting point; splitting it should follow an identified contention problem and an explicit new ownership scheme.

JVM monitors used by `synchronized` are reentrant and associated with Java thread ownership. A contending acquisition blocks that Java thread. This is not an unconditional statement that an OS carrier must remain pinned in every modern JVM configuration; [[processes-threads-fundamentals]] explains the virtual-thread release boundaries. A short non-suspending synchronized helper can also be called from a suspend function. The enclosing function's modifier does not decide the helper's semantics.

Kotlin's [coroutine Mutex](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/) is non-reentrant. Calling `lock()` again while already holding it does not become safe because execution is on the same thread or in the same coroutine. Without a diagnostic owner token, a nested acquisition can wait on its own release. A non-null token is compared by identity and detects an attempted acquisition with that same token.

These tokens are a debugging aid, not an automatically inferred coroutine identity or a security boundary. [Unlock](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/unlock.html) refuses an unlocked mutex or a mismatching token. The API does not enforce the universal rule “only the physical thread that locked it may unlock it.” That rule belongs to particular thread-owned mutex APIs and cannot be transferred to every object named Mutex.

On the JVM, an unlock of this coroutine mutex happens-before a subsequent successful acquisition of the same mutex. A failed `tryLock()` has no such memory effect. The [Java memory model](https://docs.oracle.com/javase/specs/jls/se27/html/jls-17.html) likewise defines ordering relationships rather than requiring a literal cache flush to a single main-memory location. `volatile` reads and writes have specified atomicity and ordering, but `counter++` remains a compound operation.

## Suspension retains ownership; cancellation needs cleanup

Waiting for a held coroutine mutex can suspend the caller, allowing its carrier to run something else. Once acquired, the mutex remains held across suspension inside its action. This preserves exclusion but can make the critical section long. A suspending network request under a global cache mutex can block unrelated cache users for the request's entire lifetime. A mutex changes ownership rules; it does not make slow work fast.

Use [withLock](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/with-lock.html) so normal return, failure and cancellation release an acquired mutex. The [lock acquisition contract](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/lock.html) is cancellable while waiting and includes prompt cancellation handling if ownership was obtained during the suspended acquisition. An immediately successful acquisition is not a general cancellation checkpoint for a tight loop.

```mermaid
flowchart LR
    Q[Wait for mutex] -->|acquired| H[Hold mutex]
    Q -->|cancelled while waiting| N[No critical-section entry]
    H --> S[Suspend inside action]
    S -->|resume| H
    H -->|return or throw or cancellation| F[withLock finally releases]
    F --> R[Next owner may enter]
```

The following complete example can run with the same Kotlin and coroutine dependencies as the lab. It deliberately cancels a holder while the action is suspended, joins its cleanup, and confirms a later owner can acquire the mutex. The timeout bounds a failed demonstration; it is not a latency guarantee for real systems.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

fun main() = runBlocking {
    withTimeout(5_000) {
        val mutex = Mutex()
        val entered = CompletableDeferred<Unit>()
        val holder = launch(start = CoroutineStart.UNDISPATCHED) {
            mutex.withLock {
                entered.complete(Unit)
                awaitCancellation()
            }
        }
        entered.await()
        check(mutex.isLocked)
        holder.cancelAndJoin()
        check(!mutex.isLocked)
        mutex.withLock { println("ownership available after cleanup") }
    }
}
```

Releasing ownership is only resource cleanup. It does not roll back mutations already made. If a debit must not remain alone, either compute and validate the replacement before publishing it in a short non-suspending commit, or define compensation and persistence behavior appropriate to the operation. Do not wrap arbitrary remote work in a large non-cancellable region to imitate a transaction. [[databases-transactions-acid]] explains the stronger guarantees a database can provide inside its own boundary.

The lab also holds a mutex across a forced suspension between two field changes. An observer using the same mutex cannot see that intermediate state and sees the completed pair after release. This is evidence about cooperating accesses. It cannot protect a reader that bypasses the lock or make an externally visible side effect reversible.

## A semaphore accounts for capacity over a lifetime

A semaphore represents available permits. Acquiring one reduces availability or waits; releasing returns one and can admit a waiter. A permit normally spans the full resource lifetime, including suspension, rather than just the short code segment that starts an operation. Four suspended requests can overlap through a dispatcher view limited to one executing segment; two permits still cap their admitted lifetimes at two. The runnable comparison is in [[concurrency-vs-parallelism]].

[Kotlin Semaphore](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/) does not track an owner like a thread-owned mutex. It does track its capacity contract. In kotlinx.coroutines 1.11.0, `Semaphore(0)` is invalid. To start with zero available permits, construct a positive capacity with all permits initially acquired, such as `Semaphore(1, acquiredPermits = 1)`. The [factory signature](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore.html) distinguishes capacity from initial acquisition.

[Acquire](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/acquire.html) processes suspended acquirers in FIFO order and supports prompt cancellation. [Release](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/release.html) rejects over-release. FIFO for the known wait queue does not promise a scheduler deadline, equal CPU time or bounded completion when a holder never releases. The lab establishes the queue order explicitly before testing the handoff.

[withPermit](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/with-permit.html) brackets acquisition and release. A cancelled waiter must not steal a permit, and a cancelled holder must return its permit after the action's cleanup. The lab checks these separately, including retention across suspension and rejection of an extra release. The semaphore does not close a socket, refund a remote charge or decide whether an interrupted operation is safe to retry.

A binary semaphore can enforce exclusion if every participant follows a suitable protocol, but it is not interchangeable with every mutex. Ownership, reentrancy, fairness, cancellation, maximum count and priority inheritance are API-specific. A mutex is not guaranteed to implement priority inheritance merely because it has an owner; a semaphore's absence of ownership does not excuse incorrect permit accounting.

## Wait for a predicate or communicate a message

A monitor combines protected state with operations that wait for conditions on that state. Java [Condition](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/concurrent/locks/Condition.html) associates waiting with a particular lock: waiting atomically releases that lock and suspends, then reacquires it before continuing. The waiter rechecks the predicate in a loop. A notification is not the predicate, and spurious wakeups are permitted. The complete native queue in [[os-synchronization]] demonstrates the analogous protocol.

Simply adding `Mutex` to `Channel` does not automatically reproduce a monitor's atomic check–release–wait relationship. Likewise, two item/space semaphores around an unprotected mutable buffer do not make its insertion and removal operations safe. A correct queue must coordinate both its storage invariant and its wakeup/accounting protocol, including failure between reservation and publication.

For ordinary coroutine producer–consumer code, a bounded [Channel](https://kotlinlang.org/docs/channels.html) often supplies the needed message and backpressure abstraction directly. This complete example owns its producer, closes normally after sending, drains buffered items and joins the producer. Run it with the same dependencies as the preceding example.

```kotlin
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.Channel

fun main() = runBlocking {
    withTimeout(5_000) {
        val messages = Channel<Int>(capacity = 1)
        try {
            val producer = launch {
                try {
                    for (value in 1..3) messages.send(value)
                } finally {
                    messages.close()
                }
            }
            val received = mutableListOf<Int>()
            for (value in messages) received += value
            producer.join()
            check(received == listOf(1, 2, 3))
            println(received)
        } finally {
            messages.cancel()
        }
    }
}
```

Normal close allows buffered values to drain and rejects new sends. Cancellation is a separate failure/cleanup operation. The full lab forces a second send to suspend behind capacity one, receives the first item, closes, drains the second, then tests send rejection. Sending an object reference also does not deep-copy it or prohibit the sender from mutating it afterward. Ownership of mutable payloads remains part of the application protocol.

## Atomic snapshots, StateFlow and retryable transformations

[AtomicReference](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/concurrent/atomic/AtomicReference.html) can publish one immutable state object. A compare-and-set operation checks the expected reference and conditionally replaces it; a stale expected reference fails. The operation's result and memory effects are defined by its API. Do not assume every source-level CAS maps to one particular machine instruction across every target and runtime.

A CAS update loop reads a snapshot, computes a candidate, and retries if another operation changed the expected state. The transformation can run several times. It should not send an email, issue a payment or append an irrevocable audit event merely because the candidate was computed. Even a successful local CAS does not atomically commit an external effect.

[MutableStateFlow.update](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/update.html) explicitly permits repeated evaluation of its transformation under concurrent updates. The lab pauses one transformation on an owned worker, commits another update, and releases the first. Its transform runs twice while its logical increment commits once. This tests a real retry, rather than hoping random contention happens during a short benchmark.

Use a pure transformation such as `state.update { old -> old.copy(name = nextName) }` over a suitably immutable value. A mutable list stored inside that value is not made safe by the outer flow. [StateFlow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/) uses equality-based conflation, and a slow collector can skip intermediate states. It is a state holder, not a durable event log guaranteeing delivery of every transition. Its current implementation notes also describe an internal lock; “atomic API” does not mean “wholly lock-free implementation.”

## Deadlock requires analyzing the dependency graph

For the classical resource model, the Coffman conditions identify mutual exclusion, holding while waiting, resources that cannot simply be taken away, and circular waiting. They describe the ingredients for deadlock under that model. Their presence as general system capabilities does not prove that the current execution is deadlocked. With multiple resource instances, a cycle in a resource-allocation graph alone also need not prove deadlock.

A stable total lock order prevents cycles among acquisitions that all follow that order. Give distinct accounts a stable, unique rank, handle a same-account transfer explicitly, and acquire lower before higher. Nested acquisition still holds one lock while waiting for the next; it does not become an atomic “acquire everything at once” operation. The order also does not protect against waiting on an unrelated channel or pool dependency while holding a lock.

```mermaid
flowchart LR
    A[Task A holds lock 1] -->|waits for lock 2| B[Task B holds lock 2]
    B -->|waits for lock 1| A
    O[Shared total order: lock 1 before lock 2] --> P[Competing tasks first contend for lock 1]
    P --> Q[No cycle made from these ordered acquisitions]
```

[Kotlin tryLock](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/try-lock.html) is an immediate attempt with an optional owner token; it has no `timeout` parameter. A cancellable acquisition can be enclosed in a timeout with correct ownership cleanup, but a timeout is a bounded waiting policy, not automatic rollback or forced resource preemption. Repeated symmetric retries can still livelock, starve or duplicate an effect already sent elsewhere.

Deadlock can involve one task reacquiring a non-reentrant lock, two tasks exchanging channel messages, or a pool worker waiting for a child queued on its occupied pool. [[processes-threads-fundamentals]] supplies a controlled pool snapshot with an external release. Treat sockets, permits, callbacks and executor capacity as possible graph edges alongside explicit mutexes. Do not call a subsystem deadlock proof a proof about the entire application.

## Scheduling changes the cost of waiting

Priority inversion occurs when a higher-priority task waits for a resource held by a lower-priority task whose execution can be delayed by other work. Priority inheritance temporarily raises an owner's effective priority under a supporting protocol. It does not shorten the critical section or solve unrelated dependency cycles. [[os-scheduling]] and [[os-synchronization]] explain the OS mechanisms and their limits.

Michael B. Jones's [1997 Pathfinder account](https://www.cs.cornell.edu/courses/cs614/1999sp/papers/pathfinder.html), reporting David Wilner's conference explanation, describes an information-bus mutex, intervening medium-priority communication work, watchdog resets and enabling the VxWorks mutex's priority-inheritance option. This is a useful documented account, not a justification for assigning every financial outage to a race or claiming that every mutex automatically boosts priorities.

A spinlock actively retries while a blocking lock can park a waiter. Neither is universally faster. Critical-section duration, holder scheduling, contention, preemption, cache traffic and runtime policy determine the cost. On a preemptive single-core system, a spinning thread can eventually be preempted so the holder runs; claiming it is logically impossible for the holder to run is wrong. Spinning can still waste its time slice and become disastrous under unsuitable priority or non-preemptible conditions.

A reader–writer lock admits compatible readers while excluding writers, but bookkeeping and scheduling can outweigh its benefit. [ReentrantReadWriteLock](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/concurrent/locks/ReentrantReadWriteLock.html) documents fairness choices and permits write-to-read downgrading, while a reader cannot directly upgrade to its write lock. Read-heavy frequency alone is insufficient evidence of a speedup. Compare realistic workloads, including writer latency, before adding complexity.

## Linearizability, progress and the limits of CAS

**Linearizability** means an object's concurrent operations can be explained by a legal sequential history that respects the real-time order of non-overlapping completed operations. Each operation appears to take effect at a point between invocation and response. [Herlihy and Wing's paper](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf) develops the definition and its locality property: independently linearizable objects compose into a linearizable system of those objects.

That locality does not turn a client sequence of several operations into one atomic operation. Reading two individually linearizable balances can still observe different moments. Database serializability concerns transaction histories; strict serializability adds real-time constraints. These are related specifications with different units of operation, not interchangeable words for “thread-safe.” Follow [[databases-transactions-acid]] for transaction boundaries.

A **lock-free** algorithm guarantees system-wide progress in its stated model even if an individual operation repeatedly loses. A **wait-free** algorithm additionally bounds each operation's own steps under its model. A **blocking** algorithm may depend on another participant's progress. These are properties of algorithms and operations, not labels bestowed by using an atomic variable. A lock-free update does not guarantee a wall-clock deadline when its executing thread is not scheduled.

[Herlihy's Wait-Free Synchronization](https://cs.brown.edu/~mph/Herlihy91/p124-herlihy.pdf) compares the consensus power of abstract shared objects in an asynchronous model with process failures. The consensus number is the largest number of participants for which objects of that type, with atomic registers, can solve wait-free consensus. It is not the number of threads a hardware instruction can run efficiently.

| Abstract object type | Consensus number in the classical hierarchy | Meaning |
|---|---|---|
| Read/write registers | 1 | Insufficient for deterministic wait-free consensus between two participants in this model. |
| Test-and-set, swap and standard FIFO queue objects | 2 | Stronger than registers, but insufficient for arbitrary larger consensus. |
| Compare-and-swap | Unbounded | Supports universal constructions for any fixed finite participant count under the model. |

A universal construction establishes computability under assumptions; it does not provide a practical, allocation-free, bounded-memory implementation for every application. Lock-free linked structures also need safe memory reclamation and protection against problems such as ABA, where a value changes away and back while a stale observer assumes nothing changed. [[memory-safety-ownership]] explains why lifetime safety remains a separate obligation.

Use mature concurrent collections according to their individual contracts. [ConcurrentHashMap](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/util/concurrent/ConcurrentHashMap.html) supports concurrent access and retrievals that generally do not block, but describing the whole implementation and all operations as lock-free is incorrect. Its aggregate observations and multi-step client actions also require their own reasoning. Performance and progress claims should name the operation, runtime and workload.

## Choose by the obligation you need to satisfy

| Obligation | Useful starting point | Boundary to check |
|---|---|---|
| Publish a fixed snapshot | Immutable data with safe publication | Reachable mutable objects and publication ordering. |
| Update one counter | An appropriate atomic read–modify–write | Compound conditions, overflow and external effects. |
| Preserve a multi-field invariant | A private mutex or one immutable atomic snapshot | Every observer follows the protocol; failure restores the invariant. |
| Bound admitted resource lifetimes | Semaphore around the full lifetime | Cancellation, cleanup, release balance and local versus fleet scope. |
| Transfer messages with backpressure | Bounded channel with an owner | Payload ownership, close/drain/cancel behavior and consumer failure. |
| Wait for protected state | Condition predicate plus its associated lock | Atomic release/wait, rechecking and shutdown. |
| Publish current UI state | Immutable StateFlow value with pure update | Conflation, repeated transform and absence of event durability. |

Confinement can simplify mutation when all accesses stay within the chosen boundary. However, a coroutine dispatcher view with execution parallelism one permits interleaving across suspension; it is not automatically a transaction boundary. Message passing likewise moves the coordination obligation into a protocol. Choose the simplest mechanism that expresses the actual invariant, then measure and refine it.

## Evidence, further study and questions

The local runner passes **41 native Kotlin/JVM conditions**: controlled atomic lost updates, incomplete multi-field observations, immutable-reference CAS, owner-token refusals, mutex waiting and cleanup, suspension-protected observations, semaphore capacity/cancellation/FIFO, channel backpressure/draining and a forced StateFlow retry. All owned scopes join, channel resources close or cancel, and the two-worker executor terminates. Existing compiler/dependency jars remain unchanged. The two complete chapter examples compile and run separately; their overlapping checks are not new cases. See the [execution record](../../../900-system/_audits/runtime-synchronization-checks-2026-10-30.json).

The gates establish the interleavings claimed by these examples. They do not enumerate all schedules, benchmark throughput, execute a custom memory-reclamation algorithm, or validate Native/JS/Wasm behavior. The [OS synchronization lab](../../operating-systems/examples/synchronization_queue_lab.c) provides a separate native queue/publication exercise rather than being counted again here.

For historical roots, read Dijkstra's [Cooperating Sequential Processes, EWD 123](https://www.cs.utexas.edu/~EWD/transcriptions/EWD01xx/EWD123.html), especially its mutual-exclusion development, semaphore primitives and bounded buffer. It credits Dekker's early solution. Peterson's later *Myths About the Mutual Exclusion Problem* is identified by its [1981 publication record](https://api.crossref.org/works/10.1016/0020-0190%2881%2990106-X); that metadata is not a read-through of its proof. Do not copy historical register pseudocode into a modern language without specifying its memory model.

Coffman, Elphick and Shoshani's *System Deadlocks* is verified here through its [1971 bibliographic record](https://api.crossref.org/works/10.1145/356586.356588). The Herlihy and Herlihy–Wing papers above are the primary routes into universality and linearizability; selected definitions, hierarchy and locality sections were checked. For a longer textbook path, Maurice Herlihy and Nir Shavit's [*The Art of Multiprocessor Programming*](https://cs.brown.edu/~mph/) and M. Ben-Ari's [*Principles of Concurrent and Distributed Programming*](https://raw.githubusercontent.com/motib/concurrent-distributed/master/README.md) develop algorithms and proof techniques beyond these examples. Check the author and edition when obtaining a book; no claim of complete book review is made here.

> [!question]- Why can two atomic get/set increments produce one?
> Each access is indivisible, but the combined operation is not. Both operations can read the same old value before either writes. Use an atomic read–modify–write or protect the whole sequence.

> [!question]- Does withLock make an interrupted transfer safe?
> It releases acquired ownership but does not restore a debit already made. Define a commit boundary or recovery protocol so the invariant holds before other participants observe the object.

> [!question]- Does a StateFlow update lambda run exactly once?
> No. Concurrent modification can cause repeated evaluation. Keep transformations pure, and handle external effects with their own durable protocol.

> [!question]- Why does a total lock order not prove the whole service deadlock-free?
> It rules out cycles formed by compliant ordered acquisitions. Channel waits, pool capacity, callbacks, reentry and other resources can add dependencies outside that proof.

Continue to [[async-models-overview]] to connect these local coordination contracts with task lifetimes, cancellation and stream backpressure. Return to [[os-synchronization]] for predicate waits and native publication, [[concurrency-vs-parallelism]] for dispatcher/resource limits, and [[cs-foundations-overview]] for the remaining learning route.
