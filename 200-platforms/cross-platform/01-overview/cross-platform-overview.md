---
title: "Cross-Platform: iOS vs Android сравнение"
created: 2026-01-11
modified: 2026-02-13
type: overview
reading_time: 103
difficulty: 3
status: published
tags:
  - type/overview
  - topic/cross-platform
  - topic/ios
  - topic/android
  - topic/kmp
  - level/beginner
---

# Cross-Platform: iOS vs Android сравнение

## Введение

Этот раздел — глубокое погружение в сравнение iOS и Android платформ. Но это не просто таблица "Swift vs Kotlin" или "UIKit vs Jetpack Compose". Здесь мы исследуем **ПОЧЕМУ** каждая платформа выбрала свой подход.

Понимание причин важнее запоминания различий. Когда вы знаете, что iOS пришла из мира NeXTSTEP с его детерминированным управлением памятью, а Android — из мира Java с garbage collection, различия в API перестают казаться случайными.

Каждый файл в этом разделе отвечает на три вопроса:
1. **ЧТО** — конкретные различия в API, синтаксисе, подходах
2. **ПОЧЕМУ** — исторические и технические причины различий
3. **КАК** — практические паттерны для KMP разработки

---


## Теоретические основы

### Формальное определение

> **Кросс-платформенная разработка** — подход к созданию программного обеспечения, при котором единая кодовая база (или её значительная часть) используется для развёртывания на нескольких целевых платформах (Heitkötter et al., 2012, A Cross-Platform Development Approach for Mobile Applications).

### Таксономия кросс-платформенных подходов

| Подход | Механизм | Пример | UI | Производительность |
|--------|----------|--------|----|--------------------|
| **Native** | Раздельные кодовые базы | Swift + Kotlin | Нативный | Максимальная |
| **Shared logic** | Общий код + нативный UI | KMP | Нативный | Близка к нативной |
| **Rendered UI** | Общий UI через собственный engine | Flutter | Собственный (Skia) | Высокая |
| **Bridge** | JS runtime + нативные компоненты | React Native | Нативные компоненты | Средняя |
| **WebView** | HTML/CSS/JS в нативной оболочке | Ionic, Capacitor | Веб | Ниже средней |

### Фундаментальный trade-off

Каждая платформа (iOS, Android) эволюционировала независимо, создавая **платформенную специфичность** — набор уникальных API, UX-паттернов, lifecycle моделей. Кросс-платформенная разработка решает задачу:

```
maximize(code_reuse) subject to minimize(platform_fidelity_loss)
```

Это формализуется как **оптимизационная задача с ограничениями**: чем больше кода разделяется, тем выше риск потери нативного поведения на каждой платформе.

### Историческая перспектива

| Год | Технология | Подход | Судьба |
|-----|-----------|--------|--------|
| 2008 | PhoneGap/Cordova | WebView | Устарела |
| 2011 | Xamarin | Compiled (.NET) | Поглощена MAUI |
| 2015 | React Native | Bridge (JS→Native) | Активна, New Architecture |
| 2017 | Flutter | Rendered (Dart→Skia) | Активна |
| 2020 | KMP | Shared logic (Kotlin) | Активна, Google-recommended |

> **CS-фундамент:** Кросс-платформенность связана с [[cross-decision-guide]] (выбор подхода) и [[cross-architecture]] (архитектурные паттерны). Теоретическая база — платформенная абстракция (Parnas, 1972), trade-off analysis (Kazman, ATAM, 2001).

## Ключевое философское различие

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ФУНДАМЕНТАЛЬНАЯ ФИЛОСОФИЯ ПЛАТФОРМ                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  iOS:  "ДЕТЕРМИНИЗМ И КОНТРОЛЬ"                                             │
│        ├── Разработчик контролирует lifecycle                                │
│        │   └── viewDidLoad, viewWillAppear — ВЫ решаете что делать          │
│        ├── Память освобождается предсказуемо (ARC)                          │
│        │   └── Объект умирает когда последняя ссылка исчезает               │
│        ├── Один vendor = консистентность                                     │
│        │   └── Все устройства ведут себя одинаково                          │
│        └── Закрытая экосистема = оптимизация                                │
│            └── Компилятор знает всё о целевом устройстве                    │
│                                                                              │
│  Android: "ГИБКОСТЬ И АДАПТИВНОСТЬ"                                         │
│           ├── Система контролирует lifecycle                                 │
│           │   └── onCreate, onDestroy — система УВЕДОМЛЯЕТ вас              │
│           ├── Память освобождается когда удобно (GC)                        │
│           │   └── Объект умирает когда GC решит это сделать                 │
│           ├── Много vendor'ов = адаптация                                   │
│           │   └── Код должен работать на 1000+ разных устройств             │
│           └── Открытая экосистема = универсальность                         │
│               └── Байткод JVM работает везде                                │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Почему это важно для разработчика?

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ПРАКТИЧЕСКИЕ ПОСЛЕДСТВИЯ                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Ваш код iOS:                      │  Ваш код Android:                      │
│  ─────────────────────────────────┼──────────────────────────────────────── │
│  class MyViewController {          │  class MyActivity : Activity() {       │
│      deinit {                      │      override fun onDestroy() {        │
│          // ГАРАНТИРОВАННО         │          // ВОЗМОЖНО вызовется         │
│          // вызовется              │          // но не гарантировано        │
│          cleanup()                 │          cleanup()                     │
│      }                             │      }                                  │
│  }                                 │  }                                      │
│                                    │                                         │
│  ✓ Можно полагаться на deinit     │  ✗ Нельзя полагаться на onDestroy     │
│  ✓ Ресурсы освободятся            │  → Используйте ViewModel + onCleared   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Историческое наследие

### Корни платформ

| Аспект | iOS (2007) | Android (2008) |
|--------|------------|----------------|
| **Происхождение** | NeXTSTEP → macOS → iOS | Linux kernel + Java ME влияние |
| **Философия памяти** | Reference Counting (manual → ARC) | Garbage Collection (Dalvik → ART) |
| **UI парадигма** | Cocoa (AppKit → UIKit) | Java Swing влияние → Android Views |
| **Основной язык** | Objective-C → Swift (2014) | Java → Kotlin (2017 официально) |
| **Компиляция** | AOT (Ahead-of-Time) | JIT + AOT (с Android 7) |
| **Runtime** | Objective-C runtime + Swift runtime | ART (Android Runtime) |
| **Sandboxing** | Строгий с iOS 1.0 | Эволюционировал со временем |

