---
title: "Concurrency and parallelism: task structure, simultaneous work and resource limits"
created: 2026-01-04
modified: 2026-10-30
type: concept
area: cs-foundations
confidence: high
reading_time: 32
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/concept
  - level/intermediate
related:
  - "[[processes-threads-fundamentals]]"
  - "[[async-models-overview]]"
  - "[[synchronization-primitives]]"
prerequisites:
  - "[[cpu-architecture-basics]]"
  - "[[os-processes-threads]]"
---

# Concurrency and parallelism: task structure, simultaneous work and resource limits

Concurrency asks how multiple activities make progress and coordinate while their lifetimes overlap. Parallelism asks which work actually executes simultaneously. The distinction helps explain why launching more tasks can improve a waiting-heavy workflow, leave a CPU loop unchanged, or overload a database without increasing useful throughput.

These are useful engineering questions rather than competing labels that permanently classify a language. One event loop can coordinate many pending requests, and one logical task can use SIMD lanes or an accelerator. Multiple CPU cores are one route to parallel work; they are not the only route. [[cpu-architecture-basics]] explains that hardware layer, while [[os-processes-threads]] supplies the process/thread background.

The [Kotlin fixture](examples/ConcurrencyContracts.kt) makes the resource distinction concrete. A dispatcher view limited to one permits four suspended operations to remain in flight; a semaphore held over their full lifetime limits protected operations to two. Its [local compiler runner](examples/check_kotlin_concurrency.py) also checks sequential calls, cancellation, joins and structured failure with actual Kotlin 2.4.21 and coroutines 1.11.0.

## Ask two questions about the same workload

A concurrent design separates activities so they can progress under coordination rather than requiring one activity to finish before every other begins. That does not mean the activities are unrelated or may occur in arbitrary order. A request can depend on authentication, two independent reads can overlap, and publishing a result can wait for both.

Rob Pike's [Go article and talk](https://go.dev/blog/waza-talk) give a useful introduction to task composition versus simultaneous execution. Treat the distinction as a way to inspect a design and an execution, rather than reducing it to one slogan. The same program can run with different amounts of parallel execution depending on its scheduler, resources and workload.

For two network reads, one execution lane can start the first read, suspend that task while the operation is pending, then advance another task. For a computation split into independent chunks, several workers or vector lanes may execute useful work simultaneously. In both cases, dependencies and the required final result still govern what can happen safely.

A single-threaded event loop therefore demonstrates concurrent coordination without implying parallel execution of its task code. It can still use other runtime threads, operating-system facilities or remote systems, so “the entire runtime is one thread” is a different and often incorrect claim. Likewise, a parallel library call can perform simultaneous work inside a single logical application task.

## Overlapping lifetimes do not imply simultaneous CPU execution

The following is one possible cooperative trace. Task A and task B both wait at a controlled gate before either finishes. Their lifetimes overlap even if their ready execution segments run one at a time:

```mermaid
sequenceDiagram
    participant S as Owning scope
    participant A as Task A
    participant B as Task B
    participant G as Controlled gate
    S->>A: Start owned task
    A->>G: Await release and suspend
    S->>B: Start another owned task
    B->>G: Await release and suspend
    Note over A,B: Both operations remain in flight
    S->>G: Release the waiting tasks
    G-->>A: Permit continuation
    G-->>B: Permit continuation
    A-->>S: Complete and join
    B-->>S: Complete and join
```

Suspension preserves a continuation and allows other eligible work to use the execution resource. Blocking instead occupies an underlying thread until the blocking operation returns or is otherwise interrupted under its contract. An `async` or `suspend` declaration alone does not transform every blocking call inside it into nonblocking I/O.

A CPU-heavy loop without a suspension or offload can monopolize an event-loop thread. Moving that loop into an asynchronous function changes neither its arithmetic cost nor the scheduler's ability to run other code during the uninterrupted loop. Conversely, using a nonblocking client does not automatically require wrapping every call in a blocking-I/O dispatcher.

## Choose resources from the bottleneck and dependencies

