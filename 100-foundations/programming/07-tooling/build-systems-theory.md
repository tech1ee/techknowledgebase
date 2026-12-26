---
title: "Build Systems: Dependency Graphs, Incrementality, and Caching"
created: 2026-01-09
modified: 2026-11-06
aliases:
  - "Build Systems: от Make до Gradle"
type: deep-dive
status: reviewed
confidence: high
lang: en
sources_checked: 2026-11-06
tags:
  - programming/build
  - topic/devops
  - gradle
  - make
  - type/deep-dive
  - level/intermediate
related:
  - "[[module-systems]]"
  - "[[dependency-resolution]]"
  - "[[ci-cd-pipelines]]"
prerequisites:
  - "[[module-systems]]"
  - "[[dependency-resolution]]"
reading_time: 18
difficulty: 5
---

# Build systems: dependency graphs, incrementality, and caching

A build system coordinates the work that turns source inputs into useful outputs: compiled classes, test reports, archives, generated code, container images, or documentation. The compiler may know how to translate a file, and a package manager may know how to retrieve a library, but neither alone necessarily knows which work is safe to skip, which steps can run together, or how to reuse an output from another machine. The build system connects those pieces into a repeatable workflow.

A practical build can be understood through three questions:

1. **What work must happen?** The build graph says which outputs depend on which inputs and tasks.
2. **What has changed?** The invalidation strategy decides whether an existing output is still usable.
3. **Can a previous result be reused safely?** The cache contract determines whether an earlier result matches the complete inputs and execution environment.

These questions are related, but they are not interchangeable. A graph can be correct while a cache key is incomplete. A build can be incremental without being reproducible. A remote cache can make correct builds faster, or distribute a stale result if the task failed to declare an input. “Rebuild the minimum” is therefore a goal constrained by correctness, not a guarantee every build system can make for every task.

## Start with one dependency

Suppose `src/message.txt` is copied into `build/message.txt`. The output depends on the source file, and the build directory must exist before the copy runs. In GNU Make, a normal prerequisite communicates both ordering and freshness: if the prerequisite is newer than the target, the recipe needs to run. An order-only prerequisite communicates ordering without making the directory timestamp invalidate the output.

```make
.PHONY: all clean

all: build/message.txt

build:
	mkdir -p $@

build/message.txt: src/message.txt | build
	cp $< $@

clean:
	rm -rf build
```

Run `make` once to create the output, then run it again without changing the source. The second run should have no recipe to execute. Change `src/message.txt` and the copy runs again. The `| build` edge ensures the directory is present, while a newly created file inside `build/` does not make the directory's timestamp appear to be a changed content input. This is a small file-oriented example; the `build` target is deliberately a directory, and a larger project needs careful naming and escaping rules.

The same idea generalizes beyond files. A task can compile a module, run tests, generate a schema, or publish an artifact. A useful conceptual model is:

```text
Declared inputs + tool/action contract → task execution → declared outputs
```

A task graph is usually modeled as a directed acyclic graph (DAG). An edge from `compile` to `package` means that packaging needs the compilation result first. Once a required predecessor finishes, independent tasks may be eligible to run concurrently. The graph captures dependencies; the scheduler chooses an execution order consistent with those dependencies and resource limits.

```mermaid
flowchart LR
    SRC[Source and schema files] --> GEN[Generate sources]
    GEN --> COMPILE[Compile module]
    COMPILE --> TEST[Run tests]
    COMPILE --> ARCHIVE[Create archive]
    TEST --> VERIFY[Verification result]
    ARCHIVE --> VERIFY
    DOCS[Documentation sources] --> DOC[Build documentation]
```

The graph is a contract about prerequisites. If `package` reads a generated file but the graph omits the edge from `generate`, a warm build may succeed only because the file happens to be left over from a previous run. A clean checkout or parallel build can then fail. A successful build on one machine is evidence about that run, not proof that the dependency graph is complete.

