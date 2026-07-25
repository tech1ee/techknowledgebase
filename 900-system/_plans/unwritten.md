---
title: "Ненаписанное: реестр запрошенных, но отсутствующих материалов"
created: 2026-07-25
modified: 2026-07-25
type: plan
status: published
area: system
tags:
  - type/plan
  - navigation
---

# Ненаписанное: реестр запрошенных, но отсутствующих материалов

> **Откуда взялся файл.** В базе было 600+ wiki-ссылок на заметки, которые никогда не были написаны. Такая ссылка выглядит как навигация, но ведёт в пустоту — карта, притворяющаяся картой, хотя на деле это план. 2026-07-25 все они расшиты в обычный текст, а сами имена собраны сюда.
>
> **Как читать.** Каждая строка — тема, которую материалы базы считают нужной, но которой нет. Число в колонке «Спрос» — сколько разных материалов на неё ссылались: это грубая, но честная приоритизация. Чем выше спрос, тем заметнее дыра.
>
> **Правило на будущее.** Ссылка `[[...]]` ставится только на существующий файл. Хочешь зафиксировать намерение — строка сюда, а не ссылка в никуда.

**Всего тем: 361.** По зонам: 100-foundations — 52 · 200-platforms — 235 · 300-systems — 22 · 400-ai-ml — 11 · 500-craft — 18 · 900-system — 23


## 100-foundations

| Тема | Спрос | Откуда ссылались |
|---|---|---|
| `_moc-algorithms` | 6 | backtracking, dynamic-programming, greedy-algorithms и ещё 3 |
| `normal-bump-parallax-mapping` | 4 | matrices-for-transformations, vectors-in-3d-graphics, pbr-physically-based-rendering и ещё 1 |
| `data-structures-fundamentals` | 3 | os-memory-management, os-processes-threads, type-systems-theory |
| `arrays` | 2 | graphs, heaps-priority-queues |
| `prefix-sum-pattern` | 2 | patterns-overview, sliding-window-pattern |
| `recursion` | 2 | graphs, tries |
| `rigid-body-dynamics-intro` | 2 | 3d-graphics-math-overview, android-graphics-3d-moc |
| `2025-12-29-binary-trees-bst` | 1 | trees-binary |
| `2025-12-29-dynamic-programming` | 1 | dynamic-programming |
| `2025-12-29-dynamic-programming-teaching` | 1 | dynamic-programming |
| `2025-12-29-hash-tables-teaching` | 1 | hash-tables |
| `2025-12-29-linked-lists-teaching` | 1 | linked-lists |
| `TreeMap` | 1 | hash-tables |
| `_moc-data-structures` | 1 | tries |
| `android-graphics-3d-moc#Модуль M2` | 1 | projections-perspective-orthographic |
| `backtracking-pattern` | 1 | patterns-overview |
| `bst-patterns` | 1 | patterns-overview |
| `clean-architecture` | 1 | coupling-cohesion |
| `complexity-analysis` | 1 | heaps-priority-queues |
| `convex-hull` | 1 | dp-optimization |
| `data-structures` | 1 | patterns-overview |
| `divide-conquer-pattern` | 1 | patterns-overview |
| `docker-kubernetes` | 1 | os-overview |
| `dp-grid` | 1 | patterns-overview |
| `dp-intervals` | 1 | patterns-overview |
| `dp-knapsack` | 1 | patterns-overview |
| `dp-sequences` | 1 | patterns-overview |
| `dp-unbounded` | 1 | patterns-overview |
| `dynamic-programming-patterns` | 1 | patterns-overview |
| `frequency-counting` | 1 | hash-tables |
| `graph-traversal-patterns` | 1 | patterns-overview |
| `hash-map-patterns` | 1 | patterns-overview |
| `heap-pattern` | 1 | patterns-overview |
| `heaps` | 1 | intervals-pattern |
| `kadanes-algorithm` | 1 | patterns-overview |
| `kotlin-coroutines-fundamentals` | 1 | singleton-pattern |
| `kotlin-multiplatform-overview` | 1 | module-systems |
| `lru-cache` | 1 | hash-tables |
| `matrices-for-transformations#Non-uniform scale и нормали` | 1 | homogeneous-coordinates-and-affine |
| `memory-basics` | 1 | learning-path |
| `memory-management` | 1 | linked-lists |
| `pointers-references` | 1 | linked-lists |
| `prefix-sum` | 1 | hash-tables |
| `queues` | 1 | graphs |
| `stacks` | 1 | graphs |
| `strings` | 1 | tries |
| `tree-traversal-patterns` | 1 | patterns-overview |
| `trees` | 1 | dfs-bfs-patterns |
| `trie-pattern` | 1 | patterns-overview |
| `two-sum-variations` | 1 | patterns-overview |
| `what-is-algorithm` | 1 | learning-path |
| `математические-основы` | 1 | big-o-complexity |

