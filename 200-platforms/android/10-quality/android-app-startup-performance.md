---
title: "Android app startup: from launch intent to usable screen"
created: 2026-02-09
modified: 2026-11-06
type: deep-dive
status: published
area: android
aliases:
  - "Производительность запуска приложения: от Zygote до первого кадра"
tags:
  - topic/android
  - topic/performance
  - type/deep-dive
  - level/advanced
related:
  - "[[android-overview]]"
  - "[[android-compilation-pipeline]]"
  - "[[android-process-memory]]"
  - "[[android-view-rendering-pipeline]]"
  - "[[android-content-provider-internals]]"
  - "[[android-activity-lifecycle]]"
  - "[[android-handler-looper]]"
  - "[[android-performance-profiling]]"
  - "[[android-boot-process]]"
  - "[[android-activitythread-internals]]"
  - "[[android-art-runtime]]"
prerequisites:
  - "[[android-activity-lifecycle]]"
  - "[[android-process-memory]]"
  - "[[android-view-rendering-pipeline]]"
reading_time: 28
difficulty: 7
---

# Android app startup: from launch intent to usable screen

A launch is not one callback and it does not have one useful finish line. The system may need to create a process, the app must construct enough UI to draw a window, and the app may then need to load the content that makes that screen useful. Measuring only `Application.onCreate()` misses work both before and after it. Optimizing only the first frame can also make the number look better while leaving a blank, blocked, or misleading screen in front of the user.

This chapter follows the launch from the system's request to the first frame and the app-defined fully-drawn point. It gives you a measurement loop that separates startup states, locates work on the critical path, and tests one change at a time. It also explains what App Startup, Baseline Profiles, Startup Profiles, Macrobenchmark, Perfetto, R8, StrictMode, and the SplashScreen API can—and cannot—do for launch performance.

## The useful mental model: a measured interval around a dependency graph

A cold launch may involve process creation, runtime and class initialization, provider initializers, `Application` setup, Activity creation, view composition, layout, drawing, and system presentation. These operations are not a fixed list with universal durations. Some are conditional, some overlap, some are deferred, and the exact work varies by device, Android release, app architecture, process state, and the launch path.

The performance question is therefore not “which of the twenty stages is slow?” Start instead with two questions:

1. **What did the user wait for?** The first visible frame, the content that makes the screen useful, or a later interaction?
2. **Which work prevented that point from happening sooner?** A long main-thread task, synchronous I/O, class loading, a dependency initializer, layout/drawing, lock contention, or something outside the app process?

The second answer comes from a trace and a controlled benchmark, not from an invented universal timeline. A slow operation that occurs after the first frame may hurt the screen's useful-ready time without changing TTID. Conversely, a tiny synchronous initializer before the first frame can matter because all later work is waiting for it.

## Three different boundaries: process, frame, and usable content

Android's startup guidance distinguishes **cold**, **warm**, and **hot** starts by how much process and Activity state is already present. These names describe launch conditions; they are not promises that one category always finishes within a particular number of milliseconds.

| Start condition | What already exists | Work that may still be needed |
|---|---|---|
| **Cold** | No live process for the app | Create the process, initialize app/runtime state, create the Activity and UI, draw the initial frame |
| **Warm** | A process may remain, but the Activity may need to be created again; other intermediate states also qualify | Recreate some or all Activity/UI objects and produce the frame |
| **Hot** | The task and Activity are brought forward with more state still resident | Resume and redraw as needed; memory trimming may still have removed objects that must be rebuilt |

Treat these as categories for analysis, not as a complete state machine. For benchmark comparisons, record the configured startup mode and the state established by test setup. A benchmark called “cold” that did not actually terminate or reset the target process is not testing the condition its name implies.

Next separate two measurements:

- **Time to initial display (TTID)** is the elapsed time until Android displays the app's first UI frame. The framework can report it automatically; Logcat's `Displayed` line is a convenient observation point.
- **Time to full display (TTFD)** extends from launch until the app reports its fully-drawn state. It can include meaningful content that loads after the first frame. The framework cannot infer the app's product-specific “useful enough” condition, so the app must call `reportFullyDrawn()` at an honest point. If that signal never arrives, the TTFD measurement is unavailable; reporting too early collapses it toward TTID and hides remaining work. In compact notation, `TTID = t(first displayed frame) − t(launch intent)` and `TTFD = t(app-reported fully drawn point) − t(launch intent)`, subject to the measurement API’s platform/version availability.

