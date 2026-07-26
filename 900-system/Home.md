---
title: "Home"
created: 2025-11-24
modified: 2026-02-14
type: index
aliases:
  - Home
  - Dashboard
tags:
  - type/index
  - navigation
---

# Knowledge Vault

> Персональная база знаний по IT, архитектуре и мышлению.
> **820 материалов** в 5 зонах знаний с **системой активного обучения**.
> Счётчики ниже сверены с диском 2026-07-25.

**Для обучения:** [[study-dashboard]] — дашборд прогресса | [[learning-system-guide]] — как учиться с vault | [[recommended-plugins]] — рекомендуемые плагины

---

## Точки входа

> Одна база, много способов войти. Выбери свой формат.

| Формат | Описание |
|--------|----------|
| **Я [роль]** | Персональная карта: [[role-mobile-developer]] · [[role-tech-lead]] · [[role-backend-engineer]] · [[role-interview-candidate]] |
| **Концепция X везде** | Одна тема на всех платформах: [[concept-concurrency-everywhere]] · [[concept-memory-management]] · [[concept-architecture-patterns]] · [[concept-dependency-injection]] · [[concept-testing-strategies]] · [[concept-build-systems]] |
| **У меня проблема** | Диагностика: [[problem-app-performance]] · [[problem-interview-preparation]] · [[problem-team-not-shipping]] · [[problem-choosing-architecture]] · [[problem-scaling-codebase]] |
| **Помоги выбрать** | Деревья решений: [[decide-di-framework]] · [[decide-architecture-pattern]] · [[decide-database-approach]] · [[decide-cross-platform-strategy]] · [[decide-api-style]] |
| **Построить X** | От нуля до прода: [[build-production-android-app]] · [[build-production-ios-app]] · [[build-kmp-shared-library]] · [[build-ai-powered-feature]] |
| **К интервью** | По ролям и таймингу: [[interview-android-senior]] · [[interview-system-design]] · [[interview-behavioral-leadership]] |
| **Мой уровень** | Оцени себя: [[maturity-ladder]] |
| **Топ файлы** | 30 самых полезных: [[quick-reference]] |
| **Что нового** | Последние обновления: [[whats-new]] |
| **Глоссарий** | Найти термин: [[glossary-index]] |

---

## Быстрая навигация

| Вопрос | Куда идти |
|--------|-----------|
| Готовлюсь к интервью? | [[cs-fundamentals-overview]] → [[cs-fundamentals-moc]] |
| Изучаю Android? | [[android-overview]] → [[android-moc]] |
| Изучаю iOS? | [[ios-overview]] → [[ios-moc]] |
| Изучаю язык Swift? | [[swift-overview]] → [[swift-moc]] |
| Перехожу с Android на iOS? | [[cross-languages]] → [[swift-value-semantics]] |
| Изучаю Kotlin Multiplatform? | [[kmp-overview]] → [[kmp-moc]] |
| Сравниваю iOS и Android? | [[cross-platform-overview]] → [[cross-platform-moc]] |
| Хочу понять JVM? | [[jvm-overview]] → [[jvm-moc]] |
| Проектирую архитектуру? | [[architecture-overview]] → [[architecture-moc]] |
| Работаю с базами данных? | [[databases-overview]] → [[databases-moc]] |
| Настраиваю CI/CD? | [[devops-overview]] → [[devops-moc]] |
| Безопасность приложения? | [[security-overview]] → [[security-moc]] |
| Работаю с AI/ML? | [[ai-ml-overview-v2]] → [[ai-engineering-moc]] |
| Ищу работу? | [[career-moc]] |
| Хочу стать лидером? | [[leadership-overview]] → [[leadership-moc]] |
| Улучшаю коммуникацию? | [[communication-overview]] → [[communication-moc]] |

---

## Учебные маршруты

> Структурированные пути обучения от основ до экспертного уровня по ключевым областям.
> Каждый путь содержит чек-листы, время чтения, дни повторения и рекомендации по пропуску.

### По областям (фокус на одной теме)