## 200-platforms

| Тема | Спрос | Откуда ссылались |
|---|---|---|
| `image-based-lighting-ibl` | 8 | 3d-graphics-math-overview, ar-lighting-estimation, filament-materials-and-pbr и ещё 5 |
| `compose-basics` | 6 | kmp-android-integration, kmp-desktop-jvm, kmp-web-wasm и ещё 3 |
| `shadow-mapping-on-mobile` | 6 | homogeneous-coordinates-and-affine, projections-perspective-orthographic, mobile-lighting-tradeoffs и ещё 3 |
| `functional-reactive-programming` | 3 | ios-state-management, ios-swiftui-vs-uikit, ios-swiftui |
| `gradle-kotlin-dsl` | 3 | kmp-android-integration, kmp-desktop-jvm, compose-mp-desktop |
| `graphics-apis-fundamentals` | 3 | compose-mp-desktop, compose-mp-ios, compose-mp-overview |
| `ios-app-lifecycle` | 3 | cross-lifecycle, ios-viewcontroller-lifecycle, ios-swiftui-vs-uikit |
| `ios-core-animation` | 3 | ios-swiftui-vs-uikit, ios-uikit-fundamentals, ios-view-rendering |
| `kotlin-multiplatform` | 3 | android-koin-deep-dive, jvm-languages-ecosystem, kotlin-overview |
| `swift-concurrency` | 3 | ios-swiftui, ios-combine, ios-threading-fundamentals |
| `combine-framework` | 2 | ios-viewcontroller-lifecycle, ios-threading-fundamentals |
| `compute-shaders-on-mobile` | 2 | shader-programming-fundamentals, android-graphics-3d-moc |
| `cs-data-structures` | 2 | android-compose-internals, android-navigation-evolution |
| `dependency-inversion-principle` | 2 | kmp-architecture-patterns, kmp-di-patterns |
| `design-patterns-behavioral` | 2 | android-asynctask-deprecated, android-flow-guide |
| `event-driven-programming` | 2 | ios-app-components, ios-viewcontroller-lifecycle |
| `gpu-specific-debugging-adreno-mali-powervr-xclipse` | 2 | gpu-architecture-fundamentals, android-graphics-3d-moc |
| `http-protocol-fundamentals` | 2 | kmp-ktor-networking, kmp-third-party-libs |
| `hwui-skia-hardware-rendering` | 2 | android-graphics-stack-overview-v2, android-graphics-3d-moc |
| `ios-navigation-patterns` | 2 | ios-viewcontroller-lifecycle, ios-swiftui-vs-uikit |
| `ios-performance-optimization` | 2 | ios-swiftui-vs-uikit, ios-threading-fundamentals |
| `ios-testing-strategies` | 2 | ios-swiftui-vs-uikit, ios-architecture-evolution |
| `libgdx-and-kotlin-3d` | 2 | engine-comparison-matrix, android-graphics-3d-moc |
| `reactive-programming-paradigm` | 2 | kmp-state-management, kmp-sqldelight-database |
| `rendering-pipelines` | 2 | compose-mp-ios, compose-mp-overview |
| `security-concepts` | 2 | android-firebase-platform, android-permissions-security |
| `serialization-theory` | 2 | kmp-kotlinx-libraries, kmp-ktor-networking |
| `state-machines` | 2 | ios-app-components, ios-viewcontroller-lifecycle |
| `state-machines-theory` | 2 | kmp-architecture-patterns, kmp-navigation |
| `test-isolation-principles` | 2 | kmp-integration-testing, kmp-unit-testing |
| `unity-unreal-for-android-context` | 2 | engine-comparison-matrix, android-graphics-3d-moc |
| `01-memory-management` | 1 | cross-platform-overview |
| `02-lifecycle` | 1 | cross-platform-overview |
| `03-async-concurrency` | 1 | cross-platform-overview |
| `04-data-types` | 1 | cross-platform-overview |
| `05-declarative-ui` | 1 | cross-platform-overview |
| `06-legacy-ui` | 1 | cross-platform-overview |
| `07-navigation` | 1 | cross-platform-overview |
| `08-architecture-patterns` | 1 | cross-platform-overview |
| `09-state-management` | 1 | cross-platform-overview |
| `10-animations` | 1 | cross-platform-overview |
| `11-accessibility` | 1 | cross-platform-overview |
| `12-theming` | 1 | cross-platform-overview |
| `13-networking` | 1 | cross-platform-overview |
| `14-database` | 1 | cross-platform-overview |
| `15-dependency-injection` | 1 | cross-platform-overview |
| `16-testing` | 1 | cross-platform-overview |
| `17-build-systems` | 1 | cross-platform-overview |
| `18-project-structure` | 1 | cross-platform-overview |
| `19-debugging` | 1 | cross-platform-overview |
| `20-performance` | 1 | cross-platform-overview |
| `21-platform-apis` | 1 | cross-platform-overview |
| `22-background-processing` | 1 | cross-platform-overview |
| `23-app-distribution` | 1 | cross-platform-overview |
| `24-security` | 1 | cross-platform-overview |
| `accessibility-fundamentals` | 1 | compose-mp-ios |
| `acid-transactions` | 1 | kmp-sqldelight-database |
| `actor-isolation-patterns` | 1 | ios-async-evolution |
| `ai-ml-fundamentals` | 1 | android-on-device-ai |
| `android-app-lifecycle` | 1 | cross-lifecycle |
| `android-architecture-patterns#CS-фундамент` | 1 | android-architecture-evolution |
| `android-architecture-patterns#Мифы и заблуждения` | 1 | android-architecture-evolution |
| `android-art-zygote` | 1 | android-broadcast-internals |
| `android-build-system` | 1 | android-boot-process |
| `android-coroutines` | 1 | kotlin-overview |
| `android-jetpack-compose` | 1 | ios-swiftui |
| `android-manifest-merging` | 1 | android-intent-internals |
| `android-security-model` | 1 | android-boot-process |
| `android-view-system` | 1 | ios-uikit-fundamentals |
| `apple-hig` | 1 | ios-swiftui |
| `assertion-patterns` | 1 | kmp-unit-testing |
| `async-await` | 1 | ios-combine |
| `async-io-models` | 1 | kmp-ktor-networking |
| `browser-caching-mechanisms` | 1 | compose-mp-web |
| `browser-rendering-engine` | 1 | compose-mp-web |
| `canvas-api-graphics` | 1 | compose-mp-web |
| `career-market-analysis` | 1 | ios-market-trends-2026 |
| `ci-cd` | 1 | ios-testing |
| `cloud-fundamentals` | 1 | android-firebase-platform |
| `code-coverage-theory` | 1 | kmp-testing-strategies |
| `combine` | 1 | ios-testing |
| `combine-framework-patterns` | 1 | ios-viewmodel-patterns |
| `combine-vs-rxswift` | 1 | cross-state-management |
| `component-lifecycle` | 1 | kmp-navigation |
| `compose-lifecycle` | 1 | cross-lifecycle |
| `compose-state` | 1 | compose-mp-overview |
| `composition-recomposition` | 1 | compose-mp-overview |
| `concurrency-models` | 1 | kmp-kotlinx-libraries |
| `concurrency-primitives` | 1 | kmp-state-management |
| `connection-pooling` | 1 | kmp-ktor-networking |
| `continuous-integration` | 1 | kmp-testing-strategies |
| `core-data-concurrency` | 1 | ios-threading-fundamentals |
| `cross-async` | 1 | cross-testing |
| `cross-di` | 1 | cross-testing |
| `cross-platform-development` | 1 | compose-mp-desktop |
| `cs-algorithms` | 1 | android-compose-internals |
| `cs-bridge-patterns` | 1 | kmp-migration-from-rn |
| `cs-ci-pipelines` | 1 | kmp-ci-cd |
| `cs-concurrency` | 1 | android-compose-internals |
| `cs-dag-incremental` | 1 | kmp-gradle-deep-dive |
| `cs-ipc-mechanisms` | 1 | android-architecture |
| `cs-operating-systems` | 1 | android-architecture |
| `cs-package-management` | 1 | kmp-publishing |
| `cs-process-lifecycle` | 1 | android-activity-lifecycle |
| `cs-release-engineering` | 1 | kmp-production-checklist |
| `cs-rewrite-vs-refactor` | 1 | kmp-migration-from-flutter |
| `cs-root-cause-analysis` | 1 | kmp-troubleshooting |
| `cs-strangler-fig` | 1 | kmp-migration-from-native |
| `cs-survivorship-bias` | 1 | kmp-case-studies |
| `database-testing-strategies` | 1 | kmp-integration-testing |
| `declarative-ui-paradigm` | 1 | compose-mp-overview |
| `deep-linking-guide` | 1 | cross-navigation |
| `dependency-injection` | 1 | ios-testing |
| `dependency-injection-ios` | 1 | ios-viewmodel-patterns |
| `dependency-injection-patterns` | 1 | ios-architecture-evolution |
| `dependency-management` | 1 | kmp-third-party-libs |
| `design-patterns-mvvm` | 1 | ios-swiftui |
| `flutter` | 1 | ios-swiftui |
| `gcd-best-practices` | 1 | ios-async-evolution |
| `gpu-architecture-fundamentals#Divergence penalty` | 1 | glsl-language-deep |
| `gpu-architecture-fundamentals#Register pressure` | 1 | shader-programming-fundamentals |
| `graph-data-structures` | 1 | kmp-navigation |
| `graphql-vs-rest` | 1 | kmp-third-party-libs |
| `gui-frameworks-history` | 1 | compose-mp-desktop |
| `hardware-acceleration` | 1 | compose-mp-overview |
| `http-mocking-patterns` | 1 | kmp-integration-testing |
| `immediate-vs-retained-mode` | 1 | compose-mp-overview |
| `immutability-principles` | 1 | kmp-state-management |
| `instruments-profiling` | 1 | ios-process-memory |
| `integration-testing-theory` | 1 | kmp-integration-testing |
| `inversion-of-control` | 1 | kmp-di-patterns |
| `io-streams-theory` | 1 | kmp-kotlinx-libraries |
| `ios-accessibility-uikit` | 1 | ios-uikit-fundamentals |
| `ios-animation-deep-dive` | 1 | ios-view-rendering |
| `ios-animation-lifecycle` | 1 | ios-viewcontroller-lifecycle |
| `ios-animations` | 1 | ios-swiftui |
| `ios-app-startup-performance` | 1 | android-app-startup-performance |
| `ios-auto-layout` | 1 | ios-viewcontroller-lifecycle |
| `ios-autolayout-debugging` | 1 | ios-uikit-fundamentals |
| `ios-cloudkit` | 1 | ios-swiftdata |
| `ios-combine-framework` | 1 | ios-swiftui-vs-uikit |
| `ios-container-view-controllers` | 1 | ios-viewcontroller-lifecycle |
| `ios-custom-drawing` | 1 | ios-uikit-fundamentals |
| `ios-design-system` | 1 | ios-swiftui-vs-uikit |
| `ios-interface-builder` | 1 | ios-uikit-fundamentals |
| `ios-memory-management` | 1 | ios-viewcontroller-lifecycle |
| `ios-metal-basics` | 1 | ios-view-rendering |
| `ios-migration-best-practices` | 1 | ios-swiftui-vs-uikit |
| `ios-migration-strategies` | 1 | ios-swiftui-vs-uikit |
| `ios-performance` | 1 | ios-process-memory |
| `ios-scene-delegate` | 1 | ios-app-components |
| `ios-scene-lifecycle` | 1 | ios-viewcontroller-lifecycle |
| `ios-size-classes` | 1 | ios-uikit-fundamentals |
| `ios-state-restoration` | 1 | ios-viewcontroller-lifecycle |
| `ios-swiftui-basics` | 1 | ios-uikit-fundamentals |
| `ios-uikit` | 1 | ios-swiftui |
| `ios-uikit-advanced` | 1 | ios-uikit-fundamentals |
| `ios-uitableview-collectionview` | 1 | ios-uikit-fundamentals |
| `ios-view-controllers` | 1 | ios-app-components |
| `ios-view-hierarchy` | 1 | ios-viewcontroller-lifecycle |
| `ios-widgets-development` | 1 | ios-swiftui-vs-uikit |
| `java-build-tools` | 1 | jvm-service-loader-spi |
| `javascript-engine-internals` | 1 | compose-mp-web |
| `jetpack-compose-basics` | 1 | cross-navigation |
| `jvm-internals` | 1 | compose-mp-desktop |
| `kmp-architecture` | 1 | cross-navigation |
| `kmp-lifecycle` | 1 | cross-lifecycle |
| `kmp-platform-specific` | 1 | cross-permissions |
| `kotlin-flow-guide` | 1 | cross-state-management |
| `kotlin-functions` | 1 | android-compose-internals |
| `kotlin-math` | 1 | arcore-fundamentals |
| `kotlin-multiplatform-architecture` | 1 | cross-state-management |
| `kotlin-serialization` | 1 | kmp-navigation |
| `library-evaluation-criteria` | 1 | kmp-third-party-libs |
| `linux-kernel-boot` | 1 | android-boot-process |
| `maven-gradle-basics` | 1 | jvm-annotations-processing |
| `memory-management-arc` | 1 | compose-mp-ios |
| `memory-management-mobile` | 1 | cross-lifecycle |
| `metaprogramming-basics` | 1 | kmp-di-patterns |
| `mobile-architecture-patterns` | 1 | cross-ui-imperative |
| `mobile-performance-optimization` | 1 | cross-ui-imperative |
| `mobile-platform-architecture` | 1 | ios-overview |
| `mock-stub-fake-patterns` | 1 | kmp-testing-strategies |
| `mvvm-architecture-ios` | 1 | ios-viewmodel-patterns |
| `native-code-interop` | 1 | compose-mp-ios |
| `native-packaging-distribution` | 1 | compose-mp-desktop |
| `networking-fundamentals` | 1 | ios-networking |
| `object-lifecycle` | 1 | ios-viewcontroller-lifecycle |
| `object-lifecycle-management` | 1 | kmp-di-patterns |
| `oop-abstraction-patterns` | 1 | kmp-expect-actual |
| `os-virtualization-containers` | 1 | jvm-virtual-machine-concept |
| `polymorphism-fundamentals` | 1 | kmp-expect-actual |
| `privacy-by-design` | 1 | cross-permissions |
| `process-death` | 1 | cross-lifecycle |
| `process-memory-management` | 1 | compose-mp-desktop |
| `projections-perspective-orthographic#Infinite far plane` | 1 | z-buffer-and-depth-testing |
| `quaternions-and-rotations#Representation ARCore` | 1 | arcore-fundamentals |
| `react-native` | 1 | ios-swiftui |
| `react-native-bridge` | 1 | ios-uikit-fundamentals |
| `reactive-programming-fundamentals` | 1 | cross-state-management |
| `reactive-testing-patterns` | 1 | kmp-unit-testing |
| `relational-database-theory` | 1 | kmp-sqldelight-database |
| `retry-strategies` | 1 | kmp-ktor-networking |
| `schema-migration-patterns` | 1 | kmp-sqldelight-database |
| `separation-of-concerns` | 1 | kmp-architecture-patterns |
| `service-locator-vs-di` | 1 | kmp-di-patterns |
| `software-architecture-principles` | 1 | kmp-architecture-patterns |
| `sql-query-optimization` | 1 | kmp-sqldelight-database |
| `stack-data-structure` | 1 | kmp-navigation |
| `state-restoration` | 1 | cross-lifecycle |
| `swift-concurrency-async-await` | 1 | ios-viewmodel-patterns |
| `swift-concurrency-deep-dive` | 1 | ios-async-evolution |
| `swift-property-wrappers` | 1 | ios-swiftui-vs-uikit |
| `swift-value-types` | 1 | ios-process-memory |
| `swiftui` | 1 | ios-testing |
| `swiftui-app-lifecycle` | 1 | ios-app-components |
| `swiftui-basics` | 1 | cross-navigation |
| `swiftui-lifecycle` | 1 | cross-lifecycle |
| `swiftui-performance-optimization` | 1 | ios-architecture-evolution |
| `swiftui-state-management` | 1 | ios-viewmodel-patterns |
| `swiftui-view-lifecycle` | 1 | ios-viewcontroller-lifecycle |
| `tdd` | 1 | ios-testing |
| `test-doubles-patterns` | 1 | kmp-integration-testing |
| `test-driven-development` | 1 | kmp-testing-strategies |
| `testing-pyramid-theory` | 1 | kmp-testing-strategies |
| `time-representation-computing` | 1 | kmp-kotlinx-libraries |
| `touch-event-handling` | 1 | compose-mp-ios |
| `tree-data-structures` | 1 | kmp-navigation |
| `unidirectional-data-flow` | 1 | kmp-architecture-patterns |
| `unit-testing-theory` | 1 | kmp-unit-testing |
| `vectors-in-3d-graphics#Dot product` | 1 | lighting-models-lambert-phong-blinn |
| `virtual-time-testing` | 1 | kmp-unit-testing |
| `vulkan-synchronization-memory#Memory types` | 1 | gpu-memory-management-mobile |
| `web-accessibility-fundamentals` | 1 | compose-mp-web |
| `webassembly-internals` | 1 | compose-mp-web |

