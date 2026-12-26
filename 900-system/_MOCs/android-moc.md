---
title: "Android MOC"
created: 2026-02-09
modified: 2026-04-20
type: moc
tags:
  - topic/android
  - type/moc
  - navigation
---
# Android MOC

> Полная карта Android-разработки: от архитектуры платформы до production-оптимизаций

**Путь обучения:** [[android-learning-path]]

---

## Рекомендуемый путь изучения

```
1. [[android-overview]]                — Карта раздела, общая картина платформы
         ↓
2. [[android-architecture]]            — Архитектура Android: от Linux до ART
         ↓
3. [[android-app-components]]          — Activity, Service, BR, ContentProvider
         ↓
4. [[android-activity-lifecycle]]      — Жизненный цикл Activity и его подводные камни
         ↓
5. [[android-context-internals]]       — Context: иерархия, ContextImpl, getSystemService
         ↓
6. [[android-ui-views]]                — View System: XML, ViewBinding, RecyclerView
         ↓
7. [[android-compose]]                 — Jetpack Compose: декларативный UI
         ↓
8. [[android-threading]]               — Main Thread, Coroutines, Dispatchers
         ↓
9. [[android-architecture-patterns]]   — Сравнение паттернов, decision tree
         ↓
10. [[android-data-persistence]]       — Обзор хранения данных: Room, DataStore, Files
         ↓
11. [[android-networking]]             — Retrofit, OkHttp, Ktor
         ↓
12. [[android-dependency-injection]]   — DI: обзор экосистемы фреймворков
         ↓
13. [[android-testing]]                — Unit, Integration, UI тесты
         ↓
14. [[android-gradle-fundamentals]]    — Gradle и Android Gradle Plugin
         ↓
15. [[android-performance-profiling]]  — Profiling: CPU, память, рендеринг
```

---

## Статьи по категориям

### Платформа и основы
- [[android-overview]] — карта раздела и точка входа в Android-разработку
- [[android-architecture]] — архитектура Android от Linux ядра через Binder/Zygote до ART
- [[android-app-components]] — четыре компонента приложения: Activity, Service, BR, ContentProvider
- [[android-manifest]] — AndroidManifest.xml: декларативная конфигурация приложения
- [[android-project-structure]] — структура проекта, модули, директории
- [[android-resources-system]] — система ресурсов: типы, квалификаторы, R класс

### Lifecycle и компоненты
- [[android-activity-lifecycle]] — состояния Activity, callbacks, savedInstanceState
- [[android-fragment-lifecycle]] — Fragment Lifecycle, ViewLifecycleOwner, FragmentManager
- [[android-context-internals]] — иерархия Context, ContextImpl, утечки через Activity Context
- [[android-intent-internals]] — Intent resolution, PendingIntent, Deep Links
- [[android-service-internals]] — Started/Bound/Foreground Service, Binder IPC, AIDL
- [[android-broadcast-internals]] — BroadcastReceiver, publish-subscribe, ограничения Android 8+
- [[android-content-provider-internals]] — ContentProvider: межпроцессный доступ к данным
- [[android-bundle-parcelable]] — Bundle, Parcelable, сериализация через Binder IPC

### UI: View System
- [[android-ui-views]] — XML Layouts, ViewBinding, RecyclerView, View-иерархия
- [[android-custom-view-fundamentals]] — создание Custom View: от наследования до Canvas
- [[android-view-measurement]] — onMeasure, MeasureSpec, LayoutParams
- [[android-view-rendering-pipeline]] — rendering pipeline: measure, layout, draw, GPU
- [[android-recyclerview-internals]] — четырёхуровневый кэш, DiffUtil, ViewHolder pattern
- [[android-window-system]] — PhoneWindow, DecorView, WindowManager, Surface, SurfaceFlinger
- [[android-touch-handling]] — обработка касаний: MotionEvent, dispatch, Compose pointerInput
- [[android-canvas-drawing]] — 2D-рисование: Canvas, Paint, Path, трансформации
- [[android-graphics-apis]] — графические API: OpenGL ES, Vulkan, выбор уровня абстракции
- [[android-animations]] — от ValueAnimator до Compose Transition, Choreographer и VSYNC

