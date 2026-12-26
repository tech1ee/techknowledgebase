---
title: "Dependency Resolution: From Version Requests to a Usable Graph"
created: 2026-01-09
modified: 2026-11-06
aliases:
  - "Dependency Resolution: как разрешаются зависимости"
type: deep-dive
status: reviewed
confidence: high
lang: en
sources_checked: 2026-11-06
tags:
  - topic/programming
  - programming/dependencies
  - gradle
  - npm
  - maven
  - type/deep-dive
  - level/intermediate
related:
  - "[[module-systems]]"
  - "[[build-systems-theory]]"
  - "[[security-overview]]"
prerequisites:
  - "[[module-systems]]"
reading_time: 20
difficulty: 5
---

# Dependency resolution: from version requests to a usable graph

A project rarely uses only the libraries that appear in its source files. A direct dependency may itself require other packages; those transitive dependencies become part of the resolved graph too. Before a compiler or runtime can use them, a package manager must interpret version requests, read repository metadata, select components, and build the files appropriate to a particular configuration or platform.

That process is **dependency resolution**. It answers questions such as: Which version of `shared` satisfies the requests made along all paths? Does this configuration include the implementation at runtime, or only types at compile time? Which artifact variant matches this target? A **lock file** can preserve the selected versions, while checksum or signature verification can separately help check the downloaded bytes.

These are connected decisions, but they are not one feature. A version catalog names versions; a platform or BOM can provide constraints; a resolver selects a graph; a lock file records selected versions; an integrity policy checks artifacts. None of these alone proves that an upgrade is compatible or safe.

## Begin with a graph, not a slogan

Suppose a program uses `alpha` and `beta`. Both depend on a component called `shared`, but request different versions:

```text
application
├── alpha 1.0 ──┐
│               ├── shared 1.0
└── beta 1.0 ───┘
                └── shared 2.0
```

What happens next depends on the ecosystem and its declared policy. Gradle normally selects the highest requested version for a module in the configuration being resolved. Maven uses nearest-definition mediation and, when versions are at the same depth, the first declaration wins. npm constructs an install tree and can keep multiple versions when one shared placement cannot satisfy all consumers. NuGet has its own documented restore rules. There is no universal “newest wins” algorithm, and having one version of every package is not a universal requirement.

The same input metadata can therefore lead to different resolved graphs in different tools. The resolver's answer is not a compatibility proof: a newer library may have removed an API that an older caller uses. “Version 2 won” tells you what was selected, not whether the combination behaves correctly.

A useful mental model is a pipeline:

```mermaid
flowchart LR
    DECL[Manifests and version requests] --> META[Repository metadata and package rules]
    META --> GRAPH[Resolved components and variants]
    GRAPH --> FILES[Artifacts for a configuration or target]
    POLICY[Repositories, platforms, constraints, overrides] --> META
    LOCK[Lock state] --> GRAPH
    VERIFY[Checksum/signature policy] --> FILES
```

The build system decides which configuration to resolve and when; the package resolver decides which components satisfy that request. The compiler and runtime then consume different subsets of the result. See [[build-systems-theory]] for task graphs, invalidation, and build caches, and [[module-systems]] for the boundaries that make dependencies visible to other components.

## Requests, constraints, and selections

A declaration such as `implementation("group:module:2.4.1")` requests a component. A range such as `^2.4.1` in npm permits a set of versions according to npm's range rules. A **constraint** narrows or influences what may be selected if a component enters the graph; it does not necessarily add the component by itself. A **platform** or **BOM** groups version recommendations for related libraries. An **override** or force can replace a transitive request. A **lock** records a prior selection for a defined scope.

Keeping these concepts separate makes build files easier to reason about:

| Mechanism | Main job | What it does not prove |
|---|---|---|
| Version catalog or manifest | Gives a name and declared request for a dependency | That every transitive request follows the same version |
| Constraint or platform/BOM | Influences compatible version selection | That the selected libraries are behaviorally compatible |
| Resolver | Produces a component graph for a configuration/target | That source APIs or runtime behavior remain compatible |
| Lock file | Records selected versions within tool-specific scope | Artifact integrity, trustworthiness, or identical outputs on every platform |
| Checksum/signature verification | Checks downloaded artifact bytes against trusted metadata | That the artifact itself is benign or the publisher's key was trustworthy when first accepted |

## Version numbers are promises, not compatibility tests

Semantic Versioning (SemVer) 2.0.0 describes a version as `MAJOR.MINOR.PATCH`: the publisher promises that a major increment signals incompatible API changes, a minor increment adds backward-compatible functionality, and a patch increment fixes bugs compatibly. The promise depends on the publisher's definition of its public API and on users respecting the spec. It cannot guarantee that every project, plugin, binary interface, or behavior remains compatible.

A version range is a separate language interpreted by a package manager. SemVer's core specification defines version identifiers; it does not define every ecosystem's range syntax or resolution behavior. For example, npm understands range forms such as `^2.4.1` under npm's own rules. A caret range is not a lock: a future install may select another version that still satisfies the range.

Pre-release identifiers also matter. A request for a stable release does not necessarily include a pre-release such as `2.0.0-rc.1`; the package manager's range rules decide this. Do not assume that version strings are timestamps, that “larger” means “safer,” or that a publisher's SemVer promise replaces tests against your application.

## How common ecosystems make different choices

| Ecosystem | What to expect | Practical diagnostic |
|---|---|---|
| Gradle | Resolves a graph per configuration and selects the highest requested version for a module by default; rich constraints, platforms, forces, substitutions, attributes, and rules can change the result. | `dependencies` shows the graph; `dependencyInsight` shows paths and why a version was selected. |
| Maven | Mediates competing versions by nearest definition; if candidates have equal depth, the first declaration wins. Dependency management can supply versions without adding every managed dependency. | `mvn dependency:tree` shows paths; an optional Enforcer convergence rule can fail on version disagreement. |
| npm | Builds an ideal dependency tree. It can share a compatible package placement and can install multiple versions when constraints conflict. The physical `node_modules` layout is not the resolver algorithm itself. | `npm ls` displays the installed tree; `npm explain <package>` explains why it is present. |
| pnpm | Uses a content-addressable store and a symlinked `node_modules` layout. Package selection and on-disk placement are distinct questions; the layout helps avoid relying on many undeclared hoisted packages. | Inspect the lock file and use package-manager diagnostics; do not infer a universal resolver policy from folder shape alone. |
| NuGet | PackageReference restore applies NuGet-specific rules, including lowest applicable version, floating versions, direct-dependency-wins, and cousin-dependency handling. | Inspect the restore graph and the rule that selected a package; do not apply Maven or Gradle rules to NuGet. |

These are defaults and ecosystem-specific rules, not immutable laws. Repository metadata, configuration, lock state, plugin versions, target frameworks, peer dependencies, and package-manager releases can affect the result. When investigating a build, record the tool version and the configuration you resolved.

### A concrete diamond: same graph, different policy

The companion lab contains a tiny local Maven-format repository. `alpha:1.0` requests `shared:1.0`; `beta:1.0` requests `shared:2.0`. It is intentionally synthetic so the graph can be inspected without downloading third-party artifacts:

```gradle-kotlin
plugins {
    java
}

repositories {
    maven {
        name = "localFixtures"
        url = uri(layout.projectDirectory.dir("repository"))
    }
}

dependencies {
    runtimeOnly("org.example:alpha:1.0")
    runtimeOnly("org.example:beta:1.0")
}

dependencyLocking {
    lockAllConfigurations()
}
```

Run `./gradlew dependencies --configuration runtimeClasspath --offline`. Gradle reports that `shared:1.0` was upgraded to `2.0` by conflict resolution. Then run `./gradlew dependencyInsight --dependency shared --configuration runtimeClasspath --offline`; it shows both paths and the selection reason.

