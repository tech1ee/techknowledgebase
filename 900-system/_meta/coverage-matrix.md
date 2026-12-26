---
title: "Coverage Matrix"
created: 2026-02-10
modified: 2026-07-26
type: reference
tags:
  - system/guidelines
  - system/metadata
---

# Coverage Matrix

> Матрица покрытия контента по областям и уровням сложности.
> Помогает найти пробелы в покрытии и спланировать создание контента.

---

## Сводка

Всего материалов в контентных зонах (100–500): **714**

| Область | Файлов | Beginner | Intermediate | Advanced | Expert | Без уровня |
|---------|-------:|---------:|-------------:|---------:|-------:|-----------:|
| Android | 162 | 4 | 88 | 58 | 12 | 0 |
| CS Fundamentals | 63 | 10 | 35 | 13 | 5 | 0 |
| iOS | 45 | 4 | 27 | 14 | 0 | 0 |
| Leadership | 44 | 5 | 28 | 11 | 0 | 0 |
| JVM | 41 | 9 | 19 | 13 | 0 | 0 |
| Career | 40 | 0 | 23 | 17 | 0 | 0 |
| Kotlin Multiplatform | 37 | 6 | 22 | 9 | 0 | 0 |
| AI/ML | 35 | 1 | 27 | 5 | 0 | 2 |
| Programming | 30 | 1 | 6 | 0 | 0 | 23 |
| CS Foundations (KMP) | 28 | 2 | 16 | 9 | 1 | 0 |
| Communication | 26 | 6 | 16 | 4 | 0 | 0 |
| Cross-Platform | 25 | 1 | 24 | 0 | 0 | 0 |
| Networking | 23 | 2 | 15 | 5 | 0 | 1 |
| Thinking & Learning | 22 | 1 | 21 | 0 | 0 | 0 |
| Architecture | 20 | 2 | 15 | 3 | 0 | 0 |
| Security | 19 | 3 | 16 | 0 | 0 | 0 |
| Databases | 15 | 3 | 10 | 2 | 0 | 0 |
| Swift | 14 | 2 | 7 | 5 | 0 | 0 |
| DevOps | 10 | 2 | 7 | 1 | 0 | 0 |
| Operating Systems | 8 | 1 | 7 | 0 | 0 | 0 |
| Cloud | 7 | 1 | 6 | 0 | 0 | 0 |

---

## Крупные области

