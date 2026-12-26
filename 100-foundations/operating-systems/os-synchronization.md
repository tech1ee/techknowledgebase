---
title: "Synchronization: ownership, predicates and progress"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - synchronization
  - concurrency
  - deadlock
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-processes-threads]]"
  - "[[os-scheduling]]"
  - "[[jvm-synchronization]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[os-scheduling]]"
reading_time: 30
difficulty: 7
---

# Synchronization: ownership, predicates and progress

A queue has room for two jobs. Two producers both observe one free slot, then both insert a job. Each observation was reasonable when made, but the combined operation violates the queue's capacity. Synchronization connects an observation to the state change it authorizes, so concurrent callers preserve a shared invariant.

Start with [[os-processes-threads]] for execution and shared memory, then [[os-scheduling]] for runnable and blocked threads. This chapter develops mutexes, condition variables and semaphores through a bounded queue, then connects their contracts to memory ordering, deadlock, runtime behavior and diagnosis. The [native lab](examples/synchronization_queue_lab.c) supplies the complete program; short excerpts below explain its decisions.

## Begin with an invariant and an operation

An invariant is a property that must hold whenever another participant can observe the protected state. For our queue, `0 <= count <= capacity`; every accepted item occupies one slot, and each removal releases one slot. The head, tail, count and array contents must describe the same queue. Protecting only `count` with an atomic increment leaves that larger relationship unprotected.

A critical section is the part of an operation that accesses this shared relationship under an agreed exclusion protocol. It can contain several memory accesses while appearing indivisible to other callers following that protocol. This is the relevant atomicity boundary; a source line, a machine instruction and a database transaction are different boundaries.

A **data race** and a **logical race** need different explanations. In C, conflicting accesses in different threads, at least one non-atomic, without the required ordering can produce undefined behavior. Treating the result as a predictable sequence of three load/add/store instructions is therefore misleading. A logical race can also occur in a data-race-free program: two separate atomic loads and stores can lose an update. The defined C11 example in [[os-processes-threads]] demonstrates that distinction. The C11 committee draft defines data races, happens-before and atomic operations in [§5.1.2.4 and §7.17](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf).

A time-of-check/time-of-use bug has the same larger shape: checking a pathname or a balance does not reserve its meaning until a later action. A mutex protects participants sharing that mutex, not arbitrary filesystem actors or another service. Choose an API that joins the check and action at the required boundary, then identify the remaining failure cases.

## A mutex protects a relationship between values

A mutex gives one thread ownership of an exclusive region. A successful lock acquisition and the corresponding release participate in a visibility protocol, allowing the next owner to observe protected updates. Every access that could conflict must follow the same protocol; one carefully locked writer cannot compensate for an unlocked reader.

In the queue, take the mutex before examining `count`, update the array and indices while holding it, then release it. Keep unrelated work outside the lock: processing a dequeued job can involve slow I/O without keeping every producer and consumer blocked. That choice requires moving an item into storage whose lifetime remains valid after the lock is released. Returning a pointer into a slot that another producer can overwrite defeats the protection.

Mutex types have different contracts. Recursive mutexes count acquisitions by the owner; an error-checking mutex can report certain misuse. The default type must not be treated as a portable diagnostic for recursive locking or unlocking by the wrong thread. POSIX pthread functions generally return an error number directly; checking only `errno` loses the actual result. Consult the [mutex contract and type table](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_mutex_lock.html).

Scoped ownership helps on ordinary control-flow exits: C++ uses RAII, Java uses monitor exit, and explicit locks commonly use `try/finally`. Resource lifetime still matters. Destroying a lock while another thread can use it is not repaired by a cleanup syntax construct. Forced cancellation also requires a deliberate cleanup protocol, especially when a wait has reacquired a mutex before cancellation is acted upon.

A robust POSIX mutex addresses a narrower failure. `EOWNERDEAD` can mean the caller has acquired a mutex whose previous owner died while holding it. The protected state may be half updated. The new owner must repair the invariant and mark it consistent, or leave the object unrecoverable according to the API. Robustness does not reconstruct an interrupted transfer or undo an external side effect. See [state recovery](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_mutex_consistent.html).

