---
title: "Async models: starting work, awaiting results and owning lifetimes"
created: 2026-01-04
modified: 2026-10-30
type: overview
area: cs-foundations
confidence: high
reading_time: 35
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/overview
  - level/intermediate
related:
  - "[[processes-threads-fundamentals]]"
  - "[[synchronization-primitives]]"
  - "[[kotlin-coroutines]]"
prerequisites:
  - "[[concurrency-vs-parallelism]]"
  - "[[processes-threads-fundamentals]]"
  - "[[synchronization-primitives]]"
---

# Async models: starting work, awaiting results and owning lifetimes

An asynchronous interface lets a caller express work whose result may become available later. The caller can receive a callback, hold a promise, suspend a coroutine or consume a stream. Each interface still needs answers to the same questions: when does work start, what owns it, where does its continuation execute, how are failure and cancellation observed, and what happens when production outruns consumption?

Imagine a request that fetches an account, loads its permissions and prepares a response. Loading permissions may depend on the account identity, so that dependency must remain ordered. Two independent lookups can overlap, but both still belong to the request's lifetime. If the client leaves, a local waiter can stop before an already-sent remote mutation stops. Neither indentation nor an `await` keyword decides those boundaries by itself.

[[concurrency-vs-parallelism]] distinguishes overlapping logical work from simultaneous execution, while [[processes-threads-fundamentals]] explains carriers and context. [[os-io-devices]] covers readiness, completion and the operations below the language interface. This chapter connects those foundations to callbacks, promises, event loops, coroutine lowering, structured lifetimes, channels and streams.

The [Node lab](examples/async_contracts.cjs) runs on Node 25.4.0. The [Kotlin lab](examples/AsyncContracts.kt), through its [runner](examples/check_async_kotlin.py), uses Kotlin 2.4.21, kotlinx.coroutines 1.11.0 and Java 17, including actual JVM bytecode inspection. Current Node documentation retrieved for this review identifies Node 26.13.0; examples are reported under the installed runtime actually executed.

## Separate the operation, its handle and its observer

An operation might be a socket read, a timer, a computation or a database request. A result handle represents eventual completion. An observer consumes that completion. These can have different lifetimes: a timer can remain scheduled after a result race has already rejected, or a remote server can commit after the caller stopped waiting for its reply.

A callback is simply a callable supplied to another component. Its contract must specify whether it runs inline or later, once or repeatedly, on which execution context, and with what failure convention. The word callback alone promises none of these. The Node lab first invokes one synchronously, proving why code must not assume the caller has already returned before every callback executes.

A promise or future represents eventual state, but the names vary across APIs. Some separate a writable completion source from a read-only result handle; others expose constructors and continuation methods on related objects. JavaScript Promise, Python Future and Kotlin Deferred therefore cannot be substituted merely because they all represent something available later.

| Interface | What evaluating the expression does | How completion is observed |
|---|---|---|
| JavaScript `new Promise(executor)` | Calls its executor synchronously; the executor decides what work to initiate. | Reactions, chaining and `await`. |
| JavaScript async function call | Starts executing its body until suspension or completion and returns a Promise. | `await` or a returned/chained Promise. |
| Python async function call | Creates a coroutine object; the body does not run merely from that call. | Await it or arrange task execution. |
| Kotlin direct suspend function call | Executes as part of the current coroutine and waits for its result. | Ordinary expression return within suspending code. |
| Kotlin `async` | Creates an owned Deferred with a configured start policy. | `await`, cancellation and parent scope completion. |
| Kotlin `flow { ... }` | Describes a cold producer; collection starts its execution. | A terminal collection operation. |