| Область | Путь обучения | Файлов |
|---------|---------------|--------|
| Android | [[android-learning-path]] | 66 |
| CS Fundamentals | [[cs-fundamentals-learning-path]] | 62 |
| iOS | [[ios-learning-path]] | 45 |
| JVM | [[jvm-learning-path]] | 37 |
| Kotlin Multiplatform | [[kmp-learning-path]] | 37 |
| CS Foundations | [[cs-foundations-learning-path]] | 23 |

### Интерливинг-пути (чередование тем для лучшего усвоения)

| Роль / Цель | Путь обучения | Области | Недель |
|-------------|---------------|---------|--------|
| Backend Engineer | [[interleaved-backend-engineer]] | Architecture, DB, Security, DevOps, Cloud, Networking | ~9 |
| Mobile Expert | [[interleaved-mobile-expert]] | Android, iOS, Cross-Platform, KMP | ~12 |
| Interview Prep | [[interleaved-interview-prep]] | CS Fundamentals, Career, Architecture | ~10 |
| Tech Lead | [[interleaved-tech-lead]] | Leadership, Communication, Architecture, Career | ~10 |
| Full Stack Foundation | [[interleaved-full-stack-foundation]] | Programming, DB, Networking, Security, OS, Cloud | ~10 |

---

## Зоны знаний

### 100 — Foundations: Фундамент

> Прежде чем строить — пойми, как работает компьютер.

#### CS Fundamentals
> 63 материала: алгоритмы, структуры данных, паттерны решения

**Рекомендуемый путь:** [[cs-fundamentals-overview]]

**Ключевые материалы:**
- [[patterns-overview]] — 30+ алгоритмических паттернов
- [[two-pointers-pattern]] — Two Pointers, Fast/Slow
- [[dp-patterns]] — Dynamic Programming
- [[binary-search-pattern]] — Binary Search и вариации

**MOC:** [[cs-fundamentals-moc]]

---

#### Operating Systems
> 8 материалов: процессы, память, файловые системы

- [[os-overview]] — Обзор ОС
- [[os-processes-threads]] — Процессы и потоки
- [[os-memory-management]] — Управление памятью
- [[os-synchronization]] — Синхронизация
- [[os-scheduling]] — Планировщики
- [[os-file-systems]] — Файловые системы
- [[os-io-devices]] — I/O
- [[os-virtualization]] — Виртуализация

**MOC:** [[os-moc]]

---

#### JVM Platform
> 39 материалов: JVM internals, Java, Kotlin

**Рекомендуемый путь:** [[jvm-overview]]

**JVM Internals:**
- [[jvm-basics-history]] — История, архитектура
- [[jvm-memory-model]] — Память, GC
- [[jvm-concurrency-overview]] — Concurrency, JMM
- [[jvm-production-debugging]] — Профилирование, debugging

**Kotlin:**
- [[kotlin-overview]] — Обзор языка
- [[kotlin-coroutines]] — Корутины
- [[kotlin-flow]] — Reactive streams

**MOC:** [[jvm-moc]], [[kotlin-moc]]

---

#### Programming Fundamentals
> 30 материалов: чистый код, паттерны, принципы, инструментарий

- [[programming-overview]] — Обзор
- [[solid-principles]] — SOLID принципы
- [[design-patterns-overview]] — Factory, Strategy, Observer
- [[testing-fundamentals]] — Пирамида тестов, TDD
- [[functional-programming]] — FP основы
- [[concurrency-fundamentals]] — Concurrency
- [[error-handling]] — Обработка ошибок
- [[refactoring-catalog]] — Рефакторинг

**MOC:** [[programming-moc]]

---

### 200 — Platforms: Платформы

> Где твой код работает. Мобильные платформы, JVM, кроссплатформа.

#### Android Development
> 154 материала: от основ до продвинутых паттернов, включая курс по 3D-графике (66 материалов)

**Рекомендуемый путь:** [[android-overview]]

**Ключевые материалы:**
- [[android-architecture-patterns]] — MVVM, MVI, Clean Architecture
- [[android-compose]] — Jetpack Compose
- [[android-coroutines-mistakes]] — Ошибки с корутинами
- [[android-dependency-injection]] — Hilt, Koin, Dagger
- [[android-graphics-3d-moc]] — ⭐ курс по 3D-графике: 16 модулей от математики до capstone

**MOC:** [[android-moc]]

---

