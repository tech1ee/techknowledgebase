---
title: "Processes, threads and logical tasks: isolation, carriers and request context"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 32
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[concurrency-vs-parallelism]]"
  - "[[synchronization-primitives]]"
  - "[[async-models-overview]]"
prerequisites:
  - "[[os-processes-threads]]"
  - "[[memory-model-fundamentals]]"
  - "[[concurrency-vs-parallelism]]"
---

# Processes, threads and logical tasks: isolation, carriers and request context

A process groups an address space and operating-system resources. A thread supplies an execution path inside that environment. A runtime can add logical activities such as coroutines, goroutines or virtual threads, whose lifetime and saved state need not match one underlying operating-system thread.

That distinction becomes practical when a request waits, resumes elsewhere, borrows a pooled worker or shares data with another process. A thread-local value follows a particular thread unless an appropriate context mechanism propagates it. A process has an isolation boundary but can deliberately share a memory region or external resource. Task cancellation and worker termination also have different contracts.

[[os-processes-threads]] explains the OS mechanisms, process creation, scheduling and resource sharing in detail. This chapter concentrates on the language/runtime layer and connects it to [[memory-model-fundamentals]] and [[concurrency-vs-parallelism]]. The [Kotlin contracts](examples/RuntimeThreadsContracts.kt) use owned executors to test carrier context, thread-local retention and a single-worker queue; the [runner](examples/check_runtime_threads.py) also demonstrates private JSON state versus an explicitly shared memory block.

## Keep resource ownership separate from execution state

Threads in a process normally share its address space and many resource handles while maintaining their own execution state. A call's local reference can belong to one thread's frame while its referenced object is shared. A pointer to another thread's automatic storage can also be usable when lifetime and synchronization requirements hold; “stack means inaccessible to every other thread” is too broad.

A process boundary gives a different default for private memory, but not a complete description of all effects. Processes can exchange serialized messages, inherit handles, map shared memory or modify the same database and files. A bug or failure can still affect a shared external dependency. Security and failure isolation require examining the actual capabilities and resource protocols, not counting PIDs.

The process's virtual address space is also not one universal upward heap and downward stack picture. Managed runtimes, allocators, mappings and platform ABIs can arrange storage differently. Thread stacks, logical continuation objects and native buffers have their own lifetimes. See [[os-memory-management]] and [[garbage-collection-explained]] before assigning every source variable to a permanent physical region.

| Unit | State and ownership to examine | What schedules its progress |
|---|---|---|
| OS process | Private mappings plus explicitly shared/inherited resources | OS mechanisms schedule its execution threads. |
| Platform thread | Call/execution state and thread-local mappings within the process | Usually the OS scheduler under the runtime's platform mapping. |
| Kotlin coroutine | Continuation, job and coroutine context under its owner | Dispatcher and runtime rules, possibly using caller or pool threads. |
| Java virtual thread | Java thread identity with runtime-managed execution and stack state | JVM scheduling onto carrier platform threads. |
| Go goroutine | Runtime-managed execution state in a shared process | Go runtime scheduling over underlying threads. |

This table separates contracts rather than declaring one global mapping for every runtime and platform. An actor or async task may be implemented using several of these layers at once.

## Logical state can move while a carrier thread remains reusable

The [current Java Thread API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Thread.html) distinguishes platform and virtual threads. A platform-thread implementation commonly associates its execution with an OS thread for that thread's lifetime. Logical tasks dispatched through a pool can instead use a worker for one segment, suspend or finish, and leave it available for another segment or task.

Kotlin suspending functions can be lowered into continuation/state-machine machinery that preserves the state needed after a suspension. This does not eliminate native call stacks while code is running. It also does not imply that every suspending call actually suspends, every continuation resumes on another thread, or each coroutine owns an independent OS thread.