This graph illustrates data and prerequisite relationships, not an exact Gradle task graph. For example, a project may run documentation alongside tests if neither depends on the other's outputs. In Gradle, `dependsOn` models a dependency; ordering rules such as `mustRunAfter` impose relative order only when both tasks are already scheduled. Adding order without a data dependency can hide an incorrect graph rather than fix it.

A cycle such as `A depends on B` and `B depends on A` has no valid topological execution order. The remedy is usually to identify the real shared input or prerequisite and represent it once, rather than adding more ordering constraints. Cycles are not merely a scheduler inconvenience: they often reveal that task responsibilities or module boundaries are tangled.

## Invalidation is the correctness hinge

The build system needs a rule for deciding when an output is stale. GNU Make's ordinary file rule compares modification times: a normal prerequisite newer than its target makes the target out of date. This is simple and effective, but timestamps are an approximation of content. A replaced file with preserved or coarse-grained timestamps may not be recognized as changed; an extracted archive can also make many files appear newer even when their contents did not change. Make offers order-only prerequisites for directory-like ordering edges that should not affect freshness.

Modern task-based tools can use declared task inputs and outputs, file snapshots, implementation identity, toolchains, and other task properties. Gradle's **up-to-date check** decides whether outputs already in the current build workspace remain valid for the declared task state. Its **build cache** can restore an output produced by a previous execution when the cache key matches. Bazel's action cache similarly associates actions and their declared inputs with results. The exact key calculation and task model vary by tool; it is inaccurate to describe every modern system as “just hashing all files with SHA-256.”

The key design rule is simpler: the task must declare every value that can change its output. Consider a generator whose output depends on a schema, a template, a generator version, a locale, and an environment variable. If it declares only the schema, changing the template or locale may leave the task marked up to date or produce a cache hit with the wrong result. A cache cannot compensate for an incomplete dependency model.

This is a correctness counterexample to “no changed source files means the output is unchanged”:

- the task reads `API_TOKEN` or `TARGET_PLATFORM` from the environment without declaring it;
- the task reads a file outside its declared input tree;
- the task embeds the current time or a random value in the output;
- the toolchain or generator binary changes but is not represented in the task state;
- a network response influences the output but is not pinned or captured as an input.

For each case, a cached result can be wrong even when tracked source files are identical. Either make the value an explicit, tracked input, remove the hidden dependency, or disable reuse for that work. Inputs that contain secrets should not be added to a cache key or artifact in a way that exposes the secret; model the output and credential boundary deliberately.

An output also needs a clear owner. If two tasks write the same file, task ordering may not be sufficient to make the build safe: parallel execution can expose races, and one task can overwrite another's result. Prefer one producer per output path and pass the artifact through declared dependencies.

```mermaid
flowchart LR
    DECL[Declared inputs and tool identity] --> KEY[Cache key or freshness decision]
    KEY --> HIT{Matching prior result?}
    HIT -->|yes| RESTORE[Restore or retain output]
    HIT -->|no| RUN[Execute action]
    RUN --> OUT[Declared outputs]
    HIDDEN[Clock, ambient environment, network, undeclared file] -. changes result .-> RUN
    HIDDEN -. missing from key .-> KEY
```

The dashed edges show the failure case. If an undeclared value affects the result but is absent from the key, identical declared inputs can incorrectly select a previous output. Adding more cache capacity does not fix this; a complete task contract does.

## Incremental build, output cache, and reproducibility

**Incrementality** means the tool can avoid work based on the current workspace's previous state. A task shown as up to date has not necessarily produced an artifact that can be reused on another machine.

A **build cache** stores task outputs and can reuse them when the relevant task identity and inputs match. Local caches reuse results from earlier workspaces on one machine; remote caches let other workers request shared results. In Gradle, task caching requires the task to declare inputs and outputs and be designed for cacheability. Not every task should be cached: a task that uploads a release or sends a notification has externally visible effects and cannot safely be treated as a pure file transformation.

