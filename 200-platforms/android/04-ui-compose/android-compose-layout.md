---
title: "Compose Layout: собственный замер, интринсики и Modifier.Node"
created: 2026-07-25
modified: 2026-07-26
type: deep-dive
status: published
area: android
cs-foundations: [tree-traversal, constraint-propagation, single-pass-algorithms, memoization]
tags:
  - topic/android
  - topic/compose
  - type/deep-dive
  - level/advanced
related:
  - "[[android-compose]]"
  - "[[android-compose-side-effects]]"
  - "[[android-compose-internals]]"
  - "[[android-view-rendering-pipeline]]"
prerequisites:
  - "[[android-compose]]"
  - "[[android-compose-side-effects]]"
reading_time: 26
difficulty: 8
---

# Compose Layout: собственный замер, интринсики и Modifier.Node

## TL;DR

Compose измеряет дерево за **один проход**: родитель спускает вниз `Constraints`, ребёнок возвращает наверх свой размер, родитель расставляет детей. Ребёнка нельзя измерить дважды — это не соглашение, а контракт рантайма, и именно он убирает экспоненциальную стоимость вложенных `RelativeLayout` из View System. Когда стандартных `Row`/`Column`/`Box` не хватает, пишется свой `Layout` с `MeasurePolicy`. Когда не хватает стандартных модификаторов — свой `Modifier.Node`, который, в отличие от старого `composed { }`, не выделяет объекты на каждую рекомпозицию.

---

## Зачем это нужно (проблема → решение)

> **Проблема.** Нужен ряд чипов, переносящийся на новую строку. `Row` не переносит. `FlowRow` появился позже и не всегда подходит по поведению. Наивная попытка — измерить детей, посчитать ширину, потом решить, — упирается в контракт: **измерить ребёнка второй раз нельзя**, будет исключение. А если обернуть каждый чип в `SubcomposeLayout`, чтобы «сначала посмотреть», производительность рухнет.

**Решение** — понять, что `Constraints` спускаются вниз, а размер поднимается вверх, и что решение о переносе принимается **в момент единственного измерения**, а не после. Это меняет способ думать о вёрстке: не «посчитаю и разложу», а «разложу по мере измерения».

---

## Теоретические основы

> **Layout как обход дерева с распространением ограничений.** Формально фаза Layout — обход дерева `LayoutNode` сверху вниз с передачей ограничений (constraint propagation) и снизу вверх с возвратом размеров. Compose гарантирует, что каждый узел измеряется **ровно один раз** за проход, что даёт сложность O(n) по числу узлов.

### Почему single-pass — это принципиально

| | View System | Compose |
|---|---|---|
| Число проходов измерения | `onMeasure` может вызываться многократно | Ровно один вызов `measure` на ребёнка |
| Стоимость вложенности | Двойной замер на каждом уровне → **O(2ⁿ)** при n уровнях | O(n) |
| Известное следствие | «Не вкладывайте `RelativeLayout` друг в друга» | Ограничения нет |
| Как получить второй проход | По умолчанию | Только явно: интринсики или `SubcomposeLayout` |

Проблема View System известна как **double taxation**: `RelativeLayout` и `LinearLayout` с весами измеряют детей дважды, и при вложенности стоимость удваивается на каждом уровне. Compose закрывает эту дыру контрактом, а не советом в документации.

### Три фазы и что их разделяет

```
COMPOSITION  ── что показывать ──► дерево LayoutNode
     │
LAYOUT       ── где и какого размера ──► measure (вниз Constraints, вверх размер)
     │                                    placement (расстановка)
     │
DRAWING      ── как выглядит ──► отрисовка на Canvas
```

Ценность разделения практическая: изменение, затрагивающее только позицию, **не запускает композицию**. Отсюда правило отложенного чтения состояния — см. [[android-compose-performance]].

### Constraints: четыре числа

```kotlin
class Constraints(
    val minWidth: Int, val maxWidth: Int,
    val minHeight: Int, val maxHeight: Int
)
```

| Форма | Что означает | Кто спускает |
|---|---|---|
| `min == max` | Точный размер, выбора нет | `Modifier.size(100.dp)` |
| `min = 0, max = N` | «Не больше N, дальше сам» | `Column` для ширины |
| `max = Infinity` | Неограниченно | Скроллящийся контейнер по оси скролла |

