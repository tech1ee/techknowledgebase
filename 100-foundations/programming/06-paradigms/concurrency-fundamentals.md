---
title: "Concurrency Fundamentals: Threads, Coroutines, and Synchronization"
created: 2025-12-22
modified: 2026-11-06
aliases:
  - "Concurrency Fundamentals: потоки, корутины, синхронизация"
type: deep-dive
status: reviewed
confidence: high
tags:
  - topic/programming
  - deep-dive/paradigms
  - concurrency
  - parallelism
  - coroutines
  - threads
  - level/intermediate
related:
  - "[[programming-overview]]"
  - "[[jvm-concurrency-overview]]"
  - "[[architecture-resilience-patterns]]"
  - "[[functional-programming]]"
  - "[[error-handling]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[solid-principles]]"
reading_time: 25
difficulty: 6
---
# Concurrency Fundamentals: Threads, Coroutines, and Synchronization

Concurrency is how a program makes progress on multiple activities whose steps may overlap. Parallelism is the narrower case in which instructions execute at the same time on different processing resources. A single-core program can be concurrent by switching among tasks while they wait; a multi-core program can execute independent CPU work in parallel. The distinction matters because adding tasks can improve responsiveness or throughput, but it can also introduce ordering bugs, contention, memory use, cancellation complexity, and operational cost.

This chapter starts with a shared counter, then builds the concepts needed to reason about threads, coroutine tasks, synchronization, message passing, and stream processing. It uses Kotlin/JVM for the runnable lab while comparing its behavior with the Java Memory Model, Go's memory model, and Java virtual threads. The examples are deliberately small: they teach contracts and failure modes, not a production scheduler or database.

**Prerequisites:** basic functions and objects, [[os-processes-threads]], and the idea that a reference can be shared. Readers who want the runtime and compiler side can continue to [[jvm-concurrency-overview]] and [[kotlin-coroutines]].

~~~mermaid
flowchart LR
    A[Several activities] --> B{What overlaps?}
    B -->|Waiting on I/O| C[Concurrency can improve throughput]
    B -->|CPU computation| D[Parallel execution may reduce elapsed time]
    C --> E[Choose task lifetime and cancellation]
    D --> E
    E --> F{Shared mutable state?}
    F -->|No| G[Prefer independent values or messages]
    F -->|Yes| H[Define invariant and synchronization]
    G --> I[Bound work and observe failures]
    H --> I
~~~

## 1. The first question: what does “at once” mean?

Imagine two requests increment a shared counter. Each increment is usually a read, an addition, and a write. If both requests read the old value before either write occurs, both may write the same new value. One increment disappears. The code can look sequential in source while its executions overlap in time.

Concurrency describes the *structure* of that execution: several tasks are in progress and the scheduler may interleave their steps. Parallelism describes *simultaneous execution*: two or more instructions are running on separate cores or processors at the same time. They often occur together, but neither word means “many threads” by itself.

| Workload | Useful goal | Common starting point | What it does not guarantee |
|---|---|---|---|
| Many independent network or file waits | Keep requests moving without occupying a worker for every wait | Asynchronous I/O, coroutines, or virtual threads | Lower latency for the remote service, or unlimited safe concurrency |
| CPU-heavy independent calculations | Use available cores | A bounded worker pool or parallel algorithm | A speedup when work is too small, memory-bound, or contended |
| Several operations that protect one invariant | Preserve correctness | A lock, atomic operation, transaction, or single-owner message loop | That the whole workflow is atomic or fair |
| A stream of produced and consumed items | Control rate and memory | A bounded queue or backpressure-aware stream | Durable delivery or exactly-once processing |

The boundary between “I/O-bound” and “CPU-bound” is an observation about the operation, not a permanent property of a function name. A database call that looks like I/O can also spend CPU time serializing results. Measure the bottleneck before increasing the number of workers.

### Tasks, threads, coroutines, and virtual threads

These terms describe different layers. A **process** owns an address space and operating-system resources. An **operating-system thread** is a schedulable execution context managed by the kernel. A **platform thread** on the JVM normally corresponds to a native thread. A **virtual thread** is a Java thread scheduled by the runtime over a smaller set of carrier threads. A **coroutine** is a suspendable computation whose continuation can be resumed later; it is not permanently attached to a particular operating-system thread. An application **task** is a unit of work whose lifetime and result are defined by the program.

