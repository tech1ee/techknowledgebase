---
title: "Bytecode and virtual machines: execution models, verification and runtime boundaries"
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
  - "[[compilation-pipeline]]"
  - "[[native-compilation-llvm]]"
  - "[[interpretation-jit]]"
prerequisites:
  - "[[compilation-pipeline]]"
  - "[[memory-model-fundamentals]]"
---

# Bytecode and virtual machines: execution models, verification and runtime boundaries

Bytecode describes operations for an execution model rather than directly naming a physical processor's instructions. A runtime can interpret it, compile it to machine code, or combine those strategies. The processor still executes machine instructions; the virtual machine supplies a portable contract between a program representation and its implementation.

That contract includes more than arithmetic. It can specify types, calls, class loading, exceptions, memory access and interaction with host services. A program can satisfy the bytecode verifier and still divide by zero, loop indefinitely or call a host function with file access. Verification, runtime checks and authority are separate parts of the explanation.

Read [[compilation-pipeline]] first to understand how a compiler produces a target representation, and [[memory-model-fundamentals]] for storage and lifetime. This chapter follows one expression through a typed operand stack, then examines actual JVM class files, Android's DEX/ART route and current WebAssembly contracts. The retained examples include a [small verified stack machine](examples/typed_stack_vm.py), a [JVM runner](examples/check_jvm_bytecode.py) and [native WebAssembly checks](examples/check_wasm_contracts.cjs).

## A process VM specifies a program model

The JVM is an abstract machine with specified instructions and runtime behavior. A concrete JVM implementation supplies the interpreter, compiler, collector and platform integration needed on a particular host. This is a process-level execution environment, distinct from the system virtualization described in [[os-virtualization]], where a guest operating system sees virtual hardware.

The [JVM runtime model](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-2.html) defines frames, local variables, operand stacks, the heap and other runtime areas. It deliberately leaves implementation choices open. An operand stack is part of the abstract execution model; it does not require every abstract push to become a physical stack-memory write. A JIT may keep values in registers or eliminate operations altogether.

Bytecode is also not one universal file format. A JVM `.class` file contains a version, constant pool, declarations and attributes as well as method code. WebAssembly has its own module structure and typed instruction language. DEX uses another encoding and register model. A native executable can depend on runtime libraries and a collector without being a JVM-style bytecode program.

## Follow an operand stack one instruction at a time

For integer inputs `a`, `b` and `c`, a conceptual JVM-style sequence is `load a`, `load b`, `load c`, `multiply`, `add`, `return`. Each arithmetic instruction consumes its operands from the current frame's operand stack and pushes its result. For `a = 2`, `b = 3`, `c = 4`, the progression is:

| Operation | Stack after the operation | What has been established |
|---|---|---|
| Load `a` | `[2]` | The first operand is available. |
| Load `b` | `[2, 3]` | The left operand of multiplication is available. |
| Load `c` | `[2, 3, 4]` | Both multiplication operands are available. |
| Multiply | `[2, 12]` | Multiplication consumes 3 and 4. |
| Add | `[14]` | Addition consumes 2 and 12. |
| Return | Result 14 leaves the frame | The caller receives the method result. |

The [JVM instruction specification](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-6.html) gives each instruction its own operand, stack and exceptional behavior. Integer addition wraps at its defined width; integer division by zero raises an exception. A successful type check is not a prediction that no exception will occur.

JVM local-variable slots are different from the operand stack. A method loads values from slots and stores results back when needed; the source variable name does not have to survive. Some values occupy two abstract slots, and debug metadata may connect slots or instruction offsets to source locations. An ordinary Java stack trace often shows source lines when metadata is available, rather than exposing raw bytecode offsets as its primary presentation.

A register VM names its operands explicitly. The same calculation might be written as `mul t0, b, c`, then `add t1, a, t0`, then `return t1`. Those are virtual registers or temporary values, not a promise that `t0` is a particular ARM register. The contrast concerns the instruction model; input loading, encoding width and the implementation's later optimizations affect any comparison.

## Stack versus registers is a design tradeoff

Stack instructions can encode common operations compactly because operands are implicit. Register instructions name explicit sources and destinations, so one operation may need fewer interpreter dispatches. Actual performance depends on instruction selection, encoding, decoding, dispatch, specialization, caches, the workload and whether native compilation takes over.