The version is not upgraded because `beta` is intrinsically more important. Gradle's default conflict policy selects the higher requested version for this module. If this exact graph were resolved by Maven, both paths have equal depth and Maven's documented tie rule would select the first declaration. That contrast is useful because it disproves the idea that a dependency graph alone determines the result.

```mermaid
flowchart TB
    ROOT[Application] --> A[alpha 1.0]
    ROOT --> B[beta 1.0]
    A --> C1[shared 1.0]
    B --> C2[shared 2.0]
    C1 --> G[Resolver policy]
    C2 --> G
    G --> GR[Gradle default: shared 2.0]
    G --> MV[Maven: shared 1.0 when alpha is declared first at equal depth]
```

Now generate lock state:

```bash
./gradlew dependencies --configuration runtimeClasspath --write-locks --offline
cat gradle.lockfile
./gradlew dependencies --configuration runtimeClasspath --offline
```

The lock records `shared:2.0` for `runtimeClasspath`; a later resolution uses that locked selection. The example proves only this small Gradle configuration's selected graph and lock behavior. It does not show that version 2 is API-compatible, secure, or the right version for a real application. The full fixture and captured output are in the [companion lab](dependency-resolution-lab/README.txt).

## Coordinate the versions you intend to use

### Gradle constraints and platforms

A Gradle version catalog (`gradle/libs.versions.toml`) centralizes aliases and declared versions. It helps authors reuse names and avoid scattered literals. It does not itself add every library, align all transitive dependencies, or freeze the selected graph.

A **dependency constraint** can influence the version of a module if it appears in the resolved graph. Gradle supports rich version declarations such as preferred, required, strict, rejected, or ranged versions. Use the weakest rule that expresses the real policy; a strict range can make a build fail when another dependency needs a version outside it, while a force can hide that conflict rather than resolve its cause.

A **platform** carries constraints for a set of related modules. Importing a Maven BOM is one way to align a library family. A regular Gradle platform contributes constraints; `enforcedPlatform` is stronger and can force versions through consumers, so use it deliberately. A BOM coordinates versions; it does not test that the selected set is compatible with your code.

```kotlin
dependencies {
    implementation(platform("org.example:widget-bom:4.2.0"))
    implementation("org.example:widget-core")
    implementation("org.example:widget-json")
}
```

The coordinates in this snippet are illustrative, not a published product. When using a real BOM, check its author, version, supported modules, and compatibility guidance. In Maven, an imported BOM in `dependencyManagement` supplies managed versions; it does not mean every managed module is automatically a direct dependency.

### Locking and artifact verification

A lock file answers “which versions did this project resolve in this scope?” It is valuable when ranges, changing modules, or transitive metadata could lead to a different selection on a later install. Generate it with the project’s supported package-manager command, review the diff, and commit it where the ecosystem expects. Update it intentionally as part of a tested change.

A lock file has limits. It does not ensure that a repository returns the same bytes for a coordinate, validate a publisher, prevent malicious code in a dependency, or guarantee that different operating systems produce identical application binaries. For stronger artifact integrity, tools such as Gradle support checksum and signature verification. The trust bootstrap matters: generating an allowlist from whatever an untrusted repository currently serves and accepting it blindly merely records that first response.

For npm, `package-lock.json` records the resolved install tree and should usually be committed for applications. `npm ci` requires a synchronized lock file, removes an existing `node_modules`, and does not rewrite the manifest or lock during installation. If lock generation used flags that change tree shape, CI must use the same configuration. For published libraries, follow the ecosystem's package policy: consumers often resolve the library's ranges as part of their own graph rather than treating the publisher's lock as the consumer's lock.

## Scope, variants, and the classpath