## 300-systems

| Тема | Спрос | Откуда ссылались |
|---|---|---|
| `devsecops` | 2 | security-fundamentals, threat-modeling |
| `json-basics` | 2 | databases-fundamentals-complete, nosql-databases-complete |
| `sql-fundamentals` | 2 | databases-fundamentals-complete, sql-databases-complete |
| `algorithms-fundamentals` | 1 | database-internals-complete |
| `android-basics` | 1 | mobile-databases-complete |
| `android-development` | 1 | network-bluetooth |
| `architecture-event-driven` | 1 | cloud-serverless-patterns |
| `container-kubernetes-security` | 1 | security-fundamentals |
| `devops-observability` | 1 | network-cloud-modern |
| `distributed-systems-basics` | 1 | nosql-databases-complete |
| `dotnet-dependency-injection` | 1 | dependency-injection-fundamentals |
| `kubernetes-networking` | 1 | network-cloud-modern |
| `mysql-advanced` | 1 | sql-databases-complete |
| `networking-basics` | 1 | cloud-databases-complete |
| `nosql-overview` | 1 | databases-fundamentals-complete |
| `operating-systems-basics` | 1 | database-internals-complete |
| `postgresql-deep-dive` | 1 | sql-databases-complete |
| `python-basics` | 1 | aiml-databases-complete |
| `security-cryptography` | 1 | network-wireless-iot |
| `security-zero-trust` | 1 | network-cloud-modern |
| `spring-dependency-injection` | 1 | dependency-injection-fundamentals |
| `sqlite-mobile` | 1 | sql-databases-complete |