The controlled fixture creates two single-thread executors, A and B. An outer coroutine context executes on A, enters another context on B and then returns. The recorded thread identities are distinct, so this example proves an actual carrier switch. A queued helper on B cannot run until the current segment suspends; a deferred gate makes that handoff explicit rather than assuming that `yield()` must always suspend.

```mermaid
sequenceDiagram
    participant S as Owning coroutine
    participant A as Owned carrier A
    participant B as Owned carrier B
    S->>A: Enter context with request value
    A->>B: Enter nested context and inherit logical value
    B->>B: Queue helper, then suspend awaiting it
    B->>B: Run helper and resume task
    B-->>A: Return to outer logical context
    A-->>S: Complete context and restore carrier values
    Note over A,B: Logical context differs from carrier state
```

The carriers belong to the fixture and terminate after their work. The example does not infer the number of threads used by all dispatchers or promise that ordinary application coroutines always migrate. It demonstrates why logical identity should not be reconstructed from whichever worker happens to be executing a segment.

## Plain thread-local storage belongs to the thread

The [ThreadLocal API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/ThreadLocal.html) associates values with threads. On a reused worker, completing one logical operation does not automatically erase a value left in that worker's thread-local map. A later operation on the same worker can observe it unless the lifecycle protocol removes or replaces it.

The fixture sets a fabricated `raw-A` value on carrier A, completes that context block, and reads it from a later block on A. Carrier B still sees its own initial value. Explicit removal on A clears its retained value. This is a deliberately controlled carrier experiment, not a recommendation to infer a migrating coroutine's request context from an unbound thread local.

For a request context that must remain available across relevant coroutine resumptions, Kotlin's [asContextElement API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/as-context-element.html) wraps the thread local in a coroutine context element. The full fixture uses this pattern:

```kotlin
withContext(a + local.asContextElement("request-context")) {
    verify(Thread.currentThread().name == "owned-carrier-A", "outer context executes on requested carrier A")
    verify(local.get() == "request-context", "context element installs request value on A")
    withContext(b) {
        verify(Thread.currentThread().name == "owned-carrier-B", "nested context executes on distinct carrier B")
        verify(local.get() == "request-context", "inherited context element installs value across carrier switch")
    }
}
```

This excerpt omits the additional controlled-suspension and restoration checks; the linked program includes them and the declarations. Both carriers receive the intended logical value, the outer continuation regains it, and each carrier's earlier value is restored after the context ends. All retained test values are removed or restored before the owned executors close.

The API explicitly does not track arbitrary direct mutations of the thread-local value as changes to the logical context. Install the required value through the context mechanism rather than assuming `local.set()` inside a coroutine changes every future restoration. Also distinguish selecting a reference from cloning or isolating its object: sharing a mutable payload through a context value still requires an appropriate access protocol.

## Context mechanisms differ across platform and language

Kotlin/Native's [ThreadLocal annotation](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.native.concurrent/-thread-local/) is a Native-specific API, not the JVM `ThreadLocal` class or its coroutine adapter. Its current documentation also warns that the annotation may change in a future release. Do not copy one platform's mechanism into another merely because the names resemble each other.