> ⚠️ Ребёнок **обязан** вернуть размер внутри полученных `Constraints`. `Modifier.requiredSize()` существует именно чтобы нарушить это осознанно: он подменяет ограничения и позволяет ребёнку выйти за границы родителя.

---

## Свой Layout: MeasurePolicy

Минимальная форма:

```kotlin
@Composable
fun MyColumn(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Layout(content = content, modifier = modifier) { measurables, constraints ->
        // 1) ИЗМЕРИТЬ — ровно один раз на каждого ребёнка
        val placeables = measurables.map { it.measure(constraints) }

        // 2) ОБЪЯВИТЬ свой размер (внутри constraints!)
        val height = placeables.sumOf { it.height }
            .coerceIn(constraints.minHeight, constraints.maxHeight)
        val width = (placeables.maxOfOrNull { it.width } ?: 0)
            .coerceIn(constraints.minWidth, constraints.maxWidth)

        layout(width, height) {
            // 3) РАССТАВИТЬ — эта лямбда вызывается в фазе placement,
            //    отдельно от измерения; она дешевле и может выполняться чаще
            var y = 0
            placeables.forEach { p ->
                p.placeRelative(x = 0, y = y)   // Relative учитывает RTL
                y += p.height
            }
        }
    }
}
```

Три шага всегда одни и те же: **измерить → объявить размер → расставить**. `measurables` — ещё не измеренные дети; `Placeable` — уже измеренный, с известным размером.

### FlowRow своими руками: решение по ходу измерения

```kotlin
@Composable
fun ChipFlow(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Layout(content, modifier) { measurables, constraints ->
        // ПОЧЕМУ copy(minWidth = 0): ребёнок не обязан быть шириной с родителя,
        // иначе каждый чип растянется на всю строку
        val childConstraints = constraints.copy(minWidth = 0)

        val rows = mutableListOf<MutableList<Placeable>>()
        var row = mutableListOf<Placeable>()
        var rowWidth = 0

        measurables.forEach { m ->
            val p = m.measure(childConstraints)   // единственный замер
            // решение о переносе принимается ЗДЕСЬ, в момент измерения,
            // а не после подсчёта — второго прохода не будет
            if (rowWidth + p.width > constraints.maxWidth && row.isNotEmpty()) {
                rows += row; row = mutableListOf(); rowWidth = 0
            }
            row += p; rowWidth += p.width
        }
        if (row.isNotEmpty()) rows += row

        val height = rows.sumOf { r -> r.maxOf { it.height } }
            .coerceIn(constraints.minHeight, constraints.maxHeight)

        layout(constraints.maxWidth, height) {
            var y = 0
            rows.forEach { r ->
                var x = 0
                r.forEach { p -> p.placeRelative(x, y); x += p.width }
                y += r.maxOf { it.height }
            }
        }
    }
}
```

Обратите внимание: никакого «сначала посчитаю, потом решу». Структура строк формируется **в том же цикле**, что и измерение.

---

## ParentData: как ребёнок разговаривает с родителем

`Modifier.weight(1f)` и `Modifier.align(Alignment.CenterVertically)` выглядят как обычные модификаторы, но ведут себя странно: они существуют **только внутри** `Row`/`Column`/`Box` (это скоуп-функции `RowScope`, `ColumnScope`) и, в отличие от `padding` или `background`, ничего сами не делают. Причина в том, что это не модификаторы поведения, а **канал передачи данных вверх по одному уровню**.

Измерение идёт сверху вниз: родитель даёт `Constraints`, ребёнок возвращает размер. Обратного канала нет — ребёнок не может сказать «я хочу треть свободного места», потому что «свободное место» знает только родитель. `ParentDataModifier` — это и есть обратный канал: ребёнок вешает на себя произвольный объект, а родитель читает его через `Measurable.parentData` **до** того, как вызвал `measure()`.