Yunhe Shi, Kevin Casey, M. Anton Ertl and David Gregg studied this tradeoff in *Virtual machine showdown*. Its [2008 publication record](https://api.crossref.org/works/10.1145/1328195.1328197) is checked here. A benchmark result from a particular experiment is not a theorem that all register VMs execute a fixed percentage fewer instructions or always run faster. Once native compilation transforms the program, comparing only source bytecode counts becomes even less informative.

Likewise, the name bytecode does not fix every instruction's size. JVM instructions begin with an opcode byte, but operands, prefixes and aligned switch encodings affect the total length. Other formats have their own rules. Nor does a stack VM avoid all allocation decisions: its native backend still manages physical registers and spills, while an interpreter implements its own runtime storage.

Robert Nystrom's [virtual-machine chapter](https://craftinginterpreters.com/a-virtual-machine.html) is a useful implementation route because it makes dispatch, stack effects and debugging visible in code. The smaller machine retained here focuses on verification boundaries rather than implementing a complete dynamic language.

## Verify every reachable stack path before choosing one

The teaching verifier records the abstract stack types arriving at each instruction. It checks instruction shapes and jump targets, propagates stack effects, and requires compatible incoming types and heights at joins. Arithmetic needs integers, a conditional branch consumes a boolean, and a return requires exactly one integer in this language.

```mermaid
flowchart LR
    A[Validate encoding and targets; seed entry state] --> Q{Worklist empty?}
    Q -->|Yes| I[Verified]
    Q -->|No| C[Check next instruction and stack effects]
    C -->|Invalid| R[Reject]
    C -->|Return| Q
    C -->|Successors| D{Incoming stack state}
    D -->|New: record and enqueue| Q
    D -->|Already compatible| Q
    D -->|Conflicting join| R
```

A branch condition known to be true at runtime does not excuse a malformed alternative path in this verifier. Both reachable control-flow successors are checked. The worklist terminates because each instruction receives one compatible abstract state or causes rejection; this finite analysis is different from running every possible program execution.

The following example has two paths that both arrive at instruction 5 with one integer. Run the complete Python example from this chapter's `examples` directory:

```python
from typed_stack_vm import execute, verify

code = [
    ("bool", True), ("jfalse", 4),
    ("int", 20), ("jump", 5),
    ("int", 5), ("ret", None),
]
assert verify(code)[5] == ("int",)
assert execute(code)[0] == 20
code[0] = ("bool", False)
assert execute(code)[0] == 5
```

If one branch instead supplies a boolean, the program is rejected because the joined state or required return type is incompatible. An instruction trying to add with only one operand is rejected for underflow. Neither rejection depends on letting a host-language list access fail accidentally during execution.

Verification does not prove termination. The one-instruction program `[("jump", 0)]` has a consistent empty stack forever and passes this analysis. The executor therefore has a separate instruction budget and raises `TimeoutError` when the owned run exhausts it. That budget is a teaching mechanism, not a CPU-time, memory, I/O or hostile-code isolation guarantee. The teaching machine also uses mathematical integers rather than fixed-width JVM or Wasm arithmetic. JVM and Wasm verification are much richer than this deliberately small analysis.

## Inspect the JVM artifact instead of guessing its instructions

The retained [Java subject](examples/BytecodeSubject.java) defines `score(a, b, c)`, a constant-only method, a conditional method and string concatenation. From `examples`, compile and inspect it with an installed JDK:

```bash
javac --release 17 BytecodeSubject.java
javap -c -v BytecodeSubject
```

The [javap manual](https://docs.oracle.com/en/java/javase/27/docs/specs/man/javap.html) explains disassembly and verbose output. Lines in a verbose dump include method descriptors, constant-pool entries and attributes as well as instructions. An instruction's numeric prefix is an offset within that method's code, not a source line or a global address.

The local Java 17 run emits class-file major version 61, and `score` contains integer multiply and add instructions. The constant expression `2 + 3 * 4` is already emitted as 14, so disassembling that method does not demonstrate runtime multiplication. The emitted string concatenation uses `invokedynamic` with `StringConcatFactory`; another source construct, compiler or target version can produce a different sequence.

The [class-file specification](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-4.html) defines formats, instruction constraints, stack maps and verification rules. A compatible version is required in addition to the necessary APIs and dependencies. A class file compiled for a newer release does not become runnable on an older JVM merely because both machines understand Java source. `--release` is useful for targeting a supported platform contract, while library and native dependencies still need their own compatibility checks.

The fixture runner locates `score`'s actual `Code` attribute and changes its declared `max_stack` to zero in a temporary copy. A separate JVM child refuses the class with `VerifyError`. Another copy has a damaged magic number and is refused with `ClassFormatError`. These are distinct failures: recognizing a container's format is earlier than establishing valid method execution.

## Loading, linking and initialization are distinct events

The [JVM loading specification](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-5.html) distinguishes finding and defining a class, linking it into the runtime and initializing it. Linking includes verification and preparation, with symbolic resolution allowed to occur under the specification's eager or lazy rules. Preparation is not simply “execute every static initializer.”

Initialization executes the required class initialization procedure, including applicable static field initializers and static initialization code. A runtime may load a class before the program actively initializes it. In the lab, `Class.forName(name, false, loader)` obtains the class without incrementing its initialization counter; initializing lookup increments it once, and repeating that lookup does not rerun the initializer.

```mermaid
flowchart LR
    A[Class bytes and requested name] --> B[Load and define class]
    B --> C[Verify and prepare]
    C --> D[Initialize when required]
    D --> E[Use initialized class]
    C -. Symbolic resolution may occur under specified timing rules .-> F[Resolve referenced types and members]
    E -. Later reference can require resolution .-> F
```

A class loader also contributes to type identity. Two independently defining loaders can define classes with the same binary name from identical bytes, yet those classes are different runtime types. The lab instantiates one copy and demonstrates that casting it to the other fails with `ClassCastException`. Matching a printed name is not sufficient to establish assignability.

The current [ClassLoader API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/ClassLoader.html) explains delegation and the bootstrap, platform and system/application roles. The older extension-loader terminology does not describe the current default JDK hierarchy. Applications and frameworks can introduce other loaders; the lab's direct-definition helper is a controlled identity fixture, not a recommended production plugin loader.

## Verification does not decide resource authority

A verifier can establish properties of instructions, stack states and type use under the runtime contract. Runtime checks can then detect a particular array access outside bounds or integer division by zero. Neither layer establishes that an operation is allowed by the application's business rules or that a loaded program should have network and filesystem access.

This distinction is particularly important when reading historical Java security descriptions. [JEP 486](https://openjdk.org/jeps/486) permanently disables the Security Manager in JDK 24 and does not provide a replacement Java sandbox. Do not propose loading arbitrary verified classes into an application process as sufficient isolation. The local fixture uses Java 17 only for owned sample code and corrupt copies, with separate child processes for expected failures; it makes no claim about safe execution of hostile programs.

The same principle applies to native interfaces, unsafe runtime bugs and exposed host services. A type-safe execution model supplies useful guarantees within its contract. It does not erase the trust boundary of everything connected to it.

## Android uses DEX and ART, not a desktop JVM unchanged

Android's toolchain transforms JVM class-file inputs into DEX using tools such as [D8](https://developer.android.com/tools/d8). The resulting artifact belongs to the [DEX instruction model](https://source.android.com/docs/core/runtime/dalvik-bytecode), which uses virtual registers. DEX registers are per-method abstract storage; they are not direct allocations of physical ARM registers.

[ART](https://source.android.com/docs/core/runtime) succeeded Dalvik as Android's managed runtime. Its [JIT documentation](https://source.android.com/docs/core/runtime/jit-compiler) describes interpretation, JIT, profiles and ahead-of-time compilation working together. The route taken depends on compiled artifacts, profiles, compilation filters and system behavior; it is not “the whole application is always AOT” or “every method is JIT-compiled on first call.”

A slow first launch does not identify one cause. Class initialization, dependency setup, disk reads, database migration, network requests, rendering and compilation can all contribute. Subsequent launches need not become monotonically faster, and background compilation is not guaranteed to occur at one universal overnight schedule. Inspect traces and profiles before attributing the observed delay to bytecode execution.

For Kotlin Multiplatform, distinguish the Android/JVM compiler output from the Android packaging and runtime stages. Also keep execution model separate from coroutine scheduling: using a continuation does not imply creating one native thread per coroutine or bypassing the relevant runtime's lifetime and synchronization rules.

## WebAssembly separates module validation from host integration

The live [WebAssembly core specification](https://webassembly.github.io/spec/core/) identifies release 3.0, with the retrieved draft dated October 28, 2026. The [overview](https://webassembly.github.io/spec/core/intro/overview.html) describes a portable low-level instruction format. Its [validation rules](https://webassembly.github.io/spec/core/valid/instructions.html) establish typed instruction behavior; the [execution rules](https://webassembly.github.io/spec/core/exec/instructions.html) define effects and traps. A live draft's feature set and a deployed engine's support are separate facts.

Wasm uses typed stack instructions and structured control flow, with local variables and explicit module imports and exports. Linear-memory accesses are bounds checked against the selected memory. A trap prevents an access outside that memory, but code compiled from a memory-unsafe source language can still corrupt its own objects within the permitted linear memory. Bounds checks on a memory region do not reconstruct all source-level object lifetimes.

The [module structure](https://webassembly.github.io/spec/core/syntax/modules.html) makes imports explicit. An embedding supplies their implementations when instantiating the module. A host function can grant access to a file, service or other capability, so validation alone cannot establish the consequences of calling it. A browser embedding, a standalone runtime and a WASI environment provide different integrations; Wasm is not limited to browsers or automatically entitled to every host service.

The retained Node check exercises actual core Wasm without third-party packages. A hand-encoded module computes the same three-integer expression. Replacing an integer multiply with a floating-point multiply causes validation and compilation refusal. Another module successfully loads four bytes ending at a 64 KiB memory boundary, then traps on a four-byte load crossing that boundary. A third module validates with a declared import, fails instantiation without its implementation, and successfully calls an explicitly provided host function. That function returns an owned number; the test accesses no real secret, file or network service.

## Check Kotlin/Wasm's required features and actual deployment

The current [Kotlin/Wasm overview](https://kotlinlang.org/docs/wasm-overview.html) labels Kotlin/Wasm Beta and distinguishes browser and WASI use cases. Its performance charts report particular benchmarks and browser environments, rather than proving that every application matches JVM speed. Runtime feature support, JavaScript interop, startup, bundle size and application behavior need separate evaluation.

The [configuration guide](https://kotlinlang.org/docs/wasm-configuration.html) identifies WasmGC and exception-handling requirements and gives browser-specific support information, including Safari 18.2 or later for the documented default path. “All major browsers support it” is too imprecise for a deployment decision: a supported engine family still has versions, operating-system constraints and feature combinations. Check the required set for the compiler and target you actually ship.

WasmGC provides managed reference types and runtime support useful to languages such as Kotlin; it does not mean every Wasm module uses tracing GC or that linear memory disappears. Core-spec release names, the [feature roadmap](https://webassembly.org/features/), compiler maturity and individual engine support describe different layers. The Node fixtures here execute core arithmetic, memory and import contracts; they do not execute Kotlin/Wasm, WasmGC, a browser UI or a WASI application.

## Run the examples and connect the next layer

From this chapter's directory, run the following with Python 3, an installed JDK supporting release 17, and Node with the standard WebAssembly API:

```bash
python3 -m unittest discover -s examples -p test_typed_stack_vm.py -v
python3 examples/check_jvm_bytecode.py
node examples/check_wasm_contracts.cjs
```

The model suite counts named verification and execution cases, including a structurally valid nonterminating loop stopped by an instruction budget. JVM evidence uses the actual installed Java 17 tools with `-Xverify:all -Xint`; it is not a JDK 27 or JIT benchmark. Native Wasm evidence uses the installed Node runtime. The [chapter record](../../../900-system/_audits/bytecode-vm-checks-2026-10-30.json) separates these runs, source versions, expected refusals and inspected diagrams.

Before continuing, explain why each of these statements needs correction: “a class with the right name is the same type,” “a verified loop terminates,” “valid Wasm can instantiate without its required imports,” and “slow startup proves that interpretation is the bottleneck.” Each mistake crosses a different boundary established in this chapter.

Read [[interpretation-jit]] for dispatch, profiling and native compilation during execution. Read [[native-compilation-llvm]] for the native route and its ABI/linking obligations. Use [[garbage-collection-explained]] to connect managed runtime roots to object lifetime, and return to [[cs-foundations-overview]] for the full learning path.