#### iOS Development
> 45 материалов: SwiftUI, UIKit, async/await, архитектура

**Рекомендуемый путь:** [[ios-overview]]

**Ключевые материалы:**
- [[ios-architecture-patterns]] — MVVM, VIPER, TCA
- [[ios-swiftui]] — SwiftUI
- [[ios-concurrency-mistakes]] — async/await, Actors
- [[ios-process-memory]] — ARC, retain cycles

**MOC:** [[ios-moc]]

---

#### Swift (язык)
> 14 материалов: типы, протоколы, семантика значений, метапрограммирование, ABI

**Рекомендуемый путь:** [[swift-overview]]

**Ключевые материалы:**
- [[swift-value-semantics]] — struct vs class, copy-on-write, владение
- [[swift-type-system]] — `some` против `any`, овеществлённые дженерики
- [[swift-protocols]] — protocol-oriented programming и его ловушки
- [[swift-runtime-dispatch]] — во что компилируется вызов и сколько он стоит

**MOC:** [[swift-moc]]

---

#### Kotlin Multiplatform
> 37 материалов: shared code, Compose MP, production

**Рекомендуемый путь:** [[kmp-overview]]

- [[kmp-overview]] — Обзор KMP
- [[kmp-architecture-patterns]] — Архитектура KMP проектов
- [[compose-mp-overview]] — Compose Multiplatform

**MOC:** [[kmp-moc]]

---

#### Cross-Platform
> 24 материала: iOS vs Android сравнения по аспектам

**Рекомендуемый путь:** [[cross-platform-overview]]

- [[cross-memory-management]] — ARC vs GC
- [[cross-lifecycle]] — Lifecycle сравнение
- [[cross-architecture]] — Архитектурные паттерны

**MOC:** [[cross-platform-moc]]

---

#### CS Foundations
> 29 материалов: низкоуровневые основы — память, компиляция, типы, interop

**Рекомендуемый путь:** [[cs-foundations-overview]]

- Memory, Compilation, Concurrency
- Type Systems, Platform Interop

**MOC:** [[cs-foundations-moc]]

---

### 300 — Systems: Проектирование и эксплуатация

> Как проектировать, строить и поддерживать production-системы.

#### Архитектура систем
> 16 материалов: проектирование систем, паттерны, API Design, технический долг

- [[microservices-vs-monolith]] — Когда что выбирать
- [[technical-debt]] — $2 триллиона проблем
- [[api-design]] — REST, GraphQL и когда что использовать
- [[caching-strategies]] — Redis и стратегии кэширования
- [[event-driven-architecture]] — Kafka, Event Sourcing, Saga
- [[performance-optimization]] — От 3s до 300ms
- [[architecture-distributed-systems]] — Распределённые системы
- [[architecture-resilience-patterns]] — Circuit Breaker, Retry, Bulkhead

**MOC:** [[architecture-moc]]

---

#### Databases
> 15 материалов: SQL, NoSQL, оптимизация запросов

- [[databases-overview]] — Обзор баз данных
- [[databases-sql-fundamentals]] — SQL основы
- [[databases-transactions-acid]] — Транзакции, ACID
- [[databases-nosql-comparison]] — MongoDB, Redis, Cassandra
- [[database-design-optimization]] — Индексы, N+1
- [[databases-replication-sharding]] — Репликация, шардинг
- [[databases-backup-recovery]] — Бэкапы
- [[databases-monitoring-security]] — Мониторинг

**MOC:** [[databases-moc]]

---

#### Networking
> 23 материала: от физического уровня до cloud networking

- [[networking-overview]] — Обзор сетей
- [[network-physical-layer]] — L1: физический уровень
- [[network-ip-routing]] — L3: IP, маршрутизация
- [[network-transport-layer]] — L4: TCP, UDP
- [[network-dns-tls]] — DNS, TLS
- [[network-http-evolution]] — HTTP/1.1 → HTTP/3
- [[network-cloud-modern]] — Cloud networking
- [[os-networking]] — Сетевой стек ОС

**MOC:** [[networking-moc]]

---

#### Security
> 19 материалов: безопасность приложений, OWASP, AuthN/AuthZ, DevSecOps