```kotlin
// 1) Данные, которые ребёнок передаёт наверх
private data class WeightData(val weight: Float)

// 2) Модификатор кладёт их в parentData. modifyParentData вызывается
//    в фазе измерения, до измерения самого ребёнка.
private class WeightModifier(val weight: Float) : ParentDataModifier {
    override fun Density.modifyParentData(parentData: Any?) = WeightData(weight)
}

// 3) Скоуп — чтобы .myWeight() был доступен только внутри своего Layout
@LayoutScopeMarker
interface MyRowScope {
    fun Modifier.myWeight(weight: Float): Modifier = this.then(WeightModifier(weight))
}
private object MyRowScopeInstance : MyRowScope

@Composable
fun MyRow(modifier: Modifier = Modifier, content: @Composable MyRowScope.() -> Unit) {
    Layout(content = { MyRowScopeInstance.content() }, modifier = modifier) { measurables, constraints ->
        // Читаем parentData ДО измерения — вот ради чего всё затевалось
        val weights = measurables.map { (it.parentData as? WeightData)?.weight ?: 0f }

        // Сначала невзвешенные — они забирают, сколько хотят
        val plain = measurables.mapIndexed { i, m ->
            if (weights[i] == 0f) m.measure(constraints.copy(minWidth = 0)) else null
        }
        val used = plain.filterNotNull().sumOf { it.width }

        // Остаток делим пропорционально весам и задаём ФИКСИРОВАННУЮ ширину
        val remaining = (constraints.maxWidth - used).coerceAtLeast(0)
        val totalWeight = weights.sum()
        val placeables = measurables.mapIndexed { i, m ->
            plain[i] ?: run {
                val w = (remaining * weights[i] / totalWeight).toInt()
                m.measure(constraints.copy(minWidth = w, maxWidth = w))
            }
        }

        layout(constraints.maxWidth, placeables.maxOf { it.height }) {
            var x = 0
            placeables.forEach { p -> p.placeRelative(x, 0); x += p.width }
        }
    }
}
```

Отсюда сразу следуют две вещи, которые обычно узнают эмпирически:

**Почему `weight` работает только на прямом ребёнке.** `parentData` читает тот `Layout`, который непосредственно измеряет `Measurable`. Обернули элемент в `Box` — вес прочитает `Box`, а не `Row`, и потеряет его. Это не баг, это ровно один уровень по определению.

**Почему `weight(1f)` ломает `LazyColumn` внутри `Row` с `IntrinsicSize`.** Взвешенный ребёнок получает фиксированные constraints, а интринсики требуют опросить его до измерения — у ленивых списков интринсиков нет, потому что они не знают своего содержимого целиком.

`@LayoutScopeMarker` — часть контракта, а не украшение: он запрещает неявно обращаться к внешнему скоупу, так что `Modifier.weight()` из `Row` физически нельзя применить внутри вложенного `Column`.

---

## Интринсики: легальный второй проход

Иногда размер родителя зависит от детей так, что одного прохода не хватает: «сделай оба столбца высотой с самый высокий». Для этого есть **интринсики** — запрос «какой была бы твоя высота при такой ширине» без фактического измерения.

```kotlin
Row(Modifier.height(IntrinsicSize.Min)) {
    Text("Слева", Modifier.weight(1f))
    // разделитель растянется ровно на высоту самого высокого соседа
    Divider(Modifier.fillMaxHeight().width(1.dp))
    Text("Справа", Modifier.weight(1f))
}
```

| | `IntrinsicSize.Min` | `IntrinsicSize.Max` |
|---|---|---|
| Смысл | Минимум, при котором контент ещё корректен | Размер, при котором контент не переносится |
| Пример для текста | Ширина самого длинного слова | Ширина текста в одну строку |

**Цена.** Интринсики — это дополнительный проход по поддереву: сначала опрос интринсиков, потом реальное измерение. На листе или мелком поддереве это незаметно; внутри элемента `LazyColumn`, который переизмеряется на каждом кадре скролла, — уже нет. В своём `Layout` интринсики нужно реализовать явно, переопределив `minIntrinsicHeight` и соседей, иначе будет брошено исключение.

---

## Modifier.Node: модификаторы, которые не мусорят

Модификаторы — это не «свойства», а цепочка узлов, обрабатываемая справа налево при измерении и слева направо при отрисовке. Порядок поэтому значим (см. `.contentShape` в [[ios-swiftui]] для той же логики в SwiftUI).