### Эволюция UI фреймворков

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ИСТОРИЯ UI ФРЕЙМВОРКОВ                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  iOS:                                                                        │
│  ────                                                                        │
│  1988: NeXTSTEP ──► 2001: Cocoa/AppKit ──► 2007: UIKit ──► 2019: SwiftUI    │
│                         │                      │               │             │
│                         │                      │               │             │
│                    Interface Builder      Storyboards      Declarative       │
│                    (визуальный)           (XML-based)      (код = UI)        │
│                                                                              │
│  Android:                                                                    │
│  ────────                                                                    │
│  2008: Android Views ──► 2015: ConstraintLayout ──► 2021: Jetpack Compose   │
│           │                       │                          │               │
│           │                       │                          │               │
│      XML layouts              Мощный layout            Declarative           │
│      (verbose)                (гибкий)                 (Kotlin DSL)          │
│                                                                              │
│  KMP:                                                                        │
│  ────                                                                        │
│  2020: Compose Multiplatform ──► 2023: iOS Alpha ──► 2024: iOS Beta         │
│              │                         │                    │                │
│              │                         │                    │                │
│        Desktop + Web              Skia rendering       Production-ready?     │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Эволюция языков

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ЭВОЛЮЦИЯ ЯЗЫКОВ                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Objective-C (1984)                    Java (1995)                          │
│       │                                     │                                │
│       │ Smalltalk + C                       │ C++ simplified                 │
│       │                                     │                                │
│       ▼                                     ▼                                │
│  Swift (2014)                          Kotlin (2011, Android 2017)          │
│       │                                     │                                │
│       │ Modern, safe, fast                  │ Modern, safe, interop         │
│       │                                     │                                │
│       └─────────────────┬───────────────────┘                                │
│                         │                                                    │
│                         ▼                                                    │
│                   Kotlin Multiplatform                                       │
│                   (общий код + expect/actual)                                │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Мифы и заблуждения

### Миф 1: "Android сложнее iOS"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  МИФ: Android сложнее iOS                                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  РЕАЛЬНОСТЬ: Они сложны ПО-РАЗНОМУ                                          │
│                                                                              │
│  iOS сложности:                    Android сложности:                        │
│  ─────────────────────────────    ─────────────────────────────────         │
│  • Memory management (retain       • Fragment lifecycle (когда что          │
│    cycles, weak/unowned)             вызывается?)                           │
│  • Многопоточность (actors,        • Configuration changes (поворот         │
│    @MainActor, Sendable)             экрана = пересоздание)                 │
│  • Auto Layout constraints         • Фрагментация устройств                 │
│  • App Store review process        • Background restrictions                │
│  • Закрытость экосистемы           • Permissions model                      │
│                                                                              │
│  ВЫВОД: Изучайте ОБЕ платформы — каждая научит разному                      │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Миф 2: "Swift и Kotlin — это почти одно и то же"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  МИФ: Swift и Kotlin — почти идентичны                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  РЕАЛЬНОСТЬ: Синтаксис похож, СЕМАНТИКА разная                              │
│                                                                              │
│  Swift:                            Kotlin:                                   │
│  ──────                            ───────                                   │
│  struct Point {                    data class Point(                         │
│      var x: Int                        val x: Int,                           │
│      var y: Int                        val y: Int                            │
│  }                                 )                                         │
│                                                                              │
│  let p = Point(x: 1, y: 2)        val p = Point(1, 2)                       │
│  var p2 = p                        var p2 = p                                │
│  p2.x = 10                         // p2.x = 10 — НЕЛЬЗЯ, val!              │
│                                                                              │
│  // p.x всё ещё 1                  // В Kotlin нет value types              │
│  // struct = value type            // data class = reference type            │
│                                                                              │
│  ПОСЛЕДСТВИЯ:                                                                │
│  • Swift struct в 10x быстрее для простых данных                            │
│  • Kotlin требует осторожности с мутабельностью                             │
│  • KMP: приходится выбирать подход (обычно immutable)                       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Миф 3: "GC хуже ARC"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  МИФ: Garbage Collection хуже Automatic Reference Counting                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  РЕАЛЬНОСТЬ: У каждого подхода свои trade-offs                              │
│                                                                              │
│  ARC (iOS):                        GC (Android ART):                         │
│  ──────────                        ────────────────                          │
│  ✓ Предсказуемая задержка          ✓ Автоматически решает циклы            │
│  ✓ Низкий overhead                 ✓ Проще для разработчика                │
│  ✓ Нет пауз                        ✓ Оптимизация в runtime                 │
│                                                                              │
│  ✗ Retain cycles — ваша проблема   ✗ Непредсказуемые паузы                 │
│  ✗ weak/unowned overhead           ✗ Память освобождается "когда-то"       │
│  ✗ Больше boilerplate              ✗ Больше потребление памяти             │
│                                                                              │
│  ПРАКТИКА:                                                                   │
│  • iOS: используйте Instruments для поиска retain cycles                    │
│  • Android: используйте LeakCanary для поиска memory leaks                  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Миф 4: "SwiftUI и Compose — это одно и то же"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  МИФ: SwiftUI = Jetpack Compose                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  РЕАЛЬНОСТЬ: Декларативные, но разная реализация                            │
│                                                                              │
│  SwiftUI:                          Jetpack Compose:                          │
│  ────────                          ─────────────────                         │
│  • View — struct (value type)      • @Composable — функция                  │
│  • @State — property wrapper       • remember {} — state holder             │
│  • body вызывается при изменении   • recomposition при изменении            │
│  • Поверх UIKit                    • Полностью новый рендеринг              │
│  • Интеграция с UIKit проста       • Интеграция с Views сложнее             │
│                                                                              │
│  ПРОИЗВОДИТЕЛЬНОСТЬ:                                                         │
│  • SwiftUI: diffing Views          • Compose: positional memoization        │
│  • Меньше контроля                 • Больше контроля (remember, key)        │
│                                                                              │
│  KMP ПОСЛЕДСТВИЯ:                                                            │
│  • Compose Multiplatform использует Compose модель                          │
│  • На iOS рендерит через Skia, не через UIKit                               │
│  • Разное поведение анимаций, скролла, жестов                               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Миф 5: "KMP решает все проблемы кросс-платформенности"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  МИФ: KMP — серебряная пуля                                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  РЕАЛЬНОСТЬ: KMP — инструмент с ограничениями                               │
│                                                                              │
│  ЧТО KMP ДЕЛАЕТ ХОРОШО:            ЧТО KMP НЕ РЕШАЕТ:                       │
│  ──────────────────────            ─────────────────────                     │
│  ✓ Общая бизнес-логика             ✗ UI остаётся платформенным*            │
│  ✓ Общие модели данных             ✗ Платформенные API нужно               │
│  ✓ Общий networking                  оборачивать через expect/actual        │
│  ✓ Общая валидация                 ✗ Debugging сложнее                      │
│  ✓ Общие тесты                     ✗ Build time увеличивается              │
│                                    ✗ Размер приложения растёт              │
│                                                                              │
│  * Compose Multiplatform меняет это, но пока в beta на iOS                  │
│                                                                              │
│  КОГДА ИСПОЛЬЗОВАТЬ:                                                         │
│  ✓ Сложная бизнес-логика           ✗ Простое приложение                    │
│  ✓ Большая команда                 ✗ Один разработчик                      │
│  ✓ Долгосрочный проект             ✗ MVP / прототип                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Миф 6: "Native всегда лучше"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  МИФ: Native подход всегда лучше кросс-платформенного                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  РЕАЛЬНОСТЬ: Зависит от контекста                                           │
│                                                                              │
│  NATIVE ЛУЧШЕ КОГДА:               CROSS-PLATFORM ЛУЧШЕ КОГДА:              │
│  ───────────────────               ────────────────────────────              │
│  • Критичная производительность    • Ограниченные ресурсы команды          │
│  • Глубокая интеграция с OS        • Идентичная логика на обеих            │
│  • Платформенный look & feel         платформах                             │
│    критически важен                • Быстрый time-to-market                 │
│  • Долгосрочная поддержка          • B2B приложения                        │
│    одной платформы                 • Внутренние инструменты                │
│                                                                              │
│  ПРИМЕРЫ:                                                                    │
│  • Instagram: Native + shared C++ core                                       │
│  • Airbnb: Ушли с React Native → Native                                     │
│  • Cash App: KMP для бизнес-логики                                          │
│  • Netflix: KMP для части функциональности                                  │
│                                                                              │
│  ВЫВОД: Выбор зависит от проекта, команды и бизнес-целей                   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Быстрое сравнение

