---
title: "Runtime foundations: from program memory to platform interop"
created: 2026-01-04
modified: 2026-10-30
type: overview
area: cs-foundations
confidence: high
reading_time: 12
difficulty: 4
status: published
tags:
  - topic/cs-foundations
  - type/overview
  - level/intermediate
related:
  - "[[kmp-overview]]"
---

# Runtime foundations: from program memory to platform interop

A Kotlin function can look identical in shared source while its memory management, compiled representation and platform calls differ between targets. Understanding that difference requires more than remembering “JVM on Android, native on iOS.” Follow the life of a value: where it is represented, who retains it, which thread can access it, what code executes, and how it crosses a platform boundary.

This section develops those runtime foundations through Kotlin Multiplatform examples, with connections to Swift, C, JVM and browser environments. It is a route through programming-language and runtime mechanisms, rather than a complete course in all of computer science. For algorithms, data structures and complexity, use [[cs-fundamentals-overview]] and [[big-o-complexity]] alongside this route.

## Choose a starting point and a question

If you are learning programming from zero, begin with [[code-explained-from-zero]] so variables, function calls and control flow have concrete meaning. Then follow [[memory-model-fundamentals]] and the process/thread explanations in [[os-overview]]. You do not need to master every OS detail before reading a small program, but you should be able to distinguish a value, an object and a reference to it.

If you already know Java or Kotlin and are investigating iOS behavior, begin with [[reference-counting-arc]] and [[garbage-collection-explained]], then follow [[native-compilation-llvm]] into [[ffi-foreign-function-interface]]. Bring a concrete question, such as why an object remains alive after a screen closes, why a callback runs on a particular thread, or why an exported API changes shape in Swift.

For deeper systems work, trace one operation across all layers. A native callback that outlives its creator involves object lifetime, asynchronous execution, ABI-compatible parameters and a release protocol. A successful compilation checks only part of that chain. You still need runtime behavior and lifetime evidence, just as the OS examples distinguish configuration validation from execution.

```mermaid
flowchart LR
    A["Values, references and function calls"] --> B["Storage and object lifetime"]
    B --> C["Runtime reclamation and ownership"]
    C --> D["Shared state, ordering and async lifetime"]
    A --> E["Compilation and execution format"]
    E --> F["Types, representation and ABI"]
    D --> G["Platform interop with explicit ownership"]
    F --> G
    F --> H["Optional graphics: vectors, transforms and projections"]
```

The branches represent dependencies, not a requirement to read every file before writing useful code. Compilation explains what can execute; ownership explains what remains valid while it executes. Interop brings the two together.

## Learn memory through lifetime and representation

[[memory-model-fundamentals]] introduces storage and references. Follow it with [[garbage-collection-explained]] for tracing reachability, [[reference-counting-arc]] for reference-counted ownership, and [[memory-safety-ownership]] for the rules that prevent invalid access. The OS chapter [[os-memory-management]] answers a different question about virtual addresses, backing, residency and protection. A language memory model's ordering rules are another distinct meaning of “memory model.”