Current [Native memory management](https://kotlinlang.org/docs/native-memory-manager.html) uses a shared heap and tracing collection; the old mandatory-freezing model is not a general rule for current programs. The actual platform API, ownership path and synchronization still matter. [[memory-safety-ownership]] and [[reference-counting-arc]] connect those obligations to foreign objects and callbacks.

On Java, [JEP 506](https://openjdk.org/jeps/506) finalizes scoped values in JDK 25 for sharing data through bounded dynamic scopes and the supported structured relationships. It is relevant to some immutable context uses, while explicitly not replacing every mutable ThreadLocal use or deprecating ThreadLocal. Choose from the actual data and lifetime contract rather than treating a newer API as a universal textual substitution.

The executable context fixture uses Java 17 with Kotlin coroutines. The Java 25 scoped-value and Native annotation behavior here is source-checked, not an execution claim for that fixture.

## Runtime-managed threads change mapping and costs

The familiar 1:1, N:1 and M:N descriptions are models of how logical execution units relate to underlying threads. An N:1 arrangement can lose progress when its only carrier blocks. An M:N implementation can schedule other units on available carriers, but its ability to unmount, compensate for blocking or migrate work depends on the runtime and operation.

[JEP 444](https://openjdk.org/jeps/444), delivered in JDK 21, introduces Java virtual threads as a standard thread abstraction with runtime scheduling. It recommends using them for appropriate per-task concurrency rather than pooling virtual threads to make them artificially scarce. Scarce databases, remote services and other resources still need their own limits; creating inexpensive logical threads does not create unlimited downstream capacity.

Pinning behavior also has a release boundary. [JEP 491](https://openjdk.org/jeps/491), delivered in JDK 24, removes the principal monitor-related pinning problem by allowing virtual threads blocked in synchronized constructs to release carriers. That does not justify “virtual threads never pin.” The [JDK 27 guide](https://docs.oracle.com/en/java/javase/27/core/virtual-threads.html) describes remaining cases and diagnostic events, including native or VM frames on the stack.

Kotlin coroutines, Java virtual threads and Go goroutines are therefore related scheduling ideas with different APIs, saved state and runtime contracts. The [Go runtime API](https://pkg.go.dev/runtime) also distinguishes CPU execution capacity through `GOMAXPROCS` from the total number of OS threads the runtime may use. Neither a coroutine count nor one scheduler setting directly reports all kernel-thread resources.

Fixed “one megabyte per thread versus a few hundred bytes per coroutine” tables conceal stack reservation, committed memory, continuation contents, runtime metadata and platform configuration. Measure the relevant distribution and distinguish reserved address space from resident or live memory. Runtime-managed units still allocate state and can retain large object graphs.

## A reused worker amortizes creation and retains state

A thread pool normally queues tasks and assigns them to reusable workers. Workers may be created lazily or adjusted by policy, so a pool constructor does not imply that every possible thread has already been created. Queue discipline, admission, lifetime, rejection and shutdown are part of its behavior.

Reusing workers avoids repeatedly performing some creation and teardown work, but retains worker state as the thread-local experiment demonstrates. A pool can also hide an unbounded queue while appearing to have a small worker count. The complete resource budget includes active workers, waiting tasks, captured objects, external operations and shutdown ownership.

A rough blocking-worker model can be derived from CPU utilization. If each worker computes for time `C` and waits for time `W`, its modeled compute fraction is `C/(C+W)`. To occupy `P` CPUs at target fraction `U`, the simplified count is `P*U*(1+W/C)`. For four CPUs, target 0.8 and `W/C = 9`, it gives 32 workers:

```python
from fractions import Fraction

cpus = 4
utilization = Fraction(4, 5)
wait_to_compute = 9
modeled_workers = cpus * utilization * (1 + wait_to_compute)
assert modeled_workers == 32
```

This is a model for declared blocking-worker assumptions, not an optimum for every service or a coroutine-count formula. Dependencies, queueing, wakeups, memory, heterogeneous cores, remote limits and changing workloads can invalidate the simple balance. The resource-lifetime experiment in [[concurrency-vs-parallelism]] explains why a separate semaphore or lease may still be necessary.

Brian Goetz and his coauthors' [Java Concurrency in Practice site](https://jcip.net/) provides a deeper textbook route through safe publication, executors and task structure. Read it alongside current runtime documentation for virtual threads and newer context APIs; a historical platform-thread tuning rule is not automatically a current universal recommendation.

## Blocking on your own queued dependency can stop progress

Python's [executor documentation](https://docs.python.org/3.14/library/concurrent.futures.html) describes dependency deadlocks in bounded pools. If a single worker runs task A, A queues B on the same pool and waits for B, B has no worker on which to make progress. Adding asynchronous names around that blocking wait does not supply capacity.

The Kotlin fixture demonstrates the capacity condition without actually deadlocking. A occupies the only owned worker and queues B, then waits for an external controller rather than B. The controller verifies that B has not run, releases A, and observes both tasks completing. All waits have owned failure guards, and the executor terminates.

```mermaid
flowchart LR
    subgraph Cycle[Counterfactual: outer waits for inner]
        A[Only worker occupied by outer] -->|Wait for inner| B[Inner queued for occupied worker]
        B -->|Needs worker to run| A
    end
    subgraph Controlled[Actual fixture: external release]
        C[Controller releases outer] --> D[Worker becomes free]
        D --> E[Queued inner can run]
    end
```

The snapshot demonstrates resource occupancy, not a measured delay or universal pool implementation. Suspended cooperative tasks can release execution capacity, while a blocking call occupies its thread according to the API. Fixing a dependency may require changing composition, releasing the resource or selecting an appropriate executor; simply increasing every pool can move the problem or overload another resource.

Deadlock, starvation, data races and higher-level lost updates are distinct failure modes. An uncaught managed exception, a structured-task failure and a native memory fault also have different propagation rules. A process or thread boundary is one part of the failure design, not a promise of recovery from every operation that runs within it.

## Process-private objects and explicit shared bytes are different contracts

The [subprocess API](https://docs.python.org/3.14/library/subprocess.html) lets the Python runner create an owned child and exchange a small JSON value. The child increments its decoded counter to 42 while the parent's original Python dictionary remains at 41. The child's PID differs from the parent's, and the structured result is returned explicitly.

This demonstrates a private object and a serialization boundary. It does not prove that every OS process creation physically copies all pages, or that a child cannot affect files and services it is authorized to access. [[os-processes-threads]] explains creation mechanisms, copy-on-write and inherited/shared resources in more detail.

The runner then uses [Python SharedMemory](https://docs.python.org/3.14/library/multiprocessing.shared_memory.html) to create a uniquely named four-byte payload. The child is explicitly given that name, attaches, reads 41 and writes 42 in a declared little-endian unsigned format. The parent reads only after the child exits, observes 42, closes its handle and unlinks the owned name. Reattachment after unlink is refused.

Shared memory is therefore an explicit capability that changes the sharing relationship; it is not a contradiction of private process mappings. The example has one active writer and sequenced observations, so it is not a concurrent atomic-update protocol or proof that arbitrary interprocess races are safe.

Cleanup ownership matters as much as attachment. Python 3.13 added the `track` parameter; the independently spawned child uses `track=False` because the parent owns the tracked block and its unlink lifecycle. The child closes only its own handle. This follows the documented resource-tracker distinction rather than letting an unrelated child tracker remove a name prematurely.

## Run the owned experiments and connect the next layer

From this chapter's directory, on the existing local Kotlin compiler/dependency cache and Python 3.14 environment:

```bash
python3 examples/check_runtime_threads.py
```

The runner invokes Kotlin 2.4.21 and coroutines 1.11.0 directly for JVM target 17, verifies unchanged cached public jars and removes its temporary output. It checks twenty Kotlin context/carrier/pool conditions and eight Python process-sharing conditions. All three owned executors terminate; process workers exit and the unique shared-memory object is closed and unlinked. It does not alter a global dispatcher, Gradle daemon, affinity, kernel setting or shared VM.

The [chapter record](../../../900-system/_audits/runtime-process-threads-checks-2026-10-30.json) separates these observations from source-checked Java 21/24/25+ features, Native annotations, Go scheduling and performance assumptions. Before continuing, explain why a thread-local value can leak between requests on one worker, why one logical context can appear on two carriers, why a queued child can starve in a one-worker pool, and why explicit shared memory needs lifecycle ownership.

Continue with [[synchronization-primitives]] for access and ordering invariants and [[async-models-overview]] for continuation, event-loop and task composition. Return to [[os-processes-threads]] when the question concerns kernel state, process creation or failure domains rather than a language-level task abstraction.