### Основные концепции

| Концепция | iOS (Swift) | Android (Kotlin) | KMP |
|-----------|-------------|------------------|-----|
| **Memory** | ARC (автоматический подсчёт ссылок) | GC (сборка мусора ART) | Kotlin/Native: ARC-подобный |
| **Lifecycle** | UIViewController lifecycle | Activity/Fragment lifecycle | expect/actual для lifecycle |
| **Async** | async/await, Combine | Coroutines, Flow | Coroutines (общий код) |
| **UI Modern** | SwiftUI (2019) | Jetpack Compose (2021) | Compose Multiplatform |
| **UI Legacy** | UIKit (2007) | Android Views (2008) | — |
| **Networking** | URLSession, Alamofire | OkHttp, Retrofit | Ktor |
| **Database** | Core Data, SQLite | Room, SQLite | SQLDelight |
| **DI** | Manual, Swinject | Hilt, Koin | Koin, Kodein |
| **Build** | Xcode, Swift Package Manager | Gradle, AGP | Gradle KMP Plugin |

### Детальное сравнение по категориям

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MEMORY MANAGEMENT                                    │
├──────────────────┬─────────────────────┬────────────────────────────────────┤
│      iOS         │      Android        │              KMP                   │
├──────────────────┼─────────────────────┼────────────────────────────────────┤
│ ARC              │ Garbage Collection  │ Kotlin/Native: трассирующий GC    │
│ weak, unowned    │ WeakReference       │ WeakReference в expect/actual     │
│ deinit           │ finalize (не надёж.)│ @SharedImmutable для потоков     │
│ @autoreleasepool │ —                   │ Freeze (deprecated в 1.7.20)     │
│ Instruments      │ LeakCanary, Profiler│ Комбинация инструментов          │
└──────────────────┴─────────────────────┴────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                           LIFECYCLE                                          │
├──────────────────┬─────────────────────┬────────────────────────────────────┤
│      iOS         │      Android        │              KMP                   │
├──────────────────┼─────────────────────┼────────────────────────────────────┤
│ viewDidLoad      │ onCreate            │ Lifecycle.State в общем коде     │
│ viewWillAppear   │ onStart             │ KMM-ViewModel                     │
│ viewDidAppear    │ onResume            │ Decompose (навигация)            │
│ viewWillDisappear│ onPause             │ Essenty (lifecycle)              │
│ viewDidDisappear │ onStop              │                                   │
│ deinit           │ onDestroy           │                                   │
│ —                │ onSaveInstanceState │ SavedStateHandle аналоги         │
└──────────────────┴─────────────────────┴────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                         ASYNC / CONCURRENCY                                  │
├──────────────────┬─────────────────────┬────────────────────────────────────┤
│      iOS         │      Android        │              KMP                   │
├──────────────────┼─────────────────────┼────────────────────────────────────┤
│ async/await      │ suspend fun         │ suspend fun (общий)              │
│ Task {}          │ CoroutineScope      │ CoroutineScope                   │
│ Actor            │ Mutex               │ Mutex, Atomics                   │
│ @MainActor       │ Dispatchers.Main    │ Dispatchers.Main                 │
│ Combine          │ Flow                │ Flow (общий)                     │
│ AsyncSequence    │ Flow                │ Flow                             │
│ TaskGroup        │ async {}            │ async {}                         │
└──────────────────┴─────────────────────┴────────────────────────────────────┘
```

---

## Структура раздела

### Карта зоны: 24 файла

```
┌──────────────────────────────────────────────────────────────────────────┐
│                  ПРИОРИТЕТ 1: ФУНДАМЕНТ (читать первым)                  │
├──────────────────────────────────────────────────────────────────────────┤
│  cross-languages            cross-memory-management                      │
│  ├── Swift vs Kotlin        ├── ARC vs GC                                │
│  ├── значения vs ссылки     ├── циклы удержания                          │
│  └── дерево ограничений     └── weak / unowned / Jetsam                  │
│                                                                           │
│  cross-lifecycle            cross-concurrency-modern                      │
│  ├── ViewController vs      ├── async/await vs корутины                  │
│  │   Activity/Fragment      ├── Combine vs Flow                           │
│  └── process death          └── акторы vs Mutex                           │
├──────────────────────────────────────────────────────────────────────────┤
│                     ПРИОРИТЕТ 2: UI И АРХИТЕКТУРА                        │
├──────────────────────────────────────────────────────────────────────────┤
│  cross-ui-declarative       cross-ui-imperative                           │
│  ├── SwiftUI vs Compose     ├── UIKit vs Android Views                    │
│  └── модификаторы           └── XML, Interface Builder                    │
│                                                                           │
│  cross-state-management     cross-navigation                              │
│  ├── @State vs StateFlow    ├── NavigationStack vs NavController          │
│  └── однонаправленный поток └── deep links                                │
│                                                                           │
│  cross-architecture         cross-dependency-injection                    │
│  ├── MVVM, MVI, Clean       ├── Swinject vs Hilt                          │
│  └── границы слоёв          └── Koin в KMP                                │
│                                                                           │
│  cross-graphics-rendering   cross-permissions                             │
│  ├── Core Animation vs      ├── Privacy Manifest vs                       │
│  │   RenderThread           │   runtime permissions                       │
│  └── композиция кадра       └── политика согласий                         │
├──────────────────────────────────────────────────────────────────────────┤
│                      ПРИОРИТЕТ 3: ИНФРАСТРУКТУРА                         │
├──────────────────────────────────────────────────────────────────────────┤
│  cross-networking           cross-data-persistence                        │
│  ├── URLSession vs Retrofit ├── Core Data vs Room                         │
│  └── Ktor в KMP             └── SQLDelight в KMP                          │
│                                                                           │
│  cross-testing              cross-build-systems                           │
│  ├── XCTest vs JUnit        ├── Xcode vs Gradle                           │
│  └── UI-тесты, моки         └── SPM vs Maven, KMP Gradle                  │
│                                                                           │
│  cross-performance-profiling  cross-background-work                       │
│  ├── Instruments vs           ├── BackgroundTasks vs WorkManager          │
│  │   Android Studio Profiler  └── ограничения ОС на фон                   │
│  └── что мерить                                                           │
│                                                                           │
│  cross-concurrency-legacy   cross-interop                                 │
│  ├── GCD vs Handler/Looper  ├── Swift↔ObjC vs Kotlin↔Java                 │
│  └── наследие в живом коде  └── откуда дыры в null-safety                 │
├──────────────────────────────────────────────────────────────────────────┤
│                        ПРИОРИТЕТ 4: ВЫПУСК И ВЫБОР                       │
├──────────────────────────────────────────────────────────────────────────┤
│  cross-code-signing         cross-distribution                            │
│  ├── provisioning profiles  ├── App Store vs Play Store                   │
│  └── keystore               └── TestFlight, внутренние треки              │
│                                                                           │
│  cross-decision-guide       cross-kmp-patterns                            │
│  ├── Native vs KMP vs       ├── expect/actual, SKIE                       │
│  │   Flutter                └── мост в Swift                              │
│  └── критерии выбора                                                      │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Материалы по категориям

