---
title: "Android Runtime (ART): DEX execution, compilation, profiles, and memory"
created: 2026-02-19
modified: 2026-11-06
type: deep-dive
area: android
confidence: high
tags:
  - topic/android
  - topic/art
  - topic/runtime
  - topic/internals
  - type/deep-dive
  - level/advanced
related:
  - "[[android-boot-process]]"
  - "[[android-app-startup-performance]]"
  - "[[android-process-memory]]"
  - "[[android-compilation-pipeline]]"
  - "[[android-architecture]]"
  - "[[android-kernel-extensions]]"
  - "[[jvm-basics-history]]"
  - "[[jvm-gc-tuning]]"
  - "[[jvm-memory-model]]"
  - "[[jvm-virtual-machine-concept]]"
cs-foundations: [virtual-machine, compiler-design, garbage-collection, class-loading, bytecode-interpretation, jit-compilation, aot-compilation, profile-guided-optimization]
prerequisites:
  - "[[android-architecture]]"
  - "[[android-compilation-pipeline]]"
  - "[[jvm-basics-history]]"
reading_time: 32
difficulty: 8
---

# Android Runtime (ART): DEX execution, compilation, profiles, and memory

You ship an Android app, open it on a new device, then notice that the first visit to a catalog screen feels slower than later visits. Is the Kotlin being compiled when the screen opens? Is ART interpreting every method in a debug build? Would a Baseline Profile make a slow network request faster? The right answer depends on which code path ran, which profiles and compiled artifacts were available, the app and OS version, and what the trace actually shows.

This chapter explains the runtime boundary behind those questions. It connects the build pipeline to DEX, explains how interpretation, just-in-time (JIT), and ahead-of-time (AOT) execution coexist, distinguishes developer Baseline Profiles from Startup Profiles and Cloud Profiles, and gives a careful model of garbage collection and class loading. The goal is to make evidence-based performance and debugging decisions, not memorize one compilation schedule that supposedly applies to every phone.