| Abstraction | Usually answers | May run in parallel? | Typical cost or constraint |
|---|---|---|---|
| Process | What is isolated and owned? | Yes, with other processes | Separate address space and process resources |
| Platform thread | Which synchronous call stack is executing? | Yes, subject to cores and scheduling | Native thread resources and stack reservation |
| Java virtual thread | Which Java thread-per-task call stack is executing? | Yes, when scheduled on distinct carriers | Much lighter than platform threads, but not free; CPU work still competes for cores |
| Kotlin coroutine | Which suspendable task and parent scope own this work? | Only if the selected dispatcher/runtime uses multiple threads | Cheap suspension, but task creation and retained state still consume resources |
| Event-loop callback | Which callback is ready to run on this loop? | The loop itself is usually single-threaded | Blocking it delays unrelated callbacks on that loop |

A `suspend` function does not automatically switch threads. Suspension only makes it possible for the coroutine to yield when it reaches a suspending operation. A coroutine can resume on a different worker if its context and dispatcher allow that. Conversely, launching many coroutines on one event loop creates concurrency without CPU parallelism.

### Concurrency and parallelism are not opposites

They are separate properties. A system can be concurrent but not parallel, parallel but exposed through a sequential API, both, or neither. Four CPU-intensive tasks on four cores can make progress in parallel. Several tasks waiting on one core can still be concurrent if the runtime switches among them. A program that starts four threads but protects all useful work with one global lock has multiple threads, but little useful parallelism.

The classic “concurrency is about dealing with many things; parallelism is about doing many things simultaneously” is a helpful mnemonic, not a formal definition. A scheduler, runtime, and hardware jointly determine which tasks overlap and execute at the same time.

## 2. Correctness starts with ordering and invariants

Before choosing a thread pool, write down the property that must remain true. Examples include “the balance never goes negative,” “each job is acknowledged at most once,” or “the published configuration is internally consistent.” Then ask which operations can observe or change the values involved. This shifts the discussion from “add a mutex” to “what is the critical state transition?”

### Interleavings and race conditions

A **data race** is a language-memory-model term for conflicting accesses to the same memory, at least one a write, without the required ordering or synchronization. In Java, the Java Language Specification defines data races and the happens-before relation. Other languages define their own rules; do not assume that a race that “works on my processor” is valid in another language.

A **race condition** is a broader application-level bug in which the result depends on timing or ordering. It can occur even when individual operations are thread-safe. For example, “check that a filename is unused, then create it” has a race between the check and the creation; a synchronized map does not make the two-call sequence atomic. Data races are one source of race conditions, but the terms are not interchangeable.

The shared-counter scenario is a lost update:

1. Task A reads `count = 0`.
2. Task B reads `count = 0`.
3. A writes `1`.
4. B writes `1`.

The final value is `1` even though two increments completed. The bug is not that the scheduler made a “bad” choice: the program failed to define a synchronization contract for a compound state transition.

### Atomicity, visibility, and ordering

Concurrency discussions often mix three questions:

- **Atomicity:** can an operation be observed as one indivisible step?
- **Visibility:** when one task writes, what must another task observe?
- **Ordering:** which operations are guaranteed to happen before others?

An atomic counter makes a single increment indivisible. It does not automatically make a multi-field invariant atomic. A volatile field can establish visibility and ordering under the Java Memory Model, but `volatileCount++` is still a read-modify-write sequence, not an atomic increment. Use an atomic class for one supported atomic variable operation, or protect the whole invariant with a lock or other protocol.