### Фундамент (4 файла, читать первыми)

| Файл | Ключевые темы | Критичность |
|---|---|---|
| [[cross-languages]] | Swift vs Kotlin, значения против ссылок, дерево ограничений | ⭐⭐⭐ |
| [[cross-memory-management]] | ARC vs GC, циклы удержания, weak/unowned | ⭐⭐⭐ |
| [[cross-lifecycle]] | ViewController vs Activity, process death, восстановление | ⭐⭐⭐ |
| [[cross-concurrency-modern]] | async/await vs корутины, Combine vs Flow | ⭐⭐⭐ |

Четыре темы закрывают большую часть непонимания между платформами, и порядок здесь не произволен. Языки идут первыми, потому что остальные три различия из них выводятся: модель памяти определяет, что происходит при передаче объекта; жизненный цикл — кто владеет состоянием; конкурентность — как это состояние защищено.

Без понимания **языков** переход выглядит набором случайных правил: почему у структуры нельзя вызвать метод, почему протокол вдруг не кладётся в переменную, почему изменение не дошло до владельца.

Без понимания **памяти** пишутся утечки, а `weak`/`unowned` заучиваются вместо понимания.

Без понимания **жизненного цикла** данные теряются при повороте экрана на Android и при выгрузке по нехватке памяти на iOS — и то и другое воспроизводится редко.

Без понимания **конкурентности** UI подвисает, а гонки проявляются у пользователей, а не в тестах.

### UI и архитектура (8 файлов)

| Файл | Ключевые темы | Сложность |
|---|---|---|
| [[cross-ui-declarative]] | SwiftUI vs Compose, состояние, модификаторы | средняя |
| [[cross-ui-imperative]] | UIKit vs Android Views, XML, Interface Builder | средняя |
| [[cross-state-management]] | @State, StateFlow, однонаправленный поток | высокая |
| [[cross-navigation]] | NavigationStack, NavController, deep links | высокая |
| [[cross-architecture]] | MVVM, MVI, Clean Architecture | высокая |
| [[cross-dependency-injection]] | Swinject vs Hilt, Koin | средняя |
| [[cross-graphics-rendering]] | Core Animation vs RenderThread, композиция кадра | высокая |
| [[cross-permissions]] | Privacy Manifest vs runtime permissions | средняя |

Порядок чтения зависит от проекта. Для нового: декларативный UI → состояние → навигация → архитектура. Для legacy: императивный UI → архитектура → декларативный UI как план миграции. Для Compose Multiplatform: первые три с упором на Compose-часть.

### Инфраструктура (8 файлов)

| Файл | Ключевые темы | Общее в KMP |
|---|---|---|
| [[cross-networking]] | URLSession vs Retrofit | ✅ Ktor |
| [[cross-data-persistence]] | Core Data vs Room | ✅ SQLDelight |
| [[cross-testing]] | XCTest vs JUnit, UI-тесты | ✅ kotlin.test |
| [[cross-build-systems]] | Xcode vs Gradle, SPM | ✅ Gradle KMP |
| [[cross-performance-profiling]] | Instruments vs Android Studio Profiler | ⚠️ частично |
| [[cross-background-work]] | BackgroundTasks vs WorkManager | ⚠️ частично |
| [[cross-concurrency-legacy]] | GCD vs Handler/Looper | ❌ платформенное |
| [[cross-interop]] | Swift↔ObjC vs Kotlin↔Java | ❌ платформенное |

Колонка «общее в KMP» отвечает на практический вопрос: что из этого пишется один раз, а что придётся делать дважды. Сетевой слой и база разделяются почти целиком, профилирование и фон — нет, потому что упираются в политику конкретной ОС.