### Graphics & 3D
> Полноценный курс по 3D-графике с абсолютного нуля до уровня Planner 5D / IKEA Place.

- ⭐ [[android-graphics-3d-moc]] — карта раздела: 16 модулей от математики до capstone
- **Фундамент:** [[gpu-architecture-fundamentals]] · [[tile-based-rendering-mobile]] · [[rendering-pipeline-overview]]
- **Android stack deep:** [[surfaceflinger-and-buffer-queue]] · [[vsync-choreographer-deep]] · [[android-graphics-stack-overview-v2]]
- **Низкоуровневые API:** [[vulkan-on-android-fundamentals]] · [[vulkan-pipeline-command-buffers]] · [[angle-and-gl-compatibility]] · [[opengl-vs-vulkan-decision]]
- **Шейдеры:** [[shader-programming-fundamentals]] · [[glsl-language-deep]] · [[spir-v-and-compilation]] · [[agsl-runtime-shader-compose]] · [[shader-compilation-jitter-mitigation]]
- **Движки:** ⭐ [[engine-comparison-matrix]] · [[filament-architecture-deep]] · [[sceneview-arcore-composable-3d]] · [[godot-4-on-android-renderer]]
- **Compose-интеграция:** [[compose-canvas-drawscope-deep]] · [[graphicslayer-modifier-deep]] · [[androidexternalsurface-vs-embedded]] · [[filament-inside-compose]]
- **Оптимизация:** [[frustum-culling]] · [[occlusion-culling]] · [[level-of-detail-lod]] · [[instancing-batching-draw-calls]] · [[overdraw-and-blending-cost]] · [[gpu-memory-management-mobile]]
- **Production:** [[thermal-throttling-and-adpf]] · [[frame-pacing-swappy-library]] · [[vulkan-profiles-vpa-16-android16]] · [[battery-drain-plane-detection]]
- **AR:** [[arcore-fundamentals]] · [[arcore-plane-detection-deep]] · [[arcore-depth-api]] · [[arcore-geospatial-api-vps]] · [[ar-lighting-estimation]] · [[ar-occlusion-rendering]]
- **Кейсы:** [[case-planner-5d]] · [[case-ikea-place-ar]] · [[case-sweet-home-3d-android]] · [[case-magicplan-ndk-ar]]
- **Capstone:** [[build-3d-home-planner-from-scratch]]

### UI: Jetpack Compose

Лестница выстроена по возрастанию difficulty — каждая ступень опирается на предыдущую:

| # | Материал | Уровень | О чём |
|---|---|---|---|
| 1 | [[android-compose]] | 5 | Composable, State, Recomposition — основы |
| 2 | [[android-state-management]] | 6 | StateFlow, SharedFlow, Channel и Compose State |
| 3 | [[android-compose-testing]] | 6 | Дерево семантики, синхронизация, где живёт флейк |
| 4 | [[android-compose-composition-locals]] | 6 | CompositionLocal, LocalDensity, dp ↔ px |
| 5 | [[android-compose-side-effects]] | 7 | Шесть effect handler'ов и контракты чистоты |
| 6 | [[android-compose-performance]] | 7 | Стабильность, пропуск, отложенное чтение состояния |
| 7 | [[android-compose-adaptive-layouts]] | 7 | WindowSizeClass, канонические layout'ы, LookaheadScope |
| 8 | [[android-compose-layout]] | 8 | Свой MeasurePolicy, интринсики, Modifier.Node |
| 9 | [[android-compose-lazy-layout]] | 8 | SubcomposeLayout, LazyLayout, prefetch |
| 10 | [[android-compose-snapshot-system]] | 9 | Snapshot/MVCC, Recomposer, snapshotFlow |
| 11 | [[android-compose-internals]] | 9 | Slot Table, Compiler Plugin, три фазы изнутри |

### Навигация
- [[android-navigation]] — полный гайд: Fragment, Jetpack Navigation, Compose Navigation
- [[android-navigation-evolution]] — эволюция навигации от Activity+Intent до Type-safe Navigation 3