CPU-bound work can benefit from simultaneous execution when useful independent work exists and overhead, memory traffic and synchronization do not erase the gain. Waiting-heavy work can benefit from overlapping waits when the system has capacity to support the additional operations. A workload may move between these regimes across phases or request types.

| Workload question | Resource to examine | A useful counterexample |
|---|---|---|
| Can independent computations overlap? | CPU lanes, worker capacity, dependencies and memory bandwidth | More workers do not remove a serial dependency. |
| Can pending operations overlap safely? | Nonblocking clients, connection pools and remote capacity | More requests can lengthen a saturated service's queue. |
| Must work run on a platform context? | UI/event-loop integration and its API rules | Dispatching UI work to an arbitrary pool can violate the contract. |
| How many operations may retain a scarce resource? | A permit or lease spanning the actual resource lifetime | A dispatcher limit may allow many suspended operations. |
| How much work may wait? | Admission rules, queue capacity and cancellation policy | A semaphore can bound active work while its waiters keep growing. |

For JVM Kotlin, the [dispatcher guide](https://kotlinlang.org/docs/coroutine-context-and-dispatchers.html) explains execution contexts and scheduling. `Default` is the usual compute-oriented shared dispatcher; `IO` serves blocking I/O on its supported platforms; `Main` depends on a platform integration. These purposes are more portable than a universal table assigning each dispatcher one permanent thread count.

The [JVM dispatcher source](https://raw.githubusercontent.com/Kotlin/kotlinx.coroutines/master/kotlinx-coroutines-core/jvm/src/Dispatchers.kt) and [IO API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-dispatchers/-i-o.html) describe shared implementation resources and elastic limited-parallelism views. A switch to `IO` need not mean a different physical thread, and independent IO views need not share one simple global cap. Check the target, version and configured behavior rather than treating those implementation resources as a database connection pool.

## Dispatcher limits and resource limits protect different intervals

The [limitedParallelism API](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-coroutine-dispatcher/limited-parallelism.html) limits execution parallelism through a view. With a limit of one, execution segments are sequential under the documented relation, but suspension lets another coroutine proceed. It neither dedicates one permanent OS thread nor makes an entire suspending operation mutually exclusive.

In the native fixture, four jobs use `Dispatchers.Default.limitedParallelism(1)`. Each increments an in-flight counter and awaits a gate. All four reach the gate before it opens, so the counter reaches four while none has completed. The observation concerns retained logical lifetimes; it does not measure simultaneous CPU execution segments.

The second case wraps each complete operation in a [semaphore](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.sync/-semaphore/) permit. Only two jobs can enter their protected lifetime before the gate opens, even though all four jobs already exist. After release, all finish, join and return both permits. The core pattern is:

```kotlin
permits.withPermit {
    val now = active.incrementAndGet()
    maximum.updateAndGet { old -> maxOf(old, now) }
    if (started.incrementAndGet() == 2) firstWave.complete(Unit)
    try { release.await() } finally { active.decrementAndGet() }
    finished.incrementAndGet()
}
```

The full executable supplies the declarations, owned scope, gate and joins. The permit spans suspension because that is part of the protected operation's lifetime. Acquiring and immediately releasing a permit before starting the real work would protect the wrong interval.

This still does not cap the number of waiting jobs: the fixture deliberately creates all four. Use admission and a bounded queue when retaining arbitrarily many waiters would itself be a problem. [[architecture-rate-limiting]] distinguishes rates from concurrency limits, while [[agent-cost-optimization]] connects excessive in-flight work and retries to AI pipeline cost.

```mermaid
flowchart LR
    A[Bound admission and waiting work] --> B[Acquire resource permit]
    B --> C[Protected work can suspend]
    C --> D[Confirm actual resource use ended]
    D --> E[Release permit during cleanup]
    C -. Awaiter cancelled .-> F[Track or transfer remaining resource use]
    F --> D
```

Scheduling confinement also does not establish a transaction across suspension. The actor reservation counterexample in [[memory-safety-ownership]] shows two isolated calls using a stale check across `await`. A mutex, semaphore, actor protocol or atomic state transition must match the invariant being protected; their names do not make them interchangeable.

## Sequential context changes remain sequential

Changing where a suspending operation runs does not by itself launch a second independent operation. In the fixture, a loop makes three `withContext(view)` calls, with a `yield()` inside each. The observed order is `start0, end0, start1, end1, start2, end2`: the caller awaits each context block before advancing.

The [suspending-function composition guide](https://kotlinlang.org/docs/composing-suspending-functions.html) distinguishes sequential calls from explicitly concurrent composition. Launch independent work only when the dependencies permit it, and own its lifetime. If the second request needs the first request's identifier, blindly wrapping both in asynchronous tasks does not remove that dependency.

A corresponding mistake occurs when a CPU-heavy function is marked `suspend` but never suspends, or when blocking I/O is performed directly on a single event-loop thread. The API's declaration, scheduling context, implementation and resource behavior all need to agree with the intended design.

## Structured ownership makes completion and failure explicit

An owning scope provides a place to wait for children and propagate the appropriate failure or cancellation. It makes task lifetime part of the program structure, while still requiring the application to define error handling, timeouts and resource ownership. It does not guarantee that every external operation can stop immediately or roll back its effects.

The fixture calls `cancelAndJoin` on a child waiting at a cancellable suspension and checks that its cleanup has completed before the scope continues. Another case fails one child, verifies propagation of that exact failure and checks that its sibling's cancellation cleanup has finished. Those are actual lifecycle observations for these cooperative tasks.

Current [Kotlin cancellation documentation](https://kotlinlang.org/docs/coroutines-cancellation.html) describes cooperative cancellation. A tight computation must reach a relevant check or otherwise cooperate, and a foreign blocking API has its own interruption contract. Releasing a resource permit when only an awaiter was cancelled can undercount an underlying worker that is still using the resource. [[os-io-devices]] contains the concrete cancelled-awaiter/continuing-worker example; use the actual operation's lifetime when designing leases.

Python's [asyncio task documentation](https://docs.python.org/3/library/asyncio-task.html) likewise distinguishes task scheduling, awaiting and cancellation behavior. An event loop, a thread pool and a child process solve different parts of a design. For CPU execution, the implementation and build matter: [CPython's free-threading guide](https://docs.python.org/3/howto/free-threading-python.html) describes builds with different GIL behavior and extension considerations. The local runner reports the actual Python build state rather than asserting that all Python threads either always or never execute CPU work in parallel.

## Concurrency models compose rather than compete for one label

Shared-memory threads coordinate through language-defined synchronization and state access. The [Go memory model](https://go.dev/ref/mem) gives concrete examples of synchronization and ordering; choosing message passing elsewhere does not erase the rules for shared data that remains. Race freedom is also distinct from absence of deadlock, lost updates at a higher abstraction or incorrect request ordering.

C. A. R. Hoare's [1978 Communicating Sequential Processes paper](https://www.cs.cmu.edu/~crary/819-f09/Hoare78.pdf) develops communication and parallel composition as structuring primitives. Its synchronous input/output rendezvous is a formal starting point, not a description of every buffered channel or asynchronous stream API. A channel protocol can provide useful ordering and backpressure while still deadlocking if participants wait cyclically.

Actor-style systems focus on state-owning participants and messages. The [Erlang process reference](https://www.erlang.org/doc/system/ref_man_processes.html) describes asynchronous signals and communication, while its [supervisor principles](https://www.erlang.org/doc/system/sup_princ.html) specify explicit restart and supervision policies. Fault tolerance comes from such protocols and system design; it is not an automatic fixed number of availability nines supplied by the actor label. Message protocols can still mishandle retries, stale state or ordering.

Dataflow organizes work around dependencies and available inputs. A stream abstraction can express this without spreading every stage across cores: the current [Kotlin Flow guide](https://kotlinlang.org/docs/coroutines-flow.html) describes sequential streams and explicit operators that alter context or concurrency. A coroutine can implement an actor, a channel consumer or a flow stage, so those terms name different design dimensions.

Software transactional memory offers another coordination mechanism for supported shared state. The [Clojure refs reference](https://clojure.org/reference/refs) explains retryable transactions and warns about side effects inside them. A memory transaction does not automatically undo an email, HTTP request or payment when its body retries. The same external-effect boundary appears in backend workflows and [[architecture-resilience-patterns]].

## Parallel speedup depends on the question's denominator

For fixed work, Amdahl's model in [[cpu-architecture-basics]] bounds speedup by the remaining serial portion. With 80 percent parallelizable work and four ideal workers, speedup is 2.5 before adding communication, imbalance and contention. It does not promise that four workers divide an entire application's wall-clock latency by four.

John L. Gustafson's [1988 publication record](https://api.crossref.org/works/10.1145/42411.42415) identifies a complementary scaled-work question. If a parallel run spends fraction `s` of its normalized time on serial work and the remaining work scales across `N` workers, the corresponding serial-work equivalent is `s + N*(1-s)`, or `N - s*(N-1)`.

For `s = 0.2` and four workers, that model gives 3.4. This does not contradict the fixed-work result: the workload and the reference fraction are defined differently. More resources can enable a larger problem at a similar elapsed time, while synchronization, memory capacity and communication still impose practical constraints. Neither formula replaces measurement of the actual system.

## Queueing connects resource lifetime to system capacity

John D. C. Little's [1961 paper record](https://api.crossref.org/works/10.1287/opre.9.3.383) is the bibliographic root of the relationship commonly written `L = λW`. Under the relevant stable-flow assumptions and a consistent system boundary, average population equals throughput multiplied by average residence time. Waiting and service time must be included consistently; mixing active database connections with all incoming web requests changes the population being measured.

For a hypothetical stable flow of 100 completed requests per second and mean residence time 0.2 seconds, mean in-system population is 20. This is an accounting relationship, not a promise that creating twenty coroutines will achieve that throughput. More admitted work than the service can complete can produce a growing queue instead of a stable operating point.

A finite trace makes the boundary visible. Suppose three operations have intervals `[0,4]`, `[1,3]` and `[2,5]`, and all are contained in observation window `[0,6]`. Their total occupied time is nine operation-seconds, so mean population is 9/6, completion rate is 3/6 and mean residence time is 9/3:

```python
from fractions import Fraction

intervals = [(0, 4), (1, 3), (2, 5)]
occupied_time = sum(end - start for start, end in intervals)
window = 6
population = Fraction(occupied_time, window)
throughput = Fraction(len(intervals), window)
residence = Fraction(occupied_time, len(intervals))
assert population == throughput * residence == Fraction(3, 2)
```

This equality works directly for the contained trace. Real measurement windows can cut through unfinished operations, and changing loads require more care. MIT's [queueing-model introduction](https://web.mit.edu/urban_or_book/www/book/chapter4/4.1.html) emphasizes choosing a model and understanding its assumptions before applying its answers to a real system.

## Run the contracts and choose the next layer

On this workspace's existing local toolchain cache, run from this chapter's directory:

```bash
python3 examples/check_kotlin_concurrency.py
```

The runner reads existing cached public compiler/dependency jars, invokes the compiler directly and writes only an owned temporary output jar. It runs fourteen Kotlin assertions, records the exact tool versions and verifies dependency hashes before and after. It does not launch a Gradle daemon, resolve packages over the network or modify shared build configuration. Other machines need equivalent local dependencies or can run the retained Kotlin source in an appropriately configured project.

The [chapter record](../../../900-system/_audits/concurrency-parallelism-checks-2026-10-30.json) separates these runtime checks from source-checked IO elasticity, other language models and the mathematical examples. No CPU speedup, real database workload, JS/Native/Wasm execution or forced cancellation of an underlying foreign operation is claimed.

Continue with [[processes-threads-fundamentals]] for execution and state-sharing units, [[synchronization-primitives]] for invariants and ordering, and [[async-models-overview]] for continuation and event-loop composition. Before moving on, explain why a dispatcher limit, resource semaphore, queue bound, connection pool and rate limit can all be useful in the same service without protecting the same quantity.
