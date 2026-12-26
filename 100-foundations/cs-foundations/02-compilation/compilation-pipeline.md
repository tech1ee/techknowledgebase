---
title: "Compilation pipeline: from source text to an executable program"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 34
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[bytecode-virtual-machines]]"
  - "[[native-compilation-llvm]]"
  - "[[interpretation-jit]]"
prerequisites:
  - "[[cpu-architecture-basics]]"
  - "[[memory-safety-ownership]]"
---

# Compilation pipeline: from source text to an executable program

A compiler translates a program into another representation while preserving the behavior required by its language and compilation settings. The output might be machine instructions, virtual-machine bytecode, JavaScript or another intermediate language. Producing an object file is one milestone; resolving dependencies, linking and loading can still prevent the program from running.

Consider `a + b * c`. The compiler must recognize the names and operators, establish that multiplication binds more tightly than addition, resolve each name, determine the operations' types and produce instructions with the right behavior. A native build must then connect those instructions to the rest of the executable. Following that one expression makes the larger pipeline easier to understand.

Basic variables, functions and arithmetic are enough to begin. [[cpu-architecture-basics]] explains the machine resources a native backend targets; [[memory-safety-ownership]] explains why an accepted program still has language and runtime obligations. The [small expression compiler](examples/expression_compiler.py) and [Clang runner](examples/check_clang_pipeline.py) make the stages inspectable rather than leaving them as labels in a diagram.

## Separate the representation from the tool invoking it

A lexer produces tokens, a parser produces structured syntax, and semantic analysis resolves names and checks language rules. Lowering translates a construct into a simpler representation. Optimization transforms that representation under its semantics, and code generation produces a target representation. Real implementations can combine these operations, revisit them or use several levels of IR.