## Wait for a predicate, not for a notification

An empty queue presents a different problem from mutual exclusion. A consumer cannot keep the mutex while waiting for a producer: the producer needs that same mutex to add an item. A condition-variable wait releases the associated mutex as part of entering the wait and reacquires it before returning. The protocol closes the gap between checking protected state and becoming a waiter.

The state predicate for a consumer is `count > 0 || closed`. When it wakes, the consumer must examine that predicate again while holding the mutex. A wakeup may be spurious; a notification may concern shutdown; another consumer may have taken the available item before this consumer reacquires the mutex. A notification is permission to recheck, not proof that an item belongs to the awakened thread. POSIX describes both this predicate rule and the dynamic binding between a condition variable and its associated mutex in [the wait specification](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_cond_wait.html).

```mermaid
flowchart LR
    A["Lock queue mutex"] --> B{"Item available?"}
    B -->|Yes| C["Remove item; update indices and count"]
    C --> D["Notify a producer; unlock"]
    B -->|No| E{"Queue closed?"}
    E -->|Yes| F["Unlock; report drained"]
    E -->|No| G["Wait: release mutex and block"]
    G --> H["Wake and reacquire mutex"]
    H --> B
```

Here is the essential consumer loop from the native program. The surrounding function acquires `q->mutex` before this excerpt, copies the item while still holding it, signals `not_full`, and unlocks before returning. The complete program checks each pthread result.

```c
while (q->count == 0 && !q->closed) {
    api(pthread_cond_wait(&q->not_empty, &q->mutex));
}
if (q->count == 0) {
    api(pthread_mutex_unlock(&q->mutex));
    return false;  /* Closed and empty: no more items will arrive. */
}
```

Using `if` instead of `while` allows a wakeup without data to reach the removal code. The lab creates that counterexample without relying on an accidental spurious wakeup: it waits until the consumer is blocked, broadcasts without adding an item, and checks that the consumer waits again. Only a subsequent push supplies a value.

Notifications are not stored queue entries. The complementary lab case pushes an item before starting the consumer; the consumer succeeds immediately because the predicate is already true, even though nobody was waiting when the earlier signal occurred. Protected state carries the information across time.

Use separate `not_empty` and `not_full` condition variables with the same queue mutex, because the waiter groups have different predicates. A normal insertion can signal one consumer; a removal can signal one producer. Shutdown broadcasts to both groups because every blocked caller needs to reconsider whether it can continue. Broadcasting every change may create needless contention, and signaling one arbitrary waiter is insufficient when heterogeneous predicates leave other eligible waiters asleep. Neither operation promises application fairness; see [signal and broadcast](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_cond_signal.html).

## Shutdown is part of the queue contract

Our queue rejects every push after close, preserves items already accepted, and lets consumers drain them. Close is idempotent. A blocked producer wakes and rejects its pending item; a blocked consumer exits only when the queue is both closed and empty. This makes acceptance and completion separate events: acceptance transfers a value to the queue, while completion belongs to the worker's processing protocol.

```mermaid
flowchart LR
    A["Open: accept and consume"] -->|close under mutex| B["Closed with items: reject pushes; drain"]
    B -->|last item removed| C["Closed and empty: consumers finish"]
    A -->|close while empty| C
    C --> D["Join every worker that can use queue"]
    D --> E["Destroy condition variables and mutex"]
```

Closing is a state transition; destruction ends the object's lifetime. They must occur in that order, with worker completion between them. The source retains stable worker argument storage until joins finish and handles a partial multi-consumer startup by closing the queue and joining the workers that were actually created.

The lab deliberately uses cooperative close and disables forced pthread cancellation inside queue workers. It does not claim cancellation safety for an arbitrary caller. A production API that supports cancellation must specify who releases the mutex, whether an item was accepted, and how cancellation interacts with the caller's own resources. A timeout likewise does not roll back a message already sent to another service.

Timed condition waits also require a clock contract. An absolute deadline avoids resetting the whole timeout after each wakeup; a monotonic clock avoids wall-clock corrections where the API supports it. On return, examine the predicate under the mutex even if the function reports timeout: the state transition and deadline can race. POSIX specifies [clock selection and timeout behavior](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_cond_clockwait.html), but availability still depends on the target library. The native lab does not exercise timed waits.

