---
title: "Что нового в базе знаний"
created: 2026-02-14
modified: 2026-07-25
type: view
tags:
  - type/view
  - navigation
---

# Что нового

История изменений базы знаний.

---

## Июль 2026

### Ревизия качества и достоверности (2026-07-25)

Сквозной аудит 820 материалов и починка того, что он вскрыл.

**Достоверность:**
- Удалена сфабрикованная ссылка «Leland J. et al. (2019)» из [[android-compose-internals]] — такой работы не существует; заменена реальным первоисточником Richardson L., *Compose from First Principles*
- Из [[microservices-vs-monolith]] сняты 6 числовых утверждений (61% / 29% / 42% / 60% / +35% / +50–100%), ссылавшихся на голые домены без прослеживаемого источника
- Исправлены даты: Prime Video 2024→2023, Conway 1967→1968, Belady 1970→1969, AGP 8.0 2022→2023, таймлайн Gradle/Bazel сведён к одной шкале
- [[os-memory-management]]: размер TLB назывался четырьмя разными числами — выведена явная иерархия L1/L2, все расчёты сходятся

**Актуальность:**
- [[ios-swiftui]] переписан вокруг Observation: `@Observable` / `@Bindable` / `@Environment(Тип.self)`; `ObservableObject`-эпоха помечена legacy с таблицей перехода. Заодно снято два ложных утверждения о Compose и починен перевёрнутый диагноз hit-testing (`.contentShape`)
- Новый [[versions]] — единый источник правды по версиям; `compose-bom` больше не заявляется четырьмя поколениями одновременно
- Ландшафт моделей: протухший срез → архив [[models-landscape-2024-2025]], на его месте [[models-landscape]] — устойчивый метод выбора вместо таблицы, которая протухает за недели

**Навигация:**
- 600+ ссылок вели на ненаписанные заметки — расшиты; всё запрошенное собрано в [[unwritten]] (361 тема с приоритетом по спросу). Битых ссылок: 601 → 4
- [[thinking-moc]] достроен с 9 до 22 материалов покрытия
- Поля интервального повторения стали opt-in: 2400 мёртвых строк убраны, [[study-dashboard]] переведён на новую семантику
- Все 4 плана в `_plans/` помечены архивными; живой реестр — [[unwritten]]

---

## Апрель 2026

### 3D-графика на Android (2026-04-20)

Крупнейшее контентное пополнение в истории базы — целый курс, который в этот файл не попал и полгода оставался невидимым из навигации.

- 66 материалов в [[android-moc|200-platforms/android/12-graphics-3d]]: 16 модулей от математического фундамента до capstone
- Карта раздела: [[android-graphics-3d-moc]]
- Охват: матрицы и векторы, GPU-конвейер, OpenGL ES и Vulkan, шейдеры, PBR и освещение, форматы ассетов (glTF, KTX2), Filament, профилирование (AGI, Perfetto), AR, физика, case studies

---

## Февраль 2026

### Android Ecosystem Reference (2026-02-14)
- 8 новых файлов по экосистеме Android (актуально на февраль 2026)
- **Master справочник:** [[android-ecosystem-2026]] — полная карта инструментов, библиотек и трендов
- **Платформа:** [[android-platform-versions]] — API levels, feature matrix, minSdk guide
- **Jetpack:** [[android-jetpack-libraries-map]] — карта 80+ AndroidX-библиотек
- **Firebase:** [[android-firebase-platform]] — 15+ сервисов, альтернативы, pricing
- **Аналитика:** [[android-analytics-crash-reporting]] — Crashlytics, Sentry, Amplitude, Mixpanel
- **Качество кода:** [[android-code-quality-tools]] — Detekt, ktlint, Lint, Spotless
- **Feature flags:** [[android-feature-flags-remote-config]] — Firebase RC, LaunchDarkly, архитектура
- **On-device AI:** [[android-on-device-ai]] — Gemini Nano, ML Kit GenAI, LiteRT, MediaPipe