The exact metric fields depend on the measurement tool and Android version. For example, Macrobenchmark's `StartupTimingMetric` documents `timeToInitialDisplayMs` and `timeToFullDisplayMs`, with TTFD availability depending on platform support. Use the metric documentation for the library version in your benchmark. In Compose, prefer the Compose-aware `ReportDrawn`, `ReportDrawnWhen`, or `ReportDrawnAfter` utilities when applicable rather than manually signaling too early.

```mermaid
flowchart LR
    Intent[Launch intent reaches system] --> Process[Process and app initialization when required]
    Process --> Activity[Activity and initial UI setup]
    Activity --> First[First frame displayed: TTID]
    First --> Content[Required asynchronous content becomes available]
    Content --> Ready[App reports a meaningful fully drawn point: TTFD]
```

The diagram shows measurement boundaries, not a required serial implementation. Some work may be deferred or overlap, and not every launch performs every process-start step. `reportFullyDrawn()` is a measurement signal, not a magic function that loads data or makes the interface interactive.

### A perceived-speed counterexample

Suppose a shopping app draws its toolbar and a white body immediately, reports fully drawn, and fetches the catalog for another three seconds. Its TTID and reported TTFD can look excellent while the user still waits for the thing they opened the app to see. The first frame is useful only if it gives a clear, stable response; TTFD is useful only if its signal corresponds to the screen's actual ready condition. Decide the condition with product and design context, then measure it consistently.

The opposite case also matters: a screen may intentionally be usable before every optional image or recommendation arrives. Waiting for all network content before calling `reportFullyDrawn()` would overstate the critical user journey. Report when the essential content and interactions are ready, and measure optional work separately.

## Where startup work accumulates

For a cold start, the system creates the app process and the app's main thread. Framework and app initialization then lead to Activity creation, initial UI work, and the first frame. A provider or library may perform work during process initialization before `Application.onCreate()`. Each synchronous initializer on this route adds work before later callbacks can proceed.

```mermaid
flowchart LR
    User[User launches app] --> System[System resolves launch and process state]
    System -->|process absent| Zygote[System creates app process]
    System -->|process exists| Reuse[Reuse process state]
    Zygote --> Bind[App process binds and initializes]
    Reuse --> Providers
    Bind --> Providers[Declared provider and library initialization as configured]
    Providers --> App[Application setup]
    App --> Activity[Activity creates initial UI]
    Activity --> Display[Window produces first displayed frame]
```

A warm or hot start can skip process creation, but it may still pay for Activity recreation, data restoration, view rebuilding, or a slow main-thread resume. Do not use “the process is warm” as evidence that the visible screen should be instant.

A useful first-pass decomposition is:

| Interval | Examples of work | Evidence to inspect |
|---|---|---|
| System dispatch and process creation | Task selection, process fork when needed, app binding | Startup trace and process state; compare cold with warm/hot |
| Process initialization | Class loading, provider initializers, `Application` setup, dependency graph construction | Main-thread slices, initializer names, app trace sections |
| Activity setup | Activity creation, saved-state restoration, dependency lookup, navigation setup | `Activity`/main-thread trace, synchronous repository calls |
| Initial rendering | Compose composition or View inflation, measure/layout/draw, image decoding | Frame timeline, render thread, expensive recomposition/layout, allocations |
| Content readiness | Database/network result, image or model availability, `reportFullyDrawn()` | App-defined trace section and TTFD; inspect asynchronous handoffs |

These buckets are a way to ask better questions, not standardized Android measurements. Do not sum overlapping trace slices as if they were sequential wall-clock time. The critical path is the set of dependencies that gates the chosen finish line. An expensive background task that does not block that path may not change launch time; a smaller main-thread wait that gates the first frame can.

## Initialization: providers, libraries, and the temptation to do everything early

Content providers are created as part of app process setup and may run before `Application.onCreate()`. Libraries have historically used provider initialization to run setup automatically. AndroidX App Startup provides an initializer registry and dependency ordering behind an initialization provider; it can consolidate library initialization and make dependencies explicit. It does not remove initialization cost. If initializers still perform database migrations, disk reads, service discovery, or network work synchronously before the first frame, moving them into one registry does not make that work free.

Audit startup in dependency order:

