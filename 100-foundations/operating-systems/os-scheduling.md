---
title: "CPU scheduling: eligibility, fairness and latency"
created: 2025-12-02
modified: 2026-10-30
type: deep-dive
status: published
area: operating-systems
confidence: high
tags:
  - topic/os
  - scheduling
  - cpu
  - concurrency
  - type/deep-dive
  - level/intermediate
related:
  - "[[os-overview]]"
  - "[[os-processes-threads]]"
  - "[[os-synchronization]]"
  - "[[jvm-executors-futures]]"
prerequisites:
  - "[[os-processes-threads]]"
difficulty: 6
---

# CPU scheduling: eligibility, fairness and latency

A request can be waiting in an application queue, waiting for a runnable thread to receive CPU time, or blocked on a resource that CPU time cannot supply. A host can have idle processors while a particular workload is throttled. A high-priority task can depend on a lower-priority lock owner. These distinctions explain why changing a thread count or priority often fails to fix a latency problem.

Read [[os-processes-threads]] for execution and lifecycle, then [[os-memory-management]] for the memory effects of placement and switching. This chapter introduces scheduling metrics with an executable single-CPU model, develops dependencies and policy choices, and then connects current Linux behavior to application design. The model's time units and native observations remain distinct throughout.

## Start with the schedulable work

A scheduler chooses which eligible execution context runs on a CPU. Here, **CPU** means a logical execution resource; a physical core can expose multiple hardware threads that share some resources. Several logical CPUs can execute work concurrently, but their throughput need not be identical or add up without interference. The [OSTEP multiprocessor chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-multi.pdf) develops the additional placement and coordination problems.

A thread is **running** when executing, **runnable** when it could execute but has not been selected, and **blocked** when progress requires an event such as I/O completion or lock availability. Actual kernel state encodings are more detailed. Giving a blocked thread more nominal priority does not supply the missing data or release somebody else's lock.

**Preemption** lets the system take execution away under the applicable rules. Blocking and exit also lead to a new scheduling decision. Entering a system call does not necessarily switch threads, and a timer interrupt does not require selecting a different thread every time. Kernel critical sections, interrupts and preemption configuration constrain when a decision can take effect. Linux's [tickless-kernel documentation](https://docs.kernel.org/timers/no_hz.html) is one reason not to assume a universal one-millisecond tick and ten-millisecond quantum.

A **context switch** changes the execution context. Direct bookkeeping and indirect cache, translation or placement effects can matter, but their cost is workload and platform dependent. A single task can receive consecutive scheduling intervals without switching to another task. Counting modeled quantum boundaries is consequently not the same as counting real context switches.

## Define the metric and its endpoints