**Hermeticity** means that an action depends only on declared, controlled inputs rather than accidental properties of the host machine or the wider network. A hermetic action is easier to cache, parallelize, and repeat in an isolated environment. It is a design property, not something obtained merely by running a command inside a container. The container image, mounted files, environment, network access, locale, clock, and toolchain may still introduce undeclared dependencies.

**Reproducibility** asks whether the same declared inputs and controlled toolchain produce the same output, often byte for byte. A build can be incremental but non-reproducible if it embeds a timestamp. A hermetic action can still be nondeterministic if it uses random data without a fixed seed. Pinning a dependency version helps, but full reproducibility may also require locking the resolved graph, pinning plugins and toolchains, controlling generated metadata, and preserving artifact provenance.

These properties form a practical chain:

```text
Complete input declaration → trustworthy invalidation → safe cache reuse
                                      ↓
                    controlled environment + deterministic action
                                      ↓
                          repeatable/reproducible output
```

Remote caching and remote execution are separate capabilities. A remote cache stores or serves prior action outputs. Remote execution runs an action on another worker. A tool can support one without the other. Both require a deliberate trust boundary: decide which jobs may write cache entries, who may read them, how credentials are supplied, and how artifacts are validated. A pull request from untrusted code should not automatically gain write access to a cache later consumed by a release build.

## Gradle's build model

Gradle separates **initialization**, **configuration**, and **execution**. Initialization discovers the participating projects; configuration evaluates build logic and constructs the task graph; execution runs the requested task actions. Registering tasks lazily and using providers can avoid configuring work that is not requested. The configuration cache stores configuration results under its own rules. It is distinct from the build cache, which stores outputs of cacheable tasks.

The following `Copy` task is a simple example of a typed task with well-defined source and destination properties. The built-in task type already models the files it reads and writes; do not replace a specialized task with an opaque `doLast` action just to make the build script shorter.

The example runs in the [companion lab](build-systems-lab/README.txt). Run it once with `./gradlew copyDocs --configuration-cache --no-daemon`, then run the same command again. In the tested Gradle 9.0.0 project, the second invocation reuses the configuration cache and marks `copyDocs` up to date. These statuses demonstrate two separate forms of reuse; they do not benchmark speed or show a remote output-cache hit.

```kotlin
plugins {
    base
}

tasks.register<Copy>("copyDocs") {
    from(layout.projectDirectory.dir("src/docs"))
    into(layout.buildDirectory.dir("docs"))
    include("**/*.md")
}
```

If a developer adds a task action that reads arbitrary files through `File.readText()` or calls `System.getenv()` during configuration, the build system may not see the dependency or may make configuration slower and less reusable. Use task properties, provider APIs, and supported task types to express values at the correct phase. Reading a provider inside a task action can make the value available when the task runs, but a task that uses that value to produce output must still model the relevant value as an input when required for correct invalidation and caching.

Gradle's version catalogs (usually `gradle/libs.versions.toml`) provide aliases for dependency coordinates and plugin versions. They make declarations easier to share, but they do not by themselves force every transitive dependency to the same version or replace dependency locking and constraints. Dependency resolution is a related subsystem with its own rules; see [[dependency-resolution]].

A cache configuration is a policy decision, not simply an optimization switch. A common setup lets continuous integration publish results and lets developer machines read them. Store credentials in the CI secret manager or an equivalent protected facility; do not commit tokens to `settings.gradle.kts`, print them into logs, or allow untrusted jobs to write entries used by trusted builds. Start with a local cache and measured build outcomes before introducing a shared cache.

## Tool families and trade-offs

The table compares common approaches at a high level. These are tendencies, not complete descriptions of every plugin or project setup.