Своя реализация раньше писалась через `composed { }`, и это было дорого: composed-модификатор участвует в композиции, аллоцирует объекты и мешает пропуску. Современный путь — **`Modifier.Node`**:

```kotlin
// 1) Узел — носитель состояния и поведения. Живёт, пока модификатор применён,
//    и переиспользуется между рекомпозициями.
private class PaddingNode(var padding: Dp) : LayoutModifierNode, Modifier.Node() {
    override fun MeasureScope.measure(
        measurable: Measurable,
        constraints: Constraints
    ): MeasureResult {
        val px = padding.roundToPx()
        // ПОЧЕМУ offset(-2*px): ребёнку остаётся меньше места на паддинги
        val placeable = measurable.measure(constraints.offset(-2 * px, -2 * px))
        return layout(placeable.width + 2 * px, placeable.height + 2 * px) {
            placeable.place(px, px)
        }
    }
}

// 2) Element — лёгкое ЗНАЧЕНИЕ (data class), которое Compose сравнивает,
//    чтобы понять, нужно ли обновлять узел
private data class PaddingElement(val padding: Dp) : ModifierNodeElement<PaddingNode>() {
    override fun create() = PaddingNode(padding)
    override fun update(node: PaddingNode) { node.padding = padding }  // без пересоздания
}

fun Modifier.myPadding(padding: Dp) = this then PaddingElement(padding)
```

Разделение на Element и Node — это ровно разделение **значения и состояния**: Element дёшево создать и сравнить, Node живёт долго и переиспользуется. Отсюда выигрыш: смена параметра модификатора не пересоздаёт узел, а обновляет его поле через `update`.

| Роль | Интерфейс узла |
|---|---|
| Влиять на измерение | `LayoutModifierNode` |
| Рисовать | `DrawModifierNode` |
| Обрабатывать ввод | `PointerInputModifierNode` |
| Отдавать семантику тестам и a11y | `SemanticsModifierNode` |
| Знать о своём размере/позиции | `LayoutAwareModifierNode` |

> Узел может реализовывать несколько интерфейсов сразу — это дешевле, чем цепочка из нескольких модификаторов.

---

## Дерево решений

```
Стандартных Row/Column/Box не хватает?
│
├─ Нужно изменить ПОВЕДЕНИЕ одного ребёнка (отступ, размер, отрисовка)?
│     └─► свой Modifier.Node (НЕ composed { })
│
├─ Нужно расставить НЕСКОЛЬКО детей по своей логике?
│     ├─ Логика решается в момент измерения?      ─► Layout + MeasurePolicy
│     └─ Размер родителя зависит от детей?         ─► + интринсики
│
└─ Нужно знать РЕЗУЛЬТАТ измерения одних детей,
   чтобы решить, каких детей вообще создавать?
      └─► SubcomposeLayout — дорого, см. [[android-compose-lazy-layout]]
```

---

## Типичные ошибки

| Ошибка | Последствие | Как правильно |
|---|---|---|
| Измерить ребёнка дважды | Исключение в рантайме | Принимать решение в момент единственного замера |
| Вернуть размер вне `Constraints` | Обрезка или неверная раскладка | `coerceIn(constraints.min…, constraints.max…)` |
| Передать детям `constraints` без `copy(minWidth = 0)` | Каждый ребёнок растянут на всю ширину | Ослабить минимумы для детей |
| `place` вместо `placeRelative` | Ломается RTL | `placeRelative`, если нет причин иначе |
| Интринсики внутри элемента `LazyColumn` | Лишний проход на каждый кадр скролла | Убрать или зафиксировать размер явно |
| Свой модификатор через `composed { }` | Аллокации на каждую рекомпозицию, мешает пропуску | `ModifierNodeElement` + `Modifier.Node` |
| Тяжёлые вычисления в лямбде `layout { }` | Выполняются в фазе placement, чаще чем кажется | Вынести в фазу измерения |

---

## Проверь себя