Resolution happens for a particular configuration or target, not for an abstract project-wide list. Gradle's `compileClasspath`, `runtimeClasspath`, and test configurations may include different artifacts. In a JVM library, `api` can expose a dependency to consumers' compile classpaths; `implementation` keeps it out of that exposed compile API while still using it in the library's own compile and runtime classpaths. `compileOnly` and `runtimeOnly` each describe narrower classpath roles. These are publication/usage-scope decisions; they do not implement the architectural Dependency Inversion Principle by themselves.

A dependency can resolve successfully and still be absent from the runtime package if it was declared in the wrong scope. Conversely, a runtime-only database driver may be required at execution even though source code compiles without importing its classes directly. When a program reports `ClassNotFoundException` or `NoClassDefFoundError`, inspect the exact runtime configuration or packaged artifact rather than assuming that resolution failed everywhere.

Platform attributes add another dimension. A project targeting a particular JVM, Android API level, operating system, architecture, or native target may select different variants. Two components with the same module name do not necessarily mean one identical file is usable in every configuration. This is one reason “one version per package” is a poor universal model.

## Diagnose the selected graph

Start with the resolved configuration that fails. Do not guess from the build file's declared version alone.

1. **Find the path.** Identify the direct dependency that introduces the disputed module and follow its transitive metadata.
2. **Ask the resolver why.** Use Gradle `dependencyInsight`, Maven `dependency:tree`, or npm `explain` to see paths, constraints, and the selected version.
3. **Inspect the configuration.** Check compile versus runtime, test scope, platform variant, peer or optional dependencies, and the target toolchain.
4. **Check the selection rule.** Determine whether the version came from a range, a platform/BOM, a constraint, an override, a direct dependency, a lock, or a resolver default.
5. **Change the smallest policy surface.** Prefer correcting a declared range or platform constraint over a global force. If incompatibility is real, align or upgrade the callers, add a tested substitution, or fail clearly on conflict.
6. **Test a clean restore.** A warm cache or preexisting `node_modules` can conceal metadata or undeclared-dependency problems. Use the package manager's clean/locked-install mode in CI.
7. **Review the change.** A lock-file diff is a graph change. Check why each important transitive dependency changed and run tests on affected consumers.

A convergence rule can be useful when an organization wants one version of a component throughout a Maven graph. It is a policy check, not Maven's default selection algorithm. Similarly, Gradle's `failOnVersionConflict()` opts into failing when version conflicts occur; it is distinct from the normal highest-requested-version selection.

## Failure patterns and safer responses

**“It compiled here, but a consumer cannot compile.”** A public library may expose a type from a dependency that was declared as `implementation`. Decide whether that type is intentionally part of the API; use `api` only when consumers need the dependency on their compile classpath, or hide the third-party type behind your own public abstraction.

**“The lock file changed unexpectedly.”** Compare the declared ranges, repository metadata, package-manager version, configuration flags, platform/BOM, and the exact resolver paths. A lock diff is evidence of a selection change, not a reason to accept it without review.

**“A package is importable even though we never declared it.”** In npm layouts, a dependency may be reachable because of hoisting or the current tree shape. That is a phantom dependency: add the direct declaration if the project uses the package, then verify with a clean install. A different tree or stricter layout may expose the mistake.

**“An override fixed the build; can we stop?”** An override can move every consumer to a version its authors did not request. Confirm API/binary compatibility, read release notes, test the dependency paths, and remove the override when an upstream correction is available. Prefer a targeted constraint or explicit policy with a reason over an undocumented global force.

**“The same version number produced different bytes.”** Version locking alone does not verify artifact content. Compare checksums, repository endpoints and provenance; enable supported integrity verification with a reviewed trust bootstrap. A checksum proves equality with the trusted expected digest, not benign behavior.

**“The graph has a cycle.”** That is usually a module or project-structure problem, not a version conflict. Resolver rules cannot turn cyclic module design into a clean dependency direction. See [[module-systems]] and revisit which component owns the shared contract.

## A review checklist

Before approving a dependency change, ask:

- Is this direct dependency actually used, and is its scope appropriate?
- Which transitive paths bring in the disputed module?
- What selection rule chose this version, and which package-manager version applied it?
- Do ranges express supported compatibility, or merely delay an explicit update?
- Would a platform, BOM, or constraint express a family-wide policy more clearly than a force?
- Is the lock file generated, reviewed, and consistent with the package-manager configuration used in CI?
- Are artifact checksums/signatures verified from a trust source independent of the artifact download being checked?
- Could the update affect several modules, target variants, peer dependencies, or runtime behavior?
- Do tests cover the consumers and runtime paths that depend on this library?

A useful update is not “newest is always best” or “pin everything forever.” It is an explicit, reviewable decision about supported versions, resolved paths, trust, and the behavior that the project relies on.

## Check your understanding

1. How are a version catalog, a constraint, a lock file, and a checksum-verification rule different?
2. In the local diamond, why does Gradle select `shared:2.0`? What would Maven choose for equal-depth paths if `alpha` is declared first?
3. Can an npm install tree contain two versions of the same package? Why might one version be nested?
4. Does an npm `^2.4.1` request lock the project to one exact version?
5. Why is `api` versus `implementation` a classpath/publication choice rather than a version-conflict strategy?
6. What does a lock file fail to prove about artifact bytes and software safety?
7. Which command would you use to learn why `shared` is present in Gradle? In npm?

## Connections and further reading

- [[module-systems]] explains module boundaries and exposed APIs. A module graph and a resolved package graph influence one another, but they answer different questions.
- [[build-systems-theory]] explains how a build task consumes resolved artifacts and why the same source can behave differently when inputs or toolchains change.
- [[security-overview]] frames dependency review as one control in a wider threat model. A lock file is not a malware scanner or provenance proof.
- [[android-dependencies]] applies variant and dependency-selection reasoning to Android projects.
- Gradle’s official guides: [dependency management](https://docs.gradle.org/current/userguide/dependency_management.html), [dependency constraints](https://docs.gradle.org/current/userguide/dependency_constraints.html), [platforms and BOMs](https://docs.gradle.org/current/userguide/platforms.html), [dependency locking](https://docs.gradle.org/current/userguide/dependency_locking.html), [dependency verification](https://docs.gradle.org/current/userguide/dependency_verification.html), and [viewing and debugging dependency graphs](https://docs.gradle.org/current/userguide/viewing_debugging_dependencies.html).
- Apache Maven’s [dependency mechanism](https://maven.apache.org/guides/introduction/introduction-to-dependency-mechanism.html) documents transitive dependencies, scopes, BOM imports and nearest-definition mediation. The optional [dependency convergence rule](https://maven.apache.org/enforcer/enforcer-rules/dependencyConvergence.html) can reject version disagreement.
- npm’s current guides to [`npm install`](https://docs.npmjs.com/cli/v11/commands/npm-install), [`package.json`](https://docs.npmjs.com/cli/v11/configuring-npm/package-json), [`package-lock.json`](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json), [`npm ci`](https://docs.npmjs.com/cli/v11/commands/npm-ci), and [`npm explain`](https://docs.npmjs.com/cli/v11/commands/npm-explain) describe requests, tree construction, lock state, clean installs and graph diagnosis.
- pnpm documents its [symlinked `node_modules` structure](https://pnpm.io/symlinked-node-modules-structure); the directory layout should not be confused with the general idea of dependency resolution.
- The [SemVer 2.0.0 specification](https://semver.org/spec/v2.0.0.html) defines version identifiers and publisher compatibility promises. It does not define npm's entire range syntax.
- Microsoft’s [NuGet dependency-resolution rules](https://learn.microsoft.com/en-us/nuget/concepts/dependency-resolution) and [PackageReference guidance](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files) show why resolver policies must be learned per ecosystem.
- The [companion lab](dependency-resolution-lab/README.txt) uses synthetic local POM metadata to demonstrate a Gradle version conflict and lock file without downloading third-party packages.

---

*Last substantively reviewed: 2026-11-06.*
