---
title: "Interpretation and JIT: profiles, guarded optimization and measurement"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 31
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[compilation-pipeline]]"
  - "[[bytecode-virtual-machines]]"
  - "[[native-compilation-llvm]]"
prerequisites:
  - "[[compilation-pipeline]]"
  - "[[bytecode-virtual-machines]]"
  - "[[native-compilation-llvm]]"
---

# Interpretation and JIT: profiles, guarded optimization and measurement

A runtime can interpret a program representation, compile selected code while the application runs, execute previously compiled native code, or combine these strategies. The choice changes where work occurs and which information is available to the optimizer. It does not divide languages permanently into “slow interpreted” and “fast compiled” categories.

The important JIT mechanism is a controlled trade: spend compilation and profiling resources to improve future execution, sometimes using guarded assumptions about observed behavior. When an assumption stops holding, the runtime must preserve the program's semantics through a valid fallback, deoptimization or recompilation. A changed receiver type must not quietly produce the old receiver's result.

This chapter builds on [[bytecode-virtual-machines]] and [[native-compilation-llvm]]. The [retained Java fixture](examples/JitDispatchLab.java) changes the receiver at a hot interface call. Its [runner](examples/check_jit_dispatch.py) compares interpreted and controlled C2 results and inspects actual runtime class-check traps. That is evidence about correctness and one observed compilation schedule, rather than a benchmark claiming a universal speedup.

## Interpretation executes a representation, not necessarily source lines

An interpreter may walk an AST, dispatch bytecode, execute threaded instructions or use specialized internal operations. Source parsing can already have occurred before execution begins. The small stack executor in [[bytecode-virtual-machines]] illustrates the bytecode case: it reads an opcode, obtains operands, performs the operation and advances or branches.

An implementation can reduce dispatch overhead with specialized instructions, inline caches and other techniques while remaining an interpreter for this discussion. Conversely, compiling code does not require producing a standalone executable file: a JIT can place native instructions in process-managed executable memory and connect them to the runtime.

A baseline compiler usually prioritizes compilation cost and a straightforward mapping from the runtime's existing representation. An optimizing compiler spends more effort on analysis and transformations. Those categories describe engineering objectives, not fixed millisecond budgets or guaranteed performance ratios. Code generation, runtime integration and available optimization opportunities differ across engines.

## Compilation has a break-even question

Suppose compilation costs 20 milliseconds and improves a particular repeated operation by two microseconds. In a simplified model with no other costs, it needs 10,000 future operations to recover that compilation cost:

```python
compilation_cost_us = 20_000
saved_per_operation_us = 2
break_even_operations = compilation_cost_us // saved_per_operation_us
assert break_even_operations == 10_000
```

These are hypothetical units for explaining the tradeoff, not a production hotness threshold. Real decisions include profiling overhead, code size, compilation queues, contention, future execution frequency and the possibility that a specialized version becomes invalid. A method can be hot because of loop backedges even if its entry count is small.

A short-lived process may spend a large share of its time initializing rather than executing a hot loop. A long-lived service can still have cold request paths, changing workloads or expensive compilation under load. Neither process lifetime alone nor the word JIT proves which strategy best serves the application.

## Profiles supply observations; guards protect assumptions

A runtime can record method entries, loop iterations, receiver types, branch outcomes and other events. The information helps choose compilation work and transformations. It is an observed history, not a proof that future requests will use the same types or values.

At an interface call, a compiler may see that one receiver implementation dominates and generate a fast path specialized for it. A guard checks that the assumptions required by that path still hold. Other implementations can take another valid path; the runtime may instead trigger deoptimization and reconsider the compiled version.

```mermaid
flowchart LR
    A[Observe calls and receiver types] --> B[Compile a permitted specialized path]
    B --> C{Guard still valid?}
    C -->|Yes| D[Execute specialized code]
    C -->|No| E[Fallback or deoptimize while preserving state]
    E --> F[Update observations and possibly recompile]
    F --> B
```