- [[security-overview]] — Обзор безопасности
- [[web-security-owasp]] — OWASP Top 10
- [[authentication-authorization]] — Навигационный хаб AuthN/AuthZ (7 файлов)
- [[security-cryptography-fundamentals]] — Криптография
- [[security-https-tls]] — HTTPS, TLS
- [[security-api-protection]] — API Security
- [[security-secrets-management]] — Secrets
- [[security-incident-response]] — Incident response

**MOC:** [[security-moc]]

---

#### DevOps & Platform
> 10 материалов: контейнеры, CI/CD, инфраструктура, мониторинг

- [[devops-overview]] — Обзор DevOps практик
- [[docker-for-developers]] — Docker для разработчиков
- [[ci-cd-pipelines]] — Автоматизация от коммита до прода
- [[git-workflows]] — Trunk-Based, GitFlow
- [[kubernetes-basics]] — Оркестрация контейнеров
- [[kubernetes-advanced]] — HPA, Operators, Service Mesh
- [[observability]] — Logs, Metrics, Traces
- [[infrastructure-as-code]] — Terraform
- [[gitops-argocd-flux]] — GitOps практики
- [[devops-incident-management]] — Incident management

**MOC:** [[devops-moc]]

---

#### Cloud & Infrastructure
> 7 материалов: AWS, GCP, Azure, Serverless

- [[cloud-overview]] — Обзор облачных платформ
- [[cloud-platforms-essentials]] — AWS, GCP, Azure основы
- [[cloud-aws-core-services]] — EC2, S3, Lambda, RDS
- [[cloud-gcp-core-services]] — Compute, Storage, BigQuery
- [[cloud-serverless-patterns]] — Serverless
- [[cloud-networking-security]] — VPC, Security Groups
- [[cloud-disaster-recovery]] — DR стратегии

**MOC:** [[cloud-moc]]

---

### 400 — AI/ML: Интеллект

> Слой интеллекта: от основ LLM до production AI-систем.

#### AI/ML Engineering
> 43 материала: от основ LLM до production-ready AI систем

**Рекомендуемый путь:** [[ai-ml-overview-v2]] — полная карта знаний

**Быстрый старт:**
- [[llm-fundamentals]] — Архитектура Transformer, токенизация
- [[models-landscape]] — GPT-4o, Claude, Gemini, Llama, DeepSeek
- [[prompt-engineering-masterclass]] — Zero-shot, Few-shot, CoT, ReAct

**Практические проекты:**
- [[tutorial-rag-chatbot]] — RAG чат-бот с LangChain + ChromaDB
- [[tutorial-ai-agent]] — AI Agent с инструментами
- [[tutorial-document-qa]] — Document Q&A с extraction

**Справочники:**
- [[ai-tools-ecosystem-2025]] — Каталог инструментов 2025
- [[agent-frameworks-comparison]] — LangGraph vs CrewAI vs AutoGen

**MOC:** [[ai-engineering-moc]]

---

### 500 — Craft: Мастерство

> Человеческий фактор: лидерство, коммуникация, мышление, карьера.

#### Карьера и поиск работы
> 40 материалов: от анализа рынка до negotiation

**Рекомендуемый путь:** [[career-moc]]

**Ключевые материалы:**
- [[se-interview-foundation]] — Основы интервью SE
- [[android-senior-2026]] — Android Senior подготовка
- [[salary-benchmarks]] — Зарплаты по регионам
- [[ai-interview-preparation]] — AI-powered подготовка

**MOC:** [[career-moc]]

---

#### Leadership
> 44 материала: менеджмент, найм, командная динамика, стратегия

**Рекомендуемый путь:** [[leadership-overview]]

- Роли: Tech Lead, Engineering Manager, Director
- Engineering Management, найм, 1-1
- Организационный дизайн, tech strategy

**MOC:** [[leadership-moc]]

---

#### Communication
> 26 материалов: презентации, переговоры, письменная речь

**Рекомендуемый путь:** [[communication-overview]]

- Fundamentals → Listening → Feedback
- Difficult Conversations → Negotiations
- Presentations → Written → Cross-cultural

**MOC:** [[communication-moc]]

---

#### Мышление и обучение
> 22 материала: метакогниция, когнитивные искажения, фокус

