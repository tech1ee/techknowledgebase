---
title: "ABI and Calling Conventions: Contracts Between Compiled Modules"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
reading_time: 30
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[memory-model-fundamentals]]"
  - "[[native-compilation-llvm]]"
  - "[[ffi-foreign-function-interface]]"
  - "[[memory-layout-marshalling]]"
prerequisites:
  - "[[cpu-architecture-basics]]"
  - "[[memory-model-fundamentals]]"
  - "[[native-compilation-llvm]]"
---

# ABI and Calling Conventions: Contracts Between Compiled Modules

A caller and a library can agree that a function takes two numbers and still disagree about where those numbers arrive. One places an integer in a general-purpose register; the other reads a floating-point register. Both files contain valid machine instructions, and the linker may resolve the function name successfully. The resulting call still has no valid shared contract.

An **application binary interface**, or ABI, supplies that contract. It connects separately compiled modules through rules for data representation, function calls, symbols, object files and runtime facilities. A calling convention is the part that governs a call: argument classification, result delivery, register preservation and stack obligations. These rules depend on a target platform and sometimes a particular language or function attribute. The term “C ABI” consequently names a family of target-specific contracts.

Read [[cpu-architecture-basics]] for registers and instruction sets, [[memory-model-fundamentals]] for storage and lifetime, and [[native-compilation-llvm]] for target lowering. Here the goal is to predict an ordinary native call and understand what must remain compatible when a library changes. [[ffi-foreign-function-interface]] then adds the language bindings and ownership rules needed to use that call safely.

## From a declaration to a binary boundary

A source API gives the compiler a declaration, such as a function name, parameter types and documented behavior. The target ABI determines how to lower that declaration. The compiler emits references and definitions in an object-file format; the linker and loader connect them. A loaded function finally interprets registers and memory according to its compiled assumptions.

```mermaid
flowchart LR
  H["Header and behavioral contract"] --> C["Caller compiler"]
  H --> L["Library compiler"]
  T["Target ABI and language rules"] --> C
  T --> L
  C --> O["Caller object"]
  L --> B["Library object"]
  O --> K["Linker and loader"]
  B --> K
  K --> R["Machine-level call"]
  R --> V["Arguments, result and preserved state agree"]
```

The operating system matters, but the boundary also exists between two libraries inside one process. A CPU instruction set alone is insufficient: Linux AMD64, Windows x64 and macOS x86-64 share an instruction family while differing in object formats, platform services or calling rules. This chapter's cross-target lab produces ELF, COFF and Mach-O objects; only the matching Darwin ARM64 library is executed.

Several compatibility questions therefore need separate answers:

| Question | What a positive answer establishes |
|---|---|
| Can the source compile against the new declarations? | Source compatibility for that source and toolchain |
| Can an existing binary load and call the new library? | Binary compatibility for its dependencies and ABI assumptions |
| Can another compiler read the distributed module description? | Module-format or module-interface compatibility |
| Does the call still satisfy its documented contract? | Behavioral compatibility, including errors and ownership |

A function can preserve its machine signature while changing which errors it returns. A new exported function can expand an API without disturbing existing calls. Conversely, a compiler option that changes structure packing can alter the binary contract without changing the spelling of the public header. Compatibility must be evaluated for the consumers and guarantees actually involved.

## Scalar arguments: independent pools or parameter positions?

Consider this declaration from [the complete C header](examples/abi_contract.h):

```c
double abi_mix(uint64_t a, double b, uint64_t c, double d);
```

The implementation computes `a + 2*b + 4*c + 8*d`, using small integers and exact binary fractions in its tests. Distinct weights make swapped arguments visible. For the call `abi_mix(1, 2, 3, 4)`, the expected result is 49. The declaration above is an excerpt requiring `<stdint.h>`; the linked header and implementation contain everything needed to compile it.

For these four scalar parameters, the ordinary calling conventions give:

| Profile | `a` | `b` | `c` | `d` | `double` result |
|---|---|---|---|---|---|
| AAPCS64 base convention, as used for this Linux AArch64 call | `x0` | `d0` | `x1` | `d1` | `d0` |
| Apple ARM64, for this fixed-parameter call | `x0` | `d0` | `x1` | `d1` | `d0` |
| System V AMD64, Linux LP64 | `rdi` | `xmm0` | `rsi` | `xmm1` | `xmm0` |
| Microsoft x64 default convention | `rcx` | `xmm1` | `r8` | `xmm3` | `xmm0` |