| Tool or family | Typical model | Useful when | Cost or limit to understand |
|---|---|---|---|
| GNU Make | File targets, prerequisites, recipes; timestamp freshness for ordinary file rules | Small native builds, shell-driven automation, or a transparent file graph | Shell/platform assumptions and manually maintained dependencies can make large graphs fragile. |
| Maven | Lifecycle phases execute plugin goals in a conventional project structure | JVM projects that benefit from standardized conventions and plugin ecosystems | Lifecycle and plugin behavior need to be understood; XML verbosity is only one trade-off. |
| Gradle | Task graph with a programmable Kotlin/Groovy DSL, lazy configuration, input/output tracking, and optional caches | Multi-language/JVM builds that need flexible task composition and incremental work | Flexible build logic can become a second application with its own complexity and compatibility surface. |
| Bazel | Declared targets/actions designed for scalable graph analysis, caching, and optional remote execution | Large repositories that need explicit dependency boundaries and coordinated distributed builds | Teams must invest in rules, toolchains, repository setup, and hermeticity discipline. |
| Nx or Turborepo | Workspace/task orchestration with project graphs and task caching | JavaScript/TypeScript monorepos where package boundaries and affected targets matter | Their graph and cache semantics depend on workspace configuration and plugins; inspect what the tool actually tracks. |

A build system is not “faster” merely because it has a daemon or cache. The same project can make Gradle, Maven, Bazel, or Make appear faster or slower depending on dependency analysis, configuration work, task granularity, compiler behavior, cache hit rate, storage, parallel capacity, and how the benchmark is measured. Compare clean builds, no-op builds, and representative one-file changes separately. Record the machine, tool versions, and cache state; avoid quoting one elapsed time as a universal property of a tool.

### A research lens: scheduling and rebuilding are separate choices

Mokhov, Mitchell, and Peyton Jones analyze build systems by separating the task model, scheduling algorithm, and rebuilding strategy. For example, their paper describes Make's familiar file-time approach with a topological scheduler, and studies Bazel as a system that may restart work when dependencies are discovered dynamically. These are classifications of the implementations and abstractions examined in that paper, not permanent labels for every future release of either product. The useful lesson is that two tools can both expose a DAG yet differ in how they discover dependencies, decide what became dirty, and respond when a task reveals new prerequisites.

This research model explains why “incremental build” is not one algorithm. A timestamp-based file graph, task input snapshots, and a dynamic dependency trace each carry different metadata and make different trade-offs. A topological scheduler can run known independent work without waiting for dynamically discovered edges; a restarting scheduler can accommodate dependencies found during evaluation but may redo work. Real systems combine techniques, so use the paper to understand the design space and current official manuals to verify today's behavior.

## Diagnose the common failure modes

**A task runs every time.** Check whether it declares its actual inputs and outputs, whether an output is recreated nondeterministically, whether a task is intentionally non-cacheable, and whether a preceding step deletes the output. Do not add fake outputs to trick the build system into skipping work.

**A task is skipped or restored when it should have changed.** Look for undeclared files, environment variables, generated sources, compiler flags, toolchain versions, locale, and network inputs. This is a correctness bug before it is a performance bug. Add the dependency to the task model and test the invalidation case.

**A build is slow even for a help or inspection command.** Separate configuration-time work from task actions. Avoid eagerly scanning large source trees, resolving unrelated configurations, or performing network I/O while configuring the project. Use lazy task registration and providers, then measure configuration separately from task execution.

**A cycle appears in the task graph.** Draw the actual data flow. If two tasks need a common generated input, create one producer for it; if tasks only require ordering, use an ordering rule only when that is truly the contract. A task graph should represent artifact dependencies, not encode an imagined step-by-step script.

**The build is fast locally but fails on CI or another developer's machine.** Compare the toolchain, operating system, locale, environment, filesystem case behavior, dependency resolution, and network access. Reproduction in a clean checkout or isolated worker can expose hidden host dependencies. Record the exact command and tool versions rather than relying on “works on my machine.”

**The remote cache gives surprising results.** First verify the input contract and writer trust. Then inspect task identity, plugin/toolchain changes, cache configuration, and output ownership. Deleting all caches can hide the diagnosis and impose a large cost; invalidate narrowly after understanding why an entry was wrong.

## A design and review checklist

