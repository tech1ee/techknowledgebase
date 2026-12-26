---
title: "FFI: Calls, Ownership and Errors Across Language Boundaries"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
reading_time: 28
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[abi-calling-conventions]]"
  - "[[memory-model-fundamentals]]"
  - "[[bridges-bindings-overview]]"
  - "[[memory-layout-marshalling]]"
prerequisites:
  - "[[abi-calling-conventions]]"
  - "[[memory-model-fundamentals]]"
  - "[[memory-safety-ownership]]"
  - "[[compilation-pipeline]]"
---

# FFI: Calls, Ownership and Errors Across Language Boundaries

A C library can return the right address and still leave its caller with the wrong lifetime. A callback can have the right machine signature while pointing to a function object that its language runtime has already collected. An exception can be meaningful in one language but have no defined route through the other language's stack frames. These failures occur after the basic calling convention has been understood.

A **foreign function interface**, or FFI, lets code invoke functions and exchange data across a language boundary. Its binding must connect the machine contract from [[abi-calling-conventions]] with the runtimes' rules for representation, lifetime, threads and failure. A binding generator can derive declarations from headers; it usually cannot derive whether a function retains a pointer or which event proves that callbacks have finished. Those obligations belong in the API contract and the wrapper design.

Start with [[memory-safety-ownership]] and the ABI chapter. Here we follow one concrete boundary from loading a library to releasing its last resource, then compare JNI, Java FFM, .NET, Kotlin/Native and Apple interoperability. [[memory-layout-marshalling]] supplies the next level of detail about strings, arrays and records.

## Separate the mechanisms before choosing one

A **binding** exposes an API in the caller's language. A **marshaller** adapts representations, sometimes by copying or allocating storage. A foreign-call engine arranges the actual call according to a target signature. These responsibilities can be generated, handwritten or combined, and symbol resolution can happen at link time or runtime. JNI itself supports both named native entry points and explicit method registration; calling it simply “static FFI” hides that distinction.

| Mechanism | Main boundary | What still requires an explicit contract |
|---|---|---|
| Python `ctypes`, or an engine using `libffi` | Runtime-described calls to native functions | Correct signatures, ownership, callback lifetime and threading |
| JNI | JVM objects and native code through the JNI function table | Reference scopes, thread attachment, exception state and data borrows |
| Java Foreign Function and Memory API | Java downcalls, upcalls and memory segments | Accurate layouts, native pointer validity and callback/arena lifetime |
| .NET P/Invoke | Managed declarations mapped to native entry points | Marshalling settings, resource release and callback retention |
| Kotlin/Native `cinterop` | Generated Kotlin declarations for supported C/Objective-C APIs | Platform library linkage, scoped storage, retained contexts and errors |
| Swift C/Objective-C imports | Compiler-generated imports and runtime bridging | Supported types, ownership annotations and the target's ABI |