### Архитектура приложения
- [[android-architecture-patterns]] — сравнение паттернов, decision tree, рекомендации
- [[android-architecture-evolution]] — эволюция от God Activity к Compose + MVI
- [[android-mvc-mvp]] — MVC, MVP: история, библиотеки (Mosby, Moxy), миграция
- [[android-mvvm-deep-dive]] — MVVM: три поколения, UiState, события, тестирование
- [[android-mvi-deep-dive]] — MVI: Orbit, MVIKotlin, Ballast, FlowMVI, ручная реализация
- [[android-clean-architecture]] — Clean Architecture: слои, Use Cases, Dependency Rule
- [[android-compose-architectures]] — Circuit, Decompose и Molecule: Compose-native архитектуры
- [[android-viewmodel-internals]] — как ViewModel переживает configuration change
- [[android-repository-pattern]] — Single Source of Truth и Offline-First
- [[android-modularization]] — multi-module архитектура и стратегии модуляризации

### Dependency Injection
- [[android-dependency-injection]] — навигационный хаб по DI-экосистеме Android/KMP
- [[android-hilt-deep-dive]] — Hilt: официальная DI от Google поверх Dagger 2
- [[android-dagger-deep-dive]] — Dagger 2: compile-time DI, полный контроль графа
- [[android-koin-deep-dive]] — Koin: Kotlin-native runtime DI для Android и KMP
- [[android-kotlin-inject-deep-dive]] — kotlin-inject: compile-time DI с KMP поддержкой
- [[android-metro-deep-dive]] — Metro: compiler plugin DI от Zac Sweers (2025)
- [[android-kodein-deep-dive]] — Kodein: runtime DI с множественными контейнерами для SDK
- [[android-manual-di-alternatives]] — Manual DI, Anvil (maintenance mode), Toothpick

### Асинхронность и многопоточность
- [[android-threading]] — Main Thread, Kotlin Coroutines, Dispatchers
- [[android-handler-looper]] — Handler, Looper, MessageQueue: фундамент async в Android
- [[android-async-evolution]] — эволюция async: от Thread/Handler до Coroutines (2008-2025)
- [[android-asynctask-deprecated]] — AsyncTask history, failure modes, and migration
- [[android-executors]] — Java executors, bounded queues, rejection, and ownership on Android
- [[android-coroutines-guide]] — практический гайд по корутинам: scopes, dispatchers, patterns
- [[android-flow-guide]] — Flow на каждом слое Android-архитектуры: data → domain → UI
- [[android-rxjava]] — RxJava и RxAndroid: реактивный подход
- [[android-rxjava-migration]] — миграция с RxJava на Coroutines/Flow: стратегия и паттерны
- [[android-coroutines-mistakes]] — 10 типичных ошибок с Kotlin Coroutines в Android
- [[android-async-testing]] — тестирование асинхронного кода: корутины, Flow, Turbine
- [[android-background-work]] — WorkManager, Foreground Services, Doze, App Standby

### Данные и сеть
- [[android-data-persistence]] — навигационный хаб: обзор и выбор подхода к хранению данных
- [[android-room-deep-dive]] — Room: compile-time ORM, Entity, DAO, Relations, TypeConverters
- [[android-room-migrations]] — миграции Room: AutoMigration, ручные, тестирование схем
- [[android-room-performance]] — производительность Room: индексы, WAL, batch-операции, Paging
- [[android-datastore-guide]] — DataStore: Preferences, Proto, миграция с SharedPreferences
- [[android-networking]] — Retrofit, OkHttp, Ktor: HTTP-клиенты и сериализация

### Build и CI/CD
- [[android-gradle-fundamentals]] — Gradle и AGP: task graph, конфигурация, плагины
- [[android-build-evolution]] — эволюция систем сборки: от Ant до Gradle
- [[android-compilation-pipeline]] — от исходников до APK: kotlinc, D8, R8, AAPT
- [[android-apk-aab]] — APK vs AAB, подпись, оптимизация размера, App Distribution
- [[android-proguard-r8]] — R8: code shrinking, obfuscation, bytecode optimization
- [[android-dependencies]] — управление зависимостями: Version Catalogs, BOM, conflicts
- [[android-ci-cd]] — CI/CD: GitHub Actions, Fastlane, Firebase Test Lab

