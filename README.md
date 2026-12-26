# Tech Knowledge Vault

A technical learning reference connecting computer science, software engineering, platforms, and AI systems. Chapters aim to explain mechanisms, work through examples, and show how concepts depend on one another.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

The vault is being translated and technically reviewed chapter by chapter. The [AI engineering path](400-ai-ml/ai-engineering-moc.md) is one connected English sequence; reviewed material now also spans computer science, Android, backend and distributed systems, databases, and software engineering. Many chapters still await translation or editorial review. The [technical audit](900-system/_audits/knowledge-base-audit-2026-10-21.md) and [translation record](900-system/_audits/english-migration-2026-10-27.md) distinguish completed work from material awaiting review.

## Start with a question

| Goal | Starting point |
|---|---|
| Explore the whole vault | [Home](900-system/Home.md), the main navigation page |
| Learn algorithms | [Algorithm patterns](100-foundations/cs-fundamentals/patterns/patterns-overview.md) |
| Develop for Android | [Android overview](200-platforms/android/01-fundamentals/android-overview.md) |
| Develop for iOS | [iOS overview](200-platforms/ios/01-fundamentals/ios-overview.md) |
| Build an AI feature | [AI engineering path](400-ai-ml/ai-engineering-moc.md), from requirements through evaluation and service reliability |
| Design a system | [Architecture overview](300-systems/architecture/architecture-overview.md) |
| Reason about replicated state and failures | [Distributed-systems learning route](300-systems/architecture/architecture-distributed-systems.md), with reviewed consistency, quorum, and consensus chapters |
| Prepare for an interview | [Career materials](500-craft/career/) |

The vault serves developers learning a new platform, engineers deepening their understanding of systems, interview candidates, and technical leaders. Your experience may differ across subjects. Follow prerequisites and demonstrate the exercises rather than treating a job title as a universal knowledge level.

## Other ways into the material

| Approach | Entry points |
|---|---|
| By role | [Mobile Developer](900-system/_views/roles/role-mobile-developer.md) · [Tech Lead](900-system/_views/roles/role-tech-lead.md) · [Backend Engineer](900-system/_views/roles/role-backend-engineer.md) · [Interview Candidate](900-system/_views/roles/role-interview-candidate.md) |
| Follow one concept across systems | [Concurrency](900-system/_views/concepts/concept-concurrency-everywhere.md) · [Memory](900-system/_views/concepts/concept-memory-management.md) · [Architecture](900-system/_views/concepts/concept-architecture-patterns.md) · [Dependency Injection](900-system/_views/concepts/concept-dependency-injection.md) · [Testing](900-system/_views/concepts/concept-testing-strategies.md) · [Build Systems](900-system/_views/concepts/concept-build-systems.md) |
| Diagnose a problem | [App Performance](900-system/_views/problems/problem-app-performance.md) · [Interview Preparation](900-system/_views/problems/problem-interview-preparation.md) · [Team Not Shipping](900-system/_views/problems/problem-team-not-shipping.md) |
| Compare a decision | [DI Framework](900-system/_views/decisions/decide-di-framework.md) · [Architecture](900-system/_views/decisions/decide-architecture-pattern.md) · [Database](900-system/_views/decisions/decide-database-approach.md) · [Cross-Platform Strategy](900-system/_views/decisions/decide-cross-platform-strategy.md) · [API Style](900-system/_views/decisions/decide-api-style.md) |
| Build a project | [Android App](900-system/_views/build-guides/build-production-android-app.md) · [iOS App](900-system/_views/build-guides/build-production-ios-app.md) · [KMP Library](900-system/_views/build-guides/build-kmp-shared-library.md) · [AI Feature](900-system/_views/build-guides/build-ai-powered-feature.md) |
| Prepare for an interview format | [Senior Android](900-system/_views/interview-bundles/interview-android-senior.md) · [System Design](900-system/_views/interview-bundles/interview-system-design.md) · [Behavioral](900-system/_views/interview-bundles/interview-behavioral-leadership.md) |
| Look something up | [Maturity Ladder](900-system/_views/maturity-ladder.md) · [Quick Reference](900-system/_views/quick-reference.md) · [Glossary](900-system/_views/glossary-index.md) · [What’s New](900-system/_views/whats-new.md) |

## Knowledge zones

The five numbered zones group related material. They are not a mandatory five-step curriculum: an AI project may require database transactions before mobile UI development, and communication skills matter throughout.

| Zone | Contents | Markdown files, October 27, 2026 |
|---|---|---:|
| `100-foundations` | Algorithms, data structures, memory, compilation, type systems, programming, operating systems | 129 |
| `200-platforms` | Android, iOS, Swift, JVM and Kotlin, Kotlin Multiplatform, cross-platform comparisons | 324 |
| `300-systems` | Architecture, databases, networking, security, DevOps, cloud infrastructure | 94 |
| `400-ai-ml` | Model foundations, retrieval, evaluation, agents, inference, deployment, tutorials | 40 |
| `500-craft` | Leadership, communication, career development, thinking, design references | 149 |

These are file counts, not counts of reviewed chapters or evidence of instructional completeness. Navigation and system documents are counted separately in the audit inventory.

