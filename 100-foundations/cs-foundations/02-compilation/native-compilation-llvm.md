---
title: "Native compilation and LLVM: targets, optimization, linking and interop"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 28
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[compilation-pipeline]]"
  - "[[bytecode-virtual-machines]]"
  - "[[interpretation-jit]]"
prerequisites:
  - "[[compilation-pipeline]]"
  - "[[cpu-architecture-basics]]"
  - "[[memory-model-fundamentals]]"
---

# Native compilation and LLVM: targets, optimization, linking and interop

A native build produces code for a particular machine and platform contract before that code executes. LLVM supplies reusable representations, analyses, transformations and target backends that many language toolchains use along the way. It does not make every source language, operating system and library combination interchangeable.

For Kotlin/Native, the important path is Kotlin analysis and lowering, LLVM-based native code generation, linking with the required runtime and libraries, and deployment to a supported platform. The result can execute without a JVM, while still depending on Kotlin's runtime, garbage collector, platform libraries and foreign-language interfaces. Native code and “no runtime” are different claims.

Read [[compilation-pipeline]] for the stages, [[bytecode-virtual-machines]] for alternative execution contracts and [[cpu-architecture-basics]] for machine resources. The [native runner](examples/check_native_contracts.py) makes several boundaries concrete: it emits two target objects, recompiles bitcode, runs ordinary/LTO/profile-guided builds and checks a C/Python ABI interface. These are actual C/LLVM experiments; Kotlin/Native behavior is checked against the current primary documentation separately.

## LLVM is infrastructure with several execution uses