Current Kotlin/Native uses a shared heap and tracing GC. The documentation retrieved on October 30, 2026 describes a concurrent mark-and-sweep collector without heap generations; its algorithm and tuning continue to evolve. Swift and Objective-C objects use ARC, including strong, weak and unowned relationships with their own lifetime requirements. A Kotlin object on iOS does not become ARC-managed merely because it runs on an Apple platform. See [Kotlin/Native memory management](https://kotlinlang.org/docs/native-memory-manager.html), [ARC integration](https://kotlinlang.org/docs/native-arc-integration.html) and the [Swift ARC language guide](https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/LanguageGuide/AutomaticReferenceCounting.md).

Legacy Kotlin/Native freezing restrictions are historical migration material. The current manager became the default in Kotlin 1.7.20, and support for the legacy manager was removed in 1.9.20. Removing the old sharing restriction does not make concurrent mutation safe: object sharing and synchronization remain separate contracts. The [migration guide](https://kotlinlang.org/docs/native-migration-guide.html) supplies the version boundary; [[os-synchronization]] explains invariants and publication.

An effective exercise is to draw a small ownership graph for a screen, a callback and an object retained across a bridge. Predict which references remain after the screen closes and which action releases them. Then check an actual runtime observation. A GC or ARC label alone cannot answer whether a file, task or foreign object is still in use.

## Follow source through a specific target pipeline

[[compilation-pipeline]] introduces parsing, intermediate representations, optimization and code generation. [[bytecode-virtual-machines]], [[native-compilation-llvm]] and [[interpretation-jit]] then explain different execution paths. A source language and the format delivered to a platform are separate choices; “compiled” does not by itself mean ahead-of-time native machine code.

For the ordinary Android JVM-target build path, Kotlin compilation produces JVM class-file bytecode and Android's toolchain converts that bytecode to DEX. ART executes the Android application representation using its supported runtime strategies; it is not simply a desktop JVM directly executing the class files. The [D8 tool documentation](https://developer.android.com/tools/d8), [Android JDK/build guidance](https://developer.android.com/build/jdks) and [ART overview](https://source.android.com/docs/core/runtime) establish these layers.

For Kotlin/Native targets, compilation uses a native toolchain and the result includes the runtime support needed by the program. Native machine code does not imply the absence of a runtime or collector. Kotlin/JS and Kotlin/Wasm use different target paths and integration constraints. Check the [platform support levels](https://kotlinlang.org/docs/multiplatform/supported-platforms.html), [Native target support](https://kotlinlang.org/docs/native-target-support.html) and [Wasm overview](https://kotlinlang.org/docs/wasm-overview.html) for the version and platform being studied. Core language support, UI-framework support and a particular library's target support are not interchangeable claims.

When investigating different behavior, retain the target triple or target name, compiler version, runtime and relevant build options. A comparison between an Android release build and an iOS debug build can expose several variables at once. Inspect the generated artifact and reproduce the operation before attributing every difference to one compiler optimization.

## Connect concurrency to state and task lifetime

The local sequence is [[processes-threads-fundamentals]], [[concurrency-vs-parallelism]], [[synchronization-primitives]] and [[async-models-overview]]. Use the reviewed OS chapters [[os-processes-threads]], [[os-scheduling]], [[os-synchronization]] and [[os-io-devices]] for concrete process, wait, queue, cancellation and I/O examples.

Concurrency concerns overlapping operations; parallelism concerns simultaneous execution. A coroutine can suspend without reserving a thread while suspended, yet it still needs a rule for the state it shares and the work it owns. A callback's thread, a task's cancellation state and the lifetime of an in-flight foreign buffer are separate questions. Current Native object sharing does not eliminate any of them.

Before selecting an API, state the invariant and the final event the caller needs. For a request, that might be accepted bytes, a complete response, a committed transaction or a released buffer. The OS readiness lab demonstrates why cancelling an awaiter does not necessarily terminate already-running work. Follow [[kotlin-coroutines]] and [[kmp-state-management]] when applying these distinctions to UI and shared application state.

## Use types to express constraints, then inspect the runtime boundary

Follow [[type-systems-fundamentals]] into [[generics-parametric-polymorphism]], [[variance-covariance]] and [[type-erasure-reification]]. These notes should help explain why a function can accept one type safely, why a mutable collection is not interchangeable with every read-only view, and which facts survive compilation.

Avoid the blanket contrast “JVM erases types, Native preserves them all.” Kotlin generic instances do not generally retain every type argument for arbitrary runtime checks. Inline reified parameters allow specific operations at an inlined call site, but do not reconstruct all nested generic arguments. The [Kotlin generics documentation](https://kotlinlang.org/docs/generics.html) explains both the checks and their limits.

A type-correct source API can also be difficult to export or use through another language's type system. [[kmp-expect-actual]] explains platform-specific declarations, while the official [expect/actual guide](https://kotlinlang.org/docs/multiplatform/multiplatform-expect-actual.html) provides current declaration rules. Use a minimal cross-target example to distinguish a source-level type constraint from an exported representation or runtime cast.

## Make platform calls through an explicit ABI and ownership contract

The interop sequence is [[abi-calling-conventions]], [[ffi-foreign-function-interface]], [[memory-layout-marshalling]] and [[bridges-bindings-overview]]. Start with argument and result representation, then consider alignment, layout, error reporting, callback conventions and object lifetime. An ABI describes agreement between compiled components; matching source-level names is insufficient.

For a foreign function, ask who allocates and releases each object, whether a pointer is borrowed or retained, whether a callback can escape the call, and which thread may invoke it. Read [[kmp-interop-deep-dive]] and [[kmp-ios-deep-dive]] with those questions beside the relevant API. A simulator target and a device target can differ in architecture or ABI, so compatibility must be checked rather than inferred from the same operating-system family.

Objective-C interop and Swift export are distinct integration routes. The current [Objective-C/Swift interop guide](https://kotlinlang.org/docs/native-objc-interop.html) describes its mappings; the [Swift export documentation](https://kotlinlang.org/docs/native-swift-export.html) labels Swift export Alpha at this review date and documents its own supported mappings and limitations. That status is independent of the stability of Kotlin Multiplatform's core iOS target. Do not assume one route exposes every Kotlin feature or preserves identical API shapes.

## Add CPU and graphics foundations when the work requires them

[[cpu-architecture-basics]] connects registers, caches and instruction execution to the runtime explanations. Revisit it when an optimization claim depends on locality, data layout or instruction-set behavior. [[os-overview]] provides the now-reviewed eight-chapter OS route rather than another list of unexplained performance numbers.

The graphics route begins at [[3d-graphics-math-overview]] and continues through [[vectors-in-3d-graphics]], [[matrices-for-transformations]], [[homogeneous-coordinates-and-affine]], [[projections-perspective-orthographic]] and [[quaternions-and-rotations]]. Follow vectors before transforms, homogeneous coordinates before projection, and rotation representations before interpolating orientations. These dependencies matter in rendering and spatial applications; they are not prerequisites for every backend service or shared business rule.

## Track learning evidence and review status separately

This directory contains **28 Markdown files**, including this map and 27 other notes. The graphics branch contains six of those notes and was missing from the old completion claim. The previous “22/22, 100%” label described an inconsistent existence count; it did not establish translation, factual review or understanding.

Current substantive English review covers this map, all four memory chapters, all four compilation chapters, [[cpu-architecture-basics]], [[concurrency-vs-parallelism]], [[processes-threads-fundamentals]], [[synchronization-primitives]], [[async-models-overview]], [[type-systems-fundamentals]], [[generics-parametric-polymorphism]], [[variance-covariance]], [[type-erasure-reification]], [[abi-calling-conventions]], [[ffi-foreign-function-interface]], [[memory-layout-marshalling]], [[bridges-bindings-overview]], [[3d-graphics-math-overview]], [[vectors-in-3d-graphics]], [[matrices-for-transformations]], [[homogeneous-coordinates-and-affine]], [[quaternions-and-rotations]] and [[projections-perspective-orthographic]]. All 28 local notes now have substantive English review. The linked eight-chapter OS directory has completed its own review. The [file inventory](../../900-system/_audits/english-migration-2026-10-30.json) records the current file-level status, and the [map verification record](../../900-system/_audits/cs-foundations-map-checks-2026-10-30.json) retains source and structural evidence. Linked KMP and language chapters have their own inventory status; a link does not certify their contents.

To check understanding, explain one object across allocation, retention, concurrent access, compilation and a platform call. Give a counterexample to a tempting shortcut: a shared heap does not make an update atomic, a successful compilation does not establish a valid foreign pointer, and a native binary can still use tracing GC. Then run the relevant chapter's example and identify what its observation actually proves. That combination of prediction, evidence and stated boundaries prepares the next deeper topic.