- [[thinking-overview]] — Обзор
- [[metacognition]] — Думать о том, как думаешь
- [[cognitive-biases]] — Ловушки разума
- [[deep-work]] — Фокус в мире отвлечений
- [[mental-models]] — Инструментарий мышления
- [[systems-thinking]] — Системное мышление
- [[learning-complex-things]] — Как изучать сложное
- [[how-brain-learns]] — Нейронаука обучения
- [[flow-state]] — Состояние потока
- [[deliberate-practice]] — Осознанная практика

**MOC:** [[thinking-moc]]

---

## Структура базы

```
100-foundations/   → Фундамент (144 файла)
  ├── cs-fundamentals/    → 63: Алгоритмы и паттерны
  ├── cs-foundations/      → 61: Память, компиляция, типы
  ├── operating-systems/   → 8: Процессы, планировщики
  ├── jvm/                 → 37: JVM, Java, Kotlin
  └── programming/         → 12: Код, SOLID, паттерны

200-platforms/     → Платформы (246 файлов)
  ├── android/             → 70: Android Development
  ├── ios/                 → 45: iOS Development
  ├── kotlin-multiplatform/ → 70: KMP, Compose MP
  ├── cross-platform/      → 24: iOS vs Android
  └── cs-foundations/ (→ в 100-foundations)

300-systems/       → Проектирование и эксплуатация (91 файл)
  ├── architecture/        → 16: System Design, API
  ├── databases/           → 16: SQL, NoSQL
  ├── networking/          → 23: Сети и протоколы
  ├── security/            → 19: OWASP, AuthN/AuthZ
  ├── devops/              → 10: Docker, K8s, CI/CD
  └── cloud/               → 7: AWS, GCP, Azure

400-ai-ml/         → Интеллект (43 файла)
  ├── 01-foundations/      → LLM, модели, обзоры
  ├── 02-core-skills/      → RAG, Embeddings, Prompt Eng.
  ├── 03-advanced/         → Agents, MCP, Multimodal
  ├── 04-agents/           → Фреймворки, отладка, production
  ├── 05-production/       → Cost, Deploy, Monitoring
  ├── 06-specialized/      → Mobile AI, Data Prep
  └── 07-tutorials/        → Практические проекты

500-craft/         → Мастерство (149 файлов)
  ├── leadership/          → 44: Лидерство и менеджмент
  ├── career/              → 40: Карьера, поиск работы
  ├── communication/       → 26: Коммуникация
  └── thinking/            → 22: Мышление и обучение

800-resources/     → Справочники
900-system/        → Навигация, индексы, мета
  ├── _MOCs/               → 21 карта навигации
  ├── _views/              → 31 точка входа
  ├── _meta/               → Стандарты контента, в т.ч. versions.md
  ├── _plans/              → Планы развития, в т.ч. unwritten.md
  └── _templates/          → Шаблоны заметок
```

**Служебное — куда смотреть, когда правишь базу:**

| Файл | Зачем |
|---|---|
| [[versions]] | Единый источник правды по версиям. В прозе материалов версий быть не должно |
| [[unwritten]] | Реестр тем, на которые ссылались, но которых нет. Колонка «Спрос» = приоритет |
| [[frontmatter-standard]] | Какие поля обязательны и что они означают |
| [[study-dashboard]] | Прогресс обучения (Dataview); поля SRS — opt-in |

---

## Карта навигации

```
                    ┌──────────────────┐
                    │    Home.md       │
                    │  (этот файл)     │
                    └────────┬─────────┘
                             │
      ┌──────────────────────┼──────────────────────┐
      │                      │                      │
      ▼                      ▼                      ▼
┌───────────┐      ┌──────────────┐       ┌──────────────┐
│ 900-system│      │  5 зон знаний │       │ 800-resources│
│  /_MOCs/  │      │  (контент)   │       │ (справочники)│
├───────────┤      └──────────────┘       └──────────────┘
│21 карта   │
│навигации  │
├───────────┤      Каждая область:
│ _views/   │      ├── *-overview.md (вход)
│31 точка   │      └── *-moc.md     (карта)
│входа      │
└───────────┘
```

---

*Последнее обновление: 2026-02-14*