### Android (162 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| AGSL и RuntimeShader: GPU-шейдеры прямо в Jetpack C... | — | [[agsl-runtime-shader-compose]] | — | — |
| Жизненный цикл Activity: состояния и переходы | — | [[android-activity-lifecycle]] | — | — |
| ActivityThread: внутри процесса Android-приложения | — | — | — | [[android-activitythread-internals]] |
| Аналитика и крэш-репортинг в Android | — | [[android-analytics-crash-reporting]] | — | — |
| Анимации Android: от ValueAnimator до Compose Trans... | — | [[android-animations]] | — | — |
| Android APK и AAB: форматы пакетов и дистрибуция | — | [[android-apk-aab]] | — | — |
| Компоненты приложения: Activity, Service, BR, CP | — | [[android-app-components]] | — | — |
| Производительность запуска приложения: от Zygote до... | — | — | [[android-app-startup-performance]] | — |
| Архитектура Android: от Linux до приложения | — | — | [[android-architecture]] | — |
| Эволюция архитектуры Android-приложений | — | [[android-architecture-evolution]] | — | — |
| Архитектурные паттерны Android: обзор и сравнение | — | [[android-architecture-patterns]] | — | — |
| ART Runtime: от DEX-байткода до машинного кода | — | — | — | [[android-art-runtime]] |
| Эволюция асинхронной работы в Android | — | [[android-async-evolution]] | — | — |
| Тестирование асинхронного кода в Android | — | — | [[android-async-testing]] | — |
| AsyncTask: история, проблемы и уроки | — | [[android-asynctask-deprecated]] | — | — |
| Фоновая работа: история ограничений, WorkManager, F... | — | — | [[android-background-work]] | — |
| Binder IPC: межпроцессная коммуникация Android под ... | — | — | — | [[android-binder-ipc]] |
| Загрузка Android: от кнопки питания до Launcher | — | — | — | [[android-boot-process]] |
| Broadcast Internals: механизм рассылки событий в An... | — | — | [[android-broadcast-internals]] | — |
| Эволюция систем сборки Android: от Ant до Gradle | — | [[android-build-evolution]] | — | — |
| Bundle и Parcelable: сериализация данных в Android | — | — | [[android-bundle-parcelable]] | — |
| Canvas Drawing: отрисовка на Canvas | — | — | [[android-canvas-drawing]] | — |
| Android CI/CD: от локального билда до Play Store | — | — | [[android-ci-cd]] | — |
| Clean Architecture на Android: слои, Use Cases и De... | — | — | [[android-clean-architecture]] | — |
| Инструменты качества кода: Detekt, ktlint, Lint | — | [[android-code-quality-tools]] | — | — |
| Compilation Pipeline: от исходников до APK | — | — | [[android-compilation-pipeline]] | — |
| Jetpack Compose: декларативный UI | — | [[android-compose]] | — | — |
| Адаптивный UI в Compose: размеры окна, канонические... | — | — | [[android-compose-adaptive-layouts]] | — |
| Compose-Native архитектуры: Circuit, Decompose и Mo... | — | — | [[android-compose-architectures]] | — |
| CompositionLocals: неявные зависимости дерева | — | [[android-compose-composition-locals]] | — | — |
| Внутреннее устройство Jetpack Compose | — | — | — | [[android-compose-internals]] |
| Compose Layout: собственный замер, интринсики и Mod... | — | — | [[android-compose-layout]] | — |
| Ленивые списки в Compose: SubcomposeLayout, LazyLay... | — | — | [[android-compose-lazy-layout]] | — |
| Производительность Compose: стабильность, пропуск и... | — | — | [[android-compose-performance]] | — |
| Compose Side Effects: как выйти из мира композиции ... | — | [[android-compose-side-effects]] | — | — |
| Snapshot-система Compose: как состояние узнаёт о чи... | — | — | [[android-compose-snapshot-system]] | — |
| Тестирование Compose: дерево семантики и синхронизация | — | [[android-compose-testing]] | — | — |
| ContentProvider Internals: межпроцессный доступ к д... | — | — | — | [[android-content-provider-internals]] |
| Context: иерархия, ContextImpl и getSystemService п... | — | — | — | [[android-context-internals]] |
| Kotlin Coroutines в Android: полный практический гайд | — | [[android-coroutines-guide]] | — | — |
| Kotlin Coroutines: 10 типичных ошибок в Android | — | — | [[android-coroutines-mistakes]] | — |
| Custom Views: основы создания | — | — | [[android-custom-view-fundamentals]] | — |
| Dagger и Dagger 2: Deep-Dive — compile-time DI | — | — | [[android-dagger-deep-dive]] | — |
| Хранение данных в Android: обзор и выбор подхода | — | [[android-data-persistence]] | — | — |
| DataStore: современное key-value хранилище для Android | — | [[android-datastore-guide]] | — | — |
| Управление зависимостями в Android Gradle | — | [[android-dependencies]] | — | — |
| Dependency Injection в Android: обзор и навигация | — | [[android-dependency-injection]] | — | — |
| Android Ecosystem Reference 2026 | — | [[android-ecosystem-2026]] | — | — |
| Executors и ThreadPoolExecutor в Android | — | — | [[android-executors]] | — |
| Feature Flags и Remote Config | — | [[android-feature-flags-remote-config]] | — | — |
| Firebase Platform: полный гайд для Android | — | [[android-firebase-platform]] | — | — |
| Kotlin Flow в Android: полный практический гайд | — | [[android-flow-guide]] | — | — |
| Fragment Lifecycle: состояния, View lifecycle и Fra... | — | — | [[android-fragment-lifecycle]] | — |
| Android GPU Inspector (AGI): главный инструмент про... | — | [[android-gpu-inspector-agi]] | — | — |
| Gradle и Android Gradle Plugin: полное руководство | — | [[android-gradle-fundamentals]] | — | — |
| Graphics APIs: OpenGL, Vulkan, Metal для мобильных | — | — | [[android-graphics-apis]] | — |
| Android Graphics Stack: вертикальный срез от App до... | — | [[android-graphics-stack-overview-v2]] | — | — |
| Handler, Looper и MessageQueue: устройство Main Thread | — | — | [[android-handler-looper]] | — |
| Hilt Deep-dive: от Dagger до production | — | — | [[android-hilt-deep-dive]] | — |
| Intent: resolution, PendingIntent и Deep Links под ... | — | — | — | [[android-intent-internals]] |
| Android System Internals: карта глубокого погружения | — | — | [[android-internals-overview]] | — |
| Карта Jetpack (AndroidX) библиотек | — | [[android-jetpack-libraries-map]] | — | — |
| Linux Kernel: что Android добавил к ядру | — | — | — | [[android-kernel-extensions]] |
| Kodein: Deep-Dive — runtime DI для Kotlin | — | [[android-kodein-deep-dive]] | — | — |
| Koin Deep-dive: Kotlin-native DI для Android и KMP | — | — | [[android-koin-deep-dive]] | — |
| kotlin-inject: Deep-Dive — compile-time DI для KMP | — | — | [[android-kotlin-inject-deep-dive]] | — |
| AndroidManifest.xml: конфигурация приложения | [[android-manifest]] | — | — | — |
| Manual DI и альтернативные фреймворки | — | [[android-manual-di-alternatives]] | — | — |
| Memory Leaks в Android: паттерны, обнаружение и пре... | — | — | [[android-memory-leaks]] | — |
| Metro: Deep-Dive — DI фреймворк нового поколения | — | — | [[android-metro-deep-dive]] | — |
| Модуляризация Android-приложений | — | — | [[android-modularization]] | — |
| MVC и MVP на Android: от God Activity к первому раз... | — | [[android-mvc-mvp]] | — | — |
| MVI на Android: от Redux до Orbit — unidirectional ... | — | — | [[android-mvi-deep-dive]] | — |
| MVVM на Android: от LiveData к Compose --- все вари... | — | [[android-mvvm-deep-dive]] | — | — |
| Android Navigation: Полный гайд по всем подходам | — | [[android-navigation]] | — | — |
| Эволюция навигации в Android | — | [[android-navigation-evolution]] | — | — |
| Сеть: Retrofit, OkHttp, Ktor | — | — | [[android-networking]] | — |
| Notifications: система уведомлений Android от канал... | — | — | [[android-notifications]] | — |
| On-Device AI: Gemini Nano, ML Kit, TFLite | — | — | [[android-on-device-ai]] | — |
| Android: карта раздела | [[android-overview]] | — | — | — |
| Профилирование производительности Android | — | — | [[android-performance-profiling]] | — |
| Permissions и Security: Runtime Permissions, Secure... | — | [[android-permissions-security]] | — | — |
| Версии Android: API levels и feature matrix | [[android-platform-versions]] | — | — | — |
| Процессы и память: как Android управляет ресурсами | — | — | [[android-process-memory]] | — |
| Android ProGuard и R8: Code Shrinking, Obfuscation ... | — | — | [[android-proguard-r8]] | — |
| Структура Android-проекта: модули, директории, конф... | [[android-project-structure]] | — | — | — |
| RecyclerView Internals: кэширование, переработка и ... | — | — | — | [[android-recyclerview-internals]] |
| Android Repository Pattern: Single Source of Truth ... | — | [[android-repository-pattern]] | — | — |
| Система ресурсов Android: типы, квалификаторы, R класс | — | [[android-resources-system]] | — | — |
| Room Deep-dive: ORM поверх SQLite для Android | — | [[android-room-deep-dive]] | — | — |
| Миграции Room: обновление схемы без потери данных | — | [[android-room-migrations]] | — | — |
| Производительность Room: индексы, WAL, оптимизация ... | — | [[android-room-performance]] | — | — |
| RxJava и RxAndroid: полный гайд | — | — | [[android-rxjava]] | — |
| Миграция RxJava → Kotlin Coroutines и Flow | — | [[android-rxjava-migration]] | — | — |
| Service: Started, Bound, Foreground — жизненный цик... | — | — | [[android-service-internals]] | — |
| Управление состоянием в Android | — | [[android-state-management]] | — | — |
| System Server и системные сервисы Android: AMS, WMS... | — | — | — | [[android-system-services]] |
| Тестирование: Unit, Integration, UI тесты | — | [[android-testing]] | — | — |
| Threading в Android: Main Thread и Coroutines | — | [[android-threading]] | — | — |
| Обработка касаний в Android | — | — | [[android-touch-handling]] | — |
| View System: XML Layouts, ViewBinding, RecyclerView | — | [[android-ui-views]] | — | — |
| View Measurement: onMeasure и MeasureSpec | — | — | [[android-view-measurement]] | — |
| Конвейер рендеринга View в Android | — | — | [[android-view-rendering-pipeline]] | — |
| Внутреннее устройство Android ViewModel | — | — | [[android-viewmodel-internals]] | — |
| Window System: PhoneWindow, DecorView, WindowManage... | — | — | — | [[android-window-system]] |
| AndroidExternalSurface vs AndroidEmbeddedExternalSu... | — | [[androidexternalsurface-vs-embedded]] | — | — |
| ANGLE на Android: OpenGL ES поверх Vulkan в 2026 | — | [[angle-and-gl-compatibility]] | — | — |
| AR Lighting Estimation: виртуальные объекты под реа... | — | [[ar-lighting-estimation]] | — | — |
| AR occlusion rendering: как скрывать виртуальные об... | — | — | [[ar-occlusion-rendering]] | — |
| ARCore Depth API: реальная глубина сцены | — | [[arcore-depth-api]] | — | — |
| ARCore fundamentals: Session, Pose, Anchor, SLAM | — | [[arcore-fundamentals]] | — | — |
| ARCore Geospatial API: глобальная локализация через... | — | — | [[arcore-geospatial-api-vps]] | — |
| ARCore plane detection: как ARCore находит поверхности | — | [[arcore-plane-detection-deep]] | — | — |
| Asset loading и streaming на Android | — | [[asset-loading-streaming]] | — | — |
| Battery drain на AR-apps: plane detection и mitigation | — | [[battery-drain-plane-detection]] | — | — |
| Blending и compositing: alpha, premultiplied, Porte... | — | [[blending-and-compositing]] | — | — |
| Case study: IKEA Place — AR furniture shopping | — | [[case-ikea-place-ar]] | — | — |
| Case study: MagicPlan — AR-based floor plan measure... | — | [[case-magicplan-ndk-ar]] | — | — |
| Case study: Planner 5D — архитектура и инженерия | — | [[case-planner-5d]] | — | — |
| Case study: Sweet Home 3D — open-source interior de... | — | [[case-sweet-home-3d-android]] | — | — |
| Compose Canvas и DrawScope: 2D-графика в Jetpack Co... | — | [[compose-canvas-drawscope-deep]] | — | — |
| Сравнительная матрица 3D-движков для Android 2026: ... | — | [[engine-comparison-matrix]] | — | — |
| Google Filament: архитектура PBR-движка на Android | — | — | [[filament-architecture-deep]] | — |
| Filament внутри Compose: полный tutorial | — | [[filament-inside-compose]] | — | — |
| Filament Materials: material language и PBR на прак... | — | — | [[filament-materials-and-pbr]] | — |
| Android Frame Pacing Library (Swappy) | — | — | [[frame-pacing-swappy-library]] | — |
| Frustum culling: не рендерить то, что вне камеры | — | [[frustum-culling]] | — | — |
| GLSL: язык шейдеров в глубине | — | [[glsl-language-deep]] | — | — |
| glTF 2.0: де-факто стандарт 3D ассетов | — | [[gltf-2-format-deep]] | — | — |
| Godot 4.4 на Android: Mobile renderer и оптимизации | — | [[godot-4-on-android-renderer]] | — | — |
| Архитектура мобильного GPU: SIMT, warps и почему GP... | — | [[gpu-architecture-fundamentals]] | — | — |
| GPU memory management на mobile: VRAM, tile memory,... | — | — | [[gpu-memory-management-mobile]] | — |
| graphicsLayer Modifier: 2D/псевдо-3D трансформации ... | — | [[graphicslayer-modifier-deep]] | — | — |
| Draw calls, batching, instancing: снижение CPU over... | — | [[instancing-batching-draw-calls]] | — | — |
| Level of Detail (LOD): меньше полигонов далеко от к... | — | [[level-of-detail-lod]] | — | — |
| Lambert, Phong, Blinn: классические модели освещения | — | [[lighting-models-lambert-phong-blinn]] | — | — |
| Mesh compression: Draco и Meshopt | — | [[mesh-compression-draco]] | — | — |
| Mobile lighting tradeoffs: что реально работает на ... | — | — | [[mobile-lighting-tradeoffs]] | — |
| Occlusion culling: не рендерить то, что скрыто друг... | — | [[occlusion-culling]] | — | — |
| OpenGL ES на Android 2026: статус, версии, ANGLE | — | [[opengl-es-fundamentals-android]] | — | — |
| OpenGL ES vs Vulkan на Android 2026: decision tree | — | [[opengl-vs-vulkan-decision]] | — | — |
| Overdraw и blending cost на TBR mobile GPU | — | [[overdraw-and-blending-cost]] | — | — |
| PBR: Physically Based Rendering от Cook-Torrance до... | — | — | [[pbr-physically-based-rendering]] | — |
| Perfetto и Systrace: system-wide profiling для grap... | — | [[perfetto-and-systrace-for-graphics]] | — | — |
| Physics engines на mobile: Jolt vs Bullet vs ReactP... | — | [[physics-engines-mobile-jolt-bullet]] | — | — |
| Растеризация vs ray tracing: две парадигмы рендеринга | — | [[rasterization-vs-raytracing]] | — | — |
| Rendering pipeline: от draw call до пикселя на Andr... | — | [[rendering-pipeline-overview]] | — | — |
| SceneView Android: community successor Sceneform дл... | — | [[sceneview-arcore-composable-3d]] | — | — |
| Shader compilation jitter: как победить подтормажив... | — | — | [[shader-compilation-jitter-mitigation]] | — |
| Shader programming: фундаментальные концепции | — | [[shader-programming-fundamentals]] | — | — |
| SPIR-V и compilation pipeline для Android | — | [[spir-v-and-compilation]] | — | — |
| SurfaceFlinger и BufferQueue: как Android композити... | — | — | [[surfaceflinger-and-buffer-queue]] | — |
| Texture compression: KTX2 и Basis Universal на Android | — | [[texture-compression-ktx2-basis]] | — | — |
| Thermal throttling и ADPF: production stability | — | — | [[thermal-throttling-and-adpf]] | — |
| Tile-Based Rendering на мобилке: почему Adreno, Mal... | — | [[tile-based-rendering-mobile]] | — | — |
| Vertex и fragment shaders на практике | — | [[vertex-and-fragment-shaders-by-example]] | — | — |
| VSYNC и Choreographer: как Android дирижирует frame... | — | — | [[vsync-choreographer-deep]] | — |
| Vulkan на Android: основы, статус 2026 и VPA-16 | — | [[vulkan-on-android-fundamentals]] | — | — |
| Vulkan Pipeline, Command Buffers и Descriptor Sets | — | — | [[vulkan-pipeline-command-buffers]] | — |
| Vulkan Profile for Android 16 (VPA-16) | — | — | [[vulkan-profiles-vpa-16-android16]] | — |
| Vulkan Synchronization и Memory Management | — | — | [[vulkan-synchronization-memory]] | — |
| Z-буфер и depth testing: как GPU решает, какой пикс... | — | [[z-buffer-and-depth-testing]] | — | — |