### Выпуск и выбор (4 файла)

| Файл | Ключевые темы | Когда читать |
|---|---|---|
| [[cross-code-signing]] | provisioning profiles vs keystore | перед первой сборкой на устройство |
| [[cross-distribution]] | App Store vs Play Store, CI/CD | перед первым релизом |
| [[cross-decision-guide]] | Native vs KMP vs Flutter | до старта проекта |
| [[cross-kmp-patterns]] | expect/actual, SKIE, мост в Swift | при выборе KMP |


## С чего начать

### iOS разработчик изучает Android

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              ПУТЬ: iOS → Android                                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Неделя 1: Основы                                                           │
│  ─────────────────                                                           │
│  cross-memory-management                                                     │
│  ├── Фокус: GC вместо ARC                                                   │
│  ├── Ключевой shift: нет deinit, есть onCleared()                          │
│  └── Практика: создай memory leak и найди его LeakCanary                   │
│                                                                              │
│  cross-lifecycle                                                             │
│  ├── Фокус: Activity/Fragment lifecycle                                     │
│  ├── Ключевой shift: configuration changes = пересоздание                  │
│  └── Практика: поверни экран и сохрани состояние                           │
│                                                                              │
│  Неделя 2: Async и данные                                                   │
│  ────────────────────────                                                    │
│  cross-concurrency-modern                                                     │
│  ├── Фокус: Coroutines вместо async/await                                  │
│  ├── Ключевой shift: suspend fun ≈ async func                              │
│  └── Практика: перепиши URLSession код на Ktor                             │
│                                                                              │
│  cross-languages                                                            │
│  ├── Фокус: нет struct, только class                                        │
│  ├── Ключевой shift: data class ≈ struct с ограничениями                   │
│  └── Практика: перепиши модели на Kotlin                                   │
│                                                                              │
│  Неделя 3: UI                                                                │
│  ──────────                                                                  │
│  cross-ui-declarative                                                        │
│  ├── Фокус: Compose вместо SwiftUI                                          │
│  ├── Ключевой shift: @Composable function ≈ View struct                    │
│  └── Практика: перепиши простой экран на Compose                           │
│                                                                              │
│  Неделя 4: Инфраструктура                                                   │
│  ─────────────────────────                                                  │
│  cross-build-systems — Gradle вместо Xcode, модули вместо targets           │
│  cross-code-signing — keystore вместо provisioning profiles                 │
│                                                                             │
│  ЛОВУШКИ ДЛЯ iOS РАЗРАБОТЧИКА:                                              │
│  ──────────────────────────────                                             │
│  ✗ Не полагайся на onDestroy() как на deinit                                │
│  ✗ Не забывай про configuration changes                                     │
│  ✗ Gradle медленнее — привыкни                                              │
│  ✗ Fragments — сложно, используй Navigation Component                       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Android разработчик изучает iOS

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              ПУТЬ: Android → iOS                                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Неделя 1: Основы                                                           │
│  ─────────────────                                                           │
│  cross-memory-management                                                     │
│  ├── Фокус: ARC вместо GC                                                   │
│  ├── Ключевой shift: weak/unowned ОБЯЗАТЕЛЬНЫ для избежания циклов        │
│  └── Практика: создай retain cycle и найди его в Instruments               │
│                                                                              │
│  cross-lifecycle                                                             │
│  ├── Фокус: UIViewController lifecycle                                      │
│  ├── Ключевой shift: нет configuration changes!                            │
│  └── Практика: deinit вызывается детерминированно                          │
│                                                                              │
│  Неделя 2: Async и данные                                                   │
│  ────────────────────────                                                    │
│  cross-concurrency-modern                                                     │
│  ├── Фокус: Swift async/await                                               │
│  ├── Ключевой shift: async func ≈ suspend fun                              │
│  ├── Actors для thread safety                                               │
│  └── Практика: перепиши Retrofit код на URLSession                         │
│                                                                              │
│  cross-languages                                                            │
│  ├── Фокус: struct — value type!                                            │
│  ├── Ключевой shift: struct копируется, не ссылается                       │
│  └── Практика: почувствуй разницу struct vs class                          │
│                                                                              │
│  Неделя 3: UI                                                                │
│  ──────────                                                                  │
│  cross-ui-declarative                                                        │
│  ├── Фокус: SwiftUI                                                         │
│  ├── Ключевой shift: View — struct, не function                            │
│  └── Практика: перепиши Compose экран на SwiftUI                           │
│                                                                              │
│  Неделя 4: Инфраструктура                                                   │
│  ─────────────────────────                                                  │
│  cross-build-systems — Xcode вместо Gradle, targets вместо модулей          │
│  cross-code-signing — provisioning profiles вместо keystore                 │
│                                                                             │
│  ДАЛЬШЕ — ЯЗЫК ВГЛУБЬ (зона 200-platforms/swift/):                          │
│  ──────────────────────────────────────────────────                         │
│  [[swift-overview]] — карта языка, «переносится / обманывает»               │
│  [[swift-value-semantics]] — главный водораздел, читать первым              │
│  [[swift-protocols]] — почему протокол ≠ интерфейс                          │
│  [[swift-type-system]] — some/any и отсутствие вариантности                 │
│                                                                             │
│  ЛОВУШКИ ДЛЯ ANDROID-РАЗРАБОТЧИКА:                                          │
│  ──────────────────────────────────                                         │
│  ✗ struct ≠ data class: присваивание копирует, мутация может не дойти       │
│  ✗ [weak self] нужен в escaping-замыканиях, а не во всех подряд             │
│  ✗ ?.let {} даёт вложенность — идиоматично guard let                        │
│  ✗ Нелокального return из замыкания нет: first(where:) или for + break      │
│  ✗ Протокол на каждый класс — привычка из Java, в Swift обычно лишняя       │
│  ✗ Xcode — единственная IDE, альтернатив нет                                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

Пятая неделя — язык вглубь. Сравнение Swift и Kotlin на уровне парадигмы даёт
[[cross-languages]]; дальше зона `200-platforms/swift/` разбирает язык подробно,
и порядок там такой: [[swift-overview]] → [[swift-value-semantics]] (главный
водораздел с Kotlin) → [[swift-type-system]] → [[swift-protocols]].