These rules come from the [ECMAScript Promise specification](https://tc39.es/ecma262/multipage/control-abstraction-objects.html#sec-promise-objects), [Python 3.14 task documentation](https://docs.python.org/3.14/library/asyncio-task.html) and [Kotlin suspending-function specification](https://kotlinlang.org/spec/asynchronous-programming-with-coroutines.html). Python 3.14 also exposes `eager_start` on task creation: scheduling a Task is a separate action with its own start policy. Kotlin lazy Deferred likewise waits for an explicit start or an operation such as `await` that starts it.

## Promise composition makes dependencies explicit

A JavaScript Promise can be pending, fulfilled or rejected. Resolving it with another pending promise makes it adopt that eventual outcome; resolution does not necessarily mean immediate fulfillment. Subsequent attempts to settle the same promise do not overwrite its accepted resolution. The lab checks pending adoption and a later ignored rejection explicitly.

The executor passed to `new Promise` runs synchronously. Reactions registered through `then` execute through promise jobs after the current synchronous execution reaches the appropriate host scheduling boundary. Returning a value fulfills the derived promise with that value; throwing rejects it; returning another promise makes the chain depend on that result. Omitting the return loses that dependency even when the nested work still runs.

The modern specification includes `Promise.withResolvers()` for obtaining a promise with its resolution functions and `Promise.try()` for invoking a callback while converting its synchronous throw into rejection. Both run in the Node lab. Neither creates a worker or decides resource cancellation. The callback's CPU work still executes according to its invocation contract.

Async/await lets a function describe the same result dependencies with familiar sequencing and exception handling. An async function begins executing before its first suspension, and even awaiting an already available value resumes through a later continuation. A `try` block observes an awaited rejection; an unrelated promise created and discarded inside the block does not become part of that dependency automatically.

The following complete `.mjs` example uses controlled gates instead of timing guesses. `Promise.all` rejects after one input fails, while another input remains pending and subsequently finishes. Retaining and awaiting that sibling makes the demonstration's cleanup explicit.

```javascript
import assert from 'node:assert/strict';

const gate = Promise.withResolvers();
let finished = false;
const sibling = gate.promise.then(() => {
    finished = true;
    return 42;
});
const failure = new Error('owned failure');
await assert.rejects(
    Promise.all([Promise.reject(failure), sibling]),
    error => error === failure
);
assert.equal(finished, false);
gate.resolve();
assert.equal(await sibling, 42);
assert.equal(finished, true);
console.log('rejection observed; sibling separately joined');
```

`Promise.all` gives a result-combination policy, not automatic sibling cancellation. `Promise.allSettled` records each outcome in input order. `Promise.race` adopts a first settlement without terminating its other inputs. A race against a timeout can bound how long a caller waits while the underlying work keeps changing state. The lab forces this situation and joins the losing operation afterward.

## Event-loop rules belong to a particular host

JavaScript language evaluation, host I/O and event-loop scheduling are different layers. A browser window runs script through an agent and an event loop, while workers can supply other agents. Node can combine an event loop with operating-system I/O and worker-pool activity, and exposes [worker threads](https://nodejs.org/api/worker_threads.html) for CPU-intensive JavaScript. “JavaScript has no threads” is therefore too broad.

Within one executing JavaScript job, other ordinary jobs on that agent do not interrupt the current synchronous code. A long computation can still monopolize that execution context. Wrapping it in an async function does not make it run elsewhere; a suspension boundary must actually be reached, and yielding only through more microtasks can delay tasks or rendering. Parallel work requires an appropriate execution mechanism and a sharing protocol.

The [HTML event-loop specification](https://html.spec.whatwg.org/multipage/webappapis.html#event-loops) defines task sources, one or more task queues, microtask checkpoints and rendering opportunities. A microtask checkpoint drains queued microtasks, including ones newly queued during the checkpoint. This can postpone other work when microtasks keep producing more microtasks. A rendering opportunity is not a promise that a frame is painted after every callback.

```mermaid
sequenceDiagram
    participant C as Current script
    participant M as Promise or microtask queue
    participant T as Later host task
    C->>C: Run synchronous prefix
    C->>M: Queue reaction
    C->>T: Arrange timer or I/O callback
    C->>C: Finish current script
    M->>M: Run reaction at checkpoint
    Note over M,T: Host selects later work
    T->>T: Run later eligible task
```

This picture explains one simple script scenario, not a universal scheduler for browsers, Node and Python. Node has documented poll, check, timer and other phases, plus its `process.nextTick` queue. Its [event-loop guide](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick) describes the libuv 1.45/Node 20 change to timer processing after poll, including an initial compatibility pass. A memorized phase diagram without its runtime version can predict the wrong order.

The [process documentation](https://nodejs.org/api/process.html#when-to-use-queuemicrotask-vs-processnexttick) also distinguishes CommonJS and ES module evaluation. In the lab's top-level CommonJS child, nextTick precedes promise/queueMicrotask callbacks; in the ES module child, those microtasks precede nextTick because module evaluation is already taking place in microtask processing. Inside a controlled filesystem I/O callback, a newly scheduled immediate runs before its newly scheduled zero-delay timer. The lab does not turn that contextual result into a universal top-level immediate-versus-timer ordering rule.

Node's [filesystem APIs](https://nodejs.org/api/fs.html) include asynchronous and synchronous variants. Asynchronous completion can involve work outside the event-loop thread; “all I/O is a nonblocking system call” is inaccurate. A zero-delay timer also establishes an eligibility threshold, not an exact execution time, as the [timer documentation](https://nodejs.org/api/timers.html) explains.

## Suspension preserves an unfinished computation

A coroutine can suspend and later resume with the state needed to continue. Stackful designs retain execution state using a stack-like representation; stackless transformations encode resumable state in generated objects and call conventions. Memory cost depends on saved locals, runtime representation, stack policy, queues and retained object graphs. A fixed table declaring every Kotlin coroutine smaller or faster than every other runtime is not a usable cost model.

Stackless does not mean that suspension is permitted only at the top-level function. Kotlin suspend functions can call other suspend functions, and that nested chain can suspend. Ordinary non-suspend functions cannot arbitrarily suspend a caller's coroutine merely because it would be convenient. This restriction makes the suspension-capable call path explicit while still allowing deeply nested suspending code.

Control transfer is another classification axis. Symmetric coroutine designs can transfer control between peers; asymmetric designs use a resume/yield relationship with a resumer. The [Lua authors' first-edition explanation](https://www.lua.org/pil/9.1.html) introduces this distinction and distinguishes it from preserving the call stack. Treat it as a conceptual source, not a claim about every current Lua implementation detail. Kotlin also exposes suspend function values and a public Continuation API, so calling its machinery simply “not first-class” hides useful distinctions between a callable, a continuation and a running Job.

The [Kotlin specification's implementation section](https://kotlinlang.org/spec/asynchronous-programming-with-coroutines.html#implementation-details) describes continuation-passing transformation: a suspend function receives an additional Continuation parameter and can return a result or the suspension marker. Generated state machines retain values required after resumption. The public Continuation interface is not itself a promise that every implementation has visible fields named `label` or `result`.

The lab compiles `retainedValue(seed, gate)`, which computes a local integer, awaits a gate and uses the local afterward. `javap` shows an Object-returning method with a Continuation parameter, a suspension-marker branch, and a generated continuation containing a state label and retained integer field. The runtime result is 42 for seed 20. This is actual evidence for one compiler/backend lowering, rather than hand-written pseudocode presented as the exact output of every suspend function.

The compiler supplies language machinery; kotlinx.coroutines adds builders, Jobs, dispatchers, cancellable operations and stream/channel APIs. An immediately returning suspend function need not suspend, launch a task, allocate a dedicated thread or create an independent lifetime. Calling a suspend function and storing or discarding its result still waits for the call to finish.

## Starting independent work and owning its completion

The direct call `val account = loadAccount()` preserves a dependency in the current coroutine. A later `loadPermissions(account.id)` cannot start before the account identity is known. When two operations are independent, start both before awaiting their results. Awaiting two already-started Deferred values in source order does not erase their earlier overlap.

This complete example uses a shared gate to show that both child operations start before either result is awaited. It can run with the same Kotlin/coroutine dependencies as the lab. `UNDISPATCHED` makes the controlled initial execution explicit; it is a controlled scheduling choice here, not a default performance prescription.

```kotlin
import kotlinx.coroutines.*

fun main() = runBlocking {
    withTimeout(5_000) {
        val gate = CompletableDeferred<Unit>()
        val started = mutableListOf<String>()
        val sum = coroutineScope {
            val left = async(start = CoroutineStart.UNDISPATCHED) {
                started += "left"
                gate.await()
                20
            }
            val right = async(start = CoroutineStart.UNDISPATCHED) {
                started += "right"
                gate.await()
                22
            }
            check(started == listOf("left", "right"))
            gate.complete(Unit)
            left.await() + right.await()
        }
        check(sum == 42)
        println(sum)
    }
}
```

[Kotlin composition guidance](https://kotlinlang.org/docs/composing-suspending-functions.html) and [coroutineScope](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/coroutine-scope.html) define how the scope waits for its children and combines their outcomes. Under ordinary coroutineScope policy, a failing child fails that scoped computation, cancels sibling work and causes the function to rethrow after cleanup. A caller can catch that scoped failure and recover; failure propagation is more precise than “every exception inevitably kills every ancestor.”

[supervisorScope](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/supervisor-scope.html) lets child failures be handled independently. The lab awaits one failing async child, observes that a gated sibling remains active, then joins that sibling. A supervisor still has an owner and waits for its children. Its own block failing or its caller being cancelled changes the outcome, and an unhandled launch failure still needs an exception policy.

```mermaid
flowchart LR
    R[Request owner] --> S[Scoped computation]
    S --> A[Child lookup A]
    S --> B[Child lookup B]
    A --> J[Join owned completion and cleanup]
    B --> J
    J --> E[Scope completes or throws]
    F[Ordinary child failure] --> C[Cancel siblings and fail scope]
    C --> J
```

Structured concurrency works when tasks are attached to an appropriate owner. Detached/global scopes, replaced parent Jobs and foreign callback lifetimes can escape that structure. A scope also cannot force arbitrary native blocking code to cooperate. [[kotlin-coroutines]] expands dispatchers and lifecycle ownership; [[synchronization-primitives]] explains why scope structure does not remove shared-state races.

## Cancellation is a protocol across boundaries

Cancelling a task usually requests a change in its local control flow. Whether an operation stops depends on what is waiting, what supports cancellation, and what cleanup remains. A coroutine waiting in a cancellable operation can throw cancellation and unwind `finally`; a CPU loop needs suitable cooperative checks. Offloading blocking work can free the caller's carrier without making that foreign operation forcibly interruptible.

JavaScript [AbortController](https://nodejs.org/api/globals.html#class-abortcontroller) supplies a signal for APIs that honor it. The Node lab aborts a signal-aware promisified timer and observes AbortError, then resolves an unrelated plain promise successfully despite the signal already being aborted. A Promise does not inherit a cancellation relationship merely because an AbortController exists nearby.

A Kotlin [suspendCancellableCoroutine bridge](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/suspend-cancellable-coroutine.html) adapts a single-shot callback into suspension with a cancellation hook. Register/unregister must tolerate the documented concurrent cancellation behavior. A bridge also needs an exactly-once completion policy, normal-completion cleanup and resource handling if cancellation wins after a callback supplied a closeable value. Removing a listener is not proof that a remote operation was rolled back. Multi-shot callbacks need a stream bridge and an explicit buffer/overflow policy.

Cancellation and timeouts therefore need operation-specific contracts: stop waiting, request abort, wait for owned cleanup, and determine whether an external effect is already committed or unknown. [[os-io-devices]] demonstrates that cancelling an awaiter of already-running thread work does not terminate its worker. [[synchronization-primitives]] separates lock/permit release from restoring the protected application invariant.

## Channels, actors and streams express different protocols

CSP-style communication coordinates sequential participants through communication events. Classic rendezvous requires sender and receiver to meet; a buffered implementation changes where waiting occurs. [Go channel types](https://go.dev/ref/spec#Channel_types) specify capacity and blocking behavior, while Kotlin channels supply coroutine-oriented send/receive and close/cancel operations. Neither message syntax nor a buffer removes deadlock, overload or mutable-payload ownership concerns.

Actors combine an identity, behavior and message-based interaction. Runtime details determine mailbox policy, scheduling, message ordering, supervision and location. [Erlang's concurrent programming guide](https://www.erlang.org/doc/system/conc_prog.html) describes processes and message passing, including selective receive; it does not justify assigning every actor system one unbounded mailbox policy or exactly-once remote delivery. An actor can process sequentially yet retain stale assumptions across asynchronous interactions, and shared mutable objects can still undermine isolation where the language permits them.

A stream describes multiple values over time. Pull iteration, coroutine suspension and explicit subscriber demand provide different ways to coordinate production and consumption. The [Reactive Streams specification](https://raw.githubusercontent.com/reactive-streams/reactive-streams-jvm/master/README.md) defines asynchronous stream interaction with nonblocking backpressure through its subscription protocol. A general Flow interface or an arbitrary callback source should not be presumed to implement that exact protocol.

The Kotlin [Flow guide](https://kotlinlang.org/docs/coroutines-flow.html) describes cold flow builders and sequential collection. The lab collects a `flow { ... }` twice and observes two producer executions. Without an intervening buffer, an `emit` does not finish until the downstream collector action finishes. A slow consumer therefore delays the producer through that call chain.

The [buffer operator](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/buffer.html) introduces producer/consumer concurrency using a channel. With the default suspending overflow policy and capacity one, the lab pauses the collector on its first item, observes a second item buffered, and confirms the third emission cannot finish until consumption resumes. The finite pipeline then drains all three items in order.

```mermaid
flowchart LR
    P[Producer] --> A[Item 1 held by paused collector]
    P --> B[Item 2 occupies capacity-one buffer]
    P --> W[Item 3 emission waits for space]
    A -->|collector resumes| D[Collector takes item 2]
    D --> F[Space becomes available for item 3]
```

This is a diagram of the controlled pipeline state, not a claim that three independent producers exist. Capacity one bounds the queued channel element, not all bytes retained by the source, the collector's current item, or already-running external requests. Dropping/conflating overflow strategies and other operators have different delivery policies. Buffering a firehose does not make an uncooperative upstream producer honor demand.

Flow also has hot implementations. The lab pauses a StateFlow collector after its initial zero, publishes one and two, then resumes collection and observes zero followed by two. Intermediate state can be skipped. [[synchronization-primitives]] explains StateFlow's equality/conflation and retryable update semantics. Use a state holder for current state, and define a separate event/durability protocol when every transition must be processed.

## Historical roots and a route into deeper study

Several ideas coexist in one modern application: callback APIs can underlie a suspending bridge, tasks can own promises, and a stream can connect actors through bounded channels. Their history is more useful as a record of different problems than as a ladder on which each newer syntax replaces every earlier mechanism.

Melvin Conway's [1963 compiler paper](https://www.melconway.com/Home/pdf/compiler.pdf) develops separable programs and coroutine transfer using compiler-related examples. Its coroutine sections are a useful root for understanding retained execution state. Kotlin's modern state-machine implementation belongs to a later language/runtime design and should not be attributed directly to every detail of that historical mechanism.

Henry Baker and Carl Hewitt's [The Incremental Garbage Collection of Processes, 1977](https://www.plover.com/misc/hbaker-archive/Futures.html) discusses future-based argument evaluation and the lifetime of work that becomes irrelevant. Liskov and Shrira's *Promises: Linguistic Support for Efficient Asynchronous Procedure Calls in Distributed Systems* is identified through its [1988 bibliographic record](https://api.crossref.org/works/10.1145/53990.54016). That metadata establishes the publication, not a full reading of its protocol. These historical meanings should not be conflated with today's JavaScript settlement rules.

For Kotlin design history, the [2021 publication record](https://api.crossref.org/works/10.1145/3486607.3486751) identifies *Kotlin Coroutines: Design and Implementation* by Roman Elizarov, Mikhail Belyaev, Marat Akhin and Ilmir Usmanov. That bibliographic check is separate from the current specification and actual compiler inspection used above; the complete paper was not read here.

For communication models, compare Hoare's [Communicating Sequential Processes, 1978](https://www.cs.cmu.edu/~crary/819-f09/Hoare78.pdf) with Hewitt, Bishop and Steiger's [1973 actor paper](https://www.ijcai.org/Proceedings/73/Papers/027B.pdf). Selected introductory communication/actor sections were checked here. For task ownership, Nathaniel J. Smith's [2018 structured-concurrency essay](https://vorpus.org/blog/notes-on-structured-concurrency-or-go-statement-considered-harmful/) motivates scoped lifetimes; use current language documentation for the exact exception and cancellation rules you implement.

## Practice and verification

The Node lab passes **24 conditions** covering callback/executor timing, promise adoption and chaining, await resumption, continuing siblings and race losers, cooperative abort, allSettled, modern Promise helpers, module-sensitive scheduling and owned filesystem callbacks. The Kotlin lab passes **22 conditions**, covering direct/nested suspension, callable/lazy start, previously started children, scoped completion, supervision, cold collection, bounded buffering and hot-state conflation. JVM inspection separately confirms one generated continuation shape. Both complete chapter examples compile or execute independently as overlapping checks. The [verification record](../../../900-system/_audits/async-models-checks-2026-10-30.json) retains exact versions, hashes and source scope.

All started example work is retained and joined or cancelled, owned temporary files and compiler outputs are removed, and existing dependency jars remain unchanged. The fixtures use gates to establish the ordering being discussed; they do not claim throughput, all-schedule coverage, browser execution or a cross-platform ABI proof. Python, Go and Erlang behavior is source-checked separately from the executed Node/JVM examples.

To practice in increasing depth, first predict the Node executor/reaction trace before running it. Then change a returned nested promise into a discarded one and explain which dependency disappeared. Finally, trace the Kotlin buffered producer while the collector is paused: identify the active item, queued item and suspended emission separately before changing capacity or overflow policy.

> [!question]- Does calling a Kotlin suspend function without storing its result launch detached work?
> No. The direct call remains part of the current coroutine and waits for the result, even if the result is discarded. A builder or another explicit API creates an independent task lifetime.

> [!question]- Why does rejecting Promise.all leave another input running?
> The combinator observes input outcomes. It has no general mechanism to cancel arbitrary work behind those inputs. Use an operation-specific cancellation signal and retain ownership of cleanup.

> [!question]- Why can sequential await expressions still observe overlapping work?
> The operations may already have started. Dependencies are established when work is created and composed; the textual order of later result observation is only one part of that graph.

> [!question]- Does buffer(1) limit a whole request pipeline to one item of memory?
> It bounds that channel's queued element capacity under the selected overflow policy. The producer, active consumer item and external operations can retain additional state.

Continue with [[kotlin-coroutines]] for platform-specific implementation and lifecycle practice. Use [[synchronization-primitives]] for invariants and cancellation cleanup, [[processes-threads-fundamentals]] for carrier/context ownership, and [[cs-foundations-overview]] for the next type-system and interop prerequisites.
