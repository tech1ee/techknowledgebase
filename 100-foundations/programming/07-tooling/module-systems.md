---
title: "Module Systems: Boundaries, Visibility, and Dependency Direction"
created: 2026-01-09
modified: 2026-11-06
aliases:
  - "Module Systems: модульность в Kotlin/JVM"
type: concept
status: reviewed
confidence: high
lang: en
sources_checked: 2026-11-06
tags:
  - programming/modules
  - topic/jvm
  - kotlin
  - gradle
  - build-systems
  - type/concept
  - level/intermediate
related:
  - "[[build-systems-theory]]"
  - "[[dependency-resolution]]"
  - "[[solid-principles]]"
  - "[[android-modularization]]"
prerequisites:
  - "[[solid-principles]]"
reading_time: 19
difficulty: 5
---

# Module systems: boundaries, visibility, and dependency direction

A team adds a feature, and the change compiles on the developer's machine. In the next release, a small edit to an unrelated feature triggers a large rebuild. A consumer discovers that a helper class was accidentally part of the library's public API. A project called `core` now imports nearly every other project, so it is no longer a stable foundation.

These are symptoms of unclear boundaries. A **module** groups implementation behind a contract and declares how other parts may depend on it. The word *module* is overloaded, though: a Kotlin compilation module, a Gradle project, a published artifact, a Java Platform Module System (JPMS) module, and a Kotlin Multiplatform source set have different scopes. Naming the scope is the first step toward reasoning correctly.

By the end of this chapter, you should be able to choose a boundary around a changeable design decision, distinguish language visibility from build and runtime boundaries, keep dependencies pointed in deliberate directions, and inspect the actual compile/runtime graph instead of inferring it from folder names.

## Start with a boundary and its consumer

Suppose a networking component needs a JSON codec. It may expose a small function such as `decodeUser(bytes)` while keeping the codec and parsing details private. A caller depends on the behavior and result type; it does not need to know which parser, cache, or transport the component uses.

```mermaid
flowchart LR
    CALLER[Consumer] --> CONTRACT[Small public contract]
    subgraph MODULE[Module boundary]
        CONTRACT --> ADAPTER[Internal adapter]
        ADAPTER --> DETAIL[Parser and transport details]
    end
```

A boundary is useful when it protects a decision that may change. It is not automatically useful merely because a folder, class, or package has been given a new name. A good first question is: **which caller should be able to change independently, and what is the smallest stable contract it needs?**

Parnas's information-hiding paper is a historical foundation for this approach: modules should hide design decisions likely to change, rather than simply partitioning work into arbitrary functions. That idea is still useful, but the best boundary depends on the actual change patterns, ownership, deployment and toolchain of a project. Do not turn the historical principle into a universal module count or a numeric coupling target.

## One word, several scopes

| Term | What it bounds | Example | What it is not |
|---|---|---|---|
| Kotlin compilation module | Declarations visible to a Kotlin compilation; `internal` uses this scope | Main source set compiled as one Gradle project | A package or a security boundary |
| Gradle project | A build unit with its own tasks and declared project dependencies | `:feature:billing` | A JPMS module or necessarily a published library |
| Published artifact | A versioned file and metadata consumed by another build | `com.example:billing-api:2.1` | A source folder |
| JPMS named module | A Java runtime/compiler unit described by `module-info.java`, with readability and exports | `requires com.example.codec;` | A replacement for every classpath or package rule |
| Kotlin Multiplatform source set | Code shared by a set of declared compilation targets | `commonMain`, `jvmMain` | A Gradle project by itself |
| JavaScript package/module | Package metadata and language-level import/export rules | Node.js ESM package | The same thing as a Gradle or JPMS module |

These scopes can line up, but they need not. A Gradle project may compile several Kotlin source sets; one project may publish multiple artifacts; a JPMS module can be built inside a Gradle project; and one KMP project contains several source sets. Never infer visibility or dependency behavior from a directory name alone.

A useful picture is a graph, not a stack of increasingly large boxes:

```mermaid
flowchart TB
    SRC[Source declarations] --> KOT[Kotlin compilation module]
    KOT --> PROJ[Gradle project and task graph]
    PROJ --> ART[Published artifact and metadata]
    ART --> JPMS[Optional JPMS descriptor and runtime module]
    SRC -. target-specific source sets .-> KMP[Kotlin Multiplatform source sets]
```

A project can enforce a boundary at more than one layer. Each layer answers a different question: who may name a declaration, what enters a consumer's compile classpath, which packages a Java module exports, or which implementation a platform target supplies.

