---
title: "Processes and threads: execution, sharing and ownership"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - processes
  - threads
  - concurrency
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-scheduling]]"
  - "[[os-memory-management]]"
  - "[[os-synchronization]]"
  - "[[jvm-concurrency-overview]]"
  - "[[kotlin-coroutines]]"
difficulty: 6
---

# Processes and threads: execution, sharing and ownership

Suppose an application launches a helper to convert a document. The helper needs input, a place to write its result and a deadline. If it crashes, the application should collect its status and clean up. Now suppose the application starts a worker thread to update an in-memory index. The worker can access the index directly, but the application must coordinate concurrent changes and keep the worker's arguments alive. Both activities execute code; their sharing and lifecycle contracts are different.

Read [[os-overview]] first for user/kernel boundaries and the distinction between runnable work and waiting. Basic C pointers, function calls and object lifetime help with this chapter's complete POSIX example. By the end, you should be able to explain what `fork` duplicates, what `exec` replaces, what a join or wait establishes, and why a concurrency design needs both data ownership and resource ownership.

## What belongs to an execution context

A **program** is code and associated data; a **process** is an executing environment containing an address space, resources and at least one execution thread. A **thread** supplies an execution sequence within that process. Threads generally share the process's address space, open descriptors and other process resources, while retaining their own register state, stack and thread-specific attributes. [OSTEP's introduction to threads](https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf) develops this distinction through concrete execution examples.

| State or resource | Separate processes | Threads within one process |
|---|---|---|
| Ordinary private variables | Changes are normally private unless memory is explicitly shared | Accessible through the shared address space, subject to lifetime and synchronization rules |
| Execution position and registers | Each execution thread needs its own state | Each thread needs its own state |
| Open I/O resources | References can be inherited or explicitly transferred; underlying state may be shared | Descriptor table and related process resources are shared |
| Communication | Pipes, sockets, shared mappings and other IPC | Shared objects, queues and synchronization; IPC can also be used |
| Cleanup | Parent/supervisor owns collection of child termination status and related resources | Join or another explicit lifetime policy governs worker completion and resources |
| Protection | Address-space and permission boundaries can support containment | Threads are generally within the same memory-protection domain |

A thread's own stack is not an inaccessible private address space. Another thread can access a stack object through a valid pointer if the language's lifetime and synchronization rules are satisfied. Conversely, placing an object on the heap does not make its concurrent use correct. **Thread-local storage**, often abbreviated TLS in this context, gives each thread a distinct value of a thread-local variable; it is unrelated to the network security protocol with the same abbreviation.

A typical process image includes executable code, initialized data, zero-initialized storage, stacks and mapped regions for libraries, files or allocations. These names describe roles rather than one universal address ordering. Modern allocators can obtain several mappings; address randomization and platform layout rules matter. A diagram with one heap growing upward toward one downward-growing stack is an introductory simplification, especially with multiple threads.

Kernel textbooks often call the bookkeeping a **process control block**, or PCB. A production kernel's structures contain or refer to scheduling state, memory mappings, credentials, resources and relationships. The abstraction is useful, but a made-up C `struct PCB` is not a portable kernel interface. Linux represents schedulable tasks with structures such as `task_struct`; some referenced resources can be shared. Learn the responsibilities before reading a particular source layout.

### Identifiers do not establish permanent ownership

A process ID, or PID, identifies a process in an applicable system/namespace context while the identifier remains assigned. IDs can be reused. A recorded PID alone is therefore unsuitable as a permanent identity or authorization token. A supervisor must retain the relationship or stronger handle appropriate to its platform instead of later signaling an arbitrary process because an old number matches.