## Algorithm patterns

Pattern recognition helps when it follows an understanding of the problem’s constraints. The [pattern map](100-foundations/cs-fundamentals/patterns/patterns-overview.md) connects the techniques below to full explanations.

| Technique | Questions it helps answer |
|---|---|
| Two pointers | Can ordered traversal avoid comparing every pair? |
| Binary search | Is there an ordered boundary or monotone predicate to locate? |
| Hash maps | Do we need frequencies, grouping, or fast key lookup? |
| Sliding windows | Can a contiguous range be updated as its boundaries move? |
| Fast and slow pointers | Does a linked progression contain a cycle? |
| Cyclic sort | Can bounded integer values identify their intended positions? |
| DFS and BFS | How should we explore a graph or tree? BFS also finds shortest paths in unweighted graphs |
| Backtracking | Can partial candidates be extended or rejected systematically? |
| Dynamic programming | Do repeated subproblems and their dependencies allow reuse? |
| Heaps and top-k selection | Can we retain the most relevant items without fully sorting everything? |
| Union–find | How do connected components change as sets are joined? |
| Tries | Which keys share a prefix? |
| KMP and the Z-function | How can we reuse earlier comparisons in string matching? |
| Suffix arrays and LCP | How can ordered suffixes support substring queries? |
| Segment trees | How do we combine range queries with updates? |

Difficulty depends on the problem and the reader’s preparation; a technique’s name does not determine a universal level.

## Repository structure

```text
tech/
├── 100-foundations/
│   ├── cs-fundamentals/       # Algorithms and data structures
│   ├── cs-foundations/        # Memory, compilation, types, interoperability
│   ├── programming/           # Principles, patterns, testing
│   └── operating-systems/     # Processes, scheduling, files, devices
├── 200-platforms/
│   ├── android/
│   ├── ios/
│   ├── swift/
│   ├── jvm/
│   ├── kotlin-multiplatform/
│   └── cross-platform/
├── 300-systems/
│   ├── architecture/
│   ├── databases/
│   ├── networking/
│   ├── security/
│   ├── devops/
│   └── cloud/
├── 400-ai-ml/
│   ├── 01-foundations/
│   ├── 02-core-skills/
│   ├── 03-advanced/
│   ├── 04-agents/
│   ├── 05-production/
│   ├── 06-specialized/
│   ├── 07-tutorials/
│   └── examples/              # Runnable teaching code and local tests
├── 500-craft/
│   ├── leadership/
│   ├── career/
│   ├── communication/
│   ├── thinking/
│   └── design-references/
├── 800-resources/
└── 900-system/
    ├── Home.md
    ├── _MOCs/                 # Maps of content
    ├── _views/                # Role, concept, and problem entry points
    ├── _meta/                 # Editorial standards
    ├── _plans/                # Existing learning routes and coverage maps
    ├── _templates/
    ├── _audits/               # Review scope and evidence
    └── _checks/               # Structural validation
```

## How to learn with the vault

Start with an overview or map of content, usually called a **MOC**. Follow prerequisite links when the chapter relies on a mechanism you cannot yet explain. Run a worked example, change one condition, and predict the result before executing it. A failed prediction identifies something useful to investigate.

Revised chapters use causal explanations, examples and counterexamples, exercises with explained answers, and links that describe their purpose. These are editorial goals, not a claim that every existing page already meets the standard. Chapter length and diagram frequency follow the explanation rather than fixed quotas. See the [depth standard](900-system/_meta/depth-standard.md) and [reader levels](900-system/_meta/content-levels.md).

Overview chapters establish scope and entry points. Deep dives develop mechanisms and tradeoffs. References help retrieve a detail. Tutorials guide reproducible work. These formats have different purposes; no fixed line count measures their quality.

Obsidian callouts can hold collapsible exercise answers, Mermaid can show event or data flow, and MathJax can render formulas. Optional Dataview and Spaced Repetition plugins support dashboards and flashcards. They are not required to read the core explanations. Consult the [learning-system guide](900-system/_meta/learning-system-guide.md) and [plugin guide](900-system/_meta/recommended-plugins.md), whose older recommendations also remain subject to review.

The [Home page](900-system/Home.md) links both subject-specific paths and paths that alternate related subjects. The latter connect backend engineering, mobile development, interviews, technical leadership, and general software foundations. Schedules are planning aids; competence requires practice and feedback.

## Reading the files

To use [Obsidian](https://obsidian.md/), clone the repository and open its directory as a vault:

```sh
git clone https://github.com/tech1ee/techknowledgebase.git
```

Begin with [Home](900-system/Home.md). The files are ordinary Markdown and can also be read in a text editor or on GitHub. Obsidian-style `[[note]]` links may require manual file lookup in readers that do not support them; short names can refer to notes elsewhere in the vault. Rendering of callouts, diagrams, and formulas varies by reader.

## Contributing

Report a concrete error in an issue or propose a correction through a pull request. Explain the affected claim or learning step and provide the relevant source or reproducible check. Preserve working links and distinguish an editorial translation from a technical update.

## License

MIT License; see [LICENSE](LICENSE).