For each custom task or build step, answer these questions before optimizing it:

- What exact files, values, tools, environment variables, and network data can affect the output?
- Are all of those dependencies declared, and are the outputs written only to owned paths?
- Is the action deterministic for that declared state? If not, should it be cached at all?
- Does this edge mean “needs the output,” or only “must run after”? Is there an actual dependency?
- Can independent tasks run concurrently without writing the same outputs or sharing mutable state?
- Does a second identical invocation do less work, and does a relevant input change invalidate exactly the expected outputs?
- Is configuration work paid on commands that do not need the task?
- Who can write to a remote cache, who can read it, and can an untrusted job influence a trusted release?
- Are toolchains, plugins, dependency versions, and the resolved dependency graph controlled sufficiently for the repeatability the project requires?

A useful test has two parts: a positive case (the output changes when a relevant input changes) and a negative case (an unrelated change does not force unnecessary work). A cache test should also compare a clean execution with a cache-restored execution. If they differ, the task contract or tool behavior is wrong; do not suppress the mismatch.

## Check your understanding

1. In the Make example, why is `src/message.txt` a normal prerequisite but `build` an order-only prerequisite?
2. What is the difference between a dependency edge and an ordering-only constraint in a task graph?
3. Name two values other than source files that could make a code generator's output change.
4. Why can a task with missing inputs produce an incorrect remote-cache hit even when its cached output has a valid content hash?
5. How does Gradle's build cache differ from its configuration cache?
6. Can a hermetic build still be nondeterministic? Give an example.
7. Why are remote caching and remote execution different features?
8. What should you benchmark separately when evaluating whether a build-system change helped?

## Connections and further reading

- [[module-systems]] explains how module boundaries affect dependency graphs, compilation units, and visibility. A module graph informs the build graph, but the two are not the same abstraction.
- [[dependency-resolution]] covers repositories, version constraints, transitive dependencies, locking, and reproducible dependency selection.
- [[ci-cd-pipelines]] shows how the build becomes one stage in a delivery pipeline, where artifact identity, provenance, credentials, and untrusted changes matter.
- Mokhov, Mitchell, and Peyton Jones, [“Build Systems à la Carte: Theory and Practice”](https://www.microsoft.com/en-us/research/publication/build-systems-a-la-carte/) ([full journal paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2020/04/build-systems-jfp.pdf)) — a research framework for comparing build systems as combinations of task models, scheduling and rebuilding choices. Read the paper rather than reducing the design space to one tool ranking.
- The [GNU Make manual: rule syntax](https://www.gnu.org/software/make/manual/html_node/Rule-Syntax.html) and [prerequisite types](https://www.gnu.org/software/make/manual/html_node/Prerequisite-Types.html) document file dependencies and order-only edges.
- The [Gradle build lifecycle](https://docs.gradle.org/current/userguide/build_lifecycle.html), [incremental build](https://docs.gradle.org/current/userguide/incremental_build.html), [build cache](https://docs.gradle.org/current/userguide/build_cache.html), [configuration cache](https://docs.gradle.org/current/userguide/configuration_cache.html), [task configuration avoidance](https://docs.gradle.org/current/userguide/task_configuration_avoidance.html), [task best practices](https://docs.gradle.org/current/userguide/best_practices_tasks.html), [dependency management](https://docs.gradle.org/current/userguide/dependency_management.html), and [version catalogs](https://docs.gradle.org/current/userguide/version_catalogs.html) explain the current Gradle contracts cited here.
- The [Maven build lifecycle guide](https://maven.apache.org/guides/introduction/introduction-to-the-lifecycle.html) distinguishes lifecycle phases and plugin goals.
- Bazel's current guides to [remote caching](https://bazel.build/remote/caching) and [hermeticity](https://bazel.build/basics/hermeticity) describe declared actions, shared results, and environment isolation.
- The companion Make and Gradle examples are small executable contracts, not a comparative performance study.

---

*Last substantively reviewed: 2026-11-06.*