### Разработчик изучает KMP

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              ПУТЬ: Любая платформа → KMP                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ПРЕДВАРИТЕЛЬНЫЕ ТРЕБОВАНИЯ:                                                │
│  ────────────────────────────                                                │
│  • Знание Kotlin (хотя бы базовое)                                          │
│  • Понимание ОДНОЙ из платформ (iOS или Android)                            │
│  • Понимание концепции shared code                                          │
│                                                                              │
│  Неделя 1: Основы KMP                                                       │
│  ────────────────────                                                        │
│  • Структура KMP проекта (commonMain, iosMain, androidMain)                │
│  • expect/actual механизм                                                   │
│  • Gradle KMP plugin                                                         │
│                                                                              │
│  Материалы:                                                                  │
│  ├── [[kmp-overview]] — общий обзор                                      │
│  ├── [[kmp-project-structure]] — структура проекта                       │
│  └── cross-build-systems — Gradle для KMP                                   │
│                                                                              │
│  Неделя 2: Особенности Kotlin/Native                                        │
│  ────────────────────────────────                                            │
│  cross-memory-management                                                     │
│  ├── Фокус: новая memory model (1.7.20+)                                    │
│  ├── @SharedImmutable, @ThreadLocal (deprecated)                            │
│  └── Как GC работает в Kotlin/Native                                        │
│                                                                              │
│  cross-concurrency-modern                                                     │
│  ├── Фокус: Coroutines в KMP                                                │
│  ├── Dispatchers на разных платформах                                       │
│  └── Flow в shared code                                                      │
│                                                                              │
│  Неделя 3: Инфраструктура                                                   │
│  ─────────────────────────                                                   │
│  cross-networking — Ktor                                                     │
│  cross-data-persistence — SQLDelight                                                 │
│  cross-dependency-injection — Koin                                          │
│                                                                              │
│  Неделя 4: UI (опционально)                                                 │
│  ───────────────────────────                                                 │
│  cross-ui-declarative — Compose Multiplatform                               │
│  ├── Фокус: Compose на iOS (Skia)                                           │
│  ├── Ограничения на iOS                                                     │
│  └── Когда использовать native UI                                           │
│                                                                              │
│  КЛЮЧЕВЫЕ МОМЕНТЫ KMP:                                                       │
│  ──────────────────────                                                      │
│  ✓ Начните с бизнес-логики, не с UI                                        │
│  ✓ expect/actual только когда ДЕЙСТВИТЕЛЬНО нужно                          │
│  ✓ Тестируйте в commonTest                                                  │
│  ✗ Не пытайтесь сделать ВСЁ общим сразу                                    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Связь с другими разделами

### Навигация по Knowledge Base

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    СВЯЗАННЫЕ РАЗДЕЛЫ                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│                         ┌─────────────────┐                                 │
│                         │  ЭТОТ РАЗДЕЛ    │                                 │
│                         │  Cross-Platform │                                 │
│                         └────────┬────────┘                                 │
│                                  │                                          │
│           ┌──────────────────────┼──────────────────────┐                   │
│           │                      │                      │                   │
│           ▼                      ▼                      ▼                   │
│  ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐           │
│  │ [[ios-overview]]│   │[[android-overview]]│  │[[kmp-overview]]│         │
│  │                 │   │                 │   │                 │           │
│  │ • Swift         │   │ • Kotlin        │   │ • Shared code   │           │
│  │ • SwiftUI       │   │ • Compose       │   │ • expect/actual │           │
│  │ • UIKit         │   │ • Views         │   │ • Libraries     │           │
│  │ • Combine       │   │ • Coroutines    │   │ • Build setup   │           │
│  └─────────────────┘   └─────────────────┘   └─────────────────┘           │
│                                                                              │
│  ДОПОЛНИТЕЛЬНЫЕ СВЯЗИ:                                                       │
│  ─────────────────────                                                       │
│                                                                              │
│  [[architecture-moc]]                                                       │
│  ├── Clean Architecture — применимо к обеим платформам                     │
│  ├── MVVM patterns — различия в реализации                                  │
│  └── Dependency Injection — подходы                                         │
│                                                                              │
│  [[networking-moc]]                                                         │
│  ├── REST API design — общее                                                │
│  ├── GraphQL — Apollo Kotlin (KMP)                                          │
│  └── WebSocket — платформенные особенности                                  │
│                                                                              │
│  [[databases-moc]]                                                          │
│  ├── SQLite fundamentals — основа для обеих платформ                       │
│  ├── ORM patterns — Core Data vs Room vs SQLDelight                        │
│  └── Migrations — подходы                                                   │
│                                                                              │
│  [[cs-fundamentals-moc]]                                                    │
│  ├── Memory management theory                                               │
│  ├── Concurrency patterns                                                   │
│  └── Data structures                                                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Как использовать связи

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    СТРАТЕГИЯ НАВИГАЦИИ                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  СЦЕНАРИЙ 1: Изучаю новую концепцию                                         │
│  ───────────────────────────────────                                         │
│                                                                              │
│  Хочу понять memory management:                                              │
│  1. [[cs-fundamentals-moc]] → теория GC vs RC                               │
│  2. cross-memory-management → практические различия                         │
│  3. [[ios-overview]] → детали ARC в Swift                                   │
│  4. [[android-overview]] → детали GC в Android                              │
│                                                                              │
│  СЦЕНАРИЙ 2: Пишу KMP код                                                   │
│  ────────────────────────                                                    │
│                                                                              │
│  Нужно сделать networking:                                                   │
│  1. cross-networking → сравнение подходов                                   │
│  2. [[kmp-overview]] → Ktor setup                                        │
│  3. [[kmp-ktor-networking]] → общие паттерны                                │
│                                                                              │
│  СЦЕНАРИЙ 3: Debugging проблемы                                             │
│  ──────────────────────────────                                              │
│                                                                              │
│  Memory leak на iOS:                                                         │
│  1. cross-memory-management → как найти                                     │
│  2. [[ios-overview]] → Instruments guide                                    │
│  3. [[ios-debugging]] → LLDB и Memory Graph Debugger                        │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Источники

### Официальная документация

#### Apple

| Ресурс | URL | Описание |
|--------|-----|----------|
| Swift Documentation | developer.apple.com/swift | Официальная документация Swift |
| SwiftUI Tutorials | developer.apple.com/tutorials/swiftui | Интерактивные туториалы |
| Human Interface Guidelines | developer.apple.com/design/human-interface-guidelines | Гайдлайны дизайна |
| WWDC Videos | developer.apple.com/wwdc | Видео с конференций |
| Swift Evolution | github.com/apple/swift-evolution | Предложения по развитию Swift |

#### Android / Google