1. Find manifest providers and AndroidX Startup metadata, including entries contributed by transitive libraries.
2. Identify each initializer's `create()` work and declared dependencies. Initialization order is not the same thing as permission to block the main thread indefinitely.
3. Classify work as **required before first frame**, **required before a specific interaction**, or **safe to load later**.
4. Defer optional work until there is a real consumer. For required work, keep the synchronous path small and move I/O or CPU work off the main thread while providing an honest loading state.
5. Re-measure TTID and the relevant ready condition. Do not remove an initializer unless you also replace the contract its consumers rely on.

For example, a logger may be safely initialized before first use, while a database schema must be ready before a screen queries it. A feature flag may have a cached value available synchronously and refresh remotely after the first frame. A crash reporter's initialization requirements differ by SDK; follow that SDK's current documentation instead of assuming that every Firebase, WorkManager, or monitoring component is registered the same way.

Lazy initialization also has a counterexample: if the first tap synchronously initializes a large feature module, the user merely experiences a delayed interaction instead of a slow launch. Deferral improves the metric only when it moves noncritical work off the user-visible critical path, not when it hides the cost behind a loading spinner or a later stall.

## Profile-guided optimization: two profiles, two compilation stages

A **Baseline Profile** records important code paths that ART can use for on-device compilation so common journeys are less likely to pay interpretation or JIT warm-up costs when first executed. Profiles are generated from representative journeys and packaged for the app or library. They are not handwritten promises that a named method always runs faster; the runtime, Android version, installation/update path, profile availability, device and code path all affect the result. Use the current Android Gradle Plugin and Baseline Profile Gradle Plugin guidance to generate and validate them.

A **Startup Profile** has a different purpose. D8/R8 use startup-profile information during build-time DEX layout optimization to improve locality of startup classes. A Baseline Profile guides ART's on-device compilation; a Startup Profile influences how code is arranged in DEX. The terms sound similar because both describe hot startup paths, but they act at different stages and should be measured separately. Android's current guidance recommends using both where appropriate, then validating the produced artifact and benchmarking representative journeys.

```mermaid
flowchart LR
    Journey[Representative startup and user journeys] --> Generate[Profile generation tests]
    Generate --> Baseline[Baseline Profile rules packaged with app]
    Baseline --> Runtime[ART on-device compilation for selected paths]
    Generate --> Startup[Startup Profile input to D8/R8]
    Startup --> Layout[Build-time DEX layout for startup locality]
    Runtime --> Measure[Macrobenchmark release-like app build]
    Layout --> Measure
```

