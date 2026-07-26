---
title: "Версии: единый источник правды"
created: 2026-07-25
modified: 2026-07-26
type: meta
status: published
area: system
tags:
  - type/meta
  - navigation
---

# Версии: единый источник правды

> **Зачем этот файл.** До 2026-07 версии зашивались в прозу каждого материала по отдельности. База начала противоречить сама себе: `compose-bom` одновременно объявлялся как `2024.01.00`, `2024.10.01`, `2024.12.01` и `2026.01.01` — четыре поколения в одном репозитории. Читатель не может понять, какая цифра актуальна, и перестаёт доверять всем остальным.

## Правило

**Версия — это не знание, а состояние мира на дату.** Поэтому:

1. **В прозе материалов версий быть не должно.** Если объяснение работает только при конкретной версии — это признак, что объясняется не механизм, а release note.
2. **В примерах кода версия допустима**, но обязана быть либо (а) из таблицы ниже, либо (б) явно исторической с пометкой — «так было в X», когда именно это и есть предмет разговора.
3. **Не переписывай числа по памяти.** Каждая строка ниже проверяется по официальному источнику из колонки «Где смотреть», и рядом ставится дата проверки.
4. **Материал не обязан быть свежим — он обязан быть честным.** Устаревшая цифра с датой проверки лучше свежей на вид цифры без неё.

## Таблица

| Что | Значение | Проверено | Где смотреть (канон) |
|---|---|---|---|
| Compose BOM | `2026.06.00` | 2026-07-25 | [BOM ↔ версии библиотек](https://developer.android.com/develop/ui/compose/bom/bom-mapping) |
| Kotlin | смотреть по ссылке | — | [Kotlin releases](https://kotlinlang.org/docs/releases.html) |
| Android Gradle Plugin | смотреть по ссылке | — | [AGP release notes](https://developer.android.com/build/releases/gradle-plugin) |
| Gradle | смотреть по ссылке | — | [Gradle releases](https://gradle.org/releases/) |
| `compileSdk` / `targetSdk` | смотреть по ссылке | — | [Уровни API и требования Play](https://developer.android.com/google/play/requirements/target-sdk) |
| Room | смотреть по ссылке | — | [Room releases](https://developer.android.com/jetpack/androidx/releases/room) |
| Navigation (2.x) | смотреть по ссылке | — | [Navigation releases](https://developer.android.com/jetpack/androidx/releases/navigation) |
| Navigation 3 | артефакты `androidx.navigation3:navigation3-runtime` и `navigation3-ui` | 2026-07-25 | [Navigation 3 releases](https://developer.android.com/jetpack/androidx/releases/navigation3) |
| Swift / Xcode | смотреть по ссылке | — | [Swift releases](https://swift.org/download/) · [Xcode release notes](https://developer.apple.com/documentation/xcode-release-notes) |
| Ktor | смотреть по ссылке | — | [Ktor releases](https://ktor.io/docs/releases.html) |
| Compose Multiplatform | смотреть по ссылке | — | [CMP releases](https://github.com/JetBrains/compose-multiplatform/releases) · [совместимость с Kotlin](https://kotlinlang.org/docs/multiplatform/compose-compatibility-and-versioning.html) |
| NDK / AGP для 16 KB page size | AGP ≥ 8.5.1, NDK ≥ r28 | 2026-07-26 | [Support 16 KB page sizes](https://developer.android.com/guide/practices/page-sizes) |

> Строки со «смотреть по ссылке» — это не пробел, а осознанный выбор: у этих зависимостей релизный темп такой, что зашитое сюда число протухнет быстрее, чем кто-нибудь его прочитает. Канон — страница релизов, а не эта таблица.

## Статусы, а не версии

Статус фичи (Experimental → Beta → Stable) живёт годами и потому пригоден для прозы — в отличие от номера версии. Держим здесь то, что перепроверено, чтобы материалы ссылались, а не дублировали:

| Фича | Статус | Проверено |
|---|---|---|
| Compose Multiplatform iOS | ✅ Stable (с CMP 1.8.0, май 2025) | 2026-07-26 |
| Compose Multiplatform Web | 🧪 Beta (с CMP 1.9.0, сентябрь 2025) | 2026-07-26 |
| `expect`/`actual` classes | 🧪 Beta, нужен `-Xexpect-actual-classes` | 2026-07-26 |
| Swift Export | 🆕 Experimental | 2026-07-26 |
| Context parameters | ✅ Stable (Kotlin 2.4) | 2026-07-26 |
| Power-assert | ✅ Stable (Kotlin 2.2) | 2026-07-26 |
| `flatMapLatest` / `transformLatest` | 🧪 `@ExperimentalCoroutinesApi` | 2026-07-26 |
| Strong skipping (Compose) | ✅ по умолчанию с Kotlin 2.0.20 | 2026-07-25 |
| Navigation 3 | ✅ Stable (ноябрь 2025) | 2026-07-25 |

## Артефакты, в которых легко ошибиться

| Неверно | Верно | Почему |
|---|---|---|
| `androidx.navigation3:navigation3` | `androidx.navigation3:navigation3-runtime`, `androidx.navigation3:navigation3-ui` | Единого артефакта `navigation3` не существует — библиотека сразу вышла разделённой на runtime и UI |
| `composeCompiler { enableStrongSkipping = true }` | `composeCompiler { featureFlags.add(ComposeFeatureFlag.StrongSkipping) }` | Флаг удалён; strong skipping включён по умолчанию с Kotlin 2.0.20 |
| `$ANDROID_HOME/tools/proguard/` | правила отдаёт сам AGP через `getDefaultProguardFile(...)` | Каталог исчез вместе со старым SDK Tools |

## Как чинить материал, в котором зашита версия

1. Спросить: механизм зависит от версии — или это просто фон? Если фон — убрать число совсем.
2. Если зависит — оставить, но подписать: «на момент X» либо сослаться сюда.
3. Историческую цифру не удалять, а помечать исторической: «до AGP 8.0 поведение было таким».