| Ресурс | URL | Описание |
|--------|-----|----------|
| Android Developers | developer.android.com | Основная документация |
| Kotlin Documentation | kotlinlang.org/docs | Документация Kotlin |
| Jetpack Compose | developer.android.com/jetpack/compose | Compose документация |
| Material Design | material.io | Гайдлайны дизайна |
| Android Architecture | developer.android.com/topic/architecture | Архитектурные паттерны |

#### Kotlin Multiplatform

| Ресурс | URL | Описание |
|--------|-----|----------|
| KMP Documentation | kotlinlang.org/docs/multiplatform.html | Официальная документация |
| Compose Multiplatform | jetbrains.com/lp/compose-multiplatform | Compose для всех платформ |
| KMP Libraries | github.com/AaronLiu/awesome-kmp | Каталог библиотек |
| Kotlin Slack | kotlinlang.slack.com | Сообщество |

### Рекомендуемые книги

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         РЕКОМЕНДУЕМЫЕ КНИГИ                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  iOS:                                                                        │
│  ────                                                                        │
│  • "iOS Programming" — Big Nerd Ranch                                       │
│  • "Swift Programming" — Big Nerd Ranch                                     │
│  • "Thinking in SwiftUI" — objc.io                                          │
│  • "Advanced Swift" — objc.io                                               │
│                                                                              │
│  Android:                                                                    │
│  ────────                                                                    │
│  • "Android Programming" — Big Nerd Ranch                                   │
│  • "Kotlin in Action" — Dmitry Jemerov, Svetlana Isakova                   │
│  • "Jetpack Compose by Tutorials" — raywenderlich                           │
│                                                                              │
│  KMP:                                                                        │
│  ────                                                                        │
│  • "Kotlin Multiplatform by Tutorials" — raywenderlich                      │
│  • "Kotlin Coroutines Deep Dive" — Marcin Moskala                          │
│                                                                              │
│  Общее:                                                                      │
│  ──────                                                                      │
│  • "Clean Architecture" — Robert C. Martin                                  │
│  • "Design Patterns" — Gang of Four                                         │
│  • "Refactoring" — Martin Fowler                                            │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Блоги и ресурсы сообщества

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         БЛОГИ И РЕСУРСЫ                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  iOS:                                                                        │
│  ────                                                                        │
│  • Swift by Sundell — swiftbysundell.com                                    │
│  • Hacking with Swift — hackingwithswift.com                                │
│  • NSHipster — nshipster.com                                                │
│  • objc.io — objc.io                                                        │
│  • raywenderlich — kodeco.com                                               │
│                                                                              │
│  Android:                                                                    │
│  ────────                                                                    │
│  • Android Developers Blog — android-developers.googleblog.com              │
│  • ProAndroidDev — proandroiddev.com                                        │
│  • Styling Android — blog.stylingandroid.com                                │
│  • raywenderlich — kodeco.com                                               │
│                                                                              │
│  KMP:                                                                        │
│  ────                                                                        │
│  • Touchlab Blog — touchlab.co/blog                                         │
│  • JetBrains Blog — blog.jetbrains.com                                      │
│  • KMP Weekly — kmpweekly.com                                               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Чеклист готовности

### Самопроверка знаний

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ЧЕКЛИСТ: ГОТОВ ЛИ Я К CROSS-PLATFORM?                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ФУНДАМЕНТ (обязательно):                                                   │
│  ─────────────────────────                                                   │
│  [ ] Понимаю различия ARC vs GC                                             │
│  [ ] Понимаю lifecycle обеих платформ                                       │
│  [ ] Умею писать async код на обеих платформах                             │
│  [ ] Понимаю различия struct vs class vs data class                        │
│                                                                              │
│  UI (для full-stack mobile):                                                │
│  ────────────────────────────                                                │
│  [ ] Могу написать UI на SwiftUI                                            │
│  [ ] Могу написать UI на Jetpack Compose                                    │
│  [ ] Понимаю state management в обоих фреймворках                          │
│  [ ] Понимаю navigation в обоих фреймворках                                │
│                                                                              │
│  KMP (для shared code):                                                      │
│  ───────────────────────                                                     │
│  [ ] Понимаю expect/actual                                                  │
│  [ ] Могу настроить KMP проект                                              │
│  [ ] Знаю основные KMP библиотеки (Ktor, SQLDelight, Koin)                 │
│  [ ] Понимаю ограничения Kotlin/Native                                      │
│                                                                              │
│  РЕЗУЛЬТАТ:                                                                  │
│  ──────────                                                                  │
│  • Все [ ] в ФУНДАМЕНТ → можете начинать cross-platform                    │
│  • Все [ ] в UI → можете писать UI на обеих платформах                     │
│  • Все [ ] в KMP → готовы к production KMP                                  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Заключение

Этот раздел — ваш путеводитель по миру кросс-платформенной мобильной разработки. Вместо того чтобы запоминать сотни различий между iOS и Android, сфокусируйтесь на понимании **ПОЧЕМУ** каждая платформа работает именно так.

Начните с фундамента (файлы 01-04), затем переходите к UI и архитектуре (05-12), потом к инфраструктуре (13-20), и наконец к advanced темам (21-24) по мере необходимости.

Помните: цель не в том, чтобы стать экспертом в обеих платформах одновременно, а в том, чтобы понимать обе достаточно глубоко для эффективной работы с общим кодом и командами из разных платформ.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ФИНАЛЬНАЯ МЫСЛЬ                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  "Лучший кросс-платформенный разработчик — это тот, кто глубоко            │
│   понимает ОБЕИ платформы, а не тот, кто поверхностно знает                │
│   кросс-платформенный фреймворк."                                           │
│                                                                              │
│  Инвестируйте время в понимание платформ — это окупится.                   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

---

## Связь с другими темами

**[[ios-overview]]** — Обзор iOS-платформы охватывает Swift, SwiftUI, UIKit, Combine и экосистему Apple. Заметка описывает архитектурные паттерны iOS-разработки, инструменты (Xcode, Instruments, SPM) и ключевые API. Понимание iOS как целостной экосистемы помогает оценить, какие части можно вынести в shared-код при кросс-платформенной разработке, а какие останутся platform-specific.

**[[android-overview]]** — Обзор Android-платформы включает Kotlin, Jetpack Compose, Android Views, Coroutines и экосистему Google. Заметка раскрывает Gradle build system, Jetpack-библиотеки и архитектурные компоненты (ViewModel, LiveData, Room). Сравнение с iOS в текущем файле показывает фундаментальные различия: система контролирует lifecycle на Android vs разработчик на iOS, GC vs ARC, открытая vs закрытая экосистема.

