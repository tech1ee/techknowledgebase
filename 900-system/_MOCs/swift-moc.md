---
title: "Swift MOC"
created: 2026-07-26
modified: 2026-07-26
type: moc
tags:
  - topic/swift
  - topic/ios
  - type/moc
  - navigation
---

# Swift MOC

> Язык Apple — от синтаксиса до ABI. Зона про язык; платформа живёт в [[ios-moc]].

---

## Граница зоны

Если утверждение остаётся верным для Swift на Linux и в скрипте командной строки — оно здесь. Если ломается без UIKit, симулятора или подписи бинарника — оно в [[ios-moc]]. Полная таблица разделения труда, включая то, почему конкурентность и ARC сознательно не дублируются, — в [[swift-overview]].

---

## Путь обучения

```
1. [[swift-overview]]              — карта языка, мостик из Kotlin
        ↓
2. [[swift-basics]]                — синтаксис, опционалы, строки, числа
        ↓
3. [[swift-value-semantics]]       — struct vs class, CoW, mutating, ~Copyable
        ↓                            ← водораздел с Kotlin, пропускать нельзя
4. [[swift-type-system]]           — овеществление, some/any, нет вариантности
        ↓
5. [[swift-protocols]]             — POP, associatedtype, условные соответствия
        ↓
6. [[swift-enums-pattern-matching]] — тип-сумма, indirect, паттерны
        ↓
7. [[swift-error-handling]]        — throws, typed throws, defer
        ↓
8. [[swift-functional]]            — замыкания, захват, key paths
        ↓
9. [[swift-collections]]           — Sequence/Collection, слайсы, lazy
        ↓
10. [[swift-runtime-dispatch]]     — во что это компилируется и сколько стоит
        ↓
11. [[swift-property-wrappers]] → [[swift-result-builders]] → [[swift-macros]]
        ↓                            ← три уровня метапрограммирования
12. [[swift-api-design]]           — именование, ABI, library evolution
```

Короткий маршрут для тех, кто пришёл из Kotlin: пункты 3, 4, 6 закрывают большую часть недоразумений. Третий обязателен — без него остальное читается как набор произвольных правил.

---

## По темам

### Основание

| Материал | О чём |
|---|---|
| [[swift-overview]] | три перелома в истории языка; что переносится из Kotlin дословно, а что обманывает |
| [[swift-basics]] | четыре места, где интуиция Kotlin даёт неверные предсказания |
| [[swift-value-semantics]] | раскладка структур, copy-on-write, закон исключительности, владение |

### Система типов

| Материал | О чём |
|---|---|
| [[swift-type-system]] | почему Kotlin нужен `reified`, а Swift нет; `some` против `any`; отсутствие вариантности |
| [[swift-protocols]] | ловушка «требование против члена extension'а»; условные и retroactive соответствия |
| [[swift-enums-pattern-matching]] | тип-сумма, оптимизация тега, `indirect`, шесть форм паттернов |
| [[swift-error-handling]] | `throws` как второй канал возврата; четыре вида ошибок; typed throws |

### Практика

| Материал | О чём |
|---|---|
| [[swift-functional]] | захват переменной, `@escaping`, отсутствие нелокального возврата, key paths |
| [[swift-collections]] | иерархия из четырёх протоколов; индексы слайса; случайный порядок обхода словаря |
| [[swift-api-design]] | правила именования; ABI против module stability; `@frozen` и `@inlinable` как обещания |

### Метапрограммирование

| Материал | О чём |
|---|---|
| [[swift-property-wrappers]] | это `by` из Kotlin; развёртка, `projectedValue`, почему `@State` работает в структуре |
| [[swift-result-builders]] | преобразование блока, а не выполнение; тип как отпечаток структуры дерева |
| [[swift-macros]] | позиция между KSP и плагином компилятора; аддитивность и песочница |

### Под капотом

| Материал | О чём |
|---|---|
| [[swift-runtime-dispatch]] | четыре вида диспетчеризации; таблица «где объявлен → как вызывается»; цена абстракции |

---

## Соседние зоны

| Куда | Зачем |
|---|---|
| [[ios-moc]] | платформа: UIKit, SwiftUI, ARC на практике, конкурентность, сборка и подпись |
| [[cross-languages]] | Swift против Kotlin на уровне парадигмы: почему языки разошлись |
| [[kotlin-moc]] | второй язык; читать параллельно полезнее, чем по отдельности |
| [[kmp-moc]] | что происходит, когда Kotlin-код нужно вызвать из Swift |
| [[cross-platform-moc]] | сравнение платформ по темам: память, жизненный цикл, UI, сборка |

---

## Что сознательно не здесь

| Тема | Где живёт | Почему |
|---|---|---|
| `async`/`await`, акторы, `Sendable` | [[ios-async-await]], [[ios-concurrency-mistakes]] | разобрано подробно; дублировать нечего |
| ARC, циклы удержания, `weak`/`unowned` | [[ios-process-memory]] | ARC — рантайм платформы |
| `@State`, `@Binding` как контракт SwiftUI | [[ios-state-management]] | свойство фреймворка, не языка |
| Мост в Objective-C, `@objc` | [[ios-swift-objc-interop]] | межплатформенный шов |
| Экспорт Kotlin в Swift, SKIE | [[kmp-ios-deep-dive]] | зона KMP |

---

*Создано 2026-07-26 вместе с зоной `200-platforms/swift/`.*