---

### CS Fundamentals (63 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Массивы и строки: фундамент всех алгоритмов | [[arrays-strings]] | — | — | — |
| Перебор с возвратом (Backtracking) | — | [[backtracking]] | — | — |
| Big O нотация: полное руководство по анализу сложности | [[big-o-complexity]] | — | — | — |
| Паттерн бинарного поиска (Binary Search) | — | [[binary-search-pattern]] | — | — |
| Паттерн битовых манипуляций (Bit Manipulation) | — | [[bit-manipulation]] | — | — |
| Продвинутый код с объяснением каждой детали | — | — | [[code-explained-advanced]] | — |
| Код с объяснением каждой детали (с нуля) | [[code-explained-from-zero]] | — | — | — |
| Комбинаторика для соревновательного программирования | — | — | [[combinatorics]] | — |
| Типичные ошибки на coding интервью | — | [[common-mistakes]] | — | — |
| Обзор соревновательного программирования | — | [[competitive-programming-overview]] | — | — |
| Вычислительная геометрия | — | — | — | [[computational-geometry]] |
| Стратегия проведения контеста | — | [[contest-strategy]] | — | — |
| CS Fundamentals: Алгоритмы и Структуры Данных | [[cs-fundamentals-overview]] | — | — | — |
| Паттерн циклической сортировки (Cyclic Sort) | — | [[cyclic-sort-pattern]] | — | — |
| Паттерны DFS и BFS | — | [[dfs-bfs-patterns]] | — | — |
| Разделяй и властвуй (Divide and Conquer) | — | [[divide-and-conquer]] | — | — |
| Оптимизации динамического программирования | — | — | — | [[dp-optimization]] |
| Паттерны динамического программирования | — | — | [[dp-patterns]] | — |
| Динамическое программирование | — | [[dynamic-programming]] | — | — |
| Паттерн быстрого и медленного указателей (Floyd) | — | [[fast-slow-pointers-pattern]] | — | — |
| Дерево Фенвика (Binary Indexed Tree) | — | — | [[fenwick-tree]] | — |
| Продвинутые алгоритмы на графах | — | — | [[graph-advanced]] | — |
| Алгоритмы на графах: BFS, DFS, Dijkstra | — | [[graph-algorithms]] | — | — |
| Графы (Graphs) | — | [[graphs]] | — | — |
| Жадные алгоритмы (Greedy) | — | [[greedy-algorithms]] | — | — |
| Хеш-таблицы (Hash Tables) | — | [[hash-tables]] | — | — |
| Кучи и очереди с приоритетом (Heaps & Priority Queues) | — | [[heaps-priority-queues]] | — | — |
| Советы по реализации для соревнований | — | [[implementation-tips]] | — | — |
| Паттерн интервалов (Intervals) | — | [[intervals-pattern]] | — | — |
| Паттерн K-way Merge | — | [[k-way-merge-pattern]] | — | — |
| Путь обучения CS Fundamentals | [[100-foundations/cs-fundamentals/_meta/learning-path]] | — | — | — |
| LeetCode Roadmap: планы и стратегия подготовки | — | [[leetcode-roadmap]] | — | — |
| Связные списки (Linked Lists) | [[linked-lists]] | — | — | — |
| Паттерн Meet in the Middle | — | — | [[meet-in-the-middle]] | — |
| Минимальное остовное дерево (MST) | — | — | [[minimum-spanning-tree]] | — |
| Руководство по мок-интервью | — | [[mock-interview-guide]] | — | — |
| Паттерн монотонного стека (Monotonic Stack) | — | [[monotonic-stack-pattern]] | — | — |
| Сетевые потоки (Network Flow) | — | — | — | [[network-flow]] |
| Теория чисел для алгоритмов | — | — | [[number-theory]] | — |
| Алгоритмические паттерны: карта паттернов решения з... | — | [[patterns-overview]] | — | — |
| Персистентные структуры данных | — | — | — | [[persistent-structures]] |
| Классификация задач по ограничениям | — | [[problem-classification]] | — | — |
| Фреймворк решения задач: UMPIRE и метод Полья | [[problem-solving-framework]] | — | — | — |
| Рекурсия: полное руководство для понимания с нуля | [[recursion-fundamentals]] | — | — | — |
| Алгоритмы поиска | — | [[searching-algorithms]] | — | — |
| Дерево отрезков (Segment Tree) | — | — | [[segment-tree]] | — |
| Алгоритмы кратчайших путей | — | — | [[shortest-paths]] | — |
| Паттерн скользящего окна (Sliding Window) | — | [[sliding-window-pattern]] | — | — |
| Алгоритмы сортировки | — | [[sorting-algorithms]] | — | — |
| Разреженная таблица (Sparse Table) | — | — | [[sparse-table]] | — |
| Стеки и очереди: LIFO и FIFO от нуля | [[stacks-queues]] | — | — | — |
| Продвинутые строковые алгоритмы (Suffix Array, Aho-... | — | — | — | [[string-advanced]] |
| Строковые алгоритмы | — | [[string-algorithms]] | — | — |
| Продвинутые строковые алгоритмы | — | — | [[string-algorithms-advanced]] | — |
| Шаблон обучающего материала (Deep-Dive) | [[template-deep-dive]] | — | — | — |
| Паттерн Top K элементов | — | [[top-k-elements-pattern]] | — | — |
| Паттерн топологической сортировки (Topological Sort) | — | [[topological-sort-pattern]] | — | — |
| Продвинутые деревья: AVL и красно-чёрные деревья | — | — | [[trees-advanced]] | — |
| Бинарные деревья и деревья поиска (BST) | — | [[trees-binary]] | — | — |
| Префиксное дерево (Trie) | — | [[tries]] | — | — |
| Паттерн двух куч (Two Heaps) | — | [[two-heaps-pattern]] | — | — |
| Паттерн двух указателей (Two Pointers) | — | [[two-pointers-pattern]] | — | — |
| Паттерн Union-Find (Disjoint Set Union) | — | [[union-find-pattern]] | — | — |

---

### iOS (45 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Доступность iOS-приложений | — | [[ios-accessibility]] | — | — |
| Компоненты iOS-приложения и жизненный цикл | — | [[ios-app-components]] | — | — |
| iOS App Distribution: TestFlight, App Store, Enterp... | — | [[ios-app-distribution]] | — | — |
| iOS Architecture: Darwin, XNU и слои системы | — | — | [[ios-architecture]] | — |
| Эволюция архитектуры iOS-приложений | — | [[ios-architecture-evolution]] | — | — |
| Архитектурные паттерны iOS | — | [[ios-architecture-patterns]] | — | — |
| iOS Async/Await и современная конкурентность в Swift | — | — | [[ios-async-await]] | — |
| Эволюция асинхронности в iOS | — | [[ios-async-evolution]] | — | — |
| Фоновое выполнение в iOS | — | — | [[ios-background-execution]] | — |
| iOS CI/CD: Xcode Cloud, Fastlane, GitHub Actions | — | — | [[ios-ci-cd]] | — |
| iOS Code Signing: сертификаты, профили, entitlements | — | [[ios-code-signing]] | — | — |
| Combine Framework: реактивное программирование в iOS | — | — | [[ios-combine]] | — |
| iOS Compilation Pipeline: от Swift до .app | — | [[ios-compilation-pipeline]] | — | — |
| Типичные ошибки конкурентности в iOS | — | — | [[ios-concurrency-mistakes]] | — |
| Core Data: персистентность данных в iOS | — | — | [[ios-core-data]] | — |
| iOS Custom Views: UIView subclassing, drawing, layout | — | [[ios-custom-views]] | — | — |
| Хранение данных в iOS | — | [[ios-data-persistence]] | — | — |
| iOS Debugging: LLDB, breakpoints, crash analysis | — | [[ios-debugging]] | — | — |
| Dependency Injection в iOS | — | [[ios-dependency-injection]] | — | — |
| Grand Central Dispatch: глубокое погружение | — | — | [[ios-gcd-deep-dive]] | — |
| iOS Graphics Fundamentals: Core Graphics, Core Anim... | — | [[ios-graphics-fundamentals]] | — | — |
| iOS Market Trends 2026: рынок, востребованные навык... | [[ios-market-trends-2026]] | — | — | — |
| Модуляризация iOS-приложений | — | — | [[ios-modularization]] | — |
| Навигация в iOS: UIKit и SwiftUI | — | [[ios-navigation]] | — | — |
| iOS Networking: URLSession и современные подходы | — | [[ios-networking]] | — | — |
| Уведомления в iOS: Push, Local, Live Activities | — | [[ios-notifications]] | — | — |
| iOS: карта раздела | [[ios-overview]] | — | — | — |
| iOS Performance Profiling: Instruments, Time Profil... | — | — | [[ios-performance-profiling]] | — |
| Разрешения и безопасность в iOS | — | [[ios-permissions-security]] | — | — |
| Управление памятью и процессами в iOS (ARC) | — | — | [[ios-process-memory]] | — |
| Repository Pattern в iOS | — | [[ios-repository-pattern]] | — | — |
| iOS Scroll Performance: UITableView, UICollectionVi... | — | [[ios-scroll-performance]] | — | — |
| Управление состоянием в iOS | — | [[ios-state-management]] | — | — |
| iOS Swift-Objective-C Interop: bridging, @objc, run... | — | — | [[ios-swift-objc-interop]] | — |
| SwiftData: современная персистентность в iOS | — | [[ios-swiftdata]] | — | — |
| SwiftUI: декларативный UI для iOS | — | [[ios-swiftui]] | — | — |
| SwiftUI vs UIKit: выбор UI-фреймворка для iOS | — | [[ios-swiftui-vs-uikit]] | — | — |
| Тестирование iOS-приложений | — | [[ios-testing]] | — | — |
| Основы многопоточности в iOS | — | [[ios-threading-fundamentals]] | — | — |
| Обработка касаний в iOS | — | — | [[ios-touch-interaction]] | — |
| UIKit Fundamentals: основы построения интерфейсов в... | [[ios-uikit-fundamentals]] | — | — | — |
| iOS View Rendering: render loop, layers, off-screen... | — | — | [[ios-view-rendering]] | — |
| UIViewController Lifecycle: полный разбор жизненног... | — | [[ios-viewcontroller-lifecycle]] | — | — |
| Паттерны ViewModel в iOS | — | [[ios-viewmodel-patterns]] | — | — |
| iOS Xcode Fundamentals: проекты, targets, schemes | [[ios-xcode-fundamentals]] | — | — | — |

---

### Leadership (44 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Agile практики | [[agile-practices]] | — | — | — |
| Архитектурные решения (ADR) | — | [[architecture-decisions]] | — | — |
| Awesome Lists Resources Index | — | [[awesome-lists-index]] | — | — |
| Планирование бюджета | — | — | [[budget-planning]] | — |
| Строительство инженерной команды | — | [[building-engineering-team]] | — | — |
| Справочники компаний | [[company-handbooks]] | — | — | — |
| Кризисный менеджмент | — | — | [[crisis-management]] | — |
| CTO vs VP Engineering: ключевые различия | — | [[cto-vs-vpe]] | — | — |
| Делегирование: Отпустить контроль | — | [[delegation]] | — | — |
| Процессы разработки | — | [[development-process]] | — | — |
| Engineering Management: Фундаментальные принципы | — | [[em-fundamentals]] | — | — |
| Engineering Manager: роль и обязанности | — | [[engineering-manager]] | — | — |
| Метрики инженерии | — | [[engineering-metrics]] | — | — |
| Инженерные практики | — | [[engineering-practices]] | — | — |
| Коммуникация с руководством | — | — | [[executive-communication]] | — |
| Первые 90 дней в роли лидера | — | [[first-90-days]] | — | — |
| Founding Engineer | — | [[founding-engineer]] | — | — |
| Как нанимать инженеров: Полный гайд | — | [[hiring-engineers]] | — | — |
| IC Track vs Management Track: как выбрать | — | [[ic-vs-management]] | — | — |
| Дизайн процесса интервью | — | [[interview-process-design]] | — | — |
| Интервью на EM/Director/VP/CTO | — | — | [[leadership-interviews]] | — |
| Tech Leadership: от Tech Lead до CTO | — | [[leadership-overview]] | — | — |
| Офферы и переговоры | — | [[making-offers]] | — | — |
| Manager README: Как работать со мной | [[manager-readme]] | — | — | — |
| Мотивация команды | — | [[motivation]] | — | — |
| OKRs и KPIs для инженерии | — | [[okrs-kpis]] | — | — |
| Онбординг инженеров | [[onboarding]] | — | — | — |
| 1-on-1 Meetings: Главный инструмент менеджера | — | [[one-on-one-meetings]] | — | — |
| Performance Management: Оценка и развитие | — | [[performance-management]] | — | — |
| Масштабирование инженерной организации | — | — | [[scaling-engineering-org]] | — |
| Масштабирование с нуля | — | — | [[scaling-from-zero]] | — |
| Где искать кандидатов | — | [[sourcing-candidates]] | — | — |
| Управление stakeholders | — | — | [[stakeholder-management]] | — |
| CTO в стартапе | — | — | [[startup-cto]] | — |
| Стратегическое мышление | — | — | [[strategic-thinking]] | — |
| Культура инженерной команды | — | [[team-culture]] | — | — |
| Динамика команды | — | [[team-dynamics]] | — | — |
| Структуры команд | — | [[team-structures]] | — | — |
| Управление техническим долгом | — | [[tech-debt-management]] | — | — |
| Tech Lead: роль, обязанности, навыки | — | [[tech-lead-role]] | — | — |
| Техническое Due Diligence | — | — | [[technical-due-diligence]] | — |
| Техническое видение и стратегия | — | — | [[technical-vision]] | — |
| Шаблон материала по Tech Leadership | [[template-leadership]] | — | — | — |
| Переход от IC к менеджеру | — | [[transition-to-management]] | — | — |

---

### JVM (41 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Java Modern Features: От Java 8 до Java 21 | — | [[java-modern-features]] | — | — |
| JVM Annotations & Processing - Метапрограммирование... | — | — | [[jvm-annotations-processing]] | — |
| JVM: обзор и точка входа | [[jvm-basics-history]] | — | — | — |
| JMH: правильные бенчмарки в Java | — | [[jvm-benchmarking-jmh]] | — | — |
| JVM Bytecode Manipulation - ASM, Javassist, ByteBuddy | — | — | [[jvm-bytecode-manipulation]] | — |
| Class Loader: как JVM загружает классы | [[jvm-class-loader-deep-dive]] | — | — | — |
| JVM Concurrency: карта многопоточности | [[jvm-concurrency-overview]] | — | — | — |
| JVM Concurrent Collections: потокобезопасные коллекции | — | [[jvm-concurrent-collections]] | — | — |
| JVM Executors & Futures: управление потоками | — | [[jvm-executors-futures]] | — | — |
| GC Tuning: выбор и настройка сборщика мусора | — | [[jvm-gc-tuning]] | — | — |
| JVM Instrumentation & Agents - Модификация байткода... | — | — | [[jvm-instrumentation-agents]] | — |
| JIT Compiler: как JVM ускоряет код | [[jvm-jit-compiler]] | — | — | — |
| JVM JNI - Java Native Interface | — | — | [[jvm-jni-deep-dive]] | — |
| JVM Languages: Kotlin, Scala, Clojure, Groovy | — | [[jvm-languages-ecosystem]] | — | — |
| JVM Memory Model: где живут объекты | — | [[jvm-memory-model]] | — | — |
| Java Module System (JPMS): Модульность и инкапсуляция | — | — | [[jvm-module-system]] | — |
| JVM Overview | [[jvm-overview]] | — | — | — |
| JVM Performance: карта оптимизации | [[jvm-performance-overview]] | — | — | — |
| JVM Production Debugging: диагностика без downtime | — | [[jvm-production-debugging]] | — | — |
| JVM Profiling: как найти bottleneck | — | [[jvm-profiling]] | — | — |
| Reflection API: Интроспекция и динамическое поведен... | — | — | [[jvm-reflection-api]] | — |
| JVM Security Model - Модель безопасности Java | — | — | [[jvm-security-model]] | — |
| JVM ServiceLoader & SPI - Service Provider Interface | — | — | [[jvm-service-loader-spi]] | — |
| JVM Synchronization: synchronized, volatile, atomic | — | [[jvm-synchronization]] | — | — |
| Виртуальная машина: что это и зачем | [[jvm-virtual-machine-concept]] | — | — | — |
| Kotlin Advanced Features: Extension Functions, Dele... | — | — | [[kotlin-advanced-features]] | — |
| Kotlin: Основы языка | [[kotlin-basics]] | — | — | — |
| Kotlin Best Practices: Идиоматичный код и оптимизация | — | [[kotlin-best-practices]] | — | — |
| Kotlin Channels: каналы, CSP и select | — | — | [[kotlin-channels]] | — |
| Kotlin Collections API: List, Set, Map и их операции | — | [[kotlin-collections]] | — | — |
| Context parameters: неявные зависимости в Kotlin | — | — | [[kotlin-context-parameters]] | — |
| Kotlin Coroutines: Асинхронное программирование | — | [[kotlin-coroutines]] | — | — |
| Отмена корутин: кооперативность, CancellationExcept... | — | — | [[kotlin-coroutines-cancellation]] | — |
| Kotlin Coroutines Internals: как корутины работают ... | — | — | [[kotlin-coroutines-internals]] | — |
| Kotlin Flow: Реактивные потоки данных | — | [[kotlin-flow]] | — | — |
| Kotlin Functional Programming: Lambdas, Higher-Orde... | — | [[kotlin-functional]] | — | — |
| Kotlin-Java Interoperability: Интеграция с Java | — | [[kotlin-interop]] | — | — |
| Kotlin: Объектно-ориентированное программирование | — | [[kotlin-oop]] | — | — |
| Kotlin Overview | [[kotlin-overview]] | — | — | — |
| Kotlin Testing: JUnit, MockK, Kotest, Coroutines Te... | — | [[kotlin-testing]] | — | — |
| Kotlin Type System: Generics, Variance, Reified Types | — | [[kotlin-type-system]] | — | — |

---

### Career (40 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| AI-Era Job Search 2025: инструменты и стратегии | — | — | [[ai-era-job-search]] | — |
| AI-Powered Interview Preparation 2026: полный гайд | — | — | [[ai-interview-preparation]] | — |
| AI Interview Prompts Library: 100+ готовых промптов | — | — | [[ai-interview-prompts]] | — |
| Android Job Market 2025: реальное состояние | — | [[android-job-market-2025]] | — | — |
| Android Interview Questions 2025: 50+ вопросов с от... | — | [[android-questions]] | — | — |
| Android Senior Interview 2026: полный гайд | — | — | [[android-senior-2026]] | — |
| Architecture Interview Questions 2025: MVVM, MVI, C... | — | — | [[architecture-questions]] | — |
| Австрия для Android Developer: Red-White-Red Card и... | — | [[austria-guide]] | — | — |
| Behavioral Interview 2025: STAR method и как его пр... | — | [[behavioral-interview]] | — | — |
| Behavioral Interview Questions 2025: STAR примеры д... | — | [[behavioral-questions]] | — | — |
| Coding Challenges 2025: LeetCode patterns и подгото... | — | [[coding-challenges]] | — | — |
| Hidden Job Market 2025: 70-80% вакансий не публикуются | — | [[hidden-job-market]] | — | — |
| In-Demand Android Skills 2025: что учить, что забыть | — | [[in-demand-skills-2025]] | — | — |
| Android Interview Process 2025: от заявки до оффера | — | [[interview-process]] | — | — |
| Interview Tracking System 2026: templates и отчёты | — | [[interview-tracking-system]] | — | — |
| Job Search Strategy 2025: 15-25% success rate вмест... | — | [[job-search-strategy]] | — | — |
| Kotlin Interview Questions 2025: 40+ вопросов с отв... | — | [[kotlin-questions]] | — | — |
| LinkedIn Optimization 2026: AI-powered visibility | — | [[linkedin-optimization]] | — | — |
| Salary Negotiation 2025: как получить +$50K к офферу | — | — | [[negotiation]] | — |
| Нидерланды для Android-разработчиков: HSM виза и 30... | — | [[netherlands-guide]] | — | — |
| Networking Tactics 2025: качество над количеством | — | [[networking-tactics]] | — | — |
| Personal Brand 2025: visibility без становления инф... | — | — | [[personal-brand]] | — |
| Portfolio Strategy 2026: GitHub как proof of work | — | — | [[portfolio-strategy]] | — |
| Recruiter Relationships 2025: как работать с рекрут... | — | [[recruiter-relationships]] | — | — |
| Remote-First компании для Android-разработчиков | — | [[remote-first-companies]] | — | — |
| Resume Design Standards 2026 | — | [[resume-design-standards-2026]] | — | — |
| Resume Strategy 2026: AI-powered ATS optimization | — | [[resume-strategy]] | — | — |
| Android Developer Salary 2025: глобальные бенчмарки | — | [[salary-benchmarks]] | — | — |
| SD Exercise: Caching Library | — | — | [[sd-exercise-caching-library]] | — |
| SD Exercise: Chat Application | — | — | [[sd-exercise-chat-app]] | — |
| SD Exercise: File Downloader Library | — | — | [[sd-exercise-file-downloader]] | — |
| SD Exercise: Image Loading Library | — | — | [[sd-exercise-image-library]] | — |
| Mobile System Design: Engineering Blog Posts | — | — | [[sd-industry-resources]] | — |
| Software Engineer Interview Foundation 2026: универ... | — | [[se-interview-foundation]] | — | — |
| Staff+ Engineering: путь выше Senior | — | — | [[staff-plus-engineering]] | — |
| Standing Out 2025: как выделиться среди 250+ кандид... | — | — | [[standing-out]] | — |
| Швейцария: максимальные зарплаты в Европе | — | [[switzerland-guide]] | — | — |
| System Design для Android: думай как архитектор | — | — | [[system-design-android]] | — |
| Android Technical Interview 2025: полный гайд по ра... | — | — | [[technical-interview]] | — |
| UAE Tech Market: Dubai и Abu Dhabi для Android-разр... | — | [[uae-tech-market]] | — | — |

---

## Остальные области

### Kotlin Multiplatform (37 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Compose Multiplatform Desktop: Production-ready при... | — | [[compose-mp-desktop]] | — | — |
| Compose Multiplatform iOS: Production-ready UI для iOS | — | [[compose-mp-ios]] | — | — |
| Compose Multiplatform: Shared UI для всех платформ | [[compose-mp-overview]] | — | — | — |
| Compose Multiplatform Web: Beta для современных бра... | — | [[compose-mp-web]] | — | — |
| KMP Android Integration: Полный гайд по интеграции ... | — | [[kmp-android-integration]] | — | — |
| KMP Architecture Patterns: Clean Architecture, MVI,... | — | [[kmp-architecture-patterns]] | — | — |
| KMP Case Studies: Реальные примеры в production | — | — | [[kmp-case-studies]] | — |
| KMP CI/CD | — | [[kmp-ci-cd]] | — | — |
| KMP Debugging: LLDB, Xcode, Crash Reporting | — | — | [[kmp-debugging]] | — |
| KMP Desktop/JVM: Compose для десктопных приложений | — | [[kmp-desktop-jvm]] | — | — |
| KMP DI Patterns: Koin, kotlin-inject, Manual DI | — | [[kmp-di-patterns]] | — | — |
| expect/actual: Платформо-зависимый код в KMP | [[kmp-expect-actual]] | — | — | — |
| KMP Getting Started: Первый проект за 30 минут | [[kmp-getting-started]] | — | — | — |
| KMP Gradle Deep Dive | — | — | [[kmp-gradle-deep-dive]] | — |
| KMP Integration Testing | — | [[kmp-integration-testing]] | — | — |
| KMP Interop Deep Dive: ObjC, Swift Export, cinterop | — | — | [[kmp-interop-deep-dive]] | — |
| KMP iOS Deep Dive: Полный гайд по iOS интеграции | — | — | [[kmp-ios-deep-dive]] | — |
| kotlinx библиотеки в KMP: сериализация, дата-время,... | — | [[kmp-kotlinx-libraries]] | — | — |
| Ktor Client в Kotlin Multiplatform: сетевой слой на... | — | [[kmp-ktor-networking]] | — | — |
| KMP Memory Management: GC, ARC, и их взаимодействие | — | — | [[kmp-memory-management]] | — |
| Миграция с Flutter на KMP | — | [[kmp-migration-from-flutter]] | — | — |
| Миграция на KMP с Native (Android + iOS) | — | [[kmp-migration-from-native]] | — | — |
| Миграция с React Native на KMP | — | [[kmp-migration-from-rn]] | — | — |
| KMP Navigation: Decompose, Voyager, Compose Navigation | — | [[kmp-navigation]] | — | — |
| Kotlin Multiplatform: Полный гайд по кросс-платформ... | [[kmp-overview]] | — | — | — |
| KMP Performance Optimization: Build, Size, Runtime | — | — | [[kmp-performance-optimization]] | — |
| KMP Production Checklist: От разработки до релиза | — | — | [[kmp-production-checklist]] | — |
| KMP Project Structure: Анатомия мультиплатформенног... | [[kmp-project-structure]] | — | — | — |
| KMP Library Publishing | — | [[kmp-publishing]] | — | — |
| KMP Source Sets: Организация кода по платформам | [[kmp-source-sets]] | — | — | — |
| SQLDelight в Kotlin Multiplatform: типобезопасная б... | — | [[kmp-sqldelight-database]] | — | — |
| KMP State Management: StateFlow, MVI, Redux patterns | — | [[kmp-state-management]] | — | — |
| Стратегия тестирования в KMP: от unit до UI тестов | — | [[kmp-testing-strategies]] | — | — |
| Экосистема библиотек KMP: Apollo, Coil, Realm и другие | — | [[kmp-third-party-libs]] | — | — |
| KMP Troubleshooting: Решение типичных проблем | — | — | [[kmp-troubleshooting]] | — |
| Unit Testing в KMP: kotlin.test, Kotest, Turbine | — | [[kmp-unit-testing]] | — | — |
| KMP Web/Wasm: Kotlin для Web через WebAssembly | — | [[kmp-web-wasm]] | — | — |

---

### AI/ML (35 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| AI Agent Cost Optimization | — | — | [[agent-cost-optimization]] | — |
| AI Agent Debugging & Troubleshooting | — | [[agent-debugging-troubleshooting]] | — | — |
| AI Agent Evaluation & Testing Framework | — | [[agent-evaluation-testing]] | — | — |
| Сравнение Agent Frameworks: Полное руководство 2025 | — | [[agent-frameworks-comparison]] | — | — |
| AI Agent Production Deployment | — | [[agent-production-deployment]] | — | — |
| Agentic RAG: AI Agents + Retrieval | — | [[agentic-rag]] | — | — |
| AI Агенты - Продвинутое Руководство | — | — | [[ai-agents-advanced]] | — |
| LLM API Integration - Практическое руководство 2025 | — | [[ai-api-integration]] | — | — |
| AI Cost Optimization - Полное Руководство | — | — | [[ai-cost-optimization]] | — |
| Подготовка данных для AI: Chunking, Синтетические д... | — | [[ai-data-preparation]] | — | — |
| AI DevOps & Deployment - Полное Руководство 2025 | — | [[ai-devops-deployment]] | — | — |
| Что такое AI Engineering | — | [[ai-engineering-intro]] | — | — |
| AI Engineering MOC: карта AI инженера | — | — | — | — |
| Fine-tuning и адаптация моделей: LoRA, QLoRA, когда... | — | [[ai-fine-tuning-guide]] | — | — |
| AI/ML Engineering: Карта знаний 2025 | — | — | — | — |
| AI Observability & Monitoring - Полное Руководство ... | — | [[ai-observability-monitoring]] | — | — |
| Безопасность LLM приложений: от Prompt Injection до... | — | [[ai-security-safety]] | — | — |
| AI Tools Ecosystem 2025: Полный справочник | — | [[ai-tools-ecosystem-2025]] | — | — |
| Embeddings: Полное руководство | — | [[embeddings-complete-guide]] | — | — |
| LLM Fundamentals: От нейронных сетей к современным ... | [[llm-fundamentals]] | — | — | — |
| LLM Inference Optimization - Полное Руководство | — | — | [[llm-inference-optimization]] | — |
| Локальные LLM и Self-Hosting - Полное Руководство | — | [[local-llms-self-hosting]] | — | — |
| Model Context Protocol (MCP) | — | [[mcp-model-context-protocol]] | — | — |
| Mobile AI/ML: Complete Guide to On-Device Inference... | — | [[mobile-ai-ml-guide]] | — | — |
| Как выбирать LLM: устойчивый метод вместо таблицы м... | — | [[models-landscape]] | — | — |
| Ландшафт LLM моделей: архивный срез 2024–2025 | — | [[models-landscape-2024-2025]] | — | — |
| Multimodal AI: Полное руководство по мультимодальны... | — | [[multimodal-ai-guide]] | — | — |
| Prompt Engineering Masterclass: От основ до production | — | [[prompt-engineering-masterclass]] | — | — |
| RAG: Продвинутые техники | — | — | [[rag-advanced-techniques]] | — |
| Reasoning Models: o1, o3, DeepSeek R1, Claude Exten... | — | [[reasoning-models-guide]] | — | — |
| Structured Outputs и Tool Use: От хаоса к порядку | — | [[structured-outputs-tools]] | — | — |
| Практикум: AI Agent с инструментами | — | [[tutorial-ai-agent]] | — | — |
| Практикум: Document Q&A System | — | [[tutorial-document-qa]] | — | — |
| Tutorial: Production-Ready RAG Chatbot с нуля | — | [[tutorial-rag-chatbot]] | — | — |
| Vector Databases: Полное руководство | — | [[vector-databases-guide]] | — | — |

---

### Programming (30 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Adapter: совместимость несовместимых интерфейсов | — | — | — | — |
| Build Systems: от Make до Gradle | — | [[build-systems-theory]] | — | — |
| Builder: пошаговое создание сложных объектов | — | — | — | — |
| Clean Code: практики чистого кода | — | — | — | — |
| Code Smells: распознавание запахов кода | — | — | — | — |
| Композиция vs Наследование: когда что выбирать | — | — | — | — |
| Concurrency Fundamentals: потоки, корутины, синхрон... | — | [[concurrency-fundamentals]] | — | — |
| Coupling и Cohesion: фундаментальные метрики дизайна | — | — | — | — |
| Decorator: добавление поведения через делегирование | — | — | — | — |
| Dependency Resolution: как разрешаются зависимости | — | [[dependency-resolution]] | — | — |
| Design Patterns: классификация и выбор паттернов | — | — | — | — |
| DRY, KISS, YAGNI: мета-принципы проектирования | — | — | — | — |
| Обработка ошибок: от исключений до типизированных о... | — | — | — | — |
| Factory: создание объектов без привязки к конкретны... | — | — | — | — |
| Functional Programming: Pure Functions, Immutabilit... | — | [[functional-programming]] | — | — |
| Legacy Code: стратегии работы с унаследованным кодом | — | — | — | — |
| Mocking: стратегии подмены зависимостей в тестах | — | — | — | — |
| Module Systems: модульность в Kotlin/JVM | — | [[module-systems]] | — | — |
| Observer: реакция на изменения состояния | — | — | — | — |
| Основы ООП: четыре столпа объектно-ориентированного... | — | — | — | — |
| Programming Foundations: обзор раздела | [[programming-overview]] | — | — | — |
| Каталог рефакторингов: техники улучшения кода | — | — | — | — |
| Resilience patterns на Kotlin: корутины, Ktor, Resi... | — | — | — | — |
| Singleton: объект в единственном экземпляре | — | — | — | — |
| SOLID: пять принципов объектно-ориентированного про... | — | — | — | — |
| State: управление поведением через состояние | — | — | — | — |
| Strategy: взаимозаменяемые алгоритмы | — | — | — | — |
| TDD: разработка через тестирование | — | — | — | — |
| Основы тестирования: пирамида, типы и организация т... | — | — | — | — |
| Type Systems: теория и практика систем типов | — | [[type-systems-theory]] | — | — |

---

### CS Foundations (KMP) (28 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Математика 3D-графики: обзор и roadmap | [[3d-graphics-math-overview]] | — | — | — |
| ABI и Calling Conventions: как бинарный код общается | — | — | — | [[abi-calling-conventions]] |
| Async модели: от callbacks до coroutines | — | [[async-models-overview]] | — | — |
| Bridges и Bindings: автоматизация interop | — | — | [[bridges-bindings-overview]] | — |
| Bytecode и виртуальные машины: как код исполняется ... | — | [[bytecode-virtual-machines]] | — | — |
| Compilation Pipeline: путь кода от текста до исполн... | — | [[compilation-pipeline]] | — | — |
| Concurrency vs Parallelism: принципиальная разница | — | [[concurrency-vs-parallelism]] | — | — |
| CPU Architecture: что должен знать программист | — | [[cpu-architecture-basics]] | — | — |
| CS Foundations для KMP: Компьютерные основы для пон... | — | [[cs-foundations-overview]] | — | — |
| FFI: как языки общаются друг с другом | — | — | [[ffi-foreign-function-interface]] | — |
| Garbage Collection: как компьютер убирает за тобой | — | [[garbage-collection-explained]] | — | — |
| Generics: параметрический полиморфизм | — | [[generics-parametric-polymorphism]] | — | — |
| Однородные координаты и аффинные преобразования: по... | — | [[homogeneous-coordinates-and-affine]] | — | — |
| Интерпретация и JIT: от байткода к скорости | — | — | [[interpretation-jit]] | — |
| Матрицы для трансформаций: 4×4, TRS, column-major и... | — | [[matrices-for-transformations]] | — | — |
| Memory Layout и Marshalling: как данные хранятся и ... | — | — | [[memory-layout-marshalling]] | — |
| Модель памяти: Stack и Heap | — | [[memory-model-fundamentals]] | — | — |
| Memory Safety: от багов к гарантиям | — | — | [[memory-safety-ownership]] | — |
| Native Compilation и LLVM: как Kotlin становится ма... | — | — | [[native-compilation-llvm]] | — |
| Процессы и потоки: фундамент конкурентности | — | [[processes-threads-fundamentals]] | — | — |
| Проекции: perspective, orthographic и reverse-Z на ... | — | [[projections-perspective-orthographic]] | — | — |
| Кватернионы и вращения: от Hamilton 1843 до slerp в... | — | [[quaternions-and-rotations]] | — | — |
| Reference Counting и ARC: как Swift управляет памятью | — | [[reference-counting-arc]] | — | — |
| Synchronization Primitives: mutex, semaphore и другие | — | — | [[synchronization-primitives]] | — |
| Type Erasure и Reification: что происходит с типами... | — | — | [[type-erasure-reification]] | — |
| Type Systems: фундамент типизации | — | [[type-systems-fundamentals]] | — | — |
| Variance: ковариантность и контравариантность | — | — | [[variance-covariance]] | — |
| Векторы в 3D-графике: от стрелки до шейдерной матем... | [[vectors-in-3d-graphics]] | — | — | — |

---

### Communication (26 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Active Listening: Базовый навык коммуникации | [[active-listening]] | — | — | — |
| Async Communication: Slack, Email и Remote Best Pra... | — | [[async-communication]] | — | — |
| Communication Barriers: что мешает понять друг друга | [[communication-barriers]] | — | — | — |
| Модели коммуникации | [[communication-models]] | — | — | — |
| Communication Skills для IT-специалистов | — | [[communication-overview]] | — | — |
| Communication Styles: DISC и как адаптироваться | — | [[communication-styles]] | — | — |
| Conflict Resolution для IT-специалистов | — | — | [[conflict-resolution]] | — |
| Cultural Dimensions: Hofstede и Lewis Model | — | [[cultural-dimensions]] | — | — |
| Delivering Bad News: layoffs, cancellations и други... | — | — | [[delivering-bad-news]] | — |
| Email Communication для IT-специалистов | [[email-communication]] | — | — | — |
| Empathetic Listening: слушать чтобы понять, а не от... | — | [[empathetic-listening]] | — | — |
| Feedback Frameworks: SBI vs COIN vs DESC vs STAR vs... | — | [[feedback-frameworks]] | — | — |
| Giving Feedback: как давать обратную связь, которая... | — | [[giving-feedback]] | — | — |
| Communication: Learning Path | [[500-craft/communication/_meta/learning-path]] | — | — | — |
| Negotiation Frameworks: Harvard Method и другие под... | — | [[negotiation-frameworks]] | — | — |
| Negotiation Fundamentals для IT-специалистов | — | [[negotiation-fundamentals]] | — | — |
| Performance Conversations: reviews, PIPs и promotio... | — | — | [[performance-conversations]] | — |
| Presentation Design: Структура и визуальный дизайн ... | — | [[presentation-design]] | — | — |
| Receiving Feedback: как принимать обратную связь бе... | — | [[receiving-feedback]] | — | — |
| Remote Team Communication: Timezone, Async-First и ... | — | [[remote-team-communication]] | — | — |
| Saying No: отказывать без разрушения отношений | — | [[saying-no]] | — | — |
| Stakeholder Negotiation: работа с руководством, PM ... | — | — | [[stakeholder-negotiation]] | — |
| Technical Storytelling: Нарратив в IT-коммуникации | — | [[storytelling-tech]] | — | — |
| Technical Presentations для IT-специалистов | — | [[technical-presentations]] | — | — |
| Technical Writing: RFC, ADR и документация | — | [[technical-writing]] | — | — |
| Шаблон материала по коммуникации | [[template-communication]] | — | — | — |

---

### Cross-Platform (25 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Cross-Platform: Architecture — MVVM, Clean Architec... | — | [[cross-architecture]] | — | — |
| Cross-Platform: Background Work — BackgroundTasks v... | — | [[cross-background-work]] | — | — |
| Cross-Platform: Build Systems — Xcode vs Gradle | — | [[cross-build-systems]] | — | — |
| Cross-Platform: Code Signing — Provisioning Profile... | — | [[cross-code-signing]] | — | — |
| Cross-Platform: Legacy Concurrency — GCD vs Handler... | — | [[cross-concurrency-legacy]] | — | — |
| Cross-Platform: Modern Concurrency — async/await vs... | — | [[cross-concurrency-modern]] | — | — |
| Cross-Platform: Data Persistence — Core Data vs Room | — | [[cross-data-persistence]] | — | — |
| Cross-Platform: Decision Guide — Native vs KMP vs F... | — | [[cross-decision-guide]] | — | — |
| Cross-Platform: Dependency Injection — Swinject vs ... | — | [[cross-dependency-injection]] | — | — |
| Cross-Platform: Distribution — App Store vs Play Store | — | [[cross-distribution]] | — | — |
| Cross-Platform: Graphics — Core Animation vs Render... | — | [[cross-graphics-rendering]] | — | — |
| Cross-Platform: Interop — Swift-ObjC vs Kotlin-Java | — | [[cross-interop]] | — | — |
| Cross-Platform: KMP Patterns — expect/actual, SKIE,... | — | [[cross-kmp-patterns]] | — | — |
| Cross-Platform: Языки — Swift vs Kotlin, мостик из ... | — | [[cross-languages]] | — | — |
| Cross-Platform: Lifecycle — UIViewController vs Act... | — | [[cross-lifecycle]] | — | — |
| Cross-Platform: Memory Management — ARC vs GC | — | [[cross-memory-management]] | — | — |
| Cross-Platform: Navigation — NavigationStack vs Nav... | — | [[cross-navigation]] | — | — |
| Cross-Platform: Networking — URLSession vs Retrofit | — | [[cross-networking]] | — | — |
| Cross-Platform: Profiling — Instruments vs Android ... | — | [[cross-performance-profiling]] | — | — |
| Cross-Platform: Permissions — Privacy Manifest vs R... | — | [[cross-permissions]] | — | — |
| Cross-Platform: iOS vs Android сравнение | [[cross-platform-overview]] | — | — | — |
| Cross-Platform: State Management — @State vs StateFlow | — | [[cross-state-management]] | — | — |
| Cross-Platform: Testing — XCTest vs JUnit | — | [[cross-testing]] | — | — |
| Cross-Platform: Declarative UI — SwiftUI vs Compose | — | [[cross-ui-declarative]] | — | — |
| Cross-Platform: Imperative UI — UIKit vs Android Views | — | [[cross-ui-imperative]] | — | — |

---

### Networking (23 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Bluetooth: от гарнитур до IoT mesh | — | [[network-bluetooth]] | — | — |
| Сотовые сети: от GSM до 5G | — | [[network-cellular]] | — | — |
| Облачные сети: VPC, Load Balancing, CDN | — | [[network-cloud-modern]] | — | — |
| Network Debugging Basics | [[network-debugging-basics]] | — | — | — |
| DNS и TLS: имена и безопасность | — | [[network-dns-tls]] | — | — |
| Docker Networking Deep Dive | — | — | [[network-docker-deep-dive]] | — |
| Сетевые основы для разработчиков | [[network-fundamentals-for-developers]] | — | — | — |
| Эволюция HTTP: от 1.0 до QUIC | — | [[network-http-evolution]] | — | — |
| IP-адресация и маршрутизация | — | [[network-ip-routing]] | — | — |
| Kubernetes Networking Deep Dive | — | — | [[network-kubernetes-deep-dive]] | — |
| Network Latency Optimization | — | — | [[network-latency-optimization]] | — |
| Network Observability | — | [[network-observability]] | — | — |
| Network Performance Optimization | — | — | [[network-performance-optimization]] | — |
| Физический и канальный уровень: Ethernet, WiFi, MAC | — | [[network-physical-layer]] | — | — |
| Real-time протоколы: WebSocket, SSE, WebRTC, gRPC | — | [[network-realtime-protocols]] | — | — |
| Network Security Fundamentals | — | [[network-security-fundamentals]] | — | — |
| Network Packet Analysis: tcpdump & Wireshark | — | [[network-tcpdump-wireshark]] | — | — |
| Network Tools Reference | — | [[network-tools-reference]] | — | — |
| Транспортный уровень: TCP, UDP, QUIC | — | [[network-transport-layer]] | — | — |
| Advanced Network Troubleshooting | — | — | [[network-troubleshooting-advanced]] | — |
| Беспроводные IoT протоколы: Zigbee, Thread, Matter,... | — | [[network-wireless-iot]] | — | — |
| Сетевые технологии: карта раздела | — | — | — | — |
| Сетевой стек ОС: Linux networking, сокеты, netfilter | — | [[os-networking]] | — | — |

---

### Thinking & Learning (22 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| AI и мышление: усиление, а не замена | — | [[ai-augmented-thinking]] | — | — |
| Кризис внимания: 47 секунд и что с этим делать | — | [[attention-crisis]] | — | — |
| Burnout: как не сгореть на работе | — | [[burnout-prevention]] | — | — |
| Когнитивные искажения: ловушки разума | — | [[cognitive-biases]] | — | — |
| Теория когнитивной нагрузки: почему сложное кажется... | — | [[cognitive-load-theory]] | — | — |
| Переключение контекста: скрытый убийца продуктивности | — | [[context-switching]] | — | — |
| Deep Work: фокус в мире отвлечений | — | [[deep-work]] | — | — |
| Deliberate Practice: 10,000 часов - это миф | — | [[deliberate-practice]] | — | — |
| Desirable Difficulties: почему сложнее — значит лучше | — | [[desirable-difficulties]] | — | — |
| Писать так, чтобы читали: контент в эпоху СДВГ | — | [[engaging-writing]] | — | — |
| Физическая активность и мозг: двигайся, чтобы думать | — | [[exercise-and-brain]] | — | — |
| Flow State: когда работа становится игрой | — | [[flow-state]] | — | — |
| Как мозг учится: нейронаука обучения | — | [[how-brain-learns]] | — | — |
| Как учиться сложным вещам: научный подход | — | [[learning-complex-things]] | — | — |
| Ментальные модели: инструментарий мышления | — | [[mental-models]] | — | — |
| Метакогниция: думать о том, как ты думаешь | — | [[metacognition]] | — | — |
| Наука мотивации: почему награды не работают | — | [[motivation-science]] | — | — |
| Прокрастинация: это не лень, а эмоции | — | [[procrastination-science]] | — | — |
| Сон и обучение: почему всё забывается без отдыха | — | [[sleep-and-learning]] | — | — |
| Системное мышление: видеть лес за деревьями | — | [[systems-thinking]] | — | — |
| Thinking & Learning: Карта раздела | [[thinking-overview]] | — | — | — |
| Transfer of Learning: как применять знания | — | [[transfer-of-learning]] | — | — |

---

### Architecture (20 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| API Design: REST, GraphQL и когда что использовать | — | [[api-design]] | — | — |
| GraphQL: schema-first API design | — | [[api-graphql-deep-dive]] | — | — |
| gRPC: high-performance RPC framework | — | [[api-grpc-deep-dive]] | — | — |
| API Modern Patterns: tRPC, Webhooks, API Gateway, BFF | — | [[api-modern-patterns]] | — | — |
| REST API: от диссертации Филдинга до production | — | [[api-rest-deep-dive]] | — | — |
| Distributed Systems: карта темы | — | [[architecture-distributed-systems]] | — | — |
| Software Architecture: Карта раздела | [[architecture-overview]] | — | — | — |
| Rate Limiting: защита API от перегрузки | — | [[architecture-rate-limiting]] | — | — |
| Resilience Patterns: Circuit Breaker, Retry, Bulkhead | — | [[architecture-resilience-patterns]] | — | — |
| Search Systems: Elasticsearch, Full-Text Search, Re... | — | [[architecture-search-systems]] | — | — |
| Caching: быстро, но сложно | — | [[caching-strategies]] | — | — |
| Dependency Injection: фундаментальные концепции | [[dependency-injection-fundamentals]] | — | — | — |
| CAP, PACELC и модели согласованности | — | [[distributed-systems-cap-consistency]] | — | — |
| Консенсус: FLP, Paxos, Raft, split-brain | — | — | [[distributed-systems-consensus]] | — |
| Кворумы и разрешение конфликтов: W+R>N, vector cloc... | — | — | [[distributed-systems-quorum-conflicts]] | — |
| Распределённые транзакции: 2PC и Saga | — | [[distributed-transactions-2pc-saga]] | — | — |
| Event-Driven Architecture: реактивные системы | — | [[event-driven-architecture]] | — | — |
| Микросервисы vs Монолит: когда что выбирать | — | [[microservices-vs-monolith]] | — | — |
| Performance: от 3s до 300ms | — | — | [[performance-optimization]] | — |
| Технический долг: $2 триллиона проблем | — | [[technical-debt]] | — | — |

---

### Security (19 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Аутентификация API и сервисов: от API keys до Zero ... | — | [[auth-api-service-patterns]] | — | — |
| Модели авторизации: от ACL до Google Zanzibar | — | [[auth-authorization-models]] | — | — |
| Enterprise SSO: SAML, Kerberos и федеративная аутен... | — | [[auth-enterprise-sso]] | — | — |
| OAuth 2.0, OpenID Connect и современные протоколы д... | — | [[auth-oauth2-oidc]] | — | — |
| Passkeys, MFA и современная аутентификация: от паро... | — | [[auth-passwordless-mfa]] | — | — |
| Sessions, JWT и токены: механизмы аутентификации | — | [[auth-sessions-jwt-tokens]] | — | — |
| Authentication & Authorization: навигационный хаб | — | [[authentication-authorization]] | — | — |
| Mobile App Protection: Защита приложений от атак | — | [[mobile-app-protection]] | — | — |
| OWASP MASVS & MASTG: Mobile Application Security Ve... | — | [[mobile-security-masvs]] | — | — |
| OWASP Mobile Top 10 2024: Угрозы мобильных приложений | — | [[mobile-security-owasp]] | — | — |
| API Protection: rate limiting, input validation, AP... | — | [[security-api-protection]] | — | — |
| Cryptography Fundamentals: шифрование, хеширование,... | [[security-cryptography-fundamentals]] | — | — | — |
| Security Fundamentals: Основы информационной безопа... | [[security-fundamentals]] | — | — | — |
| HTTPS на практике: конфигурация сервера, HSTS, cert... | — | [[security-https-tls]] | — | — |
| Incident Response: detection, containment, recovery | — | [[security-incident-response]] | — | — |
| Security: карта раздела | [[security-overview]] | — | — | — |
| Secrets Management: Vault, rotation, environment va... | — | [[security-secrets-management]] | — | — |
| Threat Modeling: Моделирование угроз | — | [[threat-modeling]] | — | — |
| Web Security: OWASP Top 10 и защита приложений | — | [[web-security-owasp]] | — | — |

---

### Databases (15 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| AI/ML Databases: Vector Databases & Embeddings | — | [[aiml-databases-complete]] | — | — |
| Cloud Databases: Complete Guide | — | [[cloud-databases-complete]] | — | — |
| Databases: от SELECT * до миллисекундных запросов | — | — | [[database-design-optimization]] | — |
| Database Internals: From Storage to Transactions | — | — | [[database-internals-complete]] | — |
| Backup & Recovery: PITR, WAL, RTO/RPO | — | [[databases-backup-recovery]] | — | — |
| Базы данных: Полный фундаментальный гайд | [[databases-fundamentals-complete]] | — | — | — |
| Database Monitoring & Security: pg_stat, RLS, encry... | — | [[databases-monitoring-security]] | — | — |
| NoSQL: MongoDB, Redis, DynamoDB, Cassandra — когда ... | — | [[databases-nosql-comparison]] | — | — |
| Databases: карта раздела | [[databases-overview]] | — | — | — |
| Replication & Sharding: масштабирование баз данных | — | [[databases-replication-sharding]] | — | — |
| SQL Fundamentals: от SELECT до оконных функций | [[databases-sql-fundamentals]] | — | — | — |
| Transactions & ACID: уровни изоляции, блокировки, d... | — | [[databases-transactions-acid]] | — | — |
| Mobile Databases: Complete Guide | — | [[mobile-databases-complete]] | — | — |
| NoSQL Databases: Complete Guide | — | [[nosql-databases-complete]] | — | — |
| SQL Базы данных: PostgreSQL, MySQL, SQLite — Полный... | — | [[sql-databases-complete]] | — | — |

---

### Swift (14 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Swift: проектирование API, ABI и библиотечная эволюция | — | — | [[swift-api-design]] | — |
| Swift: основы для тех, кто знает Kotlin | [[swift-basics]] | — | — | — |
| Swift: коллекции, индексы и слайсы | — | [[swift-collections]] | — | — |
| Swift: перечисления как сумма типов и сопоставление... | — | [[swift-enums-pattern-matching]] | — | — |
| Swift: обработка ошибок, typed throws и границы вос... | — | [[swift-error-handling]] | — | — |
| Swift: замыкания, функции как значения и key paths | — | [[swift-functional]] | — | — |
| Swift: макросы | — | — | [[swift-macros]] | — |
| Swift: карта языка | [[swift-overview]] | — | — | — |
| Swift: property wrappers | — | [[swift-property-wrappers]] | — | — |
| Swift: протоколы и protocol-oriented programming | — | [[swift-protocols]] | — | — |
| Swift: result builders и как устроен SwiftUI-синтаксис | — | — | [[swift-result-builders]] | — |
| Swift: четыре вида диспетчеризации и цена абстракции | — | — | [[swift-runtime-dispatch]] | — |
| Swift: система типов, дженерики, some и any | — | — | [[swift-type-system]] | — |
| Swift: семантика значений, CoW и владение | — | [[swift-value-semantics]] | — | — |

---

### DevOps (10 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| CI/CD: автоматизация, которая меняет всё | — | [[ci-cd-pipelines]] | — | — |
| Incident Management: On-call, Runbooks, Post-mortems | — | [[devops-incident-management]] | — | — |
| DevOps: Карта раздела | [[devops-overview]] | — | — | — |
| Docker для разработчиков: от хаоса к порядку | — | [[docker-for-developers]] | — | — |
| Git Workflows: от хаоса к порядку | — | [[git-workflows]] | — | — |
| GitOps: ArgoCD, Flux, Declarative Deployments | — | [[gitops-argocd-flux]] | — | — |
| Infrastructure as Code: Terraform и декларативный п... | — | [[infrastructure-as-code]] | — | — |
| Kubernetes Advanced: RBAC, Network Policies, Operators | — | — | [[kubernetes-advanced]] | — |
| Kubernetes: оркестрация контейнеров | [[kubernetes-basics]] | — | — | — |
| Observability: видеть, что происходит в системе | — | [[observability]] | — | — |

---

### Operating Systems (8 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| Файловые системы: как данные хранятся на диске | — | [[os-file-systems]] | — | — |
| Ввод/Вывод и устройства: как CPU общается с внешним... | — | [[os-io-devices]] | — | — |
| Управление памятью: виртуальная память и paging | — | [[os-memory-management]] | — | — |
| Операционные системы: карта раздела | [[os-overview]] | — | — | — |
| Процессы и потоки: единицы выполнения | — | [[os-processes-threads]] | — | — |
| Планирование процессов: как ОС распределяет CPU | — | [[os-scheduling]] | — | — |
| Синхронизация: координация параллельных процессов | — | [[os-synchronization]] | — | — |
| Виртуализация и контейнеры: изоляция окружений | — | [[os-virtualization]] | — | — |

---

### Cloud (7 файлов)

| Тема | Beginner | Intermediate | Advanced | Expert |
|------|:--------:|:------------:|:--------:|:------:|
| AWS Core Services: EC2, RDS, Lambda, S3, IAM | — | [[cloud-aws-core-services]] | — | — |
| Cloud Disaster Recovery: Multi-AZ, Multi-Region, RT... | — | [[cloud-disaster-recovery]] | — | — |
| GCP Core Services: Compute Engine, Cloud SQL, BigQuery | — | [[cloud-gcp-core-services]] | — | — |
| Cloud Networking & Security: VPC, Security Groups, IAM | — | [[cloud-networking-security]] | — | — |
| Cloud: карта раздела | [[cloud-overview]] | — | — | — |
| Cloud Platforms: от bare metal до serverless | — | [[cloud-platforms-essentials]] | — | — |
| Serverless Patterns: Lambda, Event-Driven, Step Fun... | — | [[cloud-serverless-patterns]] | — | — |

---

## Общие пробелы

### Области без beginner-контента

- [ ] **Career** — нет файлов уровня beginner

### Области без expert-контента

- [ ] **AI/ML** — нет файлов уровня expert
- [ ] **Architecture** — нет файлов уровня expert
- [ ] **Career** — нет файлов уровня expert
- [ ] **Cloud** — нет файлов уровня expert
- [ ] **Communication** — нет файлов уровня expert
- [ ] **Cross-Platform** — нет файлов уровня expert
- [ ] **Databases** — нет файлов уровня expert
- [ ] **DevOps** — нет файлов уровня expert
- [ ] **JVM** — нет файлов уровня expert
- [ ] **Kotlin Multiplatform** — нет файлов уровня expert
- [ ] **Leadership** — нет файлов уровня expert
- [ ] **Networking** — нет файлов уровня expert
- [ ] **Operating Systems** — нет файлов уровня expert
- [ ] **Programming** — нет файлов уровня expert
- [ ] **Security** — нет файлов уровня expert
- [ ] **Swift** — нет файлов уровня expert
- [ ] **Thinking & Learning** — нет файлов уровня expert
- [ ] **iOS** — нет файлов уровня expert

### Области с файлами без указанного уровня

- [ ] **AI/ML** — 2 файлов без тега `level/`
- [ ] **Networking** — 1 файлов без тега `level/`
- [ ] **Programming** — 23 файлов без тега `level/`

---

## Связанные файлы

- [[frontmatter-standard]] — стандарт метаданных
- [[tag-taxonomy]] — таксономия тегов
- [[content-levels]] — описание уровней сложности

---

*Перегенерировано 2026-07-26 по фактическому составу зон. Предыдущая версия считала файлы в каталоге `100-areas`, упразднённом при реорганизации зон, и разошлась с диском (553 против фактических).*