**[[kmp-overview]]** — Kotlin Multiplatform — это технология JetBrains для написания shared-кода на Kotlin с компиляцией в JVM (Android), Native (iOS) и JS (Web). Заметка описывает expect/actual, Gradle-конфигурацию, SKIE, Compose Multiplatform и стратегии шаринга кода. Это практическая реализация кросс-платформенного подхода, теоретические основы которого изложены в текущем overview-файле.

---

## Источники и дальнейшее чтение

### Теоретические основы

- **Heitkötter H. et al. (2012).** *A Cross-Platform Development Approach for Mobile Applications.* SAC '12. — Таксономия кросс-платформенных подходов.
- **Parnas D. (1972).** *On the Criteria To Be Used in Decomposing Systems into Modules.* — Принцип модульности, лежащий в основе платформенной абстракции.
- **Kazman R. et al. (2001).** *ATAM: Architecture Tradeoff Analysis Method.* — Формальный анализ trade-offs кросс-платформенных решений.

### Практические руководства

- [KMP Official Documentation](https://kotlinlang.org/docs/multiplatform.html) — Документация Kotlin Multiplatform.
- [Flutter Documentation](https://flutter.dev/docs) — Документация Flutter.
- [React Native Documentation](https://reactnative.dev/docs/getting-started) — Документация React Native.

---

## Проверь себя

> [!question]- Почему iOS использует ARC, а Android -- GC, и как это влияет на паттерны разработки?
> iOS пришла из мира NeXTSTEP, где детерминированное управление памятью было приоритетом -- отсюда reference counting с предсказуемым освобождением ресурсов. Android пришёл из мира Java, где GC автоматически разрешает циклические ссылки. На практике это означает, что iOS-разработчик обязан вручную разрывать retain cycles через weak/unowned, а Android-разработчик полагается на GC, но получает непредсказуемые паузы.

> [!question]- Вам нужно спроектировать KMP-модуль для приложения с offline-first синхронизацией. Какие слои вы вынесете в shared, а какие оставите платформенными?
> В shared следует вынести бизнес-логику (use cases, валидацию), модели данных, сетевой слой (Ktor), базу данных (SQLDelight) и state management. Платформенными останутся UI (SwiftUI/Compose), push-уведомления, platform-specific APIs и часть storage (Keychain/KeyStore для секретов). Ключевой принцип -- максимум логики в commonMain, минимум в expect/actual.

> [!question]- Сценарий: команда из 3 Android-разработчиков запускает KMP-проект. Какие риски вы видите для iOS-части?
> Главные риски: iOS-сборка будет ломаться без понимания Xcode toolchain; отладка на iOS сложнее из-за непрозрачного Kotlin/Native debugging; SKIE-конфигурация может требовать Swift-знаний; производительность Kotlin/Native может отличаться от JVM. Решение -- заложить время на обучение iOS-специфике и привлечь хотя бы консультанта с iOS-опытом.

> [!question]- Почему утверждение "SwiftUI и Compose -- это одно и то же" является заблуждением?
> Хотя оба фреймворка декларативные, их реализация фундаментально различается. SwiftUI View -- это struct (value type), Compose @Composable -- это функция. SwiftUI использует diffing Views для обновления, Compose -- positional memoization. SwiftUI построен поверх UIKit, Compose -- полностью новый рендеринг-движок. На iOS Compose Multiplatform рендерит через Skia, а не через UIKit, что влияет на поведение анимаций и жестов.

---

## Ключевые карточки

Какая фундаментальная философия лежит в основе iOS-платформы?
?
Детерминизм и контроль. Разработчик контролирует lifecycle, память освобождается предсказуемо через ARC, один vendor обеспечивает консистентность. Компилятор знает всё о целевом устройстве.

Какая фундаментальная философия лежит в основе Android-платформы?
?
Гибкость и адаптивность. Система контролирует lifecycle, GC освобождает память когда удобно, код должен работать на тысячах разных устройств. Байткод JVM обеспечивает универсальность.

Чем struct в Swift отличается от data class в Kotlin?
?
struct -- это value type (копируется при присваивании, хранится на стеке), а data class -- reference type (передаётся по ссылке, хранится в куче). Swift struct в 10x быстрее для простых данных. В KMP обычно выбирают immutable подход.

Что такое deinit в iOS и почему на него можно полагаться?
?
deinit -- деструктор Swift-объекта, гарантированно вызывается при обнулении последней ссылки (ARC). В отличие от Android onDestroy(), который может не вызваться при process death, deinit вызывается детерминированно -- если нет retain cycle.

Когда KMP НЕ подходит как решение?
?
KMP не подходит для простых приложений, MVP/прототипов, команд из одного разработчика без Kotlin-опыта. Также KMP не решает проблемы платформенного UI (до стабилизации Compose Multiplatform на iOS), увеличивает build time и размер приложения.

Какие три вопроса задаёт каждый файл в разделе Cross-Platform?
?
1) ЧТО -- конкретные различия в API, синтаксисе, подходах. 2) ПОЧЕМУ -- исторические и технические причины различий. 3) КАК -- практические паттерны для KMP-разработки.

В чём разница между ARC (iOS) и GC (Android) по trade-offs?
?
ARC: предсказуемая задержка, низкий overhead, нет пауз, но retain cycles -- ваша проблема. GC: автоматически решает циклы, проще для разработчика, но непредсказуемые паузы, память освобождается "когда-то", больше потребление памяти.

Какие три категории готовности проверяет чеклист кросс-платформенного разработчика?
?
Фундамент (ARC vs GC, lifecycle, async, типы), UI (SwiftUI, Compose, state management, navigation) и KMP (expect/actual, настройка проекта, библиотеки Ktor/SQLDelight/Koin, ограничения Kotlin/Native).

---

## Куда дальше

| Направление | Куда | Зачем |
|-------------|------|-------|
| Следующий шаг | [[cross-decision-guide]] | Применить знания к выбору технологического стека |
| Углубиться | [[cross-memory-management]] | Детальное сравнение ARC vs GC с примерами кода |
| Смежная тема | [[kmp-architecture-patterns]] | Архитектурные паттерны KMP из раздела Kotlin Multiplatform |
| Обзор | [[cross-platform-overview]] | Вернуться к карте раздела |

*Последнее обновление: 2026-02-13*