## Kotlin visibility: language-level access

Kotlin has four visibility modifiers. `public` is the default. The exact scope depends on where a declaration appears.

| Modifier | Top-level declaration | Class member | Practical use |
|---|---|---|---|
| `public` | Visible wherever the declaration is otherwise available | Visible to callers permitted by the containing type | Deliberate library or module API |
| `internal` | Visible within the same Kotlin compilation module | Same module, subject to the containing type's visibility | Collaborating source inside one compilation boundary |
| `protected` | Not allowed for a top-level declaration | Available to the declaring class and its subclasses, with Kotlin's member-access rules | An inheritance extension point when inheritance is intended |
| `private` | Visible in the declaring file | Visible within the declaring class; nested declarations have their own enclosing-scope rules | Keep implementation local |

```kotlin
package sample.network

import sample.codec.CodecEngine
import sample.model.UserId

internal class RequestPolicy(val timeoutMillis: Long = 2_000)

class UserClient {
    private val codec = CodecEngine()
    private val policy = RequestPolicy()

    fun encode(id: UserId): ByteArray {
        require(policy.timeoutMillis > 0)
        return codec.encode(id.value)
    }
}
```

The example has a public argument type and an internal helper. `internal` means **the same Kotlin compilation module**, not “the same package,” “the same repository,” or “the same application process.” More precisely, Kotlin defines a module as a set of files compiled together. A Gradle source set is typically such a compilation; the Kotlin Gradle plugin also configures the test source set as a friend that can access the main source set's `internal` declarations. A different project is not that friend by default, which is what the companion test demonstrates.

For JVM targets, do not treat `internal` as a security boundary or assume Java sees the same source-level restriction. Kotlin's Java-interoperability documentation says internal declarations become public in bytecode and member names are mangled; public members declared on an internal class are not mangled and remain callable from Java. This is a compiler/API interoperability detail, not protection for secrets. Enforce security at the trust boundary with authorization and process/OS controls.

### Visibility is not package organization

A Kotlin package names declarations and provides an import namespace. It does not grant the same access semantics as Java's package-private access. Moving a Kotlin declaration to a different package does not turn `internal` into a different scope. Conversely, two Gradle projects can use similar package names while remaining different Kotlin compilation modules.

In Java, a member or top-level type without an access modifier has package access: code in the same package can access it, subject to other rules. `private`, `protected`, and `public` then refine access. This package rule is distinct from JPMS exports. A public class in a package not exported by a named module is not available to an ordinary requiring module just because its Java modifier says `public`.

## Gradle `api` and `implementation`: consumer classpaths

A Gradle project dependency connects build projects. For libraries using the Java Library plugin, `api` and `implementation` control whether a dependency contributes to a consumer's compile API. They do not change Kotlin's `internal` rule and they do not by themselves decide whether a dependency is present at runtime.

```kotlin
plugins { kotlin("jvm"); `java-library` }

dependencies {
    api(project(":model"))
    implementation(project(":codec"))
}
```

Use `api` when a consumer must compile against a type that your library exposes in a public signature or intentionally re-exports. Use `implementation` when consumers need the library but should not compile directly against that dependency through this library's API. Both dependencies can still be needed at runtime by the library.

A public signature is a clue, not the only design test. If a method returns a third-party type, callers may need that type on their compile classpath. You can intentionally expose it, or wrap it in a type you own. Hiding a type by changing `api` to `implementation` does not make the public signature well-designed; it may simply make consumers fail to compile.

The Gradle Java Library documentation describes this separation and the downstream compile-classpath effect. Its performance benefit is conditional: a smaller exposed API can reduce recompilation when internal dependencies change, but it does not guarantee that every build becomes faster. Task inputs, project structure, incremental compilation, plugins, and actual source use still matter. See [[build-systems-theory]] for build invalidation and [[dependency-resolution]] for how requested versions become a resolved graph.

### Runnable classpath example

The companion [Gradle lab](module-systems-lab/README.txt) contains a small multi-project Kotlin build. `:network` exposes a `:model` type through `api` while using `:codec` through `implementation`. The consumer can compile against `UserId`, but an attempt to import `RequestPolicy` fails because it is Kotlin `internal`; a separate negative build demonstrates that changing `:model` to `implementation` also removes the transitive compile access the sample intentionally needs.

The central lesson is two independent checks:

1. **Language access:** Is the declaration visible from this Kotlin compilation? `internal` and `private` answer this.
2. **Dependency exposure:** Is the dependency available on the consumer's compile classpath? `api` and `implementation` answer this for a Gradle library.

A consumer can pass one check and fail the other. A dependency can resolve correctly but be hidden from compilation; a dependency can be exposed on a classpath while a Kotlin declaration remains `internal`.

## JPMS: named Java modules

The Java Platform Module System arrived in Java 9. A named module has a `module-info.java` descriptor. `requires` declares readability of another module; `exports` makes a package available to other modules that can read it. `opens` supports reflective access under the module system and is not interchangeable with `exports`.

```java
module org.example.core {
    exports com.example.core.api;
}
```

The example exports an API package and grants a specific module reflective access to a persistence package. A package not exported by a named module is not part of its ordinary accessible API. JPMS has named, automatic and unnamed-module cases; many Java applications and libraries still use the classpath. Adding a descriptor is an explicit modularity choice, not a one-line cure for every dependency conflict or legacy classpath problem.

JPMS and Kotlin visibility compose rather than replace one another. A Kotlin `public` declaration may still be inside a package that a named Java module does not export. An exported package may contain Kotlin `internal` declarations unavailable to Kotlin callers in another compilation. Build tooling determines whether a dependency is placed on the classpath or module path and how descriptors are compiled.