The profile pipeline is not a substitute for removing unnecessary startup work. Android documents steps to [configure Baseline Profiles](https://developer.android.com/topic/performance/baselineprofiles/configure-baselineprofiles), and the [DEX layout optimization guide](https://developer.android.com/topic/performance/baselineprofiles/dex-layout-optimizations) explains how Startup Profile locality works. If a profile makes a tight CPU path faster, but launch still waits on disk I/O or a network request, that dependency remains. If the benchmark's journey does not exercise the real startup path, the profile may optimize code that users rarely execute.

### Build and verify rather than assuming the profile shipped

A useful workflow is to define critical user journeys, generate profiles on a representative device or test setup, build a release-like artifact, inspect the generated profile inputs and packaged output using the official toolchain, and compare with a benchmark. Keep the profile-generation and benchmark journeys aligned: a profile for launching the home screen does not automatically optimize a complex checkout path that the generation test never visited.

A small profile-generator test makes the journey concrete. This is the core of an instrumented test in a Baseline Profile module; the Gradle plugin and test-module configuration must follow the current setup guide. Here the profile captures the default startup path, so a real app should add only representative, repeatable steps that matter to its users.

```kotlin
import androidx.benchmark.macro.junit4.BaselineProfileRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class StartupProfileGenerator {
    @get:Rule
    val baselineProfileRule = BaselineProfileRule()

    @Test
    fun startup() = baselineProfileRule.collect(
        packageName = "com.example.shop",
        profileBlock = { startActivityAndWait() },
    )
}
```

The generator is an instrumented test, not ordinary app code. The profile task runs the journey, writes profile output, and the configured plugin integrates it into the release build. Generate and inspect it using the official Gradle task, such as `./gradlew :app:generateBaselineProfile`, then benchmark the release-like artifact on a representative physical device. A passing generator test proves that the scripted journey ran in that environment; it does not prove a particular launch improvement.

Baseline Profiles are delivered and consumed according to supported Android and build-tool behavior. Do not claim they improve every device or every launch by a fixed percentage. The official Android Calendar case study is evidence for that app and its tested setup, not a general promise. A profile can have little effect if the path is I/O-bound, the selected code is not hot, the package is not using the profile as expected, or noise exceeds the change.

## Measurement loop: establish a baseline, inspect, change one cause

Use Macrobenchmark for repeatable app-level journeys on a target device. `StartupTimingMetric` records startup metrics; `StartupMode` describes the initial process/activity condition; `CompilationMode` controls the compilation state the benchmark establishes for the target app. The setup, device, build variant, thermal state, iteration count, and tool versions all matter.

Here is a compact instrumentation-test example based on the official Macrobenchmark API. Replace the package name and build-module configuration for your project; the snippet is not a complete Gradle project.

```kotlin
@RunWith(AndroidJUnit4::class)
@LargeTest
class StartupBenchmark {
    @get:Rule
    val benchmarkRule = MacrobenchmarkRule()

    @Test
    fun coldStartup() = benchmarkRule.measureRepeated(
        packageName = "com.example.shop",
        metrics = listOf(StartupTimingMetric()),
        iterations = 10,
        startupMode = StartupMode.COLD,
        setupBlock = { pressHome() },
        measureBlock = { startActivityAndWait() },
    )
}
```

Use the benchmark library's current supported constraints and test runner. For a real project, include the Macrobenchmark module dependencies and instrumentation configuration from Android's [setup guide](https://developer.android.com/topic/performance/appstartup/setup-env). Run enough iterations to characterize variation; report distribution summaries such as median and range rather than one attractive run. If comparing a Baseline Profile against no profile, hold the device, app code, journey, compilation mode, and other conditions constant. Capture the app version, build variant, OS build, device model, and benchmark library version with the result. Avoid comparing a debug build on one device with a release build on another, or comparing a thermally cool run against a throttled run. Use the benchmark library’s compilation modes deliberately: the default behavior, partial compilation, no precompilation, and full compilation answer different questions. A benchmark that changes compilation state between samples cannot isolate the profile’s effect.

A complementary one-off check uses the Activity Manager command:

```sh
adb shell am start -S -W com.example.shop/.MainActivity
```

`-S` force-stops the target before launch and `-W` waits for launch completion; this is useful for a quick local check, not a replacement for a controlled Macrobenchmark. Confirm that the component is correct, the app starts in the intended state, and the result corresponds to the measurement question. Logcat's `Displayed` event and Android Studio/Perfetto traces add detail beyond a single command's summary.

### Choose the tool that answers the question

| Tool | Good question | What it does not prove by itself |
|---|---|---|
| Logcat `Displayed` / `am start -W` | Did a local change alter a quick launch observation? | Repeatable user impact or the cause of the delay |
| Macrobenchmark | How do launch metrics change under a controlled journey and startup/compilation condition? | That every device or user sees the same change |
| Baseline Profile generation | Does the profile exercise the app's important startup and interaction paths? | That ART used the profile on every install/device |
| Perfetto / system trace | Which thread, wait, or rendering interval gates the measured point? | That the visually largest slice is necessarily the root cause |
| Android vitals / production telemetry | How do real-user distributions vary by app release and device cohort? | A causal explanation without trace or experiment evidence |
| StrictMode | Did a configured debug policy catch a known class of disk/network or policy violation? | Complete coverage of CPU, lock, scheduling, or rendering problems |

These tools complement one another. A productive loop starts with a symptom and a metric, uses a benchmark to reproduce the regression, uses a trace to identify the dependency, and then checks whether a targeted change moves the same metric without shifting the delay to another user action.

### Read the trace before changing code

A system trace lets you correlate app main-thread work with scheduling, Binder calls, rendering, garbage collection, and other system activity. Begin with the startup slice or frame of interest, then inspect the app's main thread and surrounding threads. Ask what the thread was doing while the launch was blocked:

- **Long application work:** eager dependency construction, large object graphs, reflection-heavy discovery, JSON parsing, or synchronous feature setup.
- **I/O or a lock wait:** preferences/database/file reads, migration, or waiting on another thread. Move appropriate operations off the main thread and decide what the first screen can show while they complete.
- **Class loading or verification:** measure whether the selected path is actually expensive before adding profile or packaging complexity.
- **Layout or rendering:** inspect view hierarchy size, Compose work, image decoding, allocations, and frame timing. Avoid drawing a giant placeholder only to hide the real critical screen.
- **System or device contention:** CPU scheduling, thermal pressure, storage, graphics work, or other processes may dominate. Compare repeated runs and devices before attributing it to app code.

Perfetto is a trace capture and analysis system, not a diagnosis by itself. A colored bar does not explain why the launch is slow; inspect the track, slice, thread, timestamp, and neighboring work. Capture the relevant launch interval, retain the trace with the device/build details, and avoid exposing user data from production traces.

A useful experiment changes one factor at a time: remove one synchronous initializer; benchmark; verify the trace changed at the expected boundary; then keep or revert the change. If the metric does not move, the work may not be on the critical path, the test may not exercise it, or the measurement noise may be larger than the effect.

## Rendering, splash screens, and perceived readiness

The Android SplashScreen API standardizes the launch splash and its transition to app content. It improves consistency and can provide an immediate visual response, but it does not make process startup, initialization, or rendering faster. A long artificial splash delay only keeps the user waiting. Keep branding modest, dismiss the splash when the app is ready to present its first screen, and use the exit animation to transition into actual content rather than to conceal startup work.

For Compose, compare equivalent screens and states. Composition, state reads, image loading, and layout can all contribute, but “Compose is slower than Views” is not a diagnosis. Use Macrobenchmark and frame/startup traces with the same device, content, and data. Baseline Profiles can optimize representative Compose paths, and Compose's report-drawn helpers can identify an asynchronous ready condition. A list that initially draws empty and fills later should not signal fully drawn before the product's intended ready point.

StrictMode is a development diagnostic for certain accidental main-thread disk/network operations and other policy violations. It can expose a likely startup hazard, but it is not a complete profiler: it does not tell you that every operation is slow, nor identify all forms of CPU work, lock contention, or frame delay. Enable relevant checks in debug builds, then use traces and benchmarks to quantify the impact.

R8 shrinking and optimization can reduce code and change startup-relevant behavior, but the effect depends on the app and its dependency graph. Compare optimized release-like builds and validate functionality; do not infer a startup win merely from a smaller APK or a successful minified build. Keep startup-critical rules and reflection/serialization configuration correct, and use Android's current app-optimization guidance rather than copying a universal keep-rule list.

## Production monitoring and honest targets

Use Android vitals and any app-specific observability available to understand real-user startup distributions across devices and releases. Separate startup time from crashes, ANRs, slow frames, and content loading; a correlation does not prove a particular initializer caused it. The metrics and availability may vary across Android versions and reporting tools. Startup quality affects the user's experience, but do not state that a particular startup time automatically changes store ranking unless a current documented policy explicitly says so.

A practical target is product-specific: the first screen should acknowledge the action promptly and reach a defined useful state with acceptable distribution across the supported device fleet. Define those states with product/design, then track at least the initial-frame interval and a meaningful content-ready interval. Avoid optimizing toward a single-device number or a threshold copied from another app. For rollout, compare a representative cohort and monitor both startup and regressions such as crashes, timeouts, battery use, or delayed first interaction.

For `reportFullyDrawn()`, consistency matters. If the app changes its definition of ready between releases—for example, reporting after the toolbar in one release and after catalog loading in another—TTFD stops being comparable. Instrument the actual readiness boundary and document it in the benchmark and dashboard. Do not delay the signal merely to collect a larger number or fire it early to make a chart look better.

## A debugging walkthrough

Imagine a cold launch where Logcat reports TTID around 1.8 seconds, while the user reports that the home screen “does nothing” for another 2 seconds. A first hypothesis might be that the Activity takes four seconds to start. The measurements show a different story: the first frame is drawn at 1.8 seconds; a repository request begins earlier; `reportFullyDrawn()` is called only after the home feed has items, at about 3.8 seconds.

Inspecting the trace shows a synchronous analytics initializer and a database open on the main thread before the first frame. The feed request is asynchronous. The fix is not necessarily to remove all startup setup. First decide which analytics work can be deferred, whether the database open must block the first screen or can initialize asynchronously, and what empty/loading state is acceptable. Change one item, benchmark the same cold-start journey, and verify that both TTID and TTFD move in the expected direction. If TTID improves but TTFD does not, the remaining content path is now the next bottleneck. If neither changes, look for a different dependency or test setup error.

This example separates observation from diagnosis. The initial complaint does not identify a root cause; the launch metric narrows the interval, and the trace locates blocking work. The same method works for a warm-start regression, though its relevant work may begin at Activity recreation rather than process initialization.

## Review checklist

Before shipping a startup optimization, ask:

- Is the measured state truly cold, warm, or hot, and is that state reproducible?
- Are TTID and TTFD being treated as different questions? Is the fully-drawn signal honest and stable?
- Which synchronous work is on the selected user-visible critical path? Did a trace confirm it?
- Are providers or library initializers doing work before `Application.onCreate()`? Is each early task necessary?
- Does deferred work merely move a pause to the first interaction? Is there a clear loading/error state?
- Do Baseline and Startup Profiles represent journeys users actually perform, and was the built artifact verified?
- Are Macrobenchmark setup, compilation mode, device, build variant, and repetitions comparable?
- Did the change improve the intended distribution without harming correctness, first interaction, memory, or reliability?
- Does the launch splash transition to real content promptly rather than hiding a bottleneck?
- Are any Play-ranking or performance-threshold claims backed by current policy/documentation rather than folklore?

## Connections and next steps

- [[android-activitythread-internals]] — process binding, provider initialization, and Activity callback dispatch.
- [[android-art-runtime]] — interpretation, JIT/AOT behavior, and Baseline Profile context.
- [[android-handler-looper]] — why blocking main-thread work delays lifecycle and UI messages.
- [[android-view-rendering-pipeline]] — composition/inflation, layout, drawing, and frame presentation.
- [[android-content-provider-internals]] — provider lifecycle and initialization boundaries.
- [[android-performance-profiling]] — broader profiling methods and evidence interpretation.
- [[android-process-memory]] — process lifetime, memory trimming, and restart behavior.
- [[android-boot-process]] — device boot and app launch are separate paths.

## Official references

- [App startup overview, timing, and diagnosis](https://developer.android.com/topic/performance/vitals/launch-time).
- [App startup best practices](https://developer.android.com/topic/performance/appstartup/best-practices) and [analyze and optimize app startup](https://developer.android.com/topic/performance/appstartup/analysis-optimization).
- [AndroidX App Startup](https://developer.android.com/topic/libraries/app-startup).
- [Baseline Profiles overview](https://developer.android.com/topic/performance/baselineprofiles/overview), [creating profiles](https://developer.android.com/topic/performance/baselineprofiles/create-baselineprofile), [configuring them](https://developer.android.com/topic/performance/baselineprofiles/configure-baselineprofiles), and [confirming Startup Profiles](https://developer.android.com/topic/performance/baselineprofiles/confirm-startup-profiles).
- [Startup Profiles overview](https://developer.android.com/topic/performance/startupprofiles/overview), [DEX layout optimization](https://developer.android.com/topic/performance/baselineprofiles/dex-layout-optimizations), and [the difference between Baseline and Startup Profiles](https://developer.android.com/topic/performance/baselineprofiles/difference-baseline-startup).
- [Macrobenchmark overview](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-overview), [Macrobenchmark metrics](https://developer.android.com/topic/performance/benchmarking/macrobenchmark-metrics), and [`StartupTimingMetric`](https://developer.android.com/reference/androidx/benchmark/macro/StartupTimingMetric).
- [`Activity.reportFullyDrawn()`](<https://developer.android.com/reference/android/app/Activity#reportFullyDrawn()>).
- [Android app tracing](https://developer.android.com/topic/performance/tracing), [Perfetto documentation](https://perfetto.dev/docs/), and [Perfetto Android tracing quickstart](https://perfetto.dev/docs/quickstart/android-tracing).
- [Android SplashScreen API](https://developer.android.com/develop/ui/views/launch/splash-screen).
- [Compose Baseline Profiles](https://developer.android.com/develop/ui/compose/performance/baseline-profiles) and [Compose stability](https://developer.android.com/develop/ui/compose/performance/stability).
- [Enable app optimization with R8](https://developer.android.com/topic/performance/app-optimization/enable-app-optimization).
- [Android vitals](https://developer.android.com/topic/performance/vitals), [StrictMode reference](https://developer.android.com/reference/android/os/StrictMode), and the [Android Calendar Baseline Profile case study](https://developer.android.com/topic/performance/baselineprofiles/case-study-android-calendar).

The Android source pages were retrieved locally on 2026-11-06. They are current documentation snapshots, not promises that every Android release, device, or measurement library exposes identical behavior.