The **happens-before** relation is a partial order: when event A happens-before event B, the model supplies a relevant ordering and visibility guarantee. If neither event orders before the other, they are unordered by that relation; this does not mean they occurred at the same physical instant. Lamport introduced the relation for reasoning about distributed events. Language memory models define their own synchronization rules and are not identical to the original distributed-systems formulation ([Lamport’s paper](https://lamport.azurewebsites.net/pubs/time-clocks.pdf); [Java Language Specification, Chapter 17](https://docs.oracle.com/javase/specs/jls/se25/html/jls-17.html)).

In Java, examples of specified synchronization include actions before `Thread.start()` happening-before actions in the started thread, and actions in a thread happening-before another thread successfully returns from joining it. A write to a volatile variable happens-before a subsequent read of that same variable. Unlocking a monitor happens-before a later lock of that monitor. These rules provide a basis for publishing data safely; they do not mean every pair of operations has a total order.

The Go memory model provides a different language-specific specification. It documents synchronization relations for goroutine communication and warns that data races can invalidate ordinary reasoning. A Kotlin/JVM project should use the JVM and coroutine-library contracts that apply to its code; the Go rules are useful comparison, not Kotlin rules ([Go Memory Model](https://go.dev/ref/mem)).

### Sequential consistency is a model, not a performance estimate

Sequential consistency means that a concurrent execution can be understood as a single total order of operations that preserves each participant’s program order. It is an intuitive model for reasoning, but it is not the default promise for every unsynchronized program. Java defines a memory model with specific synchronizes-with and happens-before rules; the Go memory model likewise gives explicit conditions.

Do not teach that every real processor simply “reorders instructions” or that a sequentially consistent implementation must always be slow. The relevant question is what ordering the language and API guarantee for a particular program. A compiler or processor may choose implementations that preserve those guarantees. Correctness comes from using the documented synchronization contract, not from guessing about one machine’s observed execution.

### Safety, liveness, and linearizability

A **safety property** says that something bad never happens—for example, two tasks do not simultaneously enter a critical section that must be exclusive. A **liveness property** says that something good eventually happens—for example, a waiting task is not postponed forever. A program can be safe but make no progress, or make progress while violating its invariant.

Terms such as *deadlock-free*, *lock-free*, and *wait-free* have formal meanings in concurrent algorithms. Informally:

- **Deadlock:** a set of tasks is permanently unable to proceed because each waits on a dependency that cannot be released.
- **Starvation:** a particular task is repeatedly denied progress while others continue.
- **Lock-free algorithm:** system-wide progress is guaranteed; some operation completes despite contention, but an individual caller may starve.
- **Wait-free algorithm:** each participating operation completes in a bounded number of its own steps, independent of other participants.

A semaphore, mutex, or “atomic” data type is not automatically lock-free or wait-free. State the progress guarantee of the specific algorithm and API. The classic paper by Herlihy and Wing defines **linearizability** for concurrent objects: each completed operation should appear to take effect atomically at some point between its invocation and response, while respecting real-time order for non-overlapping operations. A linearizable counter is stronger than merely having an atomic field; a collection of separately atomic operations may still fail to implement one linearizable higher-level operation ([Herlihy and Wing, “Linearizability: A Correctness Condition for Concurrent Objects”](https://cs.brown.edu/~mph/HerlihyW90/p463-herlihy.pdf)).

## 3. Choose how state is owned

The safest synchronization is often to avoid shared mutable state. If tasks compute from independent inputs and return values, there may be nothing to lock. If state must be shared, prefer a small owner and a narrow protocol over many callers each updating fields independently.

### Three common approaches

1. **Immutability and independent results.** Give each task an immutable input, let it compute locally, and combine results after completion. This reduces races but does not solve duplicated side effects or stale distributed data.
2. **Shared state with synchronization.** Use a mutex or lock around the complete invariant-preserving operation. Keep the critical section short. Do not suspend, block on I/O, call unknown callbacks, or acquire unrelated locks while holding it unless the protocol explicitly accounts for those effects.
3. **Message passing and single ownership.** Send commands to one owner that serializes updates to its state. This can make invariants easier to reason about, but the mailbox needs backpressure, failure ownership, shutdown, and throughput policies.

A database transaction, actor mailbox, coroutine `Mutex`, Java monitor, atomic primitive, and operating-system semaphore solve different problems. Pick by contract, not by name similarity.

### Locks, mutexes, atomics, and semaphores

A **mutex** grants one owner at a time. In `kotlinx.coroutines`, `Mutex` suspends the waiting coroutine instead of blocking its thread, and its documented JVM memory semantics provide a happens-before relation from unlock to a subsequent successful lock. It is non-reentrant: attempting to lock it again from the owner suspends rather than re-entering ([Mutex API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/)).

An **atomic variable** can make selected operations on one location indivisible. It is appropriate for a counter or a compare-and-set state machine when the full invariant fits that operation. It is not a drop-in replacement for locking several related fields.

A **semaphore** has a number of permits. It is normally used to limit concurrent access to a scarce resource or cap active work. A permit count of one can enforce exclusive admission, but a semaphore is not automatically equivalent to an ownership-aware mutex: its API, fairness, cancellation behavior, and memory guarantees differ. In coroutines, `Semaphore.withPermit` pairs acquisition and release safely, and the API documents FIFO order for suspended acquirers ([Semaphore API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/)).

A database transaction protects a database-defined unit of work according to that database’s isolation and durability contract. It cannot automatically make an HTTP call, queue publish, and database update one atomic transaction. Cross-system effects need idempotency, an outbox/saga, compensation, or reconciliation; see [[resilience-patterns]].

### Avoiding deadlock without promising too much

The Coffman conditions describe four conditions associated with deadlock in a resource-allocation model: mutual exclusion, hold-and-wait, no forced preemption, and circular wait. Breaking one can prevent that class of deadlock, but it does not prove the whole program correct or guarantee fairness.

A common preventive rule is to acquire multiple locks in a consistent global order. Other options include shortening lock scope, avoiding nested locks, using a single state owner, or using a timed/try-lock policy where failure has a well-defined response. Arbitrary timeouts can hide a stuck invariant or create partial work; they are not a substitute for a clear protocol. Livelock and starvation are different failures: tasks may keep running while a particular goal never completes.

## 4. Kotlin coroutines: task lifetime and execution context

A coroutine is a suspendable computation. It can pause at a suspension point without holding an operating-system thread for the entire wait, then resume according to its coroutine context. Kotlin specifies suspend functions using a generated continuation parameter; platform implementations may differ. The source-level `suspend` modifier is not itself a promise of parallel execution ([Kotlin specification](https://kotlinlang.org/spec/asynchronous-programming-with-coroutines.html)).

### Launch, result, and parent scope

`launch` starts a child task whose useful result is completion; it returns a `Job`. `async` starts a child task that produces a value and returns a `Deferred<T>`, which is observed through `await`. Both are builders on a `CoroutineScope`. A returned `Job` or `Deferred` is not a reason to discard ownership: the caller must decide who waits, cancels, or handles failure.

Structured concurrency keeps child work within an owning scope. A `coroutineScope { ... }` suspends until its children complete; if a child fails, ordinary parent-child propagation cancels the scope and sibling work. `async` stores its result or exception for `await`, but under a regular parent its failure can still cancel the parent before the caller reaches `await`. Supervisor scopes change how child failures affect siblings; they do not suppress parent cancellation or remove the obligation to observe results. The official [coroutine basics](https://kotlinlang.org/docs/coroutines-basics.html), [context and dispatchers guide](https://kotlinlang.org/docs/coroutine-context-and-dispatchers.html), [coroutine exception guide](https://kotlinlang.org/docs/exception-handling.html), and [coroutine scope API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/coroutine-scope.html) describe these contracts. For ordinary failures and translation boundaries, see [[error-handling]].

A scope should match the owner’s lifetime: a request, screen, service component, or explicitly managed background worker. `GlobalScope` removes the clear lifetime relationship and is rarely appropriate for application work. A child task must not outlive the resource, request context, or user action it relies on unless ownership is deliberately transferred.

### Dispatchers choose execution resources

A dispatcher determines where and how coroutine continuations are scheduled; it does not turn every operation into parallel work.

- `Dispatchers.Default` is intended for CPU-bound work and uses a shared pool sized for processor work.
- `Dispatchers.IO` is intended for blocking I/O that would otherwise occupy a worker. It has documented parallelism limits and shares scheduler resources with `Default`; its exact thread behavior is an implementation/API concern, not a promise of one dedicated thread per I/O coroutine.
- `Dispatchers.Main` represents a platform’s main/UI dispatcher when one is available. It is usually where UI state is updated, not where blocking work belongs.
- `Dispatchers.Unconfined` starts in the caller’s context and resumes according to suspension behavior. It is for specialized cases, not a general “faster” dispatcher.

Use a dispatcher switch around code that actually needs one, such as a legacy blocking library call. Do not wrap every suspending API in `Dispatchers.IO`: a nonblocking HTTP client may already suspend efficiently. If a database driver blocks, isolate its blocking calls and apply a concurrency limit aligned with the connection pool. `Dispatchers.IO.limitedParallelism(n)` creates a limited view for a resource boundary; it does not reserve `n` physical threads or make a database accept unlimited connections ([Dispatchers.IO API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-i-o.html)).

### Cancellation is part of the contract

Coroutine cancellation is cooperative. Suspending functions from the coroutine library usually check cancellation; CPU loops or blocking calls need explicit cancellation checks, interruption-aware APIs, or a separate cancellation strategy. Cancellation means the owner no longer wants the work to continue. Catching and swallowing `CancellationException` can leave tasks running after their caller has gone away. `finally` and `use` help release resources, but cleanup itself must not indefinitely block cancellation.

A timeout is cancellation with a deadline, not proof that an external action was rolled back. The remote server may have committed before the client timed out. Bound retries and use idempotency or reconciliation when repeating side effects; read [[error-handling]] and [[resilience-patterns]].

## 5. Java threads and virtual threads

Traditional Java threads remain useful for CPU workers, native integration, and APIs built around blocking calls. Java virtual threads, finalized in JDK 21 by JEP 444, make thread-per-task code scale to many concurrent tasks when those tasks spend time waiting. They are scheduled by the JVM over carrier threads. They are not faster for CPU-bound work and do not create more processor cores; their benefit is reducing the cost of large numbers of mostly-waiting tasks ([JEP 444](https://openjdk.org/jeps/444)).

JEP 491 delivered in JDK 24 and changed monitor behavior so that synchronized code no longer pins virtual threads merely because they block while holding a monitor. Native or foreign-function calls and other cases may still pin a virtual thread. This detail is version-sensitive; use the JDK documentation for the runtime you deploy rather than repeating old “never use synchronized with virtual threads” advice ([JEP 491](https://openjdk.org/jeps/491)).

Virtual threads and coroutines are both lightweight ways to represent large numbers of tasks, but their APIs and cancellation models differ. Choose based on the language ecosystem, libraries, observability, resource limits, and ownership model. Regardless of abstraction, bound concurrency to protect downstream services and memory.

## 6. Channels and flows: messages versus streams

### Channels and bounded work

A Kotlin `Channel<E>` transfers elements between coroutines. Capacity determines whether senders rendezvous with receivers, queue a bounded number of elements, or use another documented policy. A bounded channel can apply backpressure: when the buffer fills, the producer suspends instead of accumulating an unbounded queue in memory. Closing communicates that no more elements will be sent; ownership of closing and error propagation must be explicit. See the [Kotlin channels guide](https://kotlinlang.org/docs/channels.html) and [Channel API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.channels/-channel/).

The single-consumer pattern—one coroutine receives commands and changes private state—resembles actor-style ownership. It is an application pattern, not proof that every channel use is an actor or that messages are durable. If the process exits, an in-memory channel does not preserve queued work. Use a durable queue when the delivery contract requires persistence.

### Flow, StateFlow, and SharedFlow

`Flow<T>` is the Kotlin coroutines library’s asynchronous stream abstraction. A regular flow is cold: its upstream work generally starts when a collector collects it. Operators such as `map` and `filter` transform the stream; `flowOn` changes the context of upstream operators, while `buffer` introduces a channel boundary so upstream and downstream can make progress concurrently up to the buffer policy. These operators do not imply unlimited parallelism. `flatMapMerge` or an explicit worker design is needed when independent inner work should overlap, and its concurrency should be bounded.

`StateFlow<T>` is hot state with a current value and conflated updates: a slow collector may skip intermediate values and still observe the newest state. It suits current state, such as the latest screen model, when losing transient intermediate states is acceptable. `SharedFlow<T>` is a configurable hot broadcast stream with replay and buffering behavior. It is not durable event storage; replay, buffer overflow, subscriber absence, and process restart all affect delivery. Choose a database or durable broker if an event must survive process loss. The official [Flow API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/), [StateFlow API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/), [SharedFlow API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/), [`flowOn`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/flow-on.html), and [`buffer`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/buffer.html) define these library contracts.

## 7. Runnable Kotlin lab

The companion project is a small concurrency lab. `boundedConcurrentMap` keeps task lifetime inside `coroutineScope`, limits active transformations with a semaphore, and preserves input/result order. It still creates one coroutine per input, so an enormous input list needs a bounded queue and fixed worker pool instead. `Ledger` protects a multi-operation balance invariant with a coroutine mutex and rejects negative deposits and overflow. The tests check the bound, result order, concurrent updates, and rejection behavior.

The [companion Kotlin lab](concurrency-lab/README.txt) includes the Gradle wrapper and can be run from its directory with `./gradlew test --console plain`.

~~~kotlin
// src/main/kotlin/Concurrency.kt
package concurrency

import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Semaphore

suspend fun <Input, Output> boundedConcurrentMap(
    inputs: List<Input>,
    parallelism: Int,
    transform: suspend (Input) -> Output,
): List<Output> {
    require(parallelism > 0) { "parallelism must be positive" }
    return coroutineScope {
        val permits = Semaphore(parallelism)
        inputs.map { input ->
            async {
                permits.acquire()
                try {
                    transform(input)
                } finally {
                    permits.release()
                }
            }
        }.awaitAll()
    }
}
~~~

The semaphore bounds transformations that hold a permit, not the number of coroutine objects waiting for one. For very large or unbounded input, use a bounded channel with a fixed number of workers so queued work and active work both have explicit limits.

~~~kotlin
// src/main/kotlin/Ledger.kt
package concurrency

import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

class Ledger(initialBalance: Long = 0) {
    private val mutex = Mutex()
    private var balance = initialBalance

    init {
        require(initialBalance >= 0) { "initial balance must not be negative" }
    }

    suspend fun deposit(amount: Long) {
        require(amount >= 0) { "deposit must not be negative" }
        mutex.withLock {
            balance = Math.addExact(balance, amount)
        }
    }

    suspend fun balance(): Long = mutex.withLock { balance }
}
~~~

~~~kotlin
// src/test/kotlin/ConcurrencyTest.kt
package concurrency

import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class ConcurrencyTest {
    @Test
    fun limitsInFlightWorkAndKeepsInputOrder() = runBlocking {
        val active = AtomicInteger()
        val peak = AtomicInteger()
        val result = boundedConcurrentMap((0 until 8).toList(), parallelism = 2) { value ->
            val now = active.incrementAndGet()
            peak.updateAndGet { previous -> maxOf(previous, now) }
            try {
                delay(5)
                value * value
            } finally {
                active.decrementAndGet()
            }
        }

        assertEquals(2, peak.get())
        assertEquals(listOf(0, 1, 4, 9, 16, 25, 36, 49), result)
    }

    @Test
    fun rejectsAZeroConcurrencyLimit() {
        assertThrows(IllegalArgumentException::class.java) {
            runBlocking { boundedConcurrentMap(listOf(1), 0) { it } }
        }
    }
}
~~~

~~~kotlin
// src/test/kotlin/LedgerTest.kt
package concurrency

import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Assertions.assertThrows
import org.junit.jupiter.api.Test

class LedgerTest {
    @Test
    fun concurrentDepositsPreserveTheFinalBalance() = runBlocking {
        val ledger = Ledger()
        coroutineScope {
            repeat(100) {
                launch { ledger.deposit(1) }
            }
        }
        assertEquals(100L, ledger.balance())
    }

    @Test
    fun rejectsNegativeDepositWithoutChangingBalance() {
        val ledger = Ledger(10)
        assertThrows(IllegalArgumentException::class.java) {
            runBlocking { ledger.deposit(-1) }
        }
        assertEquals(10L, runBlocking { ledger.balance() })
    }

    @Test
    fun overflowDoesNotPublishAPartialBalance() {
        val ledger = Ledger(Long.MAX_VALUE)
        assertThrows(ArithmeticException::class.java) {
            runBlocking { ledger.deposit(1) }
        }
        assertEquals(Long.MAX_VALUE, runBlocking { ledger.balance() })
    }
}
~~~

**What the tests show:** the semaphore caps active work; `awaitAll` returns results in the list’s order; the mutex serializes the balance update; `Math.addExact` throws before assignment if addition overflows. The tests do not prove fairness, distributed safety, or the absence of every interleaving bug.

## 8. Common misconceptions

- **“A coroutine is a thread.”** A coroutine is a task continuation. It may resume on a different thread, share a thread with other coroutines, or use a dispatcher with multiple threads.
- **“Async means parallel.”** `async` exposes a deferred result; scheduling and dispatcher determine overlap and parallel execution.
- **“One atomic variable makes an object thread-safe.”** Atomicity applies to supported operations on that variable; multi-field invariants need a larger protocol.
- **“A volatile counter is safe.”** Visibility does not make `read + add + write` indivisible.
- **“A lock-free algorithm never stalls.”** Lock-freedom promises system-wide progress, not per-thread fairness; wait-freedom is stronger.
- **“A channel is a durable queue.”** An in-memory channel coordinates live coroutines. Process failure loses its contents unless a separate durable mechanism is used.
- **“Flow always runs asynchronously.”** A cold flow executes when collected, and operators run according to their context and buffering rules. Concurrency must be requested explicitly.
- **“More workers always means more throughput.”** Beyond an optimal bound, contention, allocation, context switches, garbage collection, database limits, and downstream overload can reduce throughput and increase latency.
- **“Virtual threads make CPU work faster.”** They make many blocking tasks cheaper to represent; CPU throughput remains limited by cores and the workload.
- **“A timeout means the remote operation failed.”** It means the caller did not observe a result before its deadline. The side effect may already have happened.

## 9. A practical design checklist

For each concurrent feature, answer these questions before selecting a primitive:

1. What is the invariant, and which values jointly represent it?
2. Which work can overlap, and is the bottleneck waiting or computation?
3. Who owns each task, and who cancels or awaits it?
4. Can state be immutable, local, or owned by one message-processing loop?
5. If state is shared, what exact lock/atomic/transaction protocol protects it?
6. What bounds the queue, active tasks, connections, memory, and retry budget?
7. What happens on child failure, timeout, cancellation, shutdown, and partial side effects?
8. What ordering and visibility guarantees are specified by this language and API?
9. How will contention, queue depth, latency, cancellation, and failure be observed?
10. Which small executable tests demonstrate the contract, and which cases remain unproven?

## 10. Check your understanding

<details>
<summary>Can concurrency exist on a single CPU core?</summary>

Yes. The scheduler can interleave tasks, including letting one progress while another waits. There is concurrency without simultaneous CPU execution.
</details>

<details>
<summary>Does `Dispatchers.IO` create one thread per coroutine?</summary>

No. Coroutines are scheduled over shared runtime resources. The dispatcher is intended for blocking I/O and has documented limits; it does not reserve a dedicated thread for every task.
</details>

<details>
<summary>Why is a volatile increment not enough?</summary>

The read, arithmetic operation, and write form a compound update. Two tasks can both read the same value and overwrite one another. Use an atomic increment or protect the full invariant with a lock.
</details>

<details>
<summary>What does a bounded semaphore in the lab guarantee?</summary>

No more than the configured number of transformations hold a permit concurrently. It does not bound how many coroutine tasks are created and waiting; the function creates one child per input.
</details>

<details>
<summary>When is a bounded channel a better design?</summary>

When producers and workers must have explicit queue and active-work limits. A bounded channel can suspend senders when full, controlling memory and propagating backpressure. It is still in-memory and not durable.
</details>

<details>
<summary>What is the practical difference between lock-free and wait-free?</summary>

Lock-free guarantees that some operation makes progress despite contention; an individual caller can starve. Wait-free guarantees completion of each operation within a bounded number of its own steps.
</details>

<details>
<summary>What should a timeout tell you about a remote write?</summary>

Only that the caller failed to observe completion before its deadline. The remote write might have committed, so retry needs idempotency or reconciliation.
</details>

## 11. Where to go next

| If you want to… | Continue with… | Connection |
|---|---|---|
| Understand JVM memory and happens-before rules | [[memory-model-fundamentals]] and [[jvm-concurrency-overview]] | Move from task abstractions to concrete visibility/ordering guarantees |
| Learn process and thread fundamentals | [[os-processes-threads]] | Connect language runtimes to operating-system scheduling and isolation |
| Use Kotlin task scopes and cancellation | [[kotlin-coroutines]] | Continue with the coroutine library’s lifecycle and builders |
| Choose safe failure and retry behavior | [[error-handling]] and [[resilience-patterns]] | Connect child failure, timeout, and partial effects to recovery policy |
| Compare message passing with value-oriented design | [[functional-programming]] | See how immutable data can reduce shared-state coordination |
| Locate the programming topics | [[programming-overview]] | Follow the broader learning map |

## Sources and further reading

### Language and library contracts

- [Java Language Specification, Chapter 17](https://docs.oracle.com/javase/specs/jls/se25/html/jls-17.html) — Java data races, happens-before and the Java Memory Model. Its rules are specific to Java.
- [Kotlin coroutine basics](https://kotlinlang.org/docs/coroutines-basics.html), [context and dispatchers](https://kotlinlang.org/docs/coroutine-context-and-dispatchers.html), [exception handling](https://kotlinlang.org/docs/exception-handling.html), [channels](https://kotlinlang.org/docs/channels.html), and the [coroutine specification](https://kotlinlang.org/spec/asynchronous-programming-with-coroutines.html) — coroutine builders, scopes, failure propagation, scheduling, communication and suspend-function lowering.
- [`Job`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-job/), [`SupervisorJob`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-supervisor-job.html), [`coroutineScope`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/coroutine-scope.html), [`Mutex`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-mutex/), [`Semaphore`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/), [`Channel`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.channels/-channel/), [`Dispatchers.Default`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-default.html), and [`Dispatchers.IO`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-i-o.html) — current library contracts, including task ownership, memory, fairness, and parallelism notes.
- [`Flow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-flow/), [`StateFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/), [`SharedFlow`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/), [`flowOn`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/flow-on.html), and [`buffer`](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/buffer.html) — cold and hot streams, operator context, buffering and state/event trade-offs.
- [Go Memory Model](https://go.dev/ref/mem) — another language-specific statement of synchronization and data-race rules. Do not transfer its rules to Kotlin or Java.
- [JEP 444: Virtual Threads](https://openjdk.org/jeps/444) and [JEP 491: Synchronize Virtual Threads without Pinning](https://openjdk.org/jeps/491) — virtual-thread goals, limitations, and the JDK 24 monitor change.
- [Gradle 9.0.0 compatibility matrix](https://docs.gradle.org/9.0.0/userguide/compatibility.html) and [distribution checksum](https://services.gradle.org/distributions/gradle-9.0.0-bin.zip.sha256) — the lab’s JDK window and wrapper-integrity check. The local build log demonstrates this project resolved and passed on the recorded JDK; it does not certify other machines.
- [Maven Central metadata for Kotlin Gradle plugin](https://repo.maven.apache.org/maven2/org/jetbrains/kotlin/kotlin-gradle-plugin/maven-metadata.xml), [kotlinx.coroutines](https://repo.maven.apache.org/maven2/org/jetbrains/kotlinx/kotlinx-coroutines-core/maven-metadata.xml), and [JUnit Jupiter](https://repo.maven.apache.org/maven2/org/junit/jupiter/junit-jupiter/maven-metadata.xml) — confirms publication of the pinned direct versions; metadata alone is not a compatibility guarantee.

### Foundational papers

- Lamport, Leslie. “Time, Clocks, and the Ordering of Events in a Distributed System” (1978) — the original partial-order account of happened-before used here as historical grounding. A local copy was inspected; details in this chapter about Java visibility come from the JLS, not from Lamport’s distributed model.
- Herlihy, Maurice P., and Jeannette M. Wing. “Linearizability: A Correctness Condition for Concurrent Objects” (1990) — defines linearizability and motivates compositional reasoning. The paper was retrieved and inspected for the definition used above.
- For broader operating-systems background, see Remzi H. Arpaci-Dusseau and Andrea C. Arpaci-Dusseau, *Operating Systems: Three Easy Pieces*, available from the authors’ university site. It is further reading, not a source for a claim in this chapter.

---

*Last substantively reviewed: 2026-11-06.*