The [OpenJDK JEP 261](https://openjdk.org/jeps/261) describes the Java 9 module-system design; the [Java Language Specification's access-control section](https://docs.oracle.com/javase/specs/jls/se17/html/jls-6.html#jls-6.6) describes Java declaration access. Keep language access, module readability, package exports, and Gradle dependency exposure as separate questions.

## Kotlin Multiplatform: source sets and platform implementations

A Kotlin Multiplatform project has a set of targets and source sets. `commonMain` holds code compilable for the project's supported target set; platform source sets contain code that uses target-specific APIs. The source-set hierarchy expresses which code is shared by which targets. It does not mean that every source file is compiled for every platform.

`expect`/`actual` is one mechanism for declarations whose implementation differs by platform. A common source set can declare an expected function, while target source sets provide corresponding actual declarations:

```kotlin
// commonMain
expect fun platformLabel(): String

// jvmMain
actual fun platformLabel(): String = "JVM"

// jsMain
actual fun platformLabel(): String = "JavaScript"
```

The compiler checks that the declarations correspond for the configured targets. The snippet is illustrative: a real project must enable the targets and source sets it uses. Current Kotlin guidance also favors ordinary interfaces and dependency injection for many application abstractions; `expect`/`actual` is most useful when a common declaration needs a platform-specific implementation or API. Do not add it merely to encode a product-level interface that could be passed as an ordinary dependency.

KMP's boundary question is “which source set can compile this code?” not “which Gradle project can access this class?” A single project may contain `commonMain`, `jvmMain`, `androidMain`, `iosMain`, and test source sets; platform support depends on the targets configured by that build. Follow the current [expect/actual documentation](https://kotlinlang.org/docs/multiplatform/multiplatform-expect-actual.html), [project configuration guide](https://kotlinlang.org/docs/multiplatform/multiplatform-project-configuration.html), and [sharing code across platforms](https://kotlinlang.org/docs/multiplatform/multiplatform-share-on-platforms.html) for the current model and limitations.

## Android project modularization

Android modularization can help separate feature ownership, reusable components, build configuration and test boundaries. It can also add dependency declarations, configuration and maintenance overhead. Google's guidance explicitly treats modularization as a trade-off: not every project needs more modules, and gains depend on the codebase and the boundary quality.

A common direction is for feature modules to depend on stable shared contracts or platform-neutral core components, while shared modules do not depend back on features. A data module can own a repository implementation; a domain module may hold business contracts/use cases when that separation has real value; the app module assembles features. These names are conventions, not a required architecture.

```mermaid
flowchart BT
    APP[Application assembly] --> FEATURE[Feature modules]
    FEATURE --> CONTRACT[Stable contracts]
    FEATURE --> DATA[Data implementations]
    DATA --> CONTRACT
    PLATFORM[Platform and framework adapters] --> CONTRACT
```

Do not mechanically extract one Gradle project per package, screen or class. A boundary should have a reason: independent change, ownership, reuse, platform isolation, visibility enforcement, or a measured build bottleneck. If changes routinely require edits in many supposedly independent modules, the boundary may be misplaced or the contract too weak.

The [Android modularization guide](https://developer.android.com/topic/modularization) explains benefits and costs; its [common patterns](https://developer.android.com/topic/modularization/patterns) describe example module roles. Treat them as patterns to evaluate against a real dependency graph, not a mandatory `app/core/data/domain/feature` template.

## Dependency direction and cycles

A healthy module graph makes dependencies explicit and, for ordinary layered application architecture, usually acyclic. If `:feature-a` depends on `:feature-b` and `:feature-b` depends on `:feature-a`, both features may be coupled to each other's implementation and changes become difficult to isolate. In a Gradle build, actual project/task cycles can prevent the relevant task graph from being scheduled; the exact failure depends on the cycle and build configuration. The broader design problem exists even when a tool can compile the code in some order.

```text
Problem:         feature A  ↔  feature B

Option 1:        feature A  →  shared contract  ←  feature B
Option 2:        feature A  →  public API of feature B
                 (only if that ownership direction is intentional)
```

Extracting a shared contract helps only when the contract has a stable owner and useful meaning. A `common` or `utils` module that imports both features merely moves the cycle. Another option is to invert the dependency: define a port at the boundary that needs the capability, and provide an adapter from the other side. This is the connection to Dependency Inversion, while `api`/`implementation` and Kotlin visibility are build/language controls, not DIP itself.

### Six failure patterns

| Symptom | Why the boundary is weak | Better next step |
|---|---|---|
| Two project modules form a cycle | Each needs the other's implementation or ownership is unclear | Identify the shared concept; move a stable contract to a lower-level owner or choose one direction |
| `internal` code leaks through a published API | A declaration meant for one compilation appears in a consumer-visible signature or generated artifact | Inspect the compiled/public API and publication metadata; expose a deliberate type or wrap the detail |
| One `:core` project contains unrelated features and depends on every feature | The “foundation” is not stable and changes fan out | Split by cohesive responsibilities and dependency direction, not by arbitrary size |
| Nearly every dependency uses `api` | Implementation details become part of downstream compile graphs | Use `implementation` by default; promote to `api` only for intentional compile-time API exposure |
| Packages are mistaken for enforced module boundaries | Naming suggests isolation that the compiler/build does not enforce | Use a real boundary at the relevant layer: visibility, project dependency, JPMS export, or package publication |
| Feature modules depend directly on one another in both directions | Feature ownership and integration contracts are entangled | Depend on a stable contract or let the application assembly coordinate them |

**Counterexample:** A tiny app with two screens and no independent ownership may be clearer as one Gradle project with well-named packages and internal APIs. Creating many modules just to follow a diagram can make navigation and build configuration harder without providing useful isolation.

## Design principles that help choose boundaries

These principles are lenses, not an algorithm that calculates a correct module graph:

- **Information hiding:** place a volatile decision behind an interface callers can rely on. Do not hide a stable, trivial value if the wrapper only creates ceremony.
- **Cohesion:** keep code together when it changes to satisfy the same capability or invariant. A module with several unrelated reasons to change may contain several responsibilities.
- **Coupling:** count not only dependency edges but also how much a caller must know and how often changes cross the boundary. A single edge to an unstable concrete API can be more costly than several edges to small stable contracts.
- **Acyclic direction:** prefer a graph where lower-level contracts do not import high-level features. This makes ownership and build order easier to reason about, though some plugin or event systems intentionally use runtime registration rather than direct compile-time edges.
- **Small public surface:** every public type, function, package export or transitive compile dependency constrains future change. Keep the surface no larger than consumers need, but do not hide a type that is intentionally part of the contract.
- **Stable abstractions:** a stable API should not leak unstable implementation types without a reason. “Abstract” does not mean “interface everywhere”; a simple value type can be a better contract than an artificial hierarchy.

A useful review starts from observed change: select a recent feature or defect and trace which files, modules, APIs, build configurations and tests had to change. If one small change repeatedly crosses a boundary, ask whether the boundary is wrong, the public contract too broad, or the system's natural coordination requirement. A modular design does not eliminate coordination; it makes the intended coordination visible.

## Packages and JavaScript modules: keep the comparison scoped

Packages organize names. In Kotlin and Java, package naming does not itself create a Gradle project or a JPMS export. In JavaScript, ECMAScript modules use `import` and `export`, and Node.js applies package and file-format rules to decide how source is interpreted. Those are language/runtime module rules, not JVM access modifiers.

Historically, CommonJS provided `require` and `module.exports` in Node.js before native ECMAScript module support became practical. Today Node.js supports both CommonJS and ES modules, with package metadata and file extensions affecting interpretation; its [CommonJS documentation](https://nodejs.org/api/modules.html) covers the other module format. Do not repeat the old claim that JavaScript “has no modules” or that ES modules automatically guarantee tree shaking: static import syntax makes analysis possible, but actual elimination depends on the bundler and its understanding of the module graph and side effects.

The [Node.js ECMAScript module documentation](https://nodejs.org/api/esm.html) is the relevant runtime reference. The comparison is useful only at the level of contracts and import boundaries; Node's package rules are not equivalents of Kotlin `internal`, Gradle `api`, or JPMS `exports`.

## A practical boundary review

Before extracting or publishing a module, answer these questions:

1. What decision or capability is the module responsible for?
2. Who will consume it, and what types must those callers compile against?
3. Which declarations are public, internal, package-private, exported, or platform-specific—and at which layer?
4. Does the build expose only intentional dependencies on consumers' compile classpaths?
5. Can the dependency graph be drawn in one direction without a cycle? If not, is that cycle an intentional runtime protocol or an ownership problem?
6. What independent change, test, release or team boundary will this module make easier?
7. What new build, metadata, publication and versioning work will the boundary require?
8. Is there evidence that extra modules solve a real problem, or are they only following a template?

A module boundary is successful when it lets a consumer depend on a small contract while implementation can change at the pace its owner needs. That is a design outcome to observe over time, not a property guaranteed by the number of Gradle projects.

## Check your understanding

1. Name four meanings of *module* in this chapter. Which one defines Kotlin `internal` visibility?
2. Why is `internal` not a substitute for a security boundary?
3. What is the independent purpose of Gradle `api` versus Kotlin `internal`?
4. If a public library method exposes a type from another artifact, what compile-classpath decision may its consumer require? What alternative design could hide that type?
5. What is the difference between a Java package access rule and a JPMS `exports` directive?
6. When should a feature module depend on another feature, and what is a safer default when ownership should remain independent?
7. Give one reason *not* to split a small application into many Gradle projects.

## Connections and further reading

- [[dependency-resolution]] explains which versions and variants enter a resolved configuration. This chapter explains which module contracts and scopes expose those artifacts to callers.
- [[build-systems-theory]] explains how Gradle project edges affect task graphs, invalidation and build work.
- [[solid-principles]] connects dependency direction to the Dependency Inversion Principle; a build visibility setting is not that design principle.
- [[android-modularization]] develops Android-specific module types, build costs and architecture decisions.
- Kotlin's official guides: [visibility modifiers](https://kotlinlang.org/docs/visibility-modifiers.html), [packages and imports](https://kotlinlang.org/docs/packages.html), [Java interoperability](https://kotlinlang.org/docs/java-to-kotlin-interop.html), [expect/actual declarations](https://kotlinlang.org/docs/multiplatform/multiplatform-expect-actual.html), [multiplatform project configuration](https://kotlinlang.org/docs/multiplatform/multiplatform-project-configuration.html), and [sharing code across platforms](https://kotlinlang.org/docs/multiplatform/multiplatform-share-on-platforms.html).
- Gradle's [Java Library Plugin](https://docs.gradle.org/current/userguide/java_library_plugin.html) documents `api` and `implementation`; [multi-project builds](https://docs.gradle.org/current/userguide/multi_project_builds.html) describes project structure and dependency relationships.
- The [Java Platform Module System JEP](https://openjdk.org/jeps/261) and [Java Language Specification, access control](https://docs.oracle.com/javase/specs/jls/se17/html/jls-6.html#jls-6.6) define distinct module and language-level rules.
- Android's [modularization guide](https://developer.android.com/topic/modularization) and [common patterns](https://developer.android.com/topic/modularization/patterns) discuss benefits, costs and examples.
- Node.js documents [ECMAScript modules](https://nodejs.org/api/esm.html) and [CommonJS modules](https://nodejs.org/api/modules.html); those runtime rules should not be mapped one-to-one onto JVM scopes.
- Parnas, D. L. (1972). “On the Criteria To Be Used in Decomposing Systems into Modules.” *Communications of the ACM*, 15(12), 1053–1058. [https://doi.org/10.1145/361598.361623](https://doi.org/10.1145/361598.361623). The publisher route was unavailable during this review; the DOI is included as a bibliographic reference, not as a claim that the full paper was inspected.
- The [companion lab](module-systems-lab/README.txt) demonstrates Kotlin compilation visibility, transitive compile exposure and JPMS package exports using local examples.

---

*Last substantively reviewed: 2026-11-06.*