> [!question]- Почему в Compose нельзя измерить ребёнка дважды, и что этот запрет покупает?
> Запрет — контракт рантайма, а не соглашение. Он гарантирует, что фаза измерения обходит дерево за O(n). В View System `RelativeLayout` и взвешенный `LinearLayout` измеряют детей дважды, и при вложенности стоимость удваивается на каждом уровне — O(2ⁿ), явление известно как double taxation. Именно поэтому в мире View была рекомендация «не вкладывайте RelativeLayout друг в друга», а в Compose такой рекомендации нет. Плата за это — необходимость принимать решения о раскладке в момент единственного измерения, а не после него.

> [!question]- Как реализовать перенос на новую строку, если второго прохода нет?
> Решение о переносе принимается внутри цикла измерения: измеряем очередного ребёнка, сразу проверяем, помещается ли он в текущую строку по `constraints.maxWidth`, и при необходимости начинаем новую строку. Структура строк собирается тем же проходом, что и измерение. Важная деталь — детям спускается `constraints.copy(minWidth = 0)`, иначе каждый растянется на всю доступную ширину и в строке всегда будет по одному элементу.

> [!question]- Что даёт разделение `ModifierNodeElement` и `Modifier.Node`?
> Разделение значения и состояния. Element — лёгкий `data class`, который Compose дёшево создаёт и сравнивает при каждой рекомпозиции. Node — долгоживущий объект с состоянием, переиспользуемый между рекомпозициями. Когда параметр модификатора меняется, Compose не пересоздаёт узел, а вызывает `update(node)` и правит поле. Старый путь через `composed { }` этого не умел: он участвовал в композиции, аллоцировал объекты на каждую рекомпозицию и мешал пропуску.

> [!question]- Когда интринсики оправданы, а когда становятся проблемой?
> Оправданы, когда размер родителя честно зависит от детей — например, разделитель высотой с самого высокого соседа через `Modifier.height(IntrinsicSize.Min)`. Проблемой становятся из-за цены: интринсик — это дополнительный проход по поддереву перед реальным измерением. На листе он незаметен, внутри элемента `LazyColumn`, переизмеряемого на каждом кадре скролла, — заметен сразу.

---

## Ключевые карточки

Три шага MeasurePolicy?
?
1) Измерить: measurables.map { it.measure(constraints) } — ровно один раз на ребёнка. 2) Объявить свой размер внутри полученных Constraints. 3) В лямбде layout(w, h) расставить: placeable.placeRelative(x, y). Лямбда расстановки выполняется в отдельной фазе placement и вызывается чаще, чем измерение.

Что такое double taxation и как Compose его устраняет?
?
Двойной замер детей на каждом уровне вложенности (RelativeLayout, взвешенный LinearLayout) даёт O(2ⁿ) по глубине. Compose запрещает измерять ребёнка дважды на уровне контракта рантайма → O(n). Плата: решение о раскладке принимается в момент единственного измерения. Легальный второй проход есть, но только явный — интринсики и SubcomposeLayout.

Modifier.Node vs composed { }?
?
composed { } участвует в композиции и аллоцирует объекты при каждой рекомпозиции, мешая пропуску. Modifier.Node разводит лёгкий Element (data class, дёшево сравнивается) и долгоживущий Node (состояние, переиспользуется). Смена параметра вызывает update(node), а не пересоздание. Для нового кода — только Node.

Что означает Constraints с min == max?
?
Точный размер: у ребёнка нет выбора, он обязан вернуть ровно этот размер. Так работает Modifier.size(100.dp). min = 0, max = N — «не больше N, дальше решай сам». max = Infinity — неограниченно, типично для оси скролла. Вернуть размер вне Constraints нельзя; осознанно нарушить это позволяет Modifier.requiredSize().

---

## Куда дальше

| Направление | Материал | Зачем |
|---|---|---|
| Предыдущая ступень | [[android-compose-side-effects]] | Эффекты и чистота композиции |
| Следующая ступень | [[android-compose-lazy-layout]] | SubcomposeLayout, ленивые списки, prefetch |
| Производительность | [[android-compose-performance]] | Отложенное чтение состояния, стабильность, пропуск |
| Механика | [[android-compose-internals]] | Slot Table, LayoutNode, три фазы изнутри |
| Сравнение | [[android-view-rendering-pipeline]] | Как то же самое устроено в View System |