### Performance
- [[android-performance-profiling]] — Android Studio Profiler: CPU, Memory, Network, GPU
- [[android-app-startup-performance]] — оптимизация старта: Zygote, Baseline Profiles, Macrobenchmark
- [[android-memory-leaks]] — паттерны утечек, LeakCanary, WeakReference
- [[android-process-memory]] — процессы, LMK, управление памятью на уровне ОС

### Тестирование и безопасность
- [[android-testing]] — Unit/Integration/UI тесты: JUnit, MockK, Espresso, Robolectric
- [[android-permissions-security]] — Runtime Permissions, EncryptedSharedPreferences, Keystore
- [[android-notifications]] — система уведомлений: каналы, PendingIntent, Android 13+ permissions

### System Internals (Deep Dive)
- [[android-internals-overview]] — карта раздела: все deep-dive по внутренностям Android
- [[android-kernel-extensions]] — модификации Linux-ядра: Binder driver, ashmem, lmkd, SELinux, GKI
- [[android-binder-ipc]] — Binder IPC: mmap 1-copy, Proxy/Stub, AIDL, ServiceManager, security model
- [[android-boot-process]] — загрузка: Bootloader → init → Zygote → SystemServer → Launcher
- [[android-art-runtime]] — ART Runtime: DEX format, JIT/AOT, Baseline Profiles, CC GC
- [[android-system-services]] — System Server: AMS, WMS, PMS, PowerManager, Watchdog
- [[android-activitythread-internals]] — ActivityThread, ApplicationThread, ClientTransaction, lifecycle dispatch

### Экосистема и инструменты
- [[android-ecosystem-2026]] — полный справочник экосистемы: версии, библиотеки, тренды 2026
- [[android-platform-versions]] — версии Android: API levels, feature matrix, minSdk guide
- [[android-jetpack-libraries-map]] — карта 80+ Jetpack-библиотек с рекомендациями
- [[android-firebase-platform]] — Firebase: 15+ сервисов, альтернативы, pricing, интеграция
- [[android-analytics-crash-reporting]] — аналитика и крэш-репортинг: Crashlytics, Sentry, Amplitude
- [[android-code-quality-tools]] — Detekt, ktlint, Android Lint, Spotless: настройка и CI
- [[android-feature-flags-remote-config]] — feature flags: Firebase RC, LaunchDarkly, архитектура
- [[android-on-device-ai]] — on-device AI: Gemini Nano, ML Kit GenAI, LiteRT, MediaPipe

---

## Ключевые концепции

| Концепция | Суть | Подробнее |
|-----------|------|-----------|
| ART (Android Runtime) | Виртуальная машина, выполняющая DEX-байткод с AOT + JIT компиляцией | [[android-architecture]] |
| Lifecycle | State machine компонентов: onCreate → onResume → onPause → onDestroy | [[android-activity-lifecycle]] |
| Recomposition | Повторный вызов composable-функций при изменении State | [[android-compose-internals]] |
| Unidirectional Data Flow | Состояние течёт вниз, события — вверх (MVI, Compose) | [[android-mvi-deep-dive]] |
| Binder IPC | Механизм межпроцессного взаимодействия (Intent, ContentProvider, AIDL) | [[android-binder-ipc]] |
| Handler/Looper | Event loop Main Thread: MessageQueue обрабатывает сообщения по VSYNC | [[android-handler-looper]] |
| ViewHolder Pattern | Переиспользование View в списках: inflation 1 раз, binding N раз | [[android-recyclerview-internals]] |
| Structured Concurrency | Coroutine scope привязан к lifecycle; отмена каскадируется | [[android-coroutines-mistakes]] |
| R8 Shrinking | Удаление неиспользуемого кода + обфускация + bytecode optimization | [[android-proguard-r8]] |
| WorkManager | Гарантированная фоновая работа с constraints (сеть, зарядка) | [[android-background-work]] |

---

## Связанные области

- [[ios-moc]] — параллельное изучение iOS для кросс-платформенного понимания мобильной разработки
- [[cross-platform-moc]] — Flutter, React Native, KMP и другие кросс-платформенные решения
- [[kmp-moc]] — Kotlin Multiplatform: shared бизнес-логика для Android и iOS
- [[jvm-moc]] — JVM платформа: фундамент, на котором работает Android Runtime (ART)