### Реорганизация (2026-02-14)
- Зонная структура: 100-foundations/, 200-platforms/, 300-systems/, 400-ai-ml/, 500-craft/
- 35+ новых навигационных файлов (точки входа)
- Обновлены Dataview-запросы, README, Home
- Добавлены навигационные файлы:
  - **Проблемные гайды (5):** производительность, интервью, команда, архитектура, масштабирование кода
  - **Деревья решений (5):** DI-фреймворк, архитектурный паттерн, база данных, кросс-платформа, стиль API
  - **Гайды сборки (4):** Android-приложение, iOS-приложение, KMP-библиотека, AI-фича
  - **Интервью-бандлы (3):** Android Senior, System Design, Behavioral/Leadership

### Аудит и стандартизация (2026-02-09)
- Frontmatter: 94% (702/750 файлов), было 52%
- 21 MOC покрывает все области
- Навигация: Home.md → 21 MOC → 20 overviews → 640+ content files
- Исправлено: 40 битых ссылок в навигационных файлах
- Удалено: 300-content/ (318 MB), _notebooklm-export/ (214 файлов), main-index.md (дубликат)
- Создано: frontmatter-standard.md, tag-taxonomy.md (topic/type/level namespaces)
- Оставшиеся без frontmatter: 48 файлов (38 research-архивы + 10 шаблонов/README)

---

## Январь 2026

### CS Foundations KMP (2026-01-04 — 2026-01-05)
- 61 файл: memory, compilation, concurrency, type systems, platform interop
- Research-документы для каждого файла
- Связь с KMP: как CS-концепции проявляются в Kotlin Multiplatform

### Kotlin Multiplatform (2026-01-03 — 2026-01-04)
- 70 файлов с research-документами
- 10 разделов: fundamentals, platforms, Compose MP, architecture, libraries, testing, build, migration, advanced, production
- Полное покрытие: от getting started до production checklist

### iOS (2026-01-02 — 2026-01-03)
- 45 файлов
- 9 разделов: fundamentals, SwiftUI, UIKit, concurrency, architecture, data, rendering, build, system
- Параллели с Android для cross-reference

### Communication (2026-01-01 — 2026-01-02)
- 26 файлов
- 8 разделов: fundamentals, listening, feedback, difficult conversations, negotiation, presentations, written, cross-cultural

### Learning Paths (2026-01-05)
- 11 учебных маршрутов
- 6 по областям (Android, iOS, KMP, CS Foundations, CS Fundamentals, JVM)
- 5 interleaved (Mobile Expert, Interview Prep, Backend Engineer, Full-Stack Foundation, Tech Lead)

---

## Декабрь 2025

### Android (2025-12-25 — 2025-12-30)
- Завершение 100+ файлов Android-раздела
- 10 разделов: fundamentals, lifecycle, UI Views, Compose, architecture, DI, async, data, build, quality
- Research-документы для UI и performance

### CS Fundamentals (2025-12-29)
- Data structures: 12 файлов (arrays, linked lists, trees, graphs, heaps, hash tables, etc.)
- Algorithms: 15 файлов (sorting, searching, DP, graphs, etc.)
- Patterns: 16 файлов (sliding window, two pointers, DFS/BFS, etc.)
- Interview prep: LeetCode roadmap, mock interview guide

### Career (2025-12-26 — 2025-12-30)
- Interview preparation: behavioral, coding, system design
- Job search: стратегия, нетворкинг, LinkedIn
- Market analysis: Android market 2025, salary benchmarks
- Regions: Austria, Netherlands, Switzerland, UAE

### Databases (2025-12-30)
- 15 файлов: fundamentals, SQL, NoSQL, mobile, cloud, AI/ML
- Design, optimization, transactions, replication, sharding

---

## Навигация по базе
- [[Home]] — главная страница
- [[android-moc]] — Android
- [[ios-moc]] — iOS
- [[kmp-moc]] — Kotlin Multiplatform
- [[cs-fundamentals-moc]] — CS Fundamentals
- [[ai-engineering-moc]] — AI Engineering
- [[architecture-moc]] — Architecture
- [[leadership-moc]] — Leadership
- [[career-moc]] — Career