## Semaphores count admission; they do not own a critical section

A counting semaphore starts with permits. A successful wait consumes one; a post makes one available. This fits admission to a pool of connections or slots, including cases where the participant posting is different from the participant waiting. A mutex instead has an owning thread and an exclusive-access contract. Reducing a semaphore to one permit does not make the two APIs interchangeable.

An application must prevent duplicate returns and distinguish a permit from the resource it authorizes. A connection that has been returned to a pool cannot still be used by its previous borrower. POSIX does not generally make a semaphore's initial count its permanent upper bound; a stray post can corrupt an application's accounting before the API reaches its implementation limit. `sem_wait` can also fail with `EINTR`, unlike a pthread call that returns an error code directly. Read [wait](https://pubs.opengroup.org/onlinepubs/9799919799/functions/sem_wait.html), [post](https://pubs.opengroup.org/onlinepubs/9799919799/functions/sem_post.html) and [initialization](https://pubs.opengroup.org/onlinepubs/9799919799/functions/sem_init.html) together before choosing a platform implementation.

The synchronous teaching model makes application ownership visible:

```python
from synchronization_models import PermitPool

pool = PermitPool(1)
lease = pool.acquire()
assert lease is not None and pool.acquire() is None
pool.close()                    # New admissions stop; live work still owns its lease.
pool.release(lease)
assert pool.available == 1 and pool.acquire() is None
try:
    pool.release(lease)
except ValueError:
    pass                       # A second return would invent capacity.
else:
    raise AssertionError("duplicate return accepted")
```

This model checks identity and exact-once return within one cooperating program. It is neither thread-safe nor a security authority: its Python objects are inspectable, and it does not instantiate a native semaphore. The native queue uses condition variables, avoiding an assumption that unnamed POSIX semaphores are supported on every development platform.

## Ordering makes publication meaningful

Mutual exclusion supplies both exclusion and ordering. Atomic operations let a program express narrower relationships, but the atomic variable must participate in a complete protocol. The lab's publisher writes a three-integer payload, then stores `true` to `ready` with release ordering. The consumer waits until an acquire load reads that publication, then reads the payload before either thread is joined.

```mermaid
flowchart LR
    A["Publisher: write payload"] --> B["Store ready = true with release"]
    B -->|acquire reads this publication| C["Consumer: load ready with acquire"]
    C --> D["Consumer: read payload"]
```

The example has one publisher, one transition to true, a payload that is not subsequently mutated, and storage that outlives both threads. Those assumptions establish the intended relationship. Replacing the store and load with relaxed operations would retain atomic access to `ready` while removing the publication ordering for the non-atomic payload. Reusing the storage for a second message would require another protocol for ownership and lifetime.

“Happens-before” describes permitted observations under a language memory model, not an instruction to flush every cache. C `volatile` does not supply the synchronization needed by this publication. Java `volatile` has a specified synchronization relationship, but `volatileCounter++` still contains a read-modify-write sequence that is not made atomic by the field modifier. Java also specifies monitor unlock/lock ordering and the actions of `wait`; consult [JLS §17](https://docs.oracle.com/javase/specs/jls/se27/html/jls-17.html).

Immutability reduces the operations requiring coordination, but construction, safe publication and reclamation remain separate questions. Likewise, confining state to one event loop prevents simultaneous execution only within that confinement; an `await` can let another task change the state between a check and its eventual action. Preserve the invariant across the complete asynchronous operation or use a protocol that detects intervening changes.

## Deadlock, starvation and livelock are different failures

Two threads can each hold a lock that the other needs. Neither can finish the operation that would release its existing lock. The classical deadlock conditions describe exclusive ownership, holding resources while waiting for more, lack of forced resource reclamation, and circular wait within the applicable resource model. Their presence as general capabilities does not prove that a particular execution is currently deadlocked.

A wait-for graph records current dependencies. In the declared single-instance exclusive-resource model, with no timeout, preemption or alternative release, a cycle identifies threads that cannot release one another. Counting resources and protocols with alternative paths require more information. The executable model makes its narrower assumptions explicit:

```python
from synchronization_models import wait_cycle, ordered_locks

assert wait_cycle({"A": "B", "B": "A"}) == ("A", "B", "A")
assert wait_cycle({"A": "B", "B": "C"}) == ()
assert ordered_locks(9, 2) == ordered_locks(2, 9) == (2, 9)
assert ordered_locks(2, 2) == (2,)   # Aliases must not lock a nonrecursive mutex twice.
```

For a transfer between two in-memory accounts, acquire locks by stable, unique account ID on every path, validate and change both balances, then release the locks. Global ordering removes circular lock acquisition within that protocol. A caller that reverses the order, invokes an unknown callback while holding a lock, or reaches an implicit runtime lock can reintroduce a cycle. Local exclusion also does not make the transfer durable or coordinate two databases; continue with [[distributed-transactions-2pc-saga]] for those boundaries.

The dining-philosophers problem isolates the same dependency: each participant holds one resource while waiting for another. Ordering the resource acquisitions breaks circular wait; a separate admission limit can prevent every participant from holding one resource simultaneously. Neither argument by itself establishes fair scheduling or correct cleanup after a participant fails.

**Starvation** means a participant repeatedly loses access while others progress. **Livelock** means participants keep changing state without completing useful work, as when two polite retry loops repeatedly give way to each other. **Priority inversion** means a high-priority task waits for a resource held by a lower-priority task whose execution can be delayed; the bounded example in [[os-scheduling]] explains priority inheritance. Linux [rt-mutex documentation](https://docs.kernel.org/locking/rt-mutex.html) describes its implementation boundaries.

A timeout can turn an indefinite wait into a reported failure, but it does not release locks owned by another thread or repair abandoned state. Similarly, `trylock` with backoff can avoid holding one lock indefinitely while waiting for another, yet still starve under contention. Recovery needs an ownership protocol and a decision about partial work, not merely another retry delay.

## Choose a primitive for the workload and progress contract

A read-write lock allows compatible readers while excluding a writer. It helps only when the protected read work and contention justify its extra bookkeeping. Writer preference and starvation behavior depend on the implementation and scheduling rules; a universal “90% reads” threshold cannot select the correct design. POSIX explicitly distinguishes the applicable [reader admission policies](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_rwlock_rdlock.html).

A barrier coordinates phases: each required participant arrives before that generation proceeds. The count and lifetime must match the actual participants. If one exits early or waits for work that only a blocked participant can produce, the others can remain stranded. The special serial-thread return value is a successful outcome for one participant, not an error; see [barrier wait](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_barrier_wait.html).

Spinning repeatedly tests a synchronization state while consuming CPU. It needs an atomic protocol, ordering and a reason to expect the owner to run soon. A plain `while (locked) {}` followed by `locked = true` has neither safe acquisition nor the required language semantics. Whether spinning beats blocking depends on contention, scheduling and the cost of entering a wait. Kernel context matters too: Linux PREEMPT_RT changes the behavior of several lock types, while raw spinlocks retain distinct constraints. Those are [kernel lock contracts](https://docs.kernel.org/locking/locktypes.html), not a recipe for application code.

A Linux futex combines user-space state with kernel waiting. The wait operation compares against an expected value and blocks atomically with respect to the futex operations, addressing the check-to-sleep race. It does not supply the entire ownership, wakeup, fairness or memory-ordering protocol of a mutex. See the [system call](https://man7.org/linux/man-pages/man2/futex.2.html) and [usage overview](https://man7.org/linux/man-pages/man7/futex.7.html). This Linux mechanism does not describe the implementation of every runtime on every OS.

Lock-free progress guarantees system-wide progress under its model; it does not promise that each caller completes. Wait-free progress provides a bound for each operation under its stated assumptions. A CAS loop alone proves neither property. ABA, memory reclamation and object lifetime can invalidate an otherwise plausible pointer update, and an atomic type is not necessarily implemented lock-free on every target. Prefer a documented concurrent container unless the specialized algorithm and its reclamation protocol can be justified together.

## Runtime guarantees still need application invariants

Java synchronization should be taught from the language contract before implementation history. Biased locking was disabled by default and deprecated in JDK 15 through [JEP 374](https://openjdk.org/jeps/374); a timeless progression from biased to lightweight to heavyweight locks misrepresents current behavior. JDK 24's [JEP 491](https://openjdk.org/jeps/491) removed the earlier monitor-related virtual-thread pinning limitation in its stated scope. Neither change makes shared mutable application state safe without coordination; [[jvm-synchronization]] develops those rules further.

Kotlin coroutines can suspend without reserving an OS thread, but two coroutines can still access shared mutable state. Choose actual confinement, atomics or a coroutine-aware mutex according to the operation. Blocking a thread and suspending a coroutine have different scheduling costs; neither is a substitute for the invariant. The [Kotlin shared-state guide](https://kotlinlang.org/docs/shared-mutable-state-and-concurrency.html) compares these approaches.

CPython's optional free-threaded builds further expose the distinction between internal container protection and application transactions. Internal locks in a dictionary do not make a read-check-update sequence atomic as a whole. Explicit synchronization is recommended for shared application state; see [free-threading guidance](https://docs.python.org/3/howto/free-threading-python.html). A container that protects its representation does not automatically preserve a relationship across two containers.

## Run the examples and interpret the evidence

From this directory, run the standard-library models and the native pthread program:

```bash
python3 -m unittest discover -s examples -p 'test_synchronization_models.py' -v
python3 examples/check_synchronization_lab.py --tsan
```

The 31 model tests cover dependency cycles, stable lock ordering, exact-once lease return and queue predicates. The optimized C11 program passes 33 assertions covering a wakeup without data, data present before a waiter exists, blocked-consumer close, blocked-producer rejection, draining, finite two-consumer FIFO dequeue order and release/acquire publication. Consumer completion order is allowed to differ from dequeue order; sequence numbers are assigned under the queue lock to check the latter.

The same native cases passed under ThreadSanitizer on Apple Clang 21/macOS ARM64. That is an instrumented repeat, not 33 additional cases or a proof of all schedules, deadlock freedom or production suitability. ThreadSanitizer detects certain observed data races in instrumented programs and has platform and instrumentation requirements documented in [the Clang guide](https://clang.llvm.org/docs/ThreadSanitizer.html). The lab does not execute native semaphores, robust mutex recovery, priority inheritance, timed waits or forced cancellation. Exact artifacts and source evidence are retained in the [verification record](../../900-system/_audits/synchronization-checks-2026-10-30.json).

When diagnosing a stalled application, identify the operation that stopped progressing, capture the current owners and waiters, and relate their stacks to a shared invariant. Distinguish time blocked on a lock from time waiting on I/O, admission or a scheduler queue. High blocked time is not itself high CPU usage. Exercise startup failure, shutdown and overload paths as deliberately as the successful handoff; otherwise a fast happy path can conceal a lifetime bug.

## Reading path and deeper connections

Remzi and Andrea Arpaci-Dusseau's *Operating Systems: Three Easy Pieces* develops [locks](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf), [condition variables](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf), [semaphores](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf) and [concurrency bugs](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf). These chapters were retrieved and checked for this review. Reproduce the queue behavior first, then use the memory-model sections to explain why the same protocol makes its data visible.

Two historical roots are E. G. Coffman, M. Elphick and A. Shoshani's *System Deadlocks* (1971), and C. A. R. Hoare's *Monitors* (1974). Their [deadlock bibliographic record](https://api.crossref.org/works/10.1145/356586.356588) and [monitor bibliographic record](https://api.crossref.org/works/10.1145/355620.361161) verify authorship and publication metadata here; they are not evidence that the complete original papers were read. POSIX condition variables must be understood through their current contract rather than assumed to inherit every historical monitor semantic.

Continue to [[os-memory-management]] for address spaces and object backing, [[os-file-systems]] for durable state, and [[os-io-devices]] for asynchronous completion. The same discipline extends to database concurrency and distributed workflows: identify ownership, define acceptance and completion, preserve invariants at the correct boundary, and make failure transitions explicit.