The [HotSpot deoptimization implementation](https://raw.githubusercontent.com/openjdk/jdk/jdk-17%2B35/src/hotspot/share/runtime/deoptimization.cpp) shows machinery for reconstructing execution state. Optimized code may have inlined several methods, eliminated allocations or moved values away from their original slots. Resuming a less specialized execution mode requires metadata and runtime work to recover a valid logical state, not simply jumping to bytecode offset zero and repeating all earlier effects.

The source link is pinned to a JDK 17 release tag for implementation reading. The installed runtime in the fixture is HotSpot 17.0.12; reading the pinned source does not reconstruct every patch or build option in that binary. Other runtimes can implement fallback and deoptimization differently.

## Observe one real guard failure

The Java fixture defines `AddOne` and `SubtractOne` implementations and loads both before the warm phase. Its target method is deliberately small:

```java
static int dispatch(Operation operation, int value) { return operation.apply(value); }
```

The first batch calls `AddOne`. The fixture then calls `SubtractOne`, checks the changed result, runs another batch and returns to `AddOne`. Bounded positive and negative inputs keep the example focused on dispatch semantics rather than arithmetic edge cases.

The runner first uses `-Xint` as an interpreted reference, then launches a separate owned JVM with a controlled C2 schedule. It disables tiered compilation for this experiment, requests synchronous compilation and limits compilation to the selected method. These settings deliberately simplify the observation; they do not describe production defaults or every JVM's optimization policy.

Both modes pass the same six Java assertions and produce identical structured results. The compilation XML records C2 versions of `dispatch` and actual runtime `class_check` uncommon traps associated with that method. The parser reads runtime events directly under the log's `tty` container, so it does not mistake speculative trap sites inside compiler tasks for traps that occurred during execution.

A “made not entrant” record alone would be weaker evidence. It says that a compiled version should no longer accept new entries under that event's rules; it does not by itself demonstrate that an active optimized frame was reconstructed at that moment. The retained record distinguishes those events from the observed runtime class-check traps.

## Tiered compilation is a policy, not a fixed staircase

The [HotSpot level definitions](https://raw.githubusercontent.com/openjdk/jdk/jdk-17%2B35/src/hotspot/share/compiler/compilerDefinitions.hpp) identify these JDK 17 implementation categories:

| Level | Implementation category | Profiling role |
|---|---|---|
| 0 | Interpreter | Collects runtime observations under the active policy. |
| 1 | C1 simple compilation | A simpler compiled form. |
| 2 | C1 with limited profiling | Includes invocation and backedge counters. |
| 3 | C1 with fuller profiling | Adds richer method data. |
| 4 | Full optimization | C2 or the configured JVMCI compiler under that implementation. |

The [compilation-policy source](https://raw.githubusercontent.com/openjdk/jdk/jdk-17%2B35/src/hotspot/share/compiler/compilationPolicy.cpp) uses invocation/backedge activity and policy decisions to choose work. A method need not visit every level in numeric order, and loop execution can use on-stack replacement to enter compiled code while a method is already active. Compilation can occur on runtime compiler threads rather than pausing all application work for every compilation.

The [current Java launcher manual](https://docs.oracle.com/en/java/javase/27/docs/specs/man/java.html) documents execution, diagnostic and compiler options. Exact availability, defaults and interactions depend on the JDK and distribution. The lab's threshold setting is merely a controlled input to one run; even its observed compile counts need not equal that number because policy uses more than a literal counter comparison.

Do not turn a historical inlining option into “all methods below 35 bytes always inline” or “all methods above 325 bytes never inline.” Decisions also depend on call context, profile, compiler tier, recursion, budgets and implementation constraints. Inspect the relevant compiler evidence when inlining is the actual question.

## Inline caches remember lookup information

An inline cache associates a call or property-access site with information that speeds repeated lookup. A monomorphic site has seen one relevant receiver type or shape; a polymorphic cache can retain several alternatives. A more general strategy may be needed when the observed variety exceeds what that engine chooses to specialize.

This caches dispatch or lookup knowledge, not the business result of every method call. Two invocations on the same receiver type can return different values because inputs or object state change. Calling the cached target still has to perform the required operation unless a separate valid optimization removes it.

Urs Hölzle, Craig Chambers and David Ungar's [1991 polymorphic-inline-cache paper abstract](https://bibliography.selflanguage.org/pics.html) explains both reduced lookup work and the profiling information that can guide recompilation. Its reported SELF workload results are historical measurements. They do not establish that 90 percent of all modern call sites are monomorphic or that every engine becomes megamorphic after four or five types.

V8's [hidden-classes documentation](https://v8.dev/docs/hidden-classes) demonstrates how observed object shapes and property assumptions connect to optimization and invalidation. Keep objects and APIs understandable first; a performance investigation can then test whether shape changes or receiver diversity matter at a measured site. A universal ban on polymorphism would discard useful design without establishing a workload benefit.

## Method compilation, tracing and interpreter specialization

A method-oriented JIT commonly uses methods and their control-flow graphs as compilation units. A tracing approach records an observed path, often through repeated loop execution, and guards the conditions needed to continue along that trace. An unexpected branch or type can exit the trace; other paths can acquire their own compiled treatment. The strategies are families of implementations rather than an exhaustive binary classification.

Partial evaluation offers another useful connection: specializing an interpreter with respect to a known program can leave a residual program that still accepts that program's runtime inputs. This explains why an interpreter can participate in a compiler architecture without requiring handwritten machine-code logic for every language construct.

The current [Truffle framework overview](https://www.graalvm.org/latest/graalvm-as-a-platform/language-implementation-framework/) describes language implementations as self-modifying AST interpreters and deriving optimized execution with the Graal compiler. RPython's [JIT-generator motivation](https://rpython.readthedocs.io/en/latest/jit/overview.html) provides historical context for a reusable interpreter-based approach. That older discussion contains contemporary-at-the-time claims about other runtimes; its old speed ratios are not current performance evidence merely because the documentation site has a recent global update date.

## Different engines expose different tiers and build choices

V8's [Sparkplug article](https://v8.dev/blog/sparkplug) explains a baseline compiler between interpretation and more expensive optimization. Its [Maglev article](https://v8.dev/blog/maglev) places a faster optimizing tier between Sparkplug and TurboFan. These architectural explanations are useful, but they are dated engine descriptions rather than a guarantee that every Chrome or Node build on every platform follows exactly four mandatory stages for each function.

CPython also needs a version and build description. The [Python 3.14 `sys._jit` documentation](https://docs.python.org/3.14/library/sys.html) identifies an experimental implementation detail and separates JIT availability, process enablement and current-frame activity. The local Python 3.14.4 build exposes the API but reports availability and enablement false. That observation neither proves that Python never has a JIT nor measures PyPy or a differently configured CPython build.

The distinction matters when making recommendations. “Use language X because it is interpreted” is not a complete performance analysis. Identify implementation, version, build, workload, libraries, native extensions, startup behavior and operational constraints, then test the properties the application actually needs.

## Optimizations preserve semantics under their own conditions

Inlining can expose constants, eliminate abstraction overhead and enable further analyses. Escape analysis can help remove eligible allocations or synchronization. The [current HotSpot performance guide](https://docs.oracle.com/en/java/javase/27/vm/java-hotspot-virtual-machine-performance-enhancements.html) explicitly distinguishes scalar replacement from allocating those objects on the stack; its described HotSpot implementation does not use stack allocation for that optimization. “Does not escape” is therefore not permission to label every eliminated object stack allocated.

Loop unrolling can reduce some loop-control work while increasing code size or pressure elsewhere. An unpredictable branch may be expensive, but a 50/50 branch does not make the whole method unoptimizable. Required exceptions, memory ordering and observable calls remain part of correctness, whether or not they occur in the most common profile.

Reflection is also more nuanced than an eternal optimization black box. [JEP 416](https://openjdk.org/jeps/416), delivered in JDK 18, reimplemented core reflection using method handles. It does not guarantee that every reflective operation is free or inlined, but it invalidates treating one old implementation story as a universal rule for all current JDKs. Inspect the actual reflective path and workload.

## AOT and JIT increasingly share preparation work

The profile-guided native experiment in [[native-compilation-llvm]] already demonstrates that AOT can consume observations from an earlier run. On HotSpot, [JEP 483](https://openjdk.org/jeps/483), delivered in JDK 24, prepares classes in a loaded and linked state for a later execution. [JEP 515](https://openjdk.org/jeps/515), delivered in JDK 25, conveys method-execution profiles through an AOT cache so the JIT can begin useful work earlier. Those are different capabilities from persisting all optimized application machine code.

As checked on October 30, 2026, [JEP 544](https://openjdk.org/jeps/544) is marked Integrated for JDK 28. It describes storing optimized native code from a training run in the AOT cache while retaining JIT adaptation when workloads change. Its stated non-goals include an AOT-only mode and cross-compilation. This is an upcoming-release capability, not a feature exercised by the Java 17 fixture or a claim that the proposal's future goals have already been measured here.

[GraalVM Native Image](https://www.graalvm.org/latest/reference-manual/native-image/basics/) describes another approach: build-time reachability analysis and a native executable with its required runtime support. Dynamic features and metadata obligations need their own treatment. Native Image, a HotSpot class/profile cache and a JIT compiler are related tools with different artifact and execution contracts.

## Measure the user-visible question

Startup, warmup and steady-state behavior answer different questions. Separate process launch, class loading/initialization, dependency setup, data loading, application requests and compilation when investigating a slow first request. A latency improvement after repeated requests does not identify JIT as the sole cause, and warmup need not converge to one stable plateau under a changing production workload.

```mermaid
flowchart LR
    A[Define workload and user-visible metric] --> B[Record runtime, build, flags and environment]
    B --> C[Separate startup, warmup and measured work]
    C --> D[Preserve results and use appropriate isolation]
    D --> E[Inspect variance and compilation evidence]
    E --> F[Check representative application behavior]
```

The [JMH project](https://openjdk.org/projects/code-tools/jmh/) supplies a harness for JVM microbenchmarks. Its [dead-code example](https://raw.githubusercontent.com/openjdk/jmh/master/jmh-samples/src/main/java/org/openjdk/jmh/samples/JMHSample_08_DeadCode.java) and [constant-folding example](https://raw.githubusercontent.com/openjdk/jmh/master/jmh-samples/src/main/java/org/openjdk/jmh/samples/JMHSample_10_ConstantFold.java) explain why an apparently simple timing loop can measure optimized-away work or constants rather than the intended operation.

A meaningful benchmark needs observable results, appropriate inputs, process forks and enough inspection to understand warmup and variability. Warmup iterations are a harness feature, not proof that every relevant method reached the same tier or that the measured operation represents an entire service. The retained dispatch fixture deliberately collects no timing result: its controlled flags are for seeing a guard transition, not choosing a production compiler configuration.

## Run the fixture and finish the compilation path

From this chapter's directory, use an installed HotSpot JDK 17 and Python 3:

```bash
python3 examples/check_jit_dispatch.py
```

The runner launches only owned children, stores the compilation log in an owned temporary directory and removes classes and logs after collecting evidence. It also reports the current Python build's JIT API state without changing it. The [chapter record](../../../900-system/_audits/interpretation-jit-checks-2026-10-30.json) records exact tool versions, six semantic checks repeated in two modes, actual C2/trap observations, primary sources and inspected diagrams.

For practice, explain why the changed receiver must produce a different result, why a runtime class-check trap is stronger evidence than a speculative trap site in compiler output, and why the example is still not a benchmark. Then compare its live adaptation with the profile-guided AOT workflow in [[native-compilation-llvm]]. Return to [[cs-foundations-overview]] to connect compilation with the remaining type-system, runtime and graphics chapters.