> **Short answer:** ART is the managed runtime used by Android apps and some system services. It executes DEX bytecode and may interpret or compile methods according to profiles and platform policy. The mix of modes and stored artifacts is version-, device-, install-, and profile-dependent. [Android's ART documentation](https://source.android.com/docs/core/runtime) describes the runtime contract and its evolution.

## The boundary to keep in mind

Android development contains two related but distinct pipelines:

1. **Build time:** Kotlin and Java sources are compiled and transformed into DEX code and packaged. R8 may shrink, optimize, and obfuscate the program. This is the subject of [[android-compilation-pipeline]].
2. **Install and runtime:** The Android platform verifies, interprets, profiles, and may compile DEX code for a particular device. ART and its compilation service manage this work. The installed artifacts and chosen work can change with platform policy, available profiles, updates, and later usage.

```mermaid
flowchart LR
    Source[Kotlin and Java source]
    Build[Compiler, D8, and optional R8]
    Dex[DEX files in the app package]
    Install[Install and platform verification]
    Runtime[ART: interpret, profile, JIT, or use AOT code]
    Local[Local runtime profile]
    Background[Policy-driven background compilation]
    Source --> Build --> Dex --> Install --> Runtime
    Runtime -->|records observed methods| Local
    Baseline[Packaged Baseline Profile] -->|may guide| Background
    Local --> Background
    Background -->|compiled artifacts, when selected| Runtime
```

The diagram is a conceptual route, not a promise that every install runs the same compiler or that all methods become native code. Android's configuration documentation describes compiler filters and platform defaults that differ by Android release and build. ART's implementation also evolves; files such as `.odex`, `.vdex`, and optional `.art` images are runtime artifacts, not application-facing file formats that tools should assume remain stable. See [ART configuration](https://source.android.com/docs/core/runtime/configure).

### What ART is—and is not

ART is an Android managed runtime that loads and executes DEX bytecode. It supplies runtime services such as class loading, managed memory, garbage collection, debugging support, and execution through interpretation or compiled code. It is closely related to Java and Kotlin application development, but ART is not the Java HotSpot VM and does not simply execute JVM `.class` files as-is. The Android build pipeline converts and packages application code for the Android runtime.

Dalvik was the earlier Android runtime. ART became Android's default runtime with Android 5.0; the [Android Lollipop release documentation](https://developer.android.com/about/versions/lollipop) describes that platform transition. The important present-day lesson is not a simplistic sequence such as “first all AOT, then all JIT”: starting with Android 7, Android documents a hybrid that can combine interpretation, JIT, and profile-guided AOT. Platform releases may change the policy and implementation. ART and the managed core libraries are also delivered in the ART APEX module on supported system configurations; module packaging does not mean every device receives identical update timing or capabilities. See [ART and Dalvik](https://source.android.com/docs/core/runtime) and the [ART module description](https://source.android.com/docs/core/ota/modular-system/art).

## DEX: the code ART actually consumes

DEX is a compact executable format for Android. Its instruction model uses registers, unlike the operand-stack model familiar from JVM bytecode. This is a format distinction, not evidence that one runtime is universally faster. Instruction count, encoding size, dispatch cost, compiler optimizations, device CPU, and workload all matter; a single comparison percentage cannot predict an app's performance.

A DEX file contains a header and indexed sections for strings, types, prototypes, fields, methods, class definitions, and data. Classes refer to those tables by indexes. Method bodies are represented as code items containing register counts, input/output information, instructions, and optional exception/debug information. The [DEX format specification](https://source.android.com/docs/core/runtime/dex-format) describes the on-disk structure and versioned format details.

Here is a small smali-style illustration of register-based arithmetic. It describes the shape of an instruction, not the exact output that a Kotlin compiler must produce:

```smali
.method public static add(II)I
    .registers 3
    add-int v0, v1, v2
    return v0
.end method
```

The two integer inputs occupy registers `v1` and `v2`; `v0` receives the result. Actual register allocation, instruction selection, and method layout belong to the compiler and DEX version. When inspecting a real app, use the packaged DEX and toolchain that produced it rather than treating this sketch as a compiler guarantee.

### The 64K reference limit

A single DEX file has a 16-bit index space for method references, which yields the familiar 65,536-reference limit. This is a **per-DEX reference-table constraint**, not a limit of 65,536 source functions across an entire Android application. Modern build tools can split code into multiple DEX files; minification and shrinking can reduce references, and Android's multidex behavior depends on the device API level and app configuration. The [Android multidex guide](https://developer.android.com/build/multidex) explains when extra configuration is required, including the legacy pre-Android-5 runtime path. Do not add multidex switches reflexively: first inspect the build configuration and the actual reference count.

### Keep runtime artifacts in perspective

A platform may store verification metadata, optimized code, or runtime images alongside app code. Their names, locations, layout, and generation rules have changed. The AOSP configuration guide explicitly documents version-dependent compiler filters and artifact files. Treat those details as implementation evidence for the named release—not as a stable app API, a portable cache format, or a reliable basis for manually editing device files.

## Three execution modes that can coexist

The words **interpreter**, **JIT**, and **AOT** describe ways of executing or preparing code. They are not three mutually exclusive “modes of the phone.” A process can execute methods with different histories and compilation states during the same session.

| Mode | What happens | Why it is useful | What it does not imply |
|---|---|---|---|
| Interpretation | ART executes DEX instructions without first producing native code for that method | Code can run before the platform has compiled it; useful for less-used paths | That the whole app is interpreted or that interpretation is always the bottleneck |
| JIT compilation | ART compiles selected code while the app runs and can save profile information | Adapts to code observed as hot on this device and in its workload | That all hot code is immediately compiled or retained in one fixed cache |
| AOT compilation | A compiler such as `dex2oat` prepares native code before a later execution | Repeated paths may avoid some runtime work; profile-guided choices can limit the set | That all methods are always compiled at install or that AOT is always faster overall |

Android's JIT documentation describes code profiling and the JIT's relationship with AOT. The AOSP runtime configuration page describes an Android 7-and-later hybrid, as well as release-dependent filters such as `verify`, `speed`, and `speed-profile`. Those names are configuration vocabulary; they are not promises that a production user device selected a specific filter for your package.

### A profile-guided lifecycle

One common conceptual cycle is:

1. The app is installed with DEX and may also include a developer-generated Baseline Profile. A store may provide a Cloud Profile for supported apps and devices.
2. ART uses the available profile and platform policy to decide what work to do. Some code may be interpreted; selected methods may be AOT-compiled.
3. As people use the app, ART can gather local profile information and JIT-compile code that becomes hot.
4. The platform may later perform profile-guided compilation in the background, when its current policy permits.
5. After later launches, more of the paths selected for compilation may be available as stored native code. Other methods may still be interpreted or JIT-compiled.

The exact timings and artifacts are not an app-level contract. A baseline profile can make selected paths available for install-time AOT, but it cannot force the OS to behave identically on every distribution channel, device, or release. A user journey not included in the profile does not receive that profile's selection benefit.

## Three kinds of profile—three different roles

“Profile” is often used as if every profile does the same thing. Separate the source of the profile from the optimization it influences.

### Baseline Profiles: the developer names important journeys

A Baseline Profile is generated from representative app or library interactions and packaged for ART to use. It lets an app author identify code paths such as launch, navigation to a frequently used screen, or a common editing flow. Android's current guide says ART can AOT-compile specified paths and describes performance improvements measured by many apps; that is not a guaranteed percentage for a particular app.

A measured improvement depends on whether the profile covers the relevant work, whether installation and distribution apply it, whether the original bottleneck is code execution, and how the benchmark controls device state. A profile cannot make a server respond faster or remove time spent waiting for an unrelated lock.

A current Macrobenchmark-based profile generator has this general shape (the exact imports, Gradle plugin, test module, and UI selectors come from the versioned [creation guide](https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile)):

```kotlin
@get:Rule
val baselineProfileRule = BaselineProfileRule()

@Test
fun startupAndCatalogJourney() = baselineProfileRule.collect(PACKAGE_NAME) {
    uiAutomator {
        startApp(PACKAGE_NAME)
        onElement { textAsString() == "CATALOG" }.click()
        pressBack()
    }
}
```

The scenario expresses a product journey. It is not an ART tuning switch, and the profile should be generated and benchmarked using the Android-supported tooling. The collection API can evolve, so copy a complete example that matches your Gradle and plugin versions rather than pasting this excerpt as a stand-alone test file.

### Startup Profiles: build-time DEX layout

A Startup Profile is related to, but distinct from, a Baseline Profile. Android's build tools use startup information to arrange DEX layout so that code needed early in startup can be placed and loaded more favorably. This affects build-time layout; it is not a second name for ART's runtime JIT profile. The creation guide documents Startup Profiles alongside Baseline Profiles and advises limiting the startup set to genuinely startup-critical journeys.

**Counterexample:** a screen that users reach only after signing in may be an important journey for a Baseline Profile without belonging in the app's initial-startup profile. Including every benchmark interaction in the startup set weakens the signal and can optimize the wrong layout.

### Cloud Profiles: aggregated usage, with availability constraints

Cloud Profiles are aggregated by Google Play from runtime profile information and may be delivered to devices for profile-guided compilation. They are not available immediately for every app update, every install source, or every device. The Android guide names support and scale constraints, including Android 9 (API level 28) or later and sufficient app usage. This makes them a useful additional source of profile information, not a prerequisite to correctness and not a guarantee that a brand-new app has a warm profile on its first launch.

### How the profile sources differ

The arrows indicate which tool consumes each signal. The profile categories are related, but they enter at different stages.

```mermaid
flowchart LR
    Journeys[Selected user journeys] --> Baseline[Baseline Profile]
    Journeys --> Startup[Startup Profile]
    Usage[Observed app usage] --> Cloud[Cloud Profile, if available]
    Runtime[App runs] --> Local[Local runtime profile]
    Baseline -->|may guide| AOT[ART AOT compilation]
    Cloud -->|may guide| AOT
    Local -->|later platform work| AOT
    Startup -->|build-time layout| DexLayout[DEX layout optimization]
    AOT --> Execute[Later execution]
    DexLayout --> Execute
```

This is a data-flow sketch, not a guarantee that all four profiles exist for every package.

### Measure the thing the profile is meant to change

Benchmark before and after using the same release-like build, device class, journey, and compilation state. Android's [Baseline Profile benchmarking guide](https://developer.android.com/topic/performance/baselineprofiles/measure-baselineprofile) uses Macrobenchmark and distinguishes compilation modes so a comparison is interpretable. For app startup, measure startup and first-frame behavior; for a scroll journey, measure frame timing during that journey. Report the distribution, device/API, build, profile state, and benchmark setup. One run on one device does not establish a universal improvement.

## Garbage collection: observe allocation pressure, not folklore

Managed code allocates objects in an ART-managed heap. The collector determines which objects remain reachable, reclaims unreachable storage, and may move objects depending on the active collector. The application can observe pauses, total collection time, allocation volume, and memory pressure; the runtime implementation can change across Android versions and build configurations.

ART documentation describes a mostly concurrent garbage-collection design and concurrent copying techniques. Current AOSP code contains implementation details such as a concurrent-copying collector and read barriers; those source details should be tied to the exact Android revision being investigated. Neither source establishes that every app sees a fixed two-millisecond pause or that there is one collector with identical settings on every Android device.

A **pause duration** is not the same measurement as the **total duration** of a collection. A mostly concurrent collection may run work alongside application threads while still requiring synchronization points. If a frame misses its deadline, GC might be one contributor, but allocations, lock contention, I/O, scheduling, class loading, and rendering can also contribute. Use a trace and frame timeline to establish overlap before assigning cause.

### Generations and copying, at the right level of detail

Generational collectors use the empirical tendency for many objects to become unreachable soon after allocation. A young-generation collection can focus effort on recently allocated objects; long-lived objects may be treated differently. Concurrent-copying collectors need barriers or other synchronization techniques so a moving object remains visible to application threads during relocation. These are runtime implementation strategies, not guarantees about the lifetime of every object or the pause time of a particular collection.

Do not infer that “Android 10+ always runs generational CC” from a historical implementation description. The ART collector, generational mode, and barrier implementation can depend on release and device. The current [AOSP concurrent-copying source](https://android.googlesource.com/platform/art/+/refs/heads/main/runtime/gc/collector/concurrent_copying.cc?format=TEXT) is useful for source-level study; pin a release tag or commit when making a device-specific explanation.

### A measured allocation example

This ordinary Java method creates text for a catalog. It gives a concrete user journey to include in a profile or benchmark; it does **not** claim that this method is slow or that ART will optimize it in a specific way.

```java
import java.util.List;

final class CatalogRenderer {
    static final class Item {
        final String name;
        final int quantity;

        Item(String name, int quantity) {
            this.name = name;
            this.quantity = quantity;
        }
    }

    static String render(List<Item> items) {
        StringBuilder text = new StringBuilder();
        for (Item item : items) {
            text.append(item.name).append(" × ").append(item.quantity).append('\n');
        }
        return text.toString();
    }

    public static void main(String[] args) {
        String result = render(List.of(new Item("Adapter", 2), new Item("Cable", 4)));
        System.out.print(result);
    }
}
```

Compile and run this portable example with a JDK 11-or-later command line: `javac --release 11 CatalogRenderer.java && java CatalogRenderer`. It prints two catalog rows. This validates the Java example's source-level behavior on the local JDK; it does **not** run ART or measure Android allocation and rendering. On a device, benchmark a representative screen flow before changing object reuse or collection strategy. Reusing mutable objects indiscriminately can make lifecycle and concurrency bugs harder to see, and allocation reduction is useful only when it addresses measured pressure.

## Class loading, verification, and initialization

ART loads classes from DEX through the app's class-loader graph. Android documents both [PathClassLoader](https://developer.android.com/reference/dalvik/system/PathClassLoader) and [DexClassLoader](https://developer.android.com/reference/dalvik/system/DexClassLoader). The former is used for app code on a path; the latter can load dynamically supplied DEX or JAR files. Class-loader identity matters: two classes with the same binary name but different defining loaders are different runtime types. The [JVM loading model](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-5.html) specifies that a class is identified by both its binary name and defining loader. Parent delegation and loader path are relevant when diagnosing duplicate classes, plugin boundaries, or a `ClassCastException` that appears to contradict matching names.

Verification checks properties of class-file/DEX code and its use of types and control flow. It is part of making code safe to execute under the runtime's rules, but its exact timing and cached metadata depend on toolchain and platform. Do not describe every app class as being fully re-verified from scratch on every launch.

Class initialization is another distinct operation. A call that loads and initializes a class may run its static initializer; that work can include I/O, lock acquisition, or large allocations if the program puts those effects there. For example, Java's `Class.forName(String)` initializes the named class, while an overload exposes a separate `initialize` argument; consult the [Java API contract](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/Class.html) when diagnosing that distinction. A class-loading call on the main thread is not automatically a jank bug. It becomes a concern when expensive initialization lands on a latency-sensitive path.

The [Android `DexClassLoader` reference](https://developer.android.com/reference/dalvik/system/DexClassLoader) is especially important for dynamic code: code-loading mechanisms expand the trust boundary. Only load code from sources your app is authorized to trust, preserve integrity, and understand platform policy. A class loader is not a sandbox for untrusted code.

## Practical workflow for runtime questions

When someone reports a slow launch, extra GC activity, or a missing class, work from observation to cause:

1. **Record the conditions.** Capture device model, Android build/API, app version, install source, build type, cold/warm process state, and the exact user journey.
2. **Separate phases.** Device boot, app process creation, class loading, application initialization, first frame, and later interaction are different intervals. A cold app launch does not repeat the full device boot sequence.
3. **Profile the relevant path.** Use Android Studio Profiler, Macrobenchmark, or a system trace according to the question. Preserve the trace and benchmark configuration so another person can reproduce the measurement.
4. **Inspect compilation and profile state.** Identify whether the build includes Baseline/Startup Profiles and whether the test distribution path installs them. Do not assume a debug/release speed ratio or infer execution mode from build type alone.
5. **Form and challenge a hypothesis.** For a GC hypothesis, check allocation and collection events against missed frames. For class-loading jank, find the initialization work and the thread that performed it. For a Baseline Profile claim, verify that the measured journey and code path are represented.
6. **Change one cause and repeat.** Keep device, app, workload, and benchmark mode comparable. Explain limitations alongside the result.

### Common misconceptions and the correction

| Misconception | Better explanation |
|---|---|
| “ART is just the JVM on Android.” | ART is Android's managed runtime for DEX; its execution, packaging, and platform integration differ from HotSpot and the JVM class-file pipeline. |
| “AOT is always faster than JIT.” | AOT can avoid compilation work at runtime, but code size, compilation cost, profiles, caches, and workload affect the result. Measure the target journey. |
| “A debug build is always interpreted.” | Execution policy depends on Android version, build configuration, installation and profile state. Inspect the actual setup. |
| “The first launch is always the slowest.” | Process state, profile availability, filesystem/cache state, background work, and the tested path can change which run is slower. |
| “GC caused the jank because a GC happened.” | Temporal overlap is not causation. Compare frame deadlines, pause, total GC time, allocation pressure, and other main-thread work. |
| “Baseline Profiles optimize everything.” | They select code paths represented in the profile; omitted journeys and non-code bottlenecks are outside that selection. |
| “Multidex means the app has a 64K total function limit.” | The reference limit is per DEX file; multidex packaging and platform support determine how code is split and loaded. |
| “A class loader isolates downloaded code.” | Class loading controls name resolution, not a security sandbox. Treat loaded code as executable with the app's authority. |

## Check your understanding

1. **A code path runs slowly on a fresh install but improves later.** Name at least three possible explanations and identify the measurements needed before attributing the change to JIT.
2. **A Baseline Profile exists in source control but the release benchmark shows no difference.** What installation/distribution and journey-coverage details would you inspect?
3. **A Startup Profile includes login and a deep settings route.** Why might that make the profile less useful for initial DEX layout than a smaller startup journey?
4. **A GC overlaps a missed frame.** Which event durations and thread activity would help distinguish a collector pause from the rest of the frame's work?
5. **Two `Plugin` classes have the same fully qualified name but a cast fails.** What class-loader evidence should you gather?
6. **An app declares more than 65,536 method references across its complete codebase.** Why does that not alone prove one DEX file exceeded its index space?

## Connections to neighboring topics

| Topic | Connects ART to |
|---|---|
| [[android-compilation-pipeline]] | Source compilation, D8/R8, packaging, and the DEX handed to the platform |
| [[android-app-startup-performance]] | Launch phases, Baseline Profiles, first-frame measurements, and benchmark design |
| [[android-process-memory]] | Process importance, heap behavior, and memory pressure observed outside the runtime |
| [[android-boot-process]] | System boot and the creation of the processes in which ART runs |
| [[android-activitythread-internals]] | App-process creation, lifecycle callbacks, and main-thread dispatch |
| [[android-kernel-extensions]] | Scheduling, memory reclamation, isolation, and kernel-facing behavior |
| [[jvm-gc-tuning]] | Shared managed-memory concepts and differences from Android's runtime implementation |
| [[jvm-virtual-machine-concept]] | The broader idea of a virtual machine without conflating ART and HotSpot |

## Sources and further reading

### Official Android and AOSP documentation

- [Android runtime and Dalvik](https://source.android.com/docs/core/runtime) — runtime role, DEX, historical behavior, and GC capabilities. The [Android Lollipop release documentation](https://developer.android.com/about/versions/lollipop) records ART becoming the default runtime.
- [Implement ART's JIT compiler](https://source.android.com/docs/core/runtime/jit-compiler) — profiling and the JIT/AOT relationship.
- [Configure ART](https://source.android.com/docs/core/runtime/configure) — compiler filters, profiles, and release-dependent platform configuration.
- [Dalvik executable format](https://source.android.com/docs/core/runtime/dex-format) — DEX tables, instructions, and versioned format.
- [ART module](https://source.android.com/docs/core/ota/modular-system/art) — ART APEX role and update boundary.
- [Baseline Profiles overview](https://developer.android.com/topic/performance/baselineprofiles/overview), [creation guide](https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile), and [benchmarking guide](https://developer.android.com/topic/performance/baselineprofiles/measure-baselineprofile) — developer, startup, and Cloud Profile distinctions and measurement.
- [Multidex](https://developer.android.com/build/multidex) — per-DEX method-reference limit and Android version behavior.
- Android [PathClassLoader](https://developer.android.com/reference/dalvik/system/PathClassLoader), [DexClassLoader](https://developer.android.com/reference/dalvik/system/DexClassLoader), the Java [Class API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/Class.html), and the [JVM class-loading specification](https://docs.oracle.com/javase/specs/jvms/se25/html/jvms-5.html) — loader contracts and type identity.

### Implementation evidence

- [AOSP concurrent-copying collector](https://android.googlesource.com/platform/art/+/refs/heads/main/runtime/gc/collector/concurrent_copying.cc?format=TEXT), [JIT implementation](https://android.googlesource.com/platform/art/+/refs/heads/main/runtime/jit/jit.cc?format=TEXT), and [DEX-to-ODEX compiler](https://android.googlesource.com/platform/art/+/refs/heads/main/dex2oat/dex2oat.cc?format=TEXT). These are moving source branches: use a release tag or commit hash when documenting a specific Android build. Implementation details do not supersede public API contracts.

## Continue through Android internals

If you want the system-level request path, read [[android-system-services]]. If your question concerns Activity creation or callback dispatch, continue to [[android-activitythread-internals]]. For install-time compilation and packaging, return to [[android-compilation-pipeline]]. For launch measurements, continue to [[android-app-startup-performance]].