The [LLVM getting-started guide](https://llvm.org/docs/GettingStarted.html) describes a collection of tools and libraries rather than a single language runtime. A language frontend can produce LLVM IR, reuse transformations and select a machine backend. LLVM components can also support JIT execution, so using LLVM does not imply that every program is compiled only ahead of time.

Chris Lattner and Vikram Adve's [2004 LLVM publication record and abstract](https://llvm.org/pubs/2004-01-30-CGO-LLVM.html) describe a framework intended to support analysis and transformation across compilation, linking and execution. That historical design explains the reusable architecture; current tool behavior comes from current manuals and actual artifacts. A speculative anecdote about a compiler author's intentions is less useful than an interface the reader can inspect.

A shared IR can avoid writing an entirely separate translator for every source/target pair. The M+N frontend/backend comparison is an architectural motivation, not a theorem that platform support costs exactly that many components. Exceptions, debug information, calling conventions, object formats and runtime integration still require language- and platform-specific work.

## IR carries semantics and target assumptions

LLVM IR has an in-memory representation, human-readable `.ll` text and serialized bitcode commonly stored in `.bc`. The [language reference](https://llvm.org/docs/LangRef.html) specifies the instructions, types and module properties. A module's target triple and data layout inform code generation and memory representation; changing a filename or triple does not prove that every embedded assumption is valid for a new target.

SSA gives register-like values one definition. Mutable memory remains represented through operations such as loads and stores, and a value name does not identify a physical CPU register. The complete executed phi example in [[compilation-pipeline]] demonstrates how an incoming control-flow edge selects a value. Target lowering can implement that selection with branches, moves or other instructions rather than preserving a literal phi operation.

```mermaid
flowchart LR
    A[Language rules and frontend representations] --> B[Language-specific lowering]
    B --> C[LLVM IR with target assumptions]
    C --> D[Analysis and permitted transformations]
    D --> E[Target instruction and register decisions]
    E --> F[Objects, relocations and symbols]
    F --> G[Link runtime and platform dependencies]
```

Bitcode is not a universally self-contained executable. It needs compatible readers, target support and the appropriate surrounding toolchain. The [bitcode-format documentation](https://llvm.org/docs/BitCodeFormat.html) also distinguishes raw bitcode from wrappers. The local Darwin compiler emits a wrapper: the runner reads its declared payload bounds and verifies the raw `BC` signature inside, instead of assuming the first four file bytes must always be that signature.

This is a useful artifact-reading lesson. A failed file-format assumption should lead to inspecting the documented container, not silently discarding the check or calling an unfamiliar header corrupt. The final fixture compiles the actual bitcode back into a host executable and checks its bounded output.

## Optimization needs legality before profitability

The [LLVM pass catalog](https://llvm.org/docs/Passes.html) separates analyses from transformations. An analysis can describe control flow, value use or aliasing; a transformation uses available facts to rewrite the program under its semantics. A name such as “dead code elimination” does not mean removing every expression whose value the programmer ignores.

Constant propagation exposes known operands, and constant folding evaluates eligible operations. Inlining can reveal a callee's body and enable further simplification. Loop-invariant code motion can move a computation only when the movement preserves required behavior. A call with observable effects, an operation that must trap or an access dependent on mutable state needs the appropriate proof before removal or movement.

Scalar replacement of aggregates, or SROA, breaks eligible aggregate storage into smaller pieces and can expose promotion into SSA values. It is not a promise that every heap object becomes stack allocated or that a source-level class disappears. Escaping addresses, aliasing, externally visible layout and the operations performed on a value can prevent a desired transformation. Connect this to the scope, lifetime and optimizer distinctions in [[memory-model-fundamentals]].

Legality and profitability are different questions. A valid inlining decision can increase code size or hurt instruction-cache behavior, and a more expensive optimization pipeline can increase build time without improving a particular workload. Inspect output and measure the relevant scenario rather than inferring success from a larger optimization level or a smaller source expression.

## LTO changes what is visible across translation units

Ordinary separate compilation can leave a caller with only a callee's declaration. The compiler must preserve the external call under that information unless other facts permit a transformation. At link time, LLVM-based optimization can make participating IR available across translation-unit boundaries.

The [LTO design documentation](https://llvm.org/docs/LinkTimeOptimization.html) explains coordination with the linker and symbol visibility. LTO does not automatically recover every unavailable system library body or make all calls inline. Exported interfaces, address-taking, dynamic linking, target settings and the available input artifacts still constrain the result.

The native lab builds the retained `score` and caller sources normally, through an emitted bitcode file and with `-flto`. All three executables produce the same four bounded results. That establishes successful toolchain integration and the expected observable behavior for this example. It does not establish a speedup, smaller executable, identical machine code or equivalence for every possible C input.

## AOT can use profiles collected from execution

Ahead-of-time describes when code is compiled relative to the deployed execution, not whether the compiler can learn from previous runs. Instrumentation-based profile-guided optimization builds an instrumented program, runs a representative workload, merges the resulting profile and uses it during a later compilation. Sampling-based approaches are another route.

Clang's [profile-guided optimization documentation](https://clang.llvm.org/docs/UsersManual.html) describes profile generation and use. The retained experiment carries out the following sequence in its own temporary directory:

```mermaid
flowchart LR
    A[Build instrumented native executable] --> B[Run owned workload]
    B --> C[Write scoped profile file]
    C --> D[Merge profile with llvm-profdata]
    D --> E[Compile another native executable using profile]
    E --> F[Execute and verify bounded results]
```

The final executable runs with native code generated before that run. Therefore “AOT cannot use runtime profiles” is false. The experiment proves that the installed compiler accepts and uses this profile workflow; it does not make its tiny training workload representative of a production service or demonstrate a performance improvement.

AOT can avoid the need to compile that code during startup, but loading, relocations, initialization, data access and application work still cost time. It does not guarantee instantaneous startup, the lowest memory use or the smallest distribution. JIT can adapt to observations within an execution and may speculate under runtime guards, while AOT can use offline profiles and other specialization. Real products can combine these strategies, as ART does; continue with [[interpretation-jit]] for that layer.

## The target is more than the processor family

A target description includes architecture and platform conventions. Two ARM64 platforms can differ in ABI, object format, SDKs, supported APIs, deployment versions and packaging. The [Clang cross-compilation guide](https://clang.llvm.org/docs/CrossCompilation.html) explains why selecting a target is only part of the work: headers, libraries, a suitable sysroot and link tools must also be available.

The local fixture compiles a tiny header-free C function into ARM64 and x86-64 Mach-O objects and inspects their reported architectures. It executes only the host-native builds. Producing an x86-64 object on an ARM64 machine is evidence of that backend's object generation, not proof of an independently deployable x86-64 application or of execution on an Intel host.

The same distinction prevents an LLVM-supported architecture from becoming an automatic Kotlin/Native product target. A usable language target also needs runtime support, platform integration, testing and maintained compatibility. Embedded systems can impose constraints that a general-purpose managed runtime does not satisfy merely because its backend can emit a relevant instruction set.

## Current Kotlin/Native support is a maintained platform contract

The [Kotlin/Native overview](https://kotlinlang.org/docs/native-overview.html) describes native binaries and LLVM-based compilation. The current [target-support guide](https://kotlinlang.org/docs/native-target-support.html) organizes support into tiers with different testing and compatibility guarantees. It also distinguishes supported build hosts, final binaries and `.klib` production. Consult those tables for the actual compiler version and artifact you need.

The retrieved guide, dated August 19, 2026, lists `macosArm64`, `iosSimulatorArm64` and `iosArm64` in tier 1. It marks `macosX64` and `watchosX64` deprecated from Kotlin 2.3.20, and `watchosArm32` from 2.4.20. This is more useful than an old fixed claim of “27+ targets” or treating device ARM64, simulator ARM64 and simulator x86-64 as interchangeable products.

Apple final binaries require a supported macOS build host under that guide; producing some `.klib` artifacts on other hosts has different restrictions, particularly for cinterop dependencies. Selecting an iOS triple in a generic compiler command does not supply Xcode integration, SDK availability, signing, entitlements or device validation.

The [LLVM-pass tuning guide](https://kotlinlang.org/docs/native-llvm-passes.html) describes the module and link-time optimization sequences and their phase logs. Those logged phase names are useful for diagnosing build cost, but their example milliseconds are not universal budgets. Internal flags and pass pipelines are version-sensitive; begin with the documented workflow and exact failing build rather than pasting a historical IR-dump command into every project.

The [binary-options reference](https://kotlinlang.org/docs/native-binary-options.html) documents options and version availability. Experimental size, inlining or GC settings should be evaluated against the relevant application and toolchain. A configuration name is not evidence that the setting always improves the corresponding metric.

## Native execution still includes memory management

Current [Kotlin/Native memory documentation](https://kotlinlang.org/docs/native-memory-manager.html) describes a shared heap and a concurrent mark-and-sweep collector without generations. The binary-options page identifies CMS as the default from Kotlin 2.4.0. This is distinct from the removed HotSpot collector with the same abbreviation.

Native machine code can allocate managed objects, reach safepoints, interact with GC and bridge into ARC-managed foreign objects. Removing a JVM does not remove all runtime state, pauses or ownership obligations. [[garbage-collection-explained]] and [[reference-counting-arc]] develop those boundaries, including cross-runtime retention and explicit resource cleanup.

Likewise, shared access does not imply synchronized mutation. Allocator choice, collector configuration and thread safety concern different properties. A server, mobile framework or command-line tool needs workload-specific measurements of latency, throughput, memory, build cost and operational behavior before choosing a runtime strategy.

## An ABI connects independently compiled components

An application binary interface covers details such as calling conventions, symbol names and data representation. A C header expresses declarations, but both sides must agree on the platform ABI and on the ownership and lifetime contract. The compiler cannot infer a foreign library's asynchronous retention behavior simply from a pointer type.

The retained [C interface](examples/abi_record.h) declares this structure and a borrowing transformation:

```c
typedef struct { uint32_t kind; double value; size_t count; } TechRecord;
int tech_transform(const TechRecord *input, TechRecord *output);
```

The function reads the input and writes caller-supplied output during the call; it retains neither pointer. Its actual [implementation](examples/abi_record.c) refuses null arguments, copies the record, doubles the numeric value and increments the count. The foreign caller keeps both records alive until the synchronous call returns.

The [ctypes documentation](https://docs.python.org/3/library/ctypes.html) explains declaring argument/result types and native structures. The runner checks the Python representation's size, alignment and two field offsets against values returned by compiled C functions, then verifies the pointer call, output values, unchanged input and null refusal. On the tested ABI the structure occupies 24 bytes with alignment 8; those are observations of this interface and host, not portable constants to hard-code for every target.

A matching record layout does not validate arbitrary foreign pointers, callbacks or ownership. Giving ctypes an incorrect signature can be dangerous rather than a useful executable counterexample. The lab uses explicit signatures and valid caller-owned records; escaping pointers and callback lifetimes require separate protocols and tests.

## C, Objective-C and Swift exports have different contracts

Kotlin's [C interop guide](https://kotlinlang.org/docs/native-c-interop.html) explains generating bindings from headers with `cinterop`, foreign API opt-ins and native memory handling. A temporary `memScoped` allocation is released when its scope ends, so a foreign function that retains its address cannot safely use it later. `nativeHeap` allocation instead requires explicit release. Neither mechanism makes managed object layout a stable C struct ABI.

The [Objective-C interop guide](https://kotlinlang.org/docs/native-objc-interop.html) documents another boundary, including how Swift interacts through Objective-C-compatible exports. Read generated declarations and conversion rules rather than assuming every Kotlin generic, exception or suspend function appears unchanged in Swift.

The separate [Swift export documentation](https://kotlinlang.org/docs/native-swift-export.html) currently labels direct Swift export Alpha and describes integration and feature restrictions. It is a developing export path, not a blanket declaration that Objective-C headers and existing interop contracts have vanished from all projects. Test the actual generated API and Xcode integration used by the application.

Debugging also has an artifact contract. The [Native debugging guide](https://kotlinlang.org/docs/native-debugging.html) explains debug information and LLDB/GDB use. Symbols, optimization and source mappings affect what a debugger can show; “native stack traces are always worse” is not a diagnosis. Keep the binary, symbols, compiler settings and crash evidence aligned.

## Run the experiment and evaluate the actual result

From this chapter's directory, run the following on the tested macOS/Xcode command-line environment with Python 3:

```bash
python3 examples/check_native_contracts.py
```

The runner records Apple Clang 21 and ARM64 macOS 26.6.2. It explicitly obtains a macOS SDK path for its own invocations, keeps profiles in its temporary directory and runs the dynamic-library ABI checks in an owned child so the mapping disappears when that child exits. Cross-target objects are inspected without executing foreign code; ordinary, bitcode, LTO and profile-guided host binaries produce the expected bounded output. No package installation or shared build configuration is required.

Before choosing a native stack, identify which claim needs evidence: target object generation, successful final linking, ABI compatibility, correct ownership across FFI, deployment support, startup, steady-state speed or memory use. The [chapter record](../../../900-system/_audits/native-llvm-checks-2026-10-30.json) keeps these evidence classes separate. Continue with [[interpretation-jit]] to understand the runtime compilation tradeoffs, or return to [[cs-foundations-overview]] for the learning sequence.