The [libffi project](https://sourceware.org/libffi/) implements low-level calling-convention machinery; it does not supply the meaning of a library's returned pointer. Conversely, an interface description can document ownership while relying on another tool for machine-level invocation. RPC systems such as gRPC serialize messages across a service boundary, potentially into another process. They connect languages too, but have different addressing, failure and deployment models from an in-process FFI. See [[architecture-distributed-systems]] for the service boundary.

A native library inside a process normally shares its address space and privileges. A bounds-checked managed wrapper can prevent some invalid operations through that wrapper; it cannot turn arbitrary native code into a sandbox. A separate worker process can provide a stronger fault boundary, with communication and deployment costs of its own.

## Design the ownership contract before the wrapper

Consider [the lab's opaque byte owner](examples/ffi_lifetime.h). Creation copies an explicit number of bytes into library-owned storage. The data accessor borrows a view until destruction, and only the matching library destroy function releases that allocation. No Python object layout or C allocator structure crosses the public API.

```c
struct FfiBytes;
struct FfiBytes *ffi_bytes_create(const uint8_t *data, size_t n);
const uint8_t *ffi_bytes_data(const struct FfiBytes *owner);
size_t ffi_bytes_size(const struct FfiBytes *owner);
void ffi_bytes_destroy(struct FfiBytes *owner);
```

This declaration excerpt needs `<stdint.h>` and `<stddef.h>`; the linked header is complete. The accompanying contract says that null input is accepted only when `n == 0`, a successful creation owns a copy, and the accessor never transfers ownership. The empty owner is a valid object with length zero and a null data view. This distinguishes an empty result from failure to create an owner.

```mermaid
flowchart LR
  M["Managed input bytes"] -->|"create copies n bytes"| O["Library-owned allocation"]
  O -->|"data accessor borrows"| V["View valid before destroy"]
  V -->|"copy explicit length"| S["Independent managed snapshot"]
  O --> D["Matching destroy function"]
  D --> I["Owner and borrowed view invalid"]
  S --> R["Snapshot remains valid"]
```

The wrapper uses `try/finally` to destroy the owner even if conversion fails. If it needs data after destruction, it creates its own copy first. Returning a borrowed pointer and freeing its owner immediately afterwards would violate the contract even if a small test still printed the expected bytes. The lab verifies copying by changing the original input while the owner remains alive; it then reads only the independent managed snapshot after release.

“Who allocated it?” is a useful question, but the actionable rule is **use the release operation specified by this API**. A library may require its own destructor, reference decrement, arena close or thread-bound release; calling the host's `free` on an arbitrary returned pointer is unjustified. Likewise, a managed collector reclaiming a wrapper does not necessarily release the external resource promptly. [[reference-counting-arc]] and [[garbage-collection-explained]] explain why memory reachability and timely resource cleanup are separate concerns.

A JNI global reference illustrates the distinction. It keeps a Java object reachable through a JNI handle until that reference is deleted. It does **not** pin the object's physical address. A borrowed array buffer or a critical access operation has a different contract. Code must use the appropriate access function and paired release, obeying restrictions on critical regions rather than treating an object handle as a raw data pointer. [JNI reference design](https://docs.oracle.com/en/java/javase/27/docs/specs/jni/design.html) and [JNI access functions](https://docs.oracle.com/en/java/javase/27/docs/specs/jni/functions.html) define those obligations.

## Bytes and strings need an encoding as well as a pointer

A `char *` declaration does not tell you whether the bytes encode UTF-8, a platform code page, arbitrary binary data or a sentinel-terminated protocol. Nor does it supply a trustworthy length. Passing a pointer and a length can preserve embedded zero bytes, but only if both sides interpret that length in the same units and respect the allocation's bounds.

The lab uses `A`, an embedded zero and the emoji U+1F600. Its standard UTF-8 encoding occupies six bytes: one for `A`, one for zero and four for the emoji. A zero-terminated string operation would stop after `A`. `ctypes.string_at(pointer, length)` copies all six because it uses the declared byte length; setting a binary-returning function's result to `c_char_p` would instead invite zero-terminated conversion. The [Python `ctypes` guide](https://docs.python.org/3/library/ctypes.html) describes these pointer and conversion distinctions.

JNI adds a particularly useful counterexample: `GetStringUTFChars` uses **modified UTF-8**, not standard UTF-8. It encodes zero with two bytes and represents supplementary characters through the Java string's surrogate code units. The same test string has four UTF-16 code units, six standard UTF-8 bytes and nine modified UTF-8 bytes. Its emoji alone occupies six modified UTF-8 bytes. These are three different measurements of one string, not conflicting results.

The JNI fixture copies that modified encoding into a Java byte array and checks its actual bytes. It uses Java 17's `GetStringUTFLength` only after enforcing a small input bound. Current JNI documentation deprecates that length function because its `jsize` result cannot represent every possible modified UTF-8 length; `GetStringUTFLengthAsLong` is available since JDK 24. Choosing an encoding does not remove integer-capacity checks. [JNI type encoding](https://docs.oracle.com/en/java/javase/27/docs/specs/jni/types.html) and [current string functions](https://docs.oracle.com/en/java/javase/27/docs/specs/jni/functions.html) explain the representations and version boundary.

## A callback reverses the lifetime problem

A foreign callback is a callable entry point that native code can invoke. The runtime may need a trampoline and a managed function object behind that entry point. Keeping only its numeric address is insufficient if native code can call it after the managed object becomes unreachable.

Our C visitor is synchronous: it calls a callback for values from zero up to `count - 1`, stops at its first nonzero status, and retains neither callback nor context after returning. The Python wrapper keeps the `CFUNCTYPE` object strongly referenced throughout that call. Its opaque context points to owned, correctly typed storage. A different API that registers a callback for future use would require a longer-lived owner. Python explicitly warns that it does not automatically retain these callback objects for native code. [The callback section](https://docs.python.org/3/library/ctypes.html) also describes callbacks from foreign-created threads.

On conventional GIL-enabled CPython, `CDLL` calls release the GIL while native code runs. The GIL therefore does not automatically serialize a library's internal mutable state. Its documented thread-safety and synchronization rules still apply; the fixture's native allocation counter is explicitly single-threaded. Python callbacks from foreign-created threads can also receive temporary Python thread state, so `threading.local` persistence cannot be assumed across deliveries. The [ctypes threading guidance](https://docs.python.org/3/library/ctypes.html) states these boundaries.

An application exception should be translated according to the boundary protocol. In the fixture, a Python callback catches its `ValueError`, stores the exception and returns status 17. C stops immediately; Python raises the retained exception after the foreign call has returned. This gives each side a valid return path and makes the stop condition testable. It avoids relying on an exception to unwind through a stack whose foreign frames have no such contract.

This complete Python client exercises that pattern against the fixture library. The runner builds its own temporary library; to use this client separately, build `ffi_lifetime.c` as a native shared library and pass its absolute path as the argument.

```python
import ctypes as C
import sys
lib = C.CDLL(sys.argv[1])
Visit = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_uint32)
lib.ffi_visit.argtypes = [C.c_uint32, Visit, C.c_void_p]
lib.ffi_visit.restype = C.c_int
seen, errors = [], []
@Visit
def callback(_context, value):
    try:
        seen.append(value)
        if value == 2:
            raise ValueError("refused value 2")
        return 0
    except Exception as error:
        errors.append(error)
        return 17
status = lib.ffi_visit(5, callback, None)
assert status == 17 and seen == [0, 1, 2]
assert len(errors) == 1 and isinstance(errors[0], ValueError)
try:
    raise errors[0]
except ValueError as error:
    assert str(error) == "refused value 2"
print("Callback failure crossed as a status, then became a Python exception")
```

Some language combinations explicitly support cross-boundary unwinding. Rust, for example, distinguishes `extern "C"` from `extern "C-unwind"`; the permitted unwind path must match the foreign side, while `panic=abort` still terminates rather than unwinding. These are additional ABI and runtime guarantees, not consequences of using a C-shaped declaration. The [Rust Nomicon FFI chapter](https://doc.rust-lang.org/nomicon/ffi.html) states the supported distinctions. The Python and JNI fixtures use explicit error translation instead of testing foreign unwinding.

For an asynchronous registration, design shutdown as its own protocol. First stop new callback delivery, then establish that every in-flight callback has finished, and only then release the callback, context and library. An `unregister` function proves this only if its documented semantics include the required quiescence. Cancellation requested by the caller does not by itself establish that native code has stopped using a pointer.

```mermaid
sequenceDiagram
  participant M as Managed owner
  participant N as Native registration
  participant C as In-flight callback
  M->>N: Request delivery stop
  N-->>M: No new delivery under contract
  M->>N: Wait for in-flight callbacks
  C-->>N: Last callback returns
  N-->>M: Quiescence established
  M->>M: Release callback and context
  M->>M: Release library or owner
```

This diagram describes a required contract for a retained asynchronous callback; the runnable visitor implements the simpler synchronous case. [[async-models-overview]] supplies the cancellation and completion concepts, while [[processes-threads-fundamentals]] explains why a callback's execution context cannot be inferred from the registering thread.

## JNI: references, threads and pending exceptions

JNI native entry points receive a `JNIEnv *` and either the receiver or the declaring class. The environment supplies the JNI function table and is valid for the current thread. A `JavaVM *` can be used to obtain an environment for another attached thread; a caller's `JNIEnv *` must not be passed to an arbitrary worker. Native-created threads attach before using JNI and detach when their work is finished. [JNI interface-pointer design](https://docs.oracle.com/en/java/javase/27/docs/specs/jni/design.html) defines the thread restriction.

Local references are normally scoped to a native invocation and its thread. An attached native worker needs deliberate local-reference management as it continues running; do not assume every loop iteration creates a fresh managed-to-native frame. Global references last until explicit deletion. Weak global references do not keep the referent alive; promote one to a usable strong/local reference and check the result before accessing the object. These are runtime handles, not stable heap addresses.

The [complete JNI fixture](examples/ffi_jni.c) demonstrates both directions. `javac -h` generates its native declarations. A synchronous native visitor calls Java's `onValue` and checks `ExceptionCheck` after each invocation. If Java throws, the visitor returns with that exception pending, and the Java caller receives it. It performs no unrelated JNI work while leaving the pending exception active. Every successful string acquisition has a paired release, including allocation-failure paths.

A second entry point creates an owned native worker. It creates a global reference to the callback before starting the thread, attaches the worker, calls Java with the worker's environment, and detaches before exit. The caller joins the worker and deletes the global reference. If Java throws on the worker, the fixture captures and clears that thread's exception, promotes the throwable to a global reference, and delivers it on the caller after joining. It then deletes the throwable reference. Exception state belongs to a thread; it does not automatically jump from one environment to another.

The Java client verifies the callback's thread identity, success result, invocation count, exception delivery and recovery on a later call. Volatile fields make the fixture's shared Java state explicit. The runner enables `-Xcheck:jni` and rejects diagnostic output, but these tests do not prove every possible JNI misuse is detectable. [Android's JNI guidance](https://developer.android.com/training/articles/perf-jni) provides further reference, thread and exception patterns; Android-specific annotations and execution behavior are not inferred from a desktop JVM test.

Caching method IDs can avoid repeated lookup, but it creates a lifetime design problem rather than merely a performance shortcut. Keep the required declaring class reachable, account for class loaders, and release any owned global references at a defined shutdown point. A global `jclass` cache without cleanup or synchronization is incomplete. The lab resolves an ID for each operation and retains the callback during its worker call; it does not demonstrate a process-wide cache.

## Current API choices and their different guarantees

Java's FFM API finalized in **JDK 22** under [JEP 454](https://openjdk.org/jeps/454). Downcalls invoke native functions, upcalls expose Java code as function pointers, and memory segments/arenas describe access and lifetime. A confined arena restricts access to its owner thread; a shared arena supports multiple threads. Closing a closeable arena invalidates its segments. None of this makes a misdeclared foreign signature or a native function's out-of-bounds write safe. Retained native pointers and upcall stubs must remain within their actual arena lifetime. [Arenas](https://docs.oracle.com/en/java/javase/27/core/memory-segments-and-arenas.html) and [upcalls](https://docs.oracle.com/en/java/javase/27/core/upcalls-passing-java-code-function-pointer-foreign-function.html) describe the current model.

FFM offers another route to foreign functions; JNI remains relevant for existing libraries and JVM-object operations. The current native-access policy is a deployment concern for both. [JEP 472](https://openjdk.org/jeps/472) introduced JNI warnings in JDK 24, and the [JDK 27 launcher manual](https://docs.oracle.com/en/java/javase/27/docs/specs/man/java.html) still documents `warn` as the default and `deny` as a future default. Configure native access for the intended modules and test restrictive settings; do not mistake the fixture's installed Java 17 behavior for that policy.

For .NET 7 and later, Microsoft's [interop guidance](https://learn.microsoft.com/en-us/dotnet/standard/native-interop/best-practices) recommends `LibraryImport` where supported, while retaining `DllImport` for appropriate cases. [Source-generated P/Invoke](https://learn.microsoft.com/en-us/dotnet/standard/native-interop/pinvoke-source-generation) generates marshalling code at build time and has defined supported shapes and limitations. Specify entry points, string encoding, boolean representation and error handling deliberately. A C `bool`, Windows `BOOL` and managed `bool` cannot be treated as one universal representation.

A [SafeHandle](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.interopservices.safehandle) wrapper can centralize an unmanaged handle's release and protect its use during managed interop. Its release implementation must still call the library's correct operation, and callers should dispose resources at the appropriate time. A native callback retained beyond a call needs a separately retained delegate or other supported callback mechanism and an explicit stop/drain protocol. These .NET contracts are source-checked here; no .NET engine is installed or executed in this lab.

Kotlin/Native's [`cinterop`](https://kotlinlang.org/docs/native-c-interop.html) generates supported declarations from headers under a target-specific [definition file](https://kotlinlang.org/docs/native-definition-file.html). `memScoped` allocates scope-bound native storage; returning one of its raw pointers does not extend that storage's lifetime. `usePinned` provides a bounded pinning interval for supported managed buffers. `staticCFunction` requires a non-capturing function, so APIs with a `void *` user-data slot commonly pair it with a `StableRef`. Dispose that reference only after native code has stopped using the context. The collector cannot infer the lifetime of an untracked retained C pointer.

Objective-C introduces another runtime protocol: a selector identifies a message, and runtime lookup selects an implementation. The compiler arranges the call with the correct signature; the simplified `objc_msgSend(receiver, selector, ...)` notation is not permission to cast every message to one generic function type. Apple's [archived messaging explanation](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtHowMessagingWorks.html) describes lookup conceptually, not every modern cache optimization. Kotlin's [Objective-C interoperability](https://kotlinlang.org/docs/native-objc-interop.html) supports a defined export/import surface, and [Swift export remains Alpha](https://kotlinlang.org/docs/native-swift-export.html). Neither route promises arbitrary bidirectional access to every Swift-only type.

## Measure the boundary without inventing a nanosecond constant

Foreign calls can involve dispatch, runtime transitions, argument conversion, copying, allocation and synchronization. Which costs occur depends on the API, runtime, compiler, target and data. A trivial arithmetic call is a poor reason to introduce a native library unless another requirement justifies it. A large batch can amortize repeated transitions, but may increase latency, memory pressure or the interval before cancellation is observed.

Model the work first: how many calls occur, how many bytes cross or are copied, which allocations remain live, and which thread waits for completion? Then benchmark the actual wrapper and useful end-to-end operation, including warmup and failures where relevant. Do not assume that two calls with the same native function name have the same marshalling path. [[interpretation-jit]] explains runtime warmup; [[cpu-architecture-basics]] separates an instruction-level model from measured system performance. The lab checks contracts and reports no speedup.

## Reproduce the lifetime and JNI examples

From this chapter's `examples` directory, run `python3 check_ffi_contracts.py`. It requires macOS ARM64, Xcode tools, Python and the installed Java 17 JDK. It compiles owned libraries and generated JNI headers in a temporary directory, runs both clients in child processes, waits for their completion and removes the artifacts. No shared VM, service or downloaded package is used.

The [Python client](examples/ffi_ctypes.py) checks explicit byte length, embedded zero, a native input copy, a managed output snapshot, empty versus failed creation, paired destruction, context round trips, ordered callbacks and exception-to-status conversion. The [Java client](examples/FfiJniLab.java) checks actual modified UTF-8 bytes, JNI callback threading, global-reference lifetime, pending exceptions and safe input refusals. The complete Python example above runs independently as a repeat of the callback contract. The [retained evidence](../../../900-system/_audits/ffi-checks-2026-10-30.json) distinguishes native checks, documentation-only APIs, source hashes and visual inspection.

Before adapting a binding, answer four connected questions: what exactly crosses, who owns it, where can the call run, and how does failure return? For a retained callback, add the event that proves its last invocation has finished. If that event is absent from the API, a wrapper cannot safely invent it. Continue with [[memory-layout-marshalling]] to examine field layout, bounds and encoding, then [[bridges-bindings-overview]] to compare generated interfaces and adapter design.