The first three rows allocate integer and floating-point arguments from separate pools. In the Microsoft row, the first four **parameter positions** determine which register slot is available; the type selects its integer or floating-point register. The second parameter therefore uses `xmm1`, and the third uses `r8`. Treating the Windows convention as “the first four integers plus the first four floats” gives the wrong answer. See [Microsoft's parameter-passing examples](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170).

For simple scalar arguments, AAPCS64 offers eight integer registers `x0`–`x7` and eight SIMD/floating-point registers `v0`–`v7`; `d0` names the low 64-bit floating-point view of `v0`. System V AMD64 offers six integer slots and eight SSE slots. These are starting rules, not a complete classifier: aggregates, register exhaustion, alignment, variable arguments and vector extensions add conditions. The lab retains actual lowered prototypes and assembly alongside these source-level descriptions. [AAPCS64, release 2025Q4](https://github.com/ARM-software/abi-aa/blob/2025Q4/aapcs64/aapcs64.rst) and the [canonical AMD64 psABI PDF](https://gitlab.com/x86-psABIs/x86-64-ABI/-/jobs/artifacts/master/raw/x86-64-ABI/abi.pdf?job=build) define the full rules.

A register listing also does not define a variadic call. C applies default argument promotions, including `float` to `double`. Microsoft x64 has additional floating-point duplication rules for variadic or unprototyped calls. Apple ARM64 places variadic arguments on the stack using its documented convention, unlike the generic AAPCS64 arrangement. Bind `printf` as a variadic function with its real prototype, or use a fixed-signature wrapper; copying a fixed-argument example is insufficient. [Apple ARM64 differences](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms) explain both variadic handling and the caller's extension of narrow integer arguments.

## Structure returns expose the classification rules

A structure's byte size does not uniquely determine how a function returns it. Its members and the platform classifier matter. The lab defines three C aggregates:

```c
struct AbiQuad { float a, b, c, d; };
struct AbiPair { uint64_t number; double fraction; };
struct AbiBig  { uint64_t a, b, c; };
```

On the tested targets, `AbiQuad` and `AbiPair` are both 16 bytes, while `AbiBig` is 24 bytes. Their ordinary return paths differ:

| Result type | AAPCS64 and the tested Apple ARM64 call | System V AMD64 | Microsoft x64 default C convention |
|---|---|---|---|
| Four `float` members | Homogeneous floating-point aggregate: `s0`–`s3` | Two SSE chunks in `xmm0` and `xmm1` | Caller-provided result storage |
| `uint64_t` followed by `double` | Non-HFA small aggregate in `x0` and `x1` | Integer chunk in `rax`, floating chunk in `xmm0` | Caller-provided result storage |
| Three `uint64_t` members | Caller-provided storage addressed by `x8` | Hidden first argument points to storage | Hidden first argument points to storage |

An AAPCS64 **homogeneous floating-point aggregate**, or HFA, has a suitable common floating-point member type and at most four uniquely addressable members. The mixed `AbiPair` does not qualify. On ARM64 its second member's bits travel in `x1`; the CPU does not require every value whose source type is `double` to cross every boundary in a floating-point register.

An indirect result introduces another argument that the source declaration does not display. For `abi_big(uint64_t seed)`, AArch64 uses dedicated result-location register `x8`, leaving `seed` in `x0`. System V AMD64 uses `rdi` for the destination and shifts `seed` to `rsi`. Microsoft x64 uses `rcx` and `rdx`, respectively. This is why assuming “the first source parameter always occupies the first argument register” fails. A foreign-call engine must classify the complete signature, including the result. [AAPCS64 result return](https://github.com/ARM-software/abi-aa/blob/2025Q4/aapcs64/aapcs64.rst) and [Microsoft return values](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170) specify these mechanisms.

```mermaid
flowchart TD
  Q["Return four floats: 16 bytes"] --> A["AAPCS64: HFA in s0 through s3"]
  Q --> S["System V AMD64: two SSE chunks"]
  Q --> W["Microsoft x64: caller result storage"]
  M["Return integer plus double: 16 bytes"] --> B["AAPCS64: x0 and x1"]
  M --> X["System V AMD64: rax and xmm0"]
  M --> W
  G["Return three integers: 24 bytes"] --> I["Indirect result on all three profiles"]
  I --> H["Hidden location rules differ by profile"]
```

A further counterexample is `long`: it is eight bytes in the lab's Darwin and Linux LP64 targets but four bytes in Windows x64's LLP64 model. Replacing a public `long` with `uint64_t` can make the intended width clearer, but fixed-width fields alone do not standardize padding, alignment, byte order or aggregate calling rules. Native structure bytes are not automatically a network or file format. [[memory-layout-marshalling]] develops that distinction.

## Preserved state, stack frames and return addresses

**Call-clobbered** registers may change across a call. A caller that still needs a value must arrange to keep it elsewhere, recompute it or save it. A **call-preserved** register must retain its incoming value when the callee returns. The callee needs a save/restore sequence only when its implementation would otherwise destroy that value; the ABI does not require every function to push every preserved register.

For ordinary System V AMD64 calls, `rbx`, `rbp` and `r12`–`r15` are preserved, together with restoration of the stack pointer. Microsoft x64 has a different set, including `rdi`, `rsi` and `xmm6`–`xmm15`. In the base AAPCS64 rules, `x19`–`x29` and `sp` are preserved; only the low 64 bits of `v8`–`v15` have the base convention's preservation guarantee. SVE and SME interfaces introduce additional rules. `x18` is platform-specific, and Apple reserves it. These details matter when writing assembly; a summary table cannot replace the applicable profile. [AAPCS64 register usage](https://github.com/ARM-software/abi-aa/blob/2025Q4/aapcs64/aapcs64.rst) defines the scope of each guarantee.

On x86-64, `call` places the return address on the stack. On AArch64, `bl` places it in link register `x30`; a subsequent nested call overwrites that register. A returning non-leaf function must preserve its needed return address somehow. A leaf may return without allocating a frame, and a tail call may transfer control without returning through a new frame. Instruction count alone does not establish a universal speed ratio between these mechanisms.

A **stack frame** is the storage and bookkeeping associated with an active call. It may hold spilled values, saved registers, outgoing arguments and temporary objects. Its exact layout follows the target, optimizer and unwind requirements. A frame-pointer chain is one way to locate frames; unwind metadata can describe frames without that conventional chain. Apple specifically requires `x29` to address a valid frame record, while allowing cases such as leaf functions and tail calls to omit creating their own entry. [Apple's frame-pointer guidance](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms) is more precise than assuming one prologue for every ARM64 function.

Stack alignment also describes a point in the protocol. In the usual System V AMD64 16-byte case, the stack is aligned immediately before `call`; at callee entry the pushed return address means `(rsp + 8)` is aligned. Stack-passed values with greater alignment can impose stronger requirements. The ABI's **red zone** reserves 128 bytes below `rsp` against signal/interrupt-handler modification, but ordinary callees can overwrite that area: data needed across a nested call belongs elsewhere. Apple ARM64 separately defines its own 128-byte red zone. Neither rule is universal to an instruction set.

Microsoft x64 instead requires the caller to reserve a 32-byte register home area for the four parameter slots, even if fewer arguments are used. This **shadow space** is distinct from the return address, additional arguments and local storage. Windows treats memory below the current stack pointer as volatile. Its prologue, epilogue and unwind rules also constrain stack manipulation. [Microsoft stack usage](https://learn.microsoft.com/en-us/cpp/build/stack-usage?view=msvc-170) and the [AMD64 psABI stack section](https://gitlab.com/x86-psABIs/x86-64-ABI/-/jobs/artifacts/master/raw/x86-64-ABI/abi.pdf?job=build) explain the different contracts.

The familiar `cdecl` versus `stdcall` distinction belongs primarily to legacy 32-bit x86 interfaces: caller versus callee stack-argument cleanup for the relevant conventions. It is useful when maintaining Win32 bindings, but it does not describe modern Windows x64's ordinary four-slot convention. Nor does right-to-left stack placement specify the C language's expression-evaluation order. [Microsoft's naming and argument-passing guide](https://learn.microsoft.com/en-us/cpp/cpp/argument-passing-and-naming-conventions?view=msvc-170) separates the target-specific conventions.

## Names, virtual dispatch and language runtimes

The linker needs symbols that distinguish externally visible definitions. C++ overloads such as `add(int,int)` and `add(double,double)` therefore have different encoded names under a C++ ABI. In the native lab, the Itanium-style names `_Z3addii` and `_Z3adddd` acquire Mach-O's additional leading underscore. The C-linkage wrappers appear as `_abi_add_int` and `_abi_add_double` in `nm`. The decoration and the C++ signature encoding are separate layers.

`extern "C"` selects C language linkage for a declaration in C++; it does not make a C++ object layout portable, define the ownership of a returned pointer, or translate exceptions. Other toolchains may implement a different C++ ABI, and even compatible mangling is only one part of interoperability. Prefer a narrow documented boundary when exposing a library to multiple languages. The lab's wrappers call only bounded arithmetic and expose no C++ allocation, exception or standard-library object. [Itanium C++ ABI name mangling](https://itanium-cxx-abi.github.io/cxx-abi/abi.html) documents the observed encoding scheme.

Virtual dispatch introduces more binary assumptions. In a conventional C++ implementation, an object supplies access to virtual-function information, and an indirect call selects an override through that information. Multiple inheritance can require adjusted object pointers and thunks; a virtual table can contain offsets and type information as well as function entries. Its address point need not be the beginning of its allocation. A diagram with one pointer followed by one flat method array is a useful first example, not the C++ language's universal object representation. [Itanium's virtual-table layout section](https://itanium-cxx-abi.github.io/cxx-abi/abi.html) gives the detailed model for that ABI.

Changing a public native class can consequently affect separately compiled clients through layout, virtual entries, destructors or exception handling. A runtime such as the JVM mediates different symbolic linking rules; that does not grant universal binary compatibility. For example, removing a method referenced by existing bytecode can cause a linkage failure. The [Java binary-compatibility rules](https://docs.oracle.com/javase/specs/jls/se27/html/jls-13.html), [[bytecode-virtual-machines]] and [[type-erasure-reification]] explain the distinction between runtime method resolution and a native C++ table layout.

A system call is another boundary again. The Linux AMD64 kernel syscall interface uses `r10` for argument four, whereas an ordinary System V AMD64 function uses `rcx` for the fourth integer-class argument. A libc wrapper adapts the user-facing call. Do not reuse a function-register table as a syscall table. The [Linux `syscall` manual](https://man7.org/linux/man-pages/man2/syscall.2.html) lists the architecture-specific interfaces.

## Evolving a library without guessing compatibility

Suppose a client was compiled with `User { int id; char name[32]; }` and a replacement library inserts `age` before `name`. Old client code still uses its compiled offset for `name`; the new library uses another. Successful symbol lookup cannot repair the disagreement. Passing the changed structure by value can additionally alter argument or result classification.

A rebuild of affected consumers is one remedy. Other designs preserve an old entry point, add a versioned function, expose opaque handles or explicitly negotiate a sized record. These mechanisms work because they preserve a specified old contract, not because a version number makes arbitrary changes compatible. Even an opaque handle needs documented creation, destruction, thread and ownership rules.

The lab's `abi_read_v1(version, output_size, output)` keeps a fixed C signature and writes one version-one record into caller-owned storage. It refuses unsupported versions, undersized output and null output before writing. Its tests compare the entire owned buffer on failure and sentinels surrounding the accepted record. A caller must still supply a valid, writable, correctly aligned allocation of the promised size. An integer `output_size` cannot prove that a pointer is valid; lifetime and access remain obligations covered in [[memory-safety-ownership]].

Swift separates related stability promises. Swift 5.0 introduced a stable runtime ABI on Apple platforms. Swift 5.1 added module stability and library-evolution support for distributing binary frameworks. A textual module interface helps another compiler understand declarations; library evolution preserves allowed changes for separately updated clients. `@frozen` exposes representation choices and restricts future changes. These are not guarantees that every target, declaration change or compiler setting is compatible. [Swift's ABI explanation](https://www.swift.org/blog/abi-stability-and-more/) and [library-evolution guide](https://www.swift.org/blog/library-evolution/) distinguish the promises and when to enable them.

Kotlin/Native's established Objective-C interoperability and its Swift export path also need separate descriptions. Current Swift export is **Alpha**, exports Kotlin declarations for more idiomatic Swift use and expects breaking changes. It avoids the Objective-C-header route for supported exported APIs; that does not imply complete feature coverage or direct import of every pure-Swift API into Kotlin. Check the [current Swift export limitations](https://kotlinlang.org/docs/native-swift-export.html) and [Objective-C interoperability guide](https://kotlinlang.org/docs/native-objc-interop.html). A `.klib` compiler artifact, an exported framework and a platform C ABI are different compatibility surfaces.

## Run the contracts and inspect what the compiler emitted

The [local runner](examples/check_abi_contracts.py) requires macOS ARM64, Xcode command-line tools and Python. From this chapter's `examples` directory, run `python3 check_abi_contracts.py`. It uses an explicit SDK, compiles separate optimized C and C++ objects with LTO disabled, calls the resulting library through correctly declared Python `ctypes` prototypes, and compiles a Swift 6 client importing the C header. The Swift client's calls exercise the C boundary; they do not test Swift framework evolution.

The runner also compiles the C source for four target triples, inspects object-format signatures, retains LLVM definitions and selected assembly, and checks the reported `sizeof(long)`. Linux and Windows objects are inspected artifacts, not executed binaries. In particular, LLVM's `sret` parameter expresses an indirect result, while the target backend decides whether its address occupies `x8`, `rdi` or `rcx`. Reading IR alone would miss that final register assignment.

This complete C client demonstrates the same record and aggregate contracts. Save it as `main.c` beside the linked header and implementation, then compile with `clang -std=c17 main.c abi_contract.c -o abi-demo` using a configured native C toolchain:

```c
#include "abi_contract.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    assert(abi_mix(1, 2, 3, 4) == 49);
    struct AbiBig big = abi_big(UINT64_MAX);
    assert(big.a == UINT64_MAX && big.b == 0 && big.c == 1);
    struct AbiPair output = {7, 0.25};
    assert(abi_read_v1(2, sizeof output, &output) == 1);
    assert(output.number == 7 && output.fraction == 0.25);
    assert(abi_read_v1(1, sizeof output, &output) == 0);
    assert(output.number == 42 && output.fraction == 0.5);
    puts("ABI contracts passed");
}
```

The unsigned wrap in `abi_big(UINT64_MAX)` is defined C arithmetic; it is not a demonstration of signed overflow. The rejected version is a safe counterexample with valid storage. Deliberately calling through the wrong prototype would invoke undefined behavior and could appear to work, so it is unsuitable as a repeatable correctness example.

When diagnosing a real failure, establish the target triple and binary format first, then compare the exact header used by the caller with the library that was actually loaded. Inspect exported names and generated assembly for the complete signature, including hidden results. Check structure size, alignment and offsets on both sides before investigating the marshalling layer. Sanitizers can reveal invalid accesses, but a successful sanitized run cannot certify binary compatibility for all signatures or versions.

For deeper study, John R. Levine's [*Linkers and Loaders* author page](https://www.iecc.com/linker/) supplies a book route into symbols, relocation and loading; its manuscript index is not evidence that every chapter was read. Use the platform specifications for exact current register rules. The specification check on October 30, 2026 found Arm release **2025Q4**, published January 26, 2026; the canonical AMD64 build served a version 1.0 PDF dated March 12, 2025. These document revisions are distinct from the installed compiler version. The retained [execution and source record](../../../900-system/_audits/abi-checks-2026-10-30.json) identifies specification revisions, tested toolchains, artifact-only targets and inspected diagrams.

## Reason through the boundary

Before looking at the answer, predict where `seed` goes when returning `AbiBig` on each platform. It remains in `x0` on AArch64 because `x8` has the dedicated result-location role, but shifts to `rsi` on System V AMD64 and `rdx` on Microsoft x64. Then ask why two 16-byte structures return differently: one qualifies as an AAPCS64 HFA and the other does not. Size is one input to classification, not its complete rule.

For a library update, distinguish adding a separate function from inserting a field into a by-value public record. The former can preserve old calls; the latter changes assumptions already compiled into clients. Finally, explain why replacing all `long` fields with `uint64_t` still does not create a portable wire format: layout, byte order, padding and the protocol's encoding remain unspecified.

Continue with [[ffi-foreign-function-interface]] for callbacks, bindings and cross-language lifetime, then [[memory-layout-marshalling]] for representation conversion and [[bridges-bindings-overview]] for generated interfaces. Return to [[cs-foundations-overview]] to place the boundary between compiler fundamentals and platform engineering.