POSIX `pthread_t` is an opaque thread identifier; compare it with `pthread_equal` when appropriate, rather than assuming it is an integer or an OS thread ID. Its lifetime matters too: do not inspect an identifier after the relevant thread lifetime ends. On Linux, [the `gettid` reference](https://man7.org/linux/man-pages/man2/gettid.2.html) distinguishes the kernel thread ID from the process ID returned by `getpid`. Those names and representations are not universal across operating systems.

## Creating a child with `fork`

[POSIX `fork`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/fork.html) creates a child process. The parent receives the child's PID, the child receives zero, and failure returns `-1` in the parent without creating the child. Both successful execution paths continue after the call, so the branch is essential. Do not describe it as calling the same function twice in one process.

Ordinary private memory initially has the corresponding values in parent and child. Changing a private variable in the child does not update the parent's variable. Many systems implement suitable mappings with **copy-on-write**: they can share physical backing until a write requires a private copy. [Linux's `fork` documentation](https://man7.org/linux/man-pages/man2/fork.2.html) describes this implementation. The API behavior and the physical copying strategy are separate claims.

```mermaid
flowchart LR
    P["One process<br/>private x = 42"] --> F["fork succeeds"]
    F --> A["Parent: fork returns child PID<br/>private x remains 42"]
    F --> B["Child: fork returns 0<br/>sets private x to 99"]
    B --> C["Pipe report<br/>explicit communication"]
    C --> A
```

“Inherited” does not always mean an independent deep copy. A child's descriptor can refer to the same underlying open file description as the parent's descriptor, sharing state such as the current offset. Shared memory mappings can also remain shared. Credentials, signal attributes, timers and other resources have their own inheritance rules; consult the specification rather than infer all of them from the private-variable example.

Copy-on-write does not make `fork` free. Kernel bookkeeping, mapping structures and resource references still require work, and later writes can trigger additional allocation and copying. Neither a ten-gigabyte allocation nor a fixed page-table formula predicts the cost on every system. Measure the relevant working set and lifecycle rather than publish one universal creation time. [[os-memory-management]] explains mappings and faults in detail.

### The multithreaded-parent restriction

When a multithreaded process forks, the child contains only the calling thread, while its address space can reflect mutexes and other state associated with the former execution environment. POSIX requires the child's post-fork execution to remain within **async-signal-safe** operations until a successful exec. In particular, do not attempt ordinary allocation, logging or arbitrary application callbacks in that interval merely because they work in a single-threaded experiment. [Linux's safety reference](https://man7.org/linux/man-pages/man7/signal-safety.7.html) supplies the relevant function list and context.

Where available and suitable, [POSIX spawn](https://pubs.opengroup.org/onlinepubs/9799919799/functions/posix_spawn.html) expresses launch attributes and file actions through a defined interface. It can avoid writing a general post-fork callback, but its contract still needs to be understood. The complete lab below performs every fork stage before creating pthreads. That deliberate ordering keeps its teaching behavior distinct from launching a helper inside an already multithreaded production server.

## Replacing the program with `exec`

The [exec family](https://pubs.opengroup.org/onlinepubs/9799919799/functions/exec.html) replaces a process image. A successful exec does not create another child and does not return to the old instruction stream. The process keeps its PID while its new program receives new code, initialized data and startup state. Arguments, environment, working directory, credentials and descriptors follow specified rules; it is not equivalent to resetting every process attribute.

A useful test starts a child with an inherited global value of 73, then execs the same executable in a report mode. The new image initializes that global to 42 and reports the same child PID. Meanwhile, the parent retains 73. This single sequence distinguishes creating an execution environment, replacing its program and changing private memory.

```mermaid
flowchart LR
    A["Parent owns child<br/>launch arguments prepared"] --> B["Child setup<br/>redirect owned descriptors"]
    B --> C{"exec result"}
    C -->|"success"| D["New image<br/>same PID, new initialized state"]
    C -->|"failure returns"| E["Old image reports errno<br/>explicit _exit error path"]
    D --> W["Parent collects classified status"]
    E --> W
```

Failure is a normal branch of the interface. A missing executable, invalid format or denied access can prevent replacement. Code after `exec` is reachable on failure; it must report that failure and terminate or otherwise recover intentionally. Falling back into the parent's control flow can create duplicate work or unintended subprocess trees.

The lab uses a pipe whose child writer has `FD_CLOEXEC`. Successful exec closes that writer; a failed exec can write its saved error number before `_exit`. **EOF alone is not proof of a healthy launch**, because a child can also close the pipe or die before producing a report. The lab combines the error channel with the new image's report and classified exit status. Application readiness requires an additional application-level contract.

Descriptors surviving exec can accidentally expose files, sockets or lock-related references to the new program. Close unnecessary ends, select close-on-exec policy and pass only intended resources. In a multithreaded launcher, avoid races between descriptor creation and setting inheritance flags by using suitable atomic creation interfaces where available. The lab's single-threaded setup is not a complete secure launcher.

C library buffers are another boundary. Fork can copy unflushed user-space output buffers; calling normal `exit` in both paths can flush duplicated content. `_exit` avoids the ordinary user-space shutdown/stdio-flush path in the child. Parent-side flushing and child error handling need an intentional policy. A shell pipeline also needs disciplined descriptor closure, redirection and status collection; it should not be taught as a few unchecked calls followed by an assumed success.

Windows uses a different launch model. [Microsoft's process-creation documentation](https://learn.microsoft.com/en-us/windows/win32/procthread/creating-processes) describes `CreateProcess`, which creates a process and its primary thread rather than providing Unix fork's copied continuation. Port the lifecycle and resource intentions, not an assumed identical implementation. This chapter's executed fixture is POSIX C on macOS; it does not test Windows launch behavior.

## Termination, waiting and supervision

A parent or supervisor needs a policy for every child it starts. [POSIX waiting functions](https://pubs.opengroup.org/onlinepubs/9799919799/functions/wait.html) collect status changes and identify the child involved. Waiting for the exact owned child avoids consuming another component's status accidentally. Blocking wait can be interrupted; code must handle the specified error behavior rather than decode an uninitialized status value.

A wait status is not simply an exit code. Use `WIFEXITED` before `WEXITSTATUS`, or `WIFSIGNALED` before `WTERMSIG`. A child returning seven and a child terminated by `SIGTERM` are different outcomes. `WNOHANG` returning zero means no reportable status was obtained at that time; it does not mean successful termination. [Linux's waiting reference](https://man7.org/linux/man-pages/man2/waitpid.2.html) explains the supported status categories and options.

A **zombie** is a terminated child whose status remains to be collected under the applicable disposition. Its former program is no longer running and its normal address space has been released, but bookkeeping still consumes resources. A limit such as “32,768 zombies” is not portable, and zero application CPU does not mean zero system resource use. Reap children according to the supervisor's ownership model.

An **orphan** has lost its original parent; it may still be running. On Linux, reparenting can involve a [child subreaper](https://man7.org/linux/man-pages/man2/PR_SET_CHILD_SUBREAPER.2const.html) or the relevant init process. It is not always a global PID 1, and adoption does not make the child's remaining file, network or business activity harmless. A library should not install process-wide `SIGCHLD` ignoring as a casual cleanup fix: that can change status handling expected by other owners. Double-forking also changes supervision rather than replacing a clear service lifecycle.

Termination and cancellation are different promises. Requesting termination does not prove that a child exited, and collecting an exit does not undo its earlier external effects. Closing an output pipe does not cancel computation automatically. For production tools, define an absolute deadline, escalation policy, bounded output collection, descendant ownership and final reap. Process groups, job objects, service managers or container-level supervision may help, but each has platform-specific scope and escape conditions. [[architecture-resilience-patterns]] connects cancellation and durable effects.

## Starting threads safely

[POSIX `pthread_create`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_create.html) creates a thread with an entry function and argument pointer. The new thread can run before the creator resumes. Initialize its arguments first, keep them alive until the worker is finished, and assign a stable object to each worker when their values differ. Sharing the address of a loop variable that is still being modified does not establish that each worker receives the intended iteration value.

The source below is an excerpt of the [complete compiled lab](examples/process_thread_lab.c). `args` resides on the main thread's stack. It is valid because the array remains alive through both joins; it does not need to be heap-allocated merely because another thread reads it.

```c
struct argument args[2] = {
    {.id = 0, .mode = mode},
    {.id = 1, .mode = mode}
};
pthread_t handles[2];
/* Check each create result,then join each successfully created worker.
   Keep args alive until those joins complete;see the complete lab. */
```

Many pthread functions return an error number directly. Check that result instead of assuming `errno` contains the failure. If creating worker two fails after worker one succeeds, the first worker still needs a completion and cleanup path. The lab explicitly releases its two-party gate after partial creation, then joins the workers that were actually created. Error handling belongs to the concurrency algorithm because partial startup changes who can make progress.

[Joining](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_join.html) waits for a joinable thread to terminate and retrieves its result. Detaching changes resource-reclamation behavior; it does not make referenced objects live longer or provide an application completion receipt. A detached worker that still accesses a destroyed owner is a lifetime bug. Choose ownership before choosing joinable versus detached execution.

### Coordination protects an operation and an invariant

A mutex can protect a shared increment when every participating access follows the locking protocol. The [mutex contract](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_mutex_lock.html) supplies ownership and synchronization semantics; the application supplies the invariant. An unprotected C `counter++` data race is not a valid experimental way to promise one particular wrong result. The compiler and language model permit more than the convenient three-instruction interleaving shown in many introductions.

A better counterexample uses atomic objects but makes the compound operation incorrect. Two workers each atomically load zero. A condition-variable gate ensures both loads happen before either stores `old + 1`. Each store is atomic, yet the final counter is one. All counter accesses remain atomic, but the intended increment was not implemented as one atomic read-modify-write.

The corrected version uses `atomic_fetch_add`, yielding two. A separate mutex-protected loop gives 2,000 after two workers perform 1,000 increments each. The lab uses relaxed ordering for the isolated atomic counter; it does not claim that this ordering publishes unrelated data safely. Its condition-variable gate uses the protected predicate in a `while` loop, consistent with the [condition-variable contract](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_cond_wait.html). Wakeups alone are not the predicate.

```mermaid
flowchart LR
    A["Worker A loads 0"] --> C["Both workers pass the gate"]
    B["Worker B loads 0"] --> C
    C --> D["Each stores its old value + 1<br/>final value is 1"]
    E["Each uses atomic fetch-add<br/>one read-modify-write per increment"] --> F["Final value is 2"]
```

Atomicity, ordering and algorithmic correctness answer different questions. The [public C11 committee draft N1570](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf), particularly its memory-model and atomics sections, is useful for examining those distinctions; it is a committee draft rather than the purchased final ISO edition. This example does not assume that every atomic implementation is lock-free. Continue with [[os-synchronization]] before attempting a lock-free data structure.

## Run the complete lifecycle experiment

The [Python runner](examples/check_process_thread_lab.py) compiles the complete C source with `-O2 -std=c11 -Wall -Wextra -Werror -pthread`, runs an owned bounded fixture and removes the executable afterward. It requires a POSIX environment, a C11 compiler and Python. It creates no large allocation, unbounded fork tree or persistent service.

```bash
python3 100-foundations/operating-systems/examples/check_process_thread_lab.py
```

The checked Apple Clang 21.0.0/macOS 26.6.2 ARM64 run passes **68 native assertions**, including setup and I/O guards. It observes private parent/child values, the parent's child PID, classified exit seven, and confirms that the reaped status is no longer waitable by that owner. It then observes successful exec's PID preservation and reset image value, an actual `ENOENT` launch failure, and a child terminated by its own `SIGTERM`.

Thread stages verify stable per-worker arguments, shared process identity, distinct still-valid pthread identifiers, join results and the three counter outcomes. The controller compares thread identifiers before joining, while they remain valid. Each created child is reaped; each successful-path worker is joined; owned descriptors and the temporary build directory are closed or removed. Only the final checked run is counted.

The runner's timeout cleanup is restricted to the process group it created for this fixture. The test does not inspect or signal another session's processes. It also does not measure Linux `clone`, copy-on-write page faults, kernel scheduling costs, memory consumption or runtime-task throughput. Correct fork-visible private values are API evidence, not a physical page-copy trace. A production launcher still needs a resource and authority design appropriate to its workload.

## Runtime tasks and OS threads

**One-to-one** mapping means each runtime thread in the relevant class maps to a kernel-scheduled execution context. **Many-to-one** puts several runtime tasks on one OS execution context; a blocking operation that occupies that context can prevent the others from running. **Many-to-many** lets a runtime schedule many tasks across several OS threads. These are mapping models, not a ranking from primitive to universally superior.

Java distinguishes platform threads from virtual threads. [JEP 444](https://openjdk.org/jeps/444) delivered virtual threads in JDK 21; saying that every `java.lang.Thread` is always a separate OS thread is obsolete. Virtual threads can make suitable blocking-style request code practical at high concurrency, while CPU execution and downstream capacity remain bounded. [JEP 491](https://openjdk.org/jeps/491) changes synchronization-related pinning in JDK 24. State the runtime version when discussing such limitations.

Go's runtime is also not a fixed `GOMAXPROCS`-sized pool of OS threads that all stop forever when a system call blocks. [The runtime reference](https://pkg.go.dev/runtime#GOMAXPROCS) says this setting limits simultaneous execution of user-level Go code; threads blocked in system calls do not count against that limit. [Go's FAQ](https://go.dev/doc/faq#goroutines) explains goroutine multiplexing. Native calls can still consume OS threads and other resources, so bound concurrency where needed. Increasing `GOMAXPROCS` is not a universal cure for excessive blocking native calls.

[Kotlin coroutines](https://kotlinlang.org/docs/coroutines-basics.html) suspend according to their APIs and dispatcher context; an arbitrary blocking call remains blocking. Python's [threading documentation](https://docs.python.org/3/library/threading.html) distinguishes conventional CPython GIL execution from optional free-threaded builds. Neither a coroutine keyword nor a language name determines a complete execution model. Read [[jvm-concurrency-overview]], [[kotlin-coroutines]] and [[processes-threads-fundamentals]] with these distinctions in mind; their own review status is separate.

### Stacks and costs need measured context

Stack defaults depend on operating system, runtime, attributes and limits. [Linux's pthread creation reference](https://man7.org/linux/man-pages/man3/pthread_create.3.html) describes how NPTL defaults relate to `RLIMIT_STACK` and architecture. It does not define eight megabytes as the physical allocation for every thread on every system. A reserved range, committed backing and resident pages differ. Reducing stack size also risks overflow or incompatibility with call depth, libraries and guards; a fixed 64 KB prescription is not a safe universal optimization.

Context-switch costs depend on hardware, address-space behavior, cache and translation state, migration and mitigation settings. Shared address space can avoid some work, but neither a universal complete TLB flush nor a fixed process/thread cost ratio follows. A count of live threads does not determine a switching rate; sleeping, blocked and runnable populations matter differently. [[os-scheduling]] and [[os-memory-management]] provide the next mechanisms to inspect.

Linux's [clone-family interfaces](https://man7.org/linux/man-pages/man2/clone.2.html) expose flags controlling sharing and relationships. Library wrappers and versions choose their implementation paths. “Every process and thread is created by exactly the same `clone` call” is therefore too strong, especially as a cross-platform statement. Learn the POSIX contract first, then inspect the actual kernel and libc path when that distinction affects your investigation.

## Choose a model from requirements

Start with the boundary that must be protected. Separate processes can contain private-memory corruption and allow independent lifecycle management. They still need credential restrictions, resource limits, descriptor hygiene and IPC authorization. Threads suit cooperative work over shared objects when the design provides synchronization and lifetime ownership. Message passing can reduce shared mutation, but queues still need bounds, failure handling and data ownership.

Next identify the resource that limits progress. CPU-intensive work needs available compute and an algorithm that benefits from parallel execution. Many waiting requests need a representation that fits memory and scheduling constraints. A serial dependency chain cannot be accelerated merely by assigning its stages to different threads. Admission control and downstream connection limits remain necessary even when runtime tasks are cheap to create.

Avoid fixed thresholds such as “processes below 500 connections, threads above 500.” [PostgreSQL's architecture documentation](https://www.postgresql.org/docs/current/tutorial-arch.html) describes separate server processes, but they share database state and infrastructure. Its [crash-handling configuration](https://www.postgresql.org/docs/current/runtime-config-error-handling.html) describes reinitialization after a backend crash. Process-per-connection does not guarantee that a backend crash can never disrupt other sessions. Ordinary statement errors, backend termination and shared-state recovery must be distinguished. Pool size should follow measured demand, transaction behavior and database capacity; [[network-troubleshooting-advanced]] demonstrates pool waits and server waits separately.

Browser process models are similarly richer than one process per tab. [Chromium's current design](https://raw.githubusercontent.com/chromium/chromium/main/docs/process_model_and_site_isolation.md) uses documents, principals, site instances and platform-dependent isolation policies. One tab can involve multiple frames and processes. Cross-site authorization and sandbox restrictions complement the memory boundary. A simplistic count of tabs is not a valid memory or security model.

## Diagnose with ownership and state

For a stuck helper, establish whether launch succeeded, whether the child is running or waiting, whether output collection is blocked, and whether every inherited pipe end has the intended owner. A child can wait for input while the parent waits for output; both processes can be healthy at the OS level while the application protocol deadlocks. Collect exit status only after defining what completion means for the requested operation.

For a missing worker result, check creation errors, argument lifetime, joins, queue closure and synchronization before assuming scheduler unfairness. A worker that returns normally, a language-level exception handled by its runtime, a fatal native fault and process termination have different consequences. The slogan “any failed thread crashes everything” obscures these cases, while shared address-space corruption remains a real containment risk.

Use platform tools against the process you own or are authorized to inspect. On Linux, thread views, `/proc` data and syscall traces answer different questions; `ps` syntax and available fields vary on macOS and other systems. A trace can perturb timing and expose arguments, paths or payloads, so collect the evidence needed for the diagnosis rather than a blanket recording. The lab reports only its own resources and synthetic data.

To check understanding, predict the parent's value after the child writes 99, then explain why an inherited descriptor can nevertheless share an offset. Explain why exec preserves a PID but reinitializes the example's global. Finally, explain why the atomic load/store counter loses an update even though its individual accesses are atomic. Each answer should identify the state boundary or operation that establishes the result.

Continue to [[os-memory-management]] for copy-on-write and residency, [[os-scheduling]] for runnable work and policy, and [[os-synchronization]] for ordering and invariants. [OSTEP's process-API chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-api.pdf) and the threads chapter cited earlier provide reading roots. The POSIX specifications describe interface contracts; production kernel/runtime sources add implementation details. Keeping those evidence levels separate lets the chapter support both first principles and deeper systems work.