[OSTEP's scheduling introduction](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf) begins with explicit workload assumptions. A simple model has one CPU, known CPU bursts, stated arrival times and no I/O or switching overhead. Under those assumptions, the following quantities are useful:

| Metric | Definition in this CPU-only model | Boundary to preserve in a real application |
|---|---|---|
| Turnaround | Completion minus arrival | Specify whether arrival means accepted request, queued job or runnable task |
| First-dispatch response | First CPU execution minus arrival | This is not automatically HTTP first-byte or user-visible response time |
| Ready waiting | Turnaround minus total CPU burst | Subtracting CPU alone also includes blocked time when the model has I/O |
| Throughput | Completions per stated observation interval | Include the workload, load and interval; do not infer capacity from one latency |
| Fairness | Service relative to the selected entitlement | Equal CPU time applies only under appropriate equal-weight assumptions |

For a task that spends two units executing, five blocked on I/O and two waiting ready, turnaround is nine units. Subtracting CPU gives seven, but ready-queue waiting is only two. This counterexample matters when interpreting a slow request: a scheduler metric cannot be substituted for the entire application critical path. [[network-latency-optimization]] develops the corresponding endpoint and overlap reasoning.

## Compare policies on one consistent workload

The [complete scheduling model](examples/scheduling_models.py) implements FCFS, non-preemptive SJF and Round Robin. All examples here use jobs A, B and C arriving at zero, with CPU bursts 24, 3 and 3 units. Switching overhead is zero, so each schedule completes at 30. It is a declared model, not a Linux scheduler simulator.

**First Come, First Served**, or FCFS, runs ready jobs in arrival order until their bursts finish. A runs 0–24, B 24–27 and C 27–30. Their waits are 0, 24 and 27, averaging 17. A long first job delays short jobs even though the CPU remains fully busy: the convoy problem is about responsiveness and dependencies, not necessarily idle hardware.

**Shortest Job First**, or SJF, chooses the shortest available burst. For this all-ready, known-burst example, B runs 0–3, C 3–6 and A 6–30. Mean waiting falls to three. That is not a proof that non-preemptive SJF minimizes every metric for arbitrary arrivals. The model also verifies that a short job arriving after a long job starts cannot preempt it. Shortest Remaining Time is a different, preemptive policy; estimating future bursts is another problem again.

For two ready bursts `x <= y`, running the shorter first contributes `2x + y` to the sum of their completion times, while the reverse order contributes `x + 2y`. The exchange saves `y - x`; a shared start time adds the same amount to both cases. With all jobs ready, known independent bursts and zero overhead, this explains the shortest-first advantage for mean waiting. New arrivals and preemption change the optimization problem.

**Round Robin**, or RR, lets a task run for at most a selected quantum before requeueing unfinished work. With quantum four, A runs 0–4, B 4–7, C 7–10, then A uses the remaining intervals through 30. B and C finish before the long job, but their first dispatches occur at four and seven—not both at four. A lone remaining job can receive consecutive slices. A valid timeline must allocate only the CPU work each job requires: giving B four units when its burst is three would be an error. The checked timelines conserve the total 30 units.

![Proportional timelines for FCFS, SJF and Round Robin under one declared workload](figures/scheduling-model-comparison.png)

The [SVG version](figures/scheduling-model-comparison.svg) preserves the proportional timeline for closer inspection. Bar positions come directly from the checked model's segments. The figure is a comparison of assumptions, not an operating-system trace. Its [generator](examples/plot_scheduling_models.py) uses Matplotlib; the optional [requirements file](examples/plot_scheduling_models.requirements.txt) records the checked version.

```python
import sys
sys.path.insert(0, "100-foundations/operating-systems/examples")
from scheduling_models import Job, simulate

jobs = [Job("A", 0, 24), Job("B", 0, 3), Job("C", 0, 3)]
assert simulate(jobs, "FCFS")["mean_waiting"] == 17
assert simulate(jobs, "SJF")["mean_waiting"] == 3
rr = simulate(jobs, "RR", quantum=4)
assert rr["metrics"]["C"]["response"] == 7
assert rr["finish"] == 30
```

A smaller quantum can improve opportunities for first service while increasing dispatch frequency and possible overhead. A larger quantum approaches non-preemptive behavior for the same finite bursts. Neither choice supplies one universal response bound once arrivals, blocking, priorities and real execution costs change. The model specifies its tie rule: arrivals at a slice's end enter the ready queue before the preempted task is requeued.

### Feedback policies need accounting rules

A **multilevel feedback queue**, or MLFQ, adapts service based on observed behavior across priority queues. The [OSTEP MLFQ chapter](https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf) explains why a naive “yield early and keep high priority” rule can be gamed. Accounting for cumulative CPU allotment at a level matters; a task should not erase its consumed budget merely by yielding just before a slice ends.

Periodic priority boosts can limit starvation under a specified model, but they do not solve arbitrary lock cycles, unbounded admission or every real-time requirement. Strict-priority scheduling can starve lower-priority runnable work if higher-priority demand remains sufficient. Fair sharing, short-job preference and deadline behavior are different goals; define the goal before selecting a policy.

## A priority cannot bypass a dependency

Suppose Low already holds a mutex and needs one CPU unit to release it. High becomes ready, wants that mutex and blocks. Medium is runnable at a priority between them and has three CPU units of work. Under strict priorities without inheritance, Medium runs first, then Low releases the mutex, then High runs. High waits four units despite having the highest nominal priority.

With **priority inheritance**, the blocked High temporarily lends the necessary scheduling priority to the owner Low. Low can complete its critical section before Medium, release the mutex, and let High proceed. The [POSIX mutex protocol](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_mutexattr_getprotocol.html) distinguishes no inheritance, inheritance and priority-protection protocols. Setting a thread's priority is not the same as selecting and supporting an appropriate mutex protocol.

The [Linux rt-mutex documentation](https://docs.kernel.org/locking/rt-mutex.html) explains implementation details such as propagation through dependency chains. Inheritance addresses interference from unrelated priorities; it does not remove the critical section's execution time, break a deadlock automatically or establish a complete deadline guarantee.

```python
import sys
sys.path.insert(0, "100-foundations/operating-systems/examples")
from scheduling_models import inversion

plain = inversion()
inherited = inversion(inherit=True)
assert plain["high_wait"] == 4
assert inherited["high_wait"] == 1
assert plain["finish"] == inherited["finish"] == 5
```

This model uses one lock, finite Medium work, one CPU and strict priorities. High is blocked while Low owns the lock; it is not a runnable task being ignored by the scheduler. With finite interference, the example completes and is **not deadlock**. With an unending competing workload, the delay can become unbounded under the stated policy. [[os-synchronization]] develops ownership, wait cycles and other coordination failures.

## Current Linux fair scheduling: beyond a CFS-only account

The [CFS design documentation](https://docs.kernel.org/scheduler/sched-design-CFS.html) remains useful for weighted service and virtual runtime. A conceptual service update scales execution by a reference weight divided by the task's weight. The weight is not the numeric `nice` value: dividing by `nice` would be undefined at zero and nonsensical for negative values. Higher entitlement lets a task consume more actual CPU for the corresponding virtual-service increase.

The same documentation points readers toward [EEVDF, Earliest Eligible Virtual Deadline First](https://docs.kernel.org/scheduler/sched-eevdf.html). Linux began its transition in the 6.6 series. In the documented fair-scheduling model, lag describes service owed or already received. Eligible candidates have nonnegative lag; selection favors the earliest virtual deadline among the eligible tasks. A negative-lag task has consumed beyond its current share under that accounting.

```mermaid
flowchart LR
    A["Runnable fair-class tasks"] --> B["Account weighted service<br/>update lag and virtual time"]
    B --> C["Identify eligible tasks<br/>lag is nonnegative"]
    C --> D["Choose earliest virtual deadline<br/>among eligible candidates"]
    D --> E["Execute and update state<br/>run, block or wake"]
```

A **virtual deadline is not an application's wall-clock deadline**. Shorter service requests can improve responsiveness within the fair policy, but they do not turn ordinary fair tasks into hard real-time work. Sleep/wakeup accounting also needs to prevent a task from gaming its service history. The current EEVDF documentation discusses deferred dequeue and lag handling; details depend on kernel implementation and version.

Do not translate historical CFS tuning values into promises that every runnable task executes once within exactly 20 ms. Kernel version, weights, hierarchy, competing classes, affinity, budgets and task behavior matter. The implementation's data structures help explain a policy, but a red-black tree alone cannot establish an application's latency or fairness guarantee.

### Nice, eligibility and authority

On Linux, nice values conventionally range from −20 to 19, with lower values increasing relative priority within the applicable fair policy. A background task with low entitlement can still use otherwise idle CPU. Nice is not a CPU bandwidth reservation and is not the same number space as Linux real-time priorities.

[The `nice` interface](https://man7.org/linux/man-pages/man2/nice.2.html) documents permissions and `RLIMIT_NICE` considerations. “Only root can ever raise priority” omits capabilities and resource-limit rules. Its successful return can also be −1, so code must follow the documented `errno` convention when distinguishing that value from failure. This chapter queries its own attributes but changes no priority.

## Real-time policies require a workload argument

Linux **SCHED_FIFO** is a fixed-priority real-time policy. A selected task can continue until it blocks, yields or is displaced under the applicable scheduling rules. It is not the same as the introductory FCFS queue over all jobs. **SCHED_RR** adds rotation among runnable real-time tasks of the same priority. [The Linux scheduling reference](https://man7.org/linux/man-pages/man7/sched.7.html) describes classes, priority ranges and interactions. Neither name means every system task receives a turn under one global ten-millisecond cycle.

**SCHED_DEADLINE** uses runtime, relative deadline and period parameters, with EDF selection and Constant Bandwidth Server mechanisms described in [the kernel documentation](https://docs.kernel.org/scheduler/sched-deadline.html). The usual parameter relationship is `runtime <= deadline <= period`; admission can reject a request that does not fit the available scheduling resources. A runtime budget of five units per period ten represents a nominal utilization of one half. Admission and actual behavior additionally depend on the implementation, available capacity, affinity and the rest of the workload. Setting parameters is not proof that the full application meets its deadline through locks, I/O, interrupts and downstream systems.

[Real-time group scheduling](https://docs.kernel.org/scheduler/sched-rt-group.html) documents bandwidth controls and configuration conditions. [PREEMPT_RT theory](https://docs.kernel.org/core-api/real-time/theory.html) explains how increased kernel preemptibility, threaded interrupt handling and priority-inheritance mechanisms can reduce scheduling latency. It does not claim that ordinary application code, devices and every execution path become bounded automatically.

A real-time design therefore needs a stated execution/arrival model, critical-section bounds, resource availability, admission and overload behavior. Raising a process to maximum FIFO priority or pinning it to a core is not a substitute for that argument. The examples here do not install an RT policy or change the shared machine's scheduling configuration.

### Extensible scheduling is a separate capability

[Linux `sched_ext`](https://docs.kernel.org/scheduler/sched-ext.html) lets BPF programs define scheduling behavior through a kernel framework. This is more precise than calling every custom scheduler “a user-space plugin on top of CFS.” Which tasks it handles depends on the loaded scheduler's mode; the documented partial-switch mode leaves ordinary fair tasks with the fair-class scheduler while handling SCHED_EXT tasks separately.

Framework fallback and safety mechanisms are important, but they do not establish a custom policy's application performance or production suitability. Kernel configuration, supported interfaces, privileges and actual deployment must be checked. Unverified claims about a named company's scheduler, container density or percentage overhead are not useful evidence for choosing the policy of a different workload.

## Capacity, affinity and CPU budgets

A runnable task can use only permitted CPUs. [Linux's affinity interface](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html) describes the applicable mask and restrictions. Placement affects cache reuse and memory locality, but migration does not universally flush every cache. Pinning can improve one locality pattern while worsening load balance or making a workload wait for an overloaded allowed CPU despite idle processors elsewhere.

CPU quota is another axis. In the relevant [cgroup v2 CPU-controller interface](https://docs.kernel.org/admin-guide/cgroup-v2.html), `cpu.max` describes a maximum runtime budget over a period. A setting of `50000 100000` expresses one half of a CPU's average bandwidth under that control—not an affinity to half a physical core. The workload can consume its budget in bursts and then be throttled. Controller applicability depends on scheduling class and supported BPF bandwidth callbacks; it should not be assumed to govern every policy identically.

`cpu.weight` concerns relative entitlement under contention in the applicable hierarchy. Weights 100 and 200 do not reserve a guaranteed one-third and two-thirds of the entire machine. Those proportions require the corresponding sibling contention and policy assumptions. Ancestor limits and other eligible work can change effective service.

The current controller documentation also distinguishes usage fields from throttling counters. Some bandwidth statistics in `cpu.stat` describe the cgroup's own limit rather than all throttling inherited from ancestors; the documented local/descendant scopes matter. Inspect the hierarchy before concluding that zero in one field rules out a CPU-budget problem. A count of visible logical CPUs is not a complete capacity allocation.

## Runtime queues add another scheduling layer

An executor chooses which application task is assigned to a worker; the OS then decides when that worker can run. A task can wait in the executor while no kernel scheduler trace identifies it as a separate runnable thread. Unbounded application queues can also accumulate memory and stale work even when worker count is fixed.

```mermaid
flowchart LR
    A["Application queue<br/>waiting for a worker"] --> B["OS worker state"]
    B -->|"runnable"| C["Placement and policy<br/>affinity, entitlement and budget"]
    C --> D["Execute work<br/>completion or another wait"]
    B -->|"blocked"| E["Wait for a resource event<br/>I/O, coordination or downstream work"]
    E -->|"event allows progress"| B
    D -->|"blocks"| E
```

For CPU-bound work, a pool size near effective CPU capacity can be a starting hypothesis. An often-used waiting/compute estimate,`N * (1 + W/C)`, assumes a suitable workload and resource model; it does not account automatically for quotas, downstream limits, unequal CPUs or unbounded waiting populations. Measure actual utilization, ready waiting, queue depth and downstream capacity, then bound admission.

[Java virtual threads](https://openjdk.org/jeps/444) change the cost and mapping of many waiting tasks, while [JEP 491](https://openjdk.org/jeps/491) changes earlier synchronization-related pinning behavior. [Go's `GOMAXPROCS` documentation](https://pkg.go.dev/runtime#GOMAXPROCS) distinguishes simultaneous Go execution from blocked OS threads and describes default CPU/container considerations. Neither runtime removes CPU limits or database connection limits. [[jvm-executors-futures]] and [[kotlin-coroutines]] develop these application/runtime layers.

## Observe clocks and policy without changing them

The [native observation source](examples/scheduling_observation.c) and [runner](examples/check_scheduling_observation.py) query the current thread's POSIX scheduling attributes and clock resolutions. They request a short sleep, then perform a small synthetic computation with cooperative CPU/wall stop checks. [POSIX scheduling queries](https://pubs.opengroup.org/onlinepubs/9799919799/functions/pthread_getschedparam.html),[clock interfaces](https://pubs.opengroup.org/onlinepubs/9799919799/functions/clock_gettime.html) and [nanosleep](https://pubs.opengroup.org/onlinepubs/9799919799/functions/nanosleep.html) define the interfaces used.

On the final checked Apple Clang 21.0.0/macOS 26.6.2 ARM64 run, the current thread reports named policy `SCHED_OTHER`, numeric policy 1 and priority 31. These are this platform's values, not a Linux policy/priority mapping. The 20 ms requested sleep takes about 25.073 ms wall time while the observed thread CPU delta is about 8.125 microseconds. The computation reports about 5.356 ms wall and 5.001 ms CPU time. These are observations from one run, not fixed ratios or scheduler benchmarks.

Requested sleep duration does not promise exact wake-to-execution time. CPU time and elapsed time also have different meanings and resolutions. The sample's cooperative 100 ms wall stop check runs only when the program executes; it is not a hard real-time deadline. The native assertions verify query/sleep success, execution and nonnegative deltas rather than enforcing a machine-dependent timing ratio.

Run the commands and Python fences from the vault root:

```bash
python3 -m unittest discover -s 100-foundations/operating-systems/examples -p test_scheduling_models.py -v
python3 100-foundations/operating-systems/examples/check_scheduling_observation.py
```

The model suite passes **35 standard-library tests**, including arrivals, ties, non-preemption, RR boundary ordering, burst conservation, metrics and the bounded inversion example. The optimized C program passes **seven native observation assertions**. It reads only its own attributes; it does not test Linux EEVDF, RT admission, mutex inheritance, CPU quota, fairness or application deadlines. The temporary executable is removed, and no nice, priority, affinity, cgroup or shared-service setting changes.

## Turn a latency symptom into a question

For a slow request, follow the work through the application queue, worker state, dependency ownership and effective CPU controls. Establish whether it lacks a worker, is runnable without CPU time, or is blocked on a resource; then check lock-owner progress, ancestor throttling and downstream service delay. Host CPU percentage alone cannot separate these causes.

[Linux scheduler statistics](https://docs.kernel.org/scheduler/sched-stats.html) distinguish execution and waiting observations under their documented formats and configuration. [Pressure Stall Information](https://docs.kernel.org/accounting/psi.html) adds time stalled on CPU or other resources. Preserve the task/cgroup/host scope, units and sampling interval; do not parse a fixed column number from an unrelated tool version and call it application latency.

For a large thread population, first separate runnable, blocked and runtime-queued work. Thousands of blocked tasks do not imply thousands of context switches every millisecond. For an apparently idle host with a slow container, inspect allowed CPUs and effective quotas. For periodic deadline misses, include blocking, release jitter, execution time and interference before selecting RT parameters. For lock-related priority inversion, inspect dependency ownership rather than increasing every thread's priority together.

To check understanding, predict the first dispatch and completion of C in the RR fixture, and explain why they are different metrics. Add a late short job to the non-preemptive SJF model and explain why it cannot interrupt a current burst. Then compare the bounded inversion schedules and identify why High is not runnable while waiting for Low's lock. Finally, explain why a half-CPU quota and a two-CPU affinity mask describe different constraints.

Continue to [[os-synchronization]] for ownership and dependency protocols,[[os-memory-management]] for locality and pressure, and [[os-virtualization]] for resource-control boundaries. Remzi H. and Andrea C. Arpaci-Dusseau's OSTEP chapters cited here supply the classical scheduling roots. Current kernel and runtime documentation supply implementation-specific behavior; the executable models make the assumptions visible instead of presenting a universal tuning recipe.