## 400-ai-ml

| Тема | Спрос | Откуда ссылались |
|---|---|---|
| `langchain-ecosystem` | 3 | ai-tools-ecosystem-2025, tutorial-ai-agent, tutorial-document-qa |
| `ai-testing-evaluation` | 2 | ai-fine-tuning-guide, ai-data-preparation |
| `algorithms` | 1 | reasoning-models-guide |
| `deep-learning-basics` | 1 | embeddings-complete-guide |
| `embeddings-vector-databases` | 1 | tutorial-document-qa |
| `ios-development` | 1 | mobile-ai-ml-guide |
| `langchain-masterclass` | 1 | tutorial-rag-chatbot |
| `ml-fundamentals` | 1 | embeddings-complete-guide |
| `prompt-engineering` | 1 | ai-cost-optimization |
| `prompt-engineering-guide` | 1 | tutorial-ai-agent |
| `rag-systems` | 1 | ai-cost-optimization |

## 500-craft

| Тема | Спрос | Откуда ссылались |
|---|---|---|
| `difficult-conversations` | 8 | empathetic-listening, feedback-frameworks, giving-feedback и ещё 5 |
| `salary-negotiation` | 3 | negotiation-frameworks, negotiation-fundamentals, communication-overview |
| `staff-roles` | 3 | ic-vs-management, tech-lead-role, leadership-overview |
| `cross-cultural-communication` | 2 | communication-barriers, communication-styles |
| `leadership` | 2 | stakeholder-negotiation, leadership-interviews |
| `time-management` | 2 | async-communication, remote-team-communication |
| `Radical Candor` | 1 | performance-conversations |
| `career-development` | 1 | performance-conversations |
| `career-growth` | 1 | stakeholder-negotiation |
| `conference-speaking` | 1 | presentation-design |
| `crisis-communication` | 1 | delivering-bad-news |
| `decision-making` | 1 | delegation |
| `distributed-architecture` | 1 | remote-team-communication |
| `engineer-manager-pendulum` | 1 | leadership-overview |
| `onboarding-guide` | 1 | technical-writing |
| `pomodoro-technique` | 1 | exercise-and-brain |
| `remote-work-guide` | 1 | remote-first-companies |
| `team-leadership` | 1 | remote-team-communication |