The executable called `clang` is a driver coordinating the toolchain. Its [command guide](https://clang.llvm.org/docs/CommandGuide/clang.html) distinguishes preprocessing, parsing and semantic analysis, LLVM generation and optimization, target code generation, assembly and linking. An integrated assembler may create an object without writing a textual assembly file. The conceptual stages do not imply one separate process or disk file per stage.

```mermaid
flowchart LR
    A[Source and included headers] --> B[Preprocess tokens and macros]
    B --> C[Parse and check language rules]
    C --> D[LLVM IR and transformations]
    D --> E[Target assembly or integrated assembly]
    E --> F[Relocatable object files]
    F --> G[Link objects and required libraries]
    G --> H[Load executable and initialize runtime]
```

Preprocessing is particularly visible in C and C++; it is not a mandatory first stage of every language. Likewise, linking and runtime initialization belong on the path to execution even when a diagram of the compiler frontend ends earlier. A JIT may generate machine code within an already running process, with its runtime managing code installation and dependencies.

## Tokens identify pieces; they do not establish structure

For `a + b * c`, tokens identify three names and two operators. A token usually carries a kind, spelling and source location, so a later diagnostic can point back to the input. “Smallest meaningful unit” is a useful introduction, but tokens are defined by the particular lexical grammar rather than by an informal notion of a word.

The teaching language recognizes decimal integers, names, `true`, `false`, `+`, `*`, `==` and parentheses. It treats `trueValue` as one name rather than a boolean keyword followed by another token. It matches the two-character equality operator before single-character alternatives and reports the offset of an unsupported character such as `@`.

These details matter when writing a lexer. Splitting on spaces would fail on `a+b*c`; testing keyword prefixes before recognizing a complete identifier could misread `trueValue`. Regular expressions and finite-state techniques handle many lexical patterns, but actual languages can need lexical modes, indentation handling or other state. The distinction between lexer and parser is an implementation choice as well as a teaching aid. Robert Nystrom's [map of the territory](https://craftinginterpreters.com/a-map-of-the-territory.html) develops this progression into an executable language implementation.

A lexical error says that the input cannot be recognized under the lexical rules. A sequence of individually valid tokens can still be syntactically wrong. In the lab, `2 @ 3` fails lexically, while `2 +` reaches the parser and fails because an operand is missing. An “unexpected token” diagnostic generally concerns syntax; its wording alone is not proof of which internal compiler function produced it.

## Parsing turns precedence into a tree

The parser recognizes how tokens form constructs. A simplified grammar for the lab is:

```text
expression := addition [ "==" addition ]
addition   := product { "+" product }
product    := atom { "*" atom }
atom       := INTEGER | BOOLEAN | NAME | "(" expression ")"
```

Calling `product` from `addition` makes multiplication bind more tightly. Repeating the addition rule constructs left-associated trees. Parentheses call the full expression rule again, so `(a + b) * c` changes which operation is inside the other. Equality is deliberately non-associative here: `a == b == c` is rejected instead of inheriting an accidental interpretation.

```mermaid
flowchart TD
    subgraph Default["a + b * c"]
        A[Add] --> B[Name a]
        A --> C[Multiply]
        C --> D[Name b]
        C --> E[Name c]
    end
    subgraph Grouped["(a + b) * c"]
        F[Multiply] --> G[Add]
        F --> H[Name c]
        G --> I[Name a]
        G --> J[Name b]
    end
```

An abstract syntax tree retains the structural distinction without needing standalone nodes for every parenthesis. A concrete parse tree can preserve the grammar's punctuation and productions more directly. Compilers and editors choose the representations they need: Clang's [AST introduction](https://clang.llvm.org/docs/IntroductionToTheClangAST.html), for example, explains why its AST preserves some source-level constructs useful to refactoring tools. “An AST always removes all parentheses” would overstate the abstraction.

Context-free grammars and recursive-descent or generated parsers provide important foundations, but the grammar is not the complete language contract. Whether an identifier is declared, which overload a call selects and whether a borrow is valid require additional analysis. Do not describe context-sensitive languages as undecidable in general or infer a complete implementation architecture from the Chomsky hierarchy.

## Semantic analysis establishes what a construct means

After parsing `a + b * c`, name resolution connects each identifier use to a declaration. A symbol environment records available declarations and their properties; nested scopes typically extend or reference enclosing environments. Type checking then determines which operations are legal and what they return. Overload resolution, generic constraints, visibility and target-specific availability can make this considerably richer than looking up a string in a dictionary.

The same token `+` can denote integer addition, floating-point addition, string concatenation or a user-defined operation, depending on the language and resolved operands. Optimization must use that established meaning. Syntactically valid input can still fail here: the lab accepts `true == false` but rejects `true + 1`, because arithmetic requires two integers in its explicitly defined language.

Type inference fills in information under language rules; it does not eliminate type checking. Likewise, semantic acceptance does not establish the programmer's intended result. A well-typed billing formula can charge the wrong amount, and a valid native program can fail to link if a required definition is absent.

The lab checks the complete expression before optimizing it. Consequently, `missing * 0` remains an unknown-name error. An optimizer must not silently turn invalid source into an accepted constant by deleting text before the language's required checks. Runtime bindings are also checked: Python's `bool` is related to `int`, but the teaching language deliberately requires an exact integer input for an integer declaration.

## IR makes a transformation's assumptions explicit

An intermediate representation gives compiler components a shared contract. For integer operands, a three-address presentation of the running expression might be `t1 = b * c`, followed by `t2 = a + t1`. The names are temporary values, not promises that each gets its own machine register or allocated stack slot.

IR is a family of representations. A high-level IR can still contain classes, closures or structured loops. Lowering may turn a closure into captured state plus a callable entry point, or a structured loop into basic blocks and branches. A later machine IR can describe physical register constraints and target instructions. Saying “IR has no classes or closures” confuses one possible lowering level with all intermediate languages.

LLVM's [language reference](https://llvm.org/docs/LangRef.html) specifies a typed, SSA-based representation with explicit basic blocks and control flow. SSA gives each register-like value one definition. It does not mean that every memory location is written once: loads and stores still model mutable memory. Nor does an SSA value name guarantee residence in a CPU register.

At a control-flow join, a `phi` associates an incoming value with each predecessor edge. In the [complete LLVM fixture](examples/phi_bonus.ll), the key block is:

```llvm
join:
  %bonus = phi i32 [ 20, %preferred ], [ 5, %ordinary ]
  ret i32 %bonus
```

Arriving from `preferred` selects 20; arriving from `ordinary` selects 5. It is not an instruction that eagerly computes both alternatives, and it need not survive as a distinct machine instruction. The full fixture defines the predecessor blocks and a `main` that checks both paths; the local runner compiles and executes that complete module.

Ron Cytron, Jeanne Ferrante, Barry K. Rosen, Mark N. Wegman and F. Kenneth Zadeck developed the widely cited 1991 paper *Efficiently Computing Static Single Assignment Form and the Control Dependence Graph*. Its [bibliographic record](https://api.crossref.org/works/10.1145/115372.115320) is verified here; the current LLVM contract supplies the technical detail used by this example. A failed PDF retrieval is not counted as reading the paper.

## Optimization preserves a defined behavior, not a visual resemblance

Constant propagation replaces a use with a known value; constant folding computes an operation on known constants. They can expose opportunities for each other. Dead-code elimination removes computations whose removal is permitted, and inlining exposes a callee's body to analysis at the caller. These transformations can interact, but practical pipelines have budgets and planned pass sequences rather than a universal instruction to repeat every pass until nothing changes.

The lab uses pure expressions over mathematical integers and booleans. Its conservative folder replaces a node only when both children are constants. Compare two compilations in a Python session started from this chapter's `examples` directory:

```python
from expression_compiler import compile_expression

plain = compile_expression("x + 3 * 4", {"x": "int"}, optimize=False)
folded = compile_expression("x + 3 * 4", {"x": "int"})
assert len(plain.instructions) == 5
assert folded.instructions == (("load", "x"), ("const", 12), ("+", None))
assert plain.run({"x": 5}) == folded.run({"x": 5}) == 17
```

The instruction list is a small stack IR: push or load operands, then apply an operation to the top two stack values. It is not LLVM IR or a complete JVM bytecode format. The tests compare direct AST evaluation, unoptimized instructions and folded instructions over a finite input domain; agreement supports these implemented transformations without proving all possible compiler implementations correct.

Real semantics make apparently obvious rewrites conditional. Replacing `f() * 0` by zero can erase an observable effect or required exception. Reassociating floating-point addition can change rounding. LLVM integer flags such as `nsw` carry overflow-related promises; they are not interchangeable with the lab's arbitrary-precision integers. Revisit [[memory-model-fundamentals]] when reasoning about aliasing or lifetime assumptions that let native optimizers eliminate work.

Optimization also has several objectives: execution time, code size, memory use, compilation time and debuggability can conflict. Clang documents that `-O3` enables transformations that may take longer or generate larger code. Whether it improves a particular workload requires measurement; neither “higher is always faster” nor a fixed universal percentage between `-O2` and `-O3` follows from the option name.

## Code generation, assembly and linking solve different problems

A native backend selects target operations, allocates registers and schedules instructions under the target's constraints. A multiply-and-add may use separate instructions or a combined instruction. A shift is not automatically faster than multiplication on every processor, and an illustrative ARM instruction must actually accept its written operands. Inspect generated code before treating a sketch as an executable instruction sequence.

Register allocation concerns overlapping live values, register classes, calling conventions and reserved resources. A hundred temporaries do not automatically mean a hundred values live simultaneously or a fixed number of stack spills. Graph coloring provides an important model, while actual allocators use several strategies and heuristics. Different optimization problems require their own complexity analysis; a single NP-hard label does not explain the whole compiler.

An assembler encodes instructions and emits sections, symbols and relocations. An object can contain a reference to a function whose definition will be supplied later. The linker combines objects and libraries, resolves required symbols and arranges the resulting image. The operating-system loader and language runtime then establish what is needed to execute it. Successful parsing is therefore much earlier than successful execution.

The native lab keeps `score` and its caller in separate translation units. The caller compiles into an object even though its `score` reference is unresolved. Linking that object alone fails with the expected undefined symbol; linking it with `score.o` succeeds. This distinguishes a declaration sufficient for compilation from a definition required for the final link.

## Follow the stages with real tools

The retained [C source](examples/score.c) contains a macro multiplier and two functions, with declarations in the shared [header](examples/score.h). The [caller](examples/score_main.c) uses bounded inputs so this demonstration does not depend on signed-overflow behavior. With Clang installed, these commands expose successive artifacts; run them in an owned scratch directory using absolute source paths or copied local sources:

```bash
clang -E -P score.c -o score.i
clang -Xclang -ast-dump -fsyntax-only score.c
clang -O0 -S -emit-llvm score.c -o score-O0.ll
clang -O2 -S -emit-llvm score.c -o score-O2.ll
clang -O2 -S score.c -o score.s
clang -O2 -c score.c -o score.o
clang -O2 -c score_main.c -o main.o
clang main.o score.o -o scores
./scores
```

The inspected artifacts answer concrete questions: did preprocessing replace `MULTIPLIER` with 3, did the AST retain expression nodes, did an LLVM module appear, did assembly define the exported function, and did the caller object retain its unresolved reference? The final output is `-3:-2`, `0:7`, `5:22` and `constant:14`, one result per line.

The constant-only function already returns 14 in LLVM emitted at `-O0`. “No optimization” is not a promise that a frontend preserves every source arithmetic operation as a runtime instruction. Use the artifacts to establish what this compiler emitted rather than assuming every difference belongs to an explicit optimization pass.

The recorded native run uses Apple Clang 21.0.0 on ARM64 macOS 26.6.2. Retrieved upstream LLVM documentation identifies a newer development branch; it supplies the documented contracts used here, while the retained artifacts establish what the installed compiler actually accepts and emits.

For a reproducible local check, run the following from this chapter's directory. Python model tests need only Python 3; the native runner uses the tested macOS/Xcode command-line tools and obtains an SDK path explicitly for its own compiler invocations.

```bash
python3 -m unittest discover -s examples -p test_expression_compiler.py -v
python3 examples/check_clang_pipeline.py
```

## Kotlin shares architecture without erasing target contracts

The [K2 migration guide](https://kotlinlang.org/docs/k2-compiler-migration-guide.html) identifies the new frontend as the default from Kotlin 2.0.0 and describes improved semantic information, call resolution and type inference. Its published speed measurements concern particular projects and versions. They are evidence of those measurements, not a guarantee that every build becomes twice as fast.

A useful route is source and frontend analysis, resolved frontend information, backend IR and target-specific lowering. Kotlin's frontend representation and backend IR are not names for LLVM's SSA instruction language. Kotlin/Native uses an LLVM-based backend, as the [Native overview](https://kotlinlang.org/docs/native-overview.html) explains. The JVM route produces class files; Android tooling subsequently produces DEX for ART. JS and Wasm target other execution environments.

Shared IR can reduce duplication across languages and targets. The familiar comparison between M×N direct translators and M+N frontend/backend components is an architectural motivation under a shared interface, not a theorem about total engineering effort. ABIs, exceptions, debug information, runtime services, target features and language-specific rules still need implementations. Chris Lattner and Vikram Adve's [2004 LLVM paper abstract and publication record](https://llvm.org/pubs/2004-01-30-CGO-LLVM.html) explain the framework's original design goals; current behavior comes from current documentation.

The [Multiplatform project guide](https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html) explains that common code contributes to platform-specific binaries and must respect the available common APIs. `commonMain` does not imply exactly one physical frontend pass reused by every target build. A failure affecting Native alone may involve target-visible declarations, platform dependencies, interop, frontend checks, lowering, linking or packaging. Inspect the failing task and diagnostic before blaming the backend.

Build behavior is also part of the explanation. Kotlin's [compilation and caches guide](https://kotlinlang.org/docs/gradle-compilation-and-caches.html) describes incremental compilation and JVM classpath snapshots, while the [compiler reference](https://kotlinlang.org/docs/compiler-reference.html) documents options and target settings. A cache hit, an incremental rebuild and a clean compilation measure different work. Record compiler, plugins, targets, inputs and relevant flags when comparing them.

Finally, Kotlin `inline` has language-level consequences for eligible functions and lambda parameters, including reified type parameters and permitted non-local control flow. The [inline-functions guide](https://kotlinlang.org/docs/inline-functions.html) explains `noinline` and restrictions. `@Suppress("NOTHING_TO_INLINE")` suppresses a warning; it is not a guarantee about the final machine instruction layout. C++ `inline` and optimizer decisions require their own language and toolchain contracts.

## Diagnose the failed boundary, then continue deeper

| Observation | First evidence to inspect | Why the distinction helps |
|---|---|---|
| Unsupported character | Source spelling and lexical diagnostic | The parser may never receive a valid token stream. |
| Missing operand or delimiter | Nearby tokens and syntax location | Valid tokens can form an invalid construct. |
| Unknown name or incompatible operands | Declarations, scope, types and target API surface | Parsing does not resolve the intended operation. |
| Object exists but final build fails | Link command, symbols and required libraries | Compilation can succeed with unresolved external references. |
| Build succeeds but result is wrong | Program specification, runtime inputs and tests | Acceptance does not prove intended behavior. |
| One target or build mode fails | Exact task, compiler/plugin versions, dependencies and flags | Shared source does not erase platform or cache differences. |

For practice, change `2 + 3 * 4` to `(2 + 3) * 4` and predict both trees and results before running the lab. Then try `true + 1` and `missing * 0`: explain why both reach semantic analysis but fail there for different reasons. Finally, remove `score.o` from the link and explain why recompiling `main.o` does not supply the absent definition.

Read [[bytecode-virtual-machines]] for the execution model of a bytecode target, [[native-compilation-llvm]] for native lowering and linking, and [[interpretation-jit]] for compilation during execution. Andrew W. Appel's [Modern Compiler Implementation](https://www.cs.princeton.edu/~appel/modern/) provides a systematic textbook route; LLVM's [Kaleidoscope tutorial](https://llvm.org/docs/tutorial/MyFirstLanguageFrontend/index.html) develops a small frontend into LLVM-based execution. These are learning paths with different purposes, rather than a claim that every linked book has been read in full.

The [chapter evidence record](../../../900-system/_audits/compilation-pipeline-checks-2026-10-30.json) records exact test, source, visual and toolchain coverage. The small language intentionally omits statements, calls, effects, mutable memory and general control-flow optimization; the separate LLVM fixture supplies one concrete SSA join.