## 900-system

| Тема | Спрос | Откуда ссылались |
|---|---|---|
| `Tool A` | 1 | tool-note |
| `Tool B` | 1 | tool-note |
| `X` | 1 | concept-note |
| `Y` | 1 | concept-note |
| `android-graphics-3d-moc#Источники и первичные материалы` | 1 | build-3d-home-planner-from-scratch |
| `ar-cloud-anchors-persistence` | 1 | android-graphics-3d-moc |
| `big-o-complexity#Связь с другими темами` | 1 | deep-dive-note |
| `case-blueprint3d-opensource` | 1 | android-graphics-3d-moc |
| `case-live-home-3d-quality-presets` | 1 | android-graphics-3d-moc |
| `cognitive-science-rules#Зона ближайшего развития` | 1 | depth-standard |
| `collision-detection-fundamentals` | 1 | android-graphics-3d-moc |
| `color-spaces-hdr-mobile` | 1 | android-graphics-3d-moc |
| `depth-standard#ADHD-friendly структура` | 1 | deep-dive-note |
| `depth-standard#Правило "Код как иллюстрация"` | 1 | deep-dive-note |
| `depth-standard#Правило «Код как иллюстрация»` | 1 | anti-ai-boilerplate |
| `depth-standard#Правило источников` | 1 | frontmatter-standard |
| `depth-standard#Связность через inline wiki-links` | 1 | deep-dive-note |
| `jetpack-xr-scenecore-2026` | 1 | android-graphics-3d-moc |
| `korge-status-2026` | 1 | android-graphics-3d-moc |
| `renderdoc-for-android-vulkan` | 1 | android-graphics-3d-moc |
| `usdz-vs-gltf-cross-platform` | 1 | android-graphics-3d-moc |
| `{{A}}-подробнее` | 1 | comparison-note |
| `{{B}}-подробнее` | 1 | comparison-note |
