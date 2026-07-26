---
title: "Отмена корутин: кооперативность, CancellationException, очистка ресурсов"
created: 2026-07-26
modified: 2026-07-26
type: deep-dive
status: published
cs-foundations: [cooperative-multitasking, exception-handling, resource-management, structured-concurrency]
tags:
  - topic/kotlin
  - topic/coroutines
  - type/deep-dive
  - level/advanced
related:
  - "[[kotlin-coroutines]]"
  - "[[kotlin-coroutines-internals]]"
  - "[[kotlin-flow]]"
  - "[[android-coroutines-mistakes]]"
prerequisites:
  - "[[kotlin-coroutines]]"
reading_time: 18
difficulty: 8
---

# Отмена корутин: кооперативность, CancellationException, очистка ресурсов

## TL;DR

Отмена в Kotlin **кооперативная**: `cancel()` не останавливает код, а лишь переводит `Job` в состояние «отменяется» и выставляет флаг. Реально корутина завершится только там, где кто-то этот флаг проверит — то есть в suspend-точке или явной проверке `ensureActive()`. Чисто вычислительный цикл без suspend-точек не отменяется вообще. Механизмом доставки служит `CancellationException` — **штатный сигнал управления, а не ошибка**: рантайм его не логирует и не считает падением, но перехватить и проглотить его случайным `catch (e: Exception)` очень легко, и это самый частый способ сломать structured concurrency. После отмены корутина не может ничего приостанавливать — для очистки нужен `withContext(NonCancellable)`.

---

## Зачем это нужно (проблема → решение)

Пользователь ушёл с экрана — запросы должны прекратиться. Сработал таймаут — работа должна остановиться. Упал один из параллельных запросов — остальные незачем продолжать. Во всех трёх случаях нужно **прервать выполняющийся код**, и это одна из самых опасных операций в конкурентном программировании.

История подсказывает почему. `Thread.stop()` в Java объявлен deprecated ещё в JDK 1.2: принудительное прерывание потока может оставить объект в наполовину изменённом состоянии, а разблокированные мониторы — с нарушенными инвариантами. Замена — `Thread.interrupt()`, который *просит* поток завершиться, проверяя флаг в блокирующих операциях.

Корутины наследуют ровно эту модель — и её ограничения. Kotlin не имеет способа «убить» выполняющийся код: он может только пометить работу как отменённую и рассчитывать, что код сам это заметит.

---

## Теоретические основы

> **Кооперативная многозадачность** — модель, в которой переключение управления происходит только в точках, добровольно объявленных самим выполняющимся кодом (yield points). Противоположность — вытесняющая (preemptive), где планировщик прерывает задачу в произвольный момент.

Корутины кооперативны и в планировании, и в отмене — это одно и то же свойство, увиденное с двух сторон. Точки приостановки, где корутина отдаёт поток другой работе, служат и точками проверки отмены.

> **Отмена как исключение.** Compose доставки: `CancellationException` — обычное исключение, распространяющееся по стеку и раскручивающее его. Это даёт бесплатно всю машинерию `try/finally` и `use {}` для освобождения ресурсов, но одновременно означает, что **любой перехватчик широких исключений ломает отмену**.

Отсюда специальная обработка в рантайме: `CancellationException`, вылетевший из корутины, не считается сбоем — он не отменяет родителя и не попадает в `CoroutineExceptionHandler`. Все прочие исключения в structured concurrency распространяются вверх и отменяют родителя.

---

## Механика: три состояния и флаг

`Job` живёт в конечном автомате, и `cancel()` вызывает переход, а не остановку:

```
  New ──start──▶ Active ──cancel()──▶ Cancelling ──дети завершились──▶ Cancelled
                    │                      ▲
                    └──работа кончилась────┘ (Completing → Completed)
```

Ключевое — состояние **Cancelling**. В нём:

- `isActive == false`, `isCancelled == true`, но `isCompleted` ещё `false`;
- код продолжает выполняться, если не проверяет флаг;
- **любая приостановка немедленно бросает `CancellationException`** — корутина в этом состоянии не может ждать;
- родитель ждёт, пока все дети действительно завершатся. Зависший ребёнок задерживает всё дерево.

```kotlin
val job = launch {
    repeat(1_000) { i ->
        println("работаю $i")          // ❌ suspend-точек нет
        Thread.sleep(50)               // блокировка, а не приостановка
    }
}
delay(100)
job.cancel()
job.join()      // повиснет: корутина не проверяет отмену и досчитает до 1000
```

### Где проверка происходит сама

Все suspend-функции из `kotlinx.coroutines` проверяют отмену **перед** началом работы и бросают `CancellationException`, если флаг выставлен: `delay`, `yield`, `withContext`, `join`, `await`, `Mutex.withLock`, приём из `Channel`, сбор `Flow`. Библиотеки, построенные на них корректно (Ktor, Retrofit с suspend, Room), наследуют это поведение.

Практический вывод: **корутина с сетевыми и дисковыми вызовами отменяется сама**. Проблема возникает только в чистом вычислении.

### Как проверять вручную

```kotlin
// вариант 1: ensureActive() — бросает CancellationException. Обычно то, что нужно
while (hasMoreWork()) {
    ensureActive()
    processChunk()
}

// вариант 2: isActive — не бросает, позволяет выйти самому
while (isActive && hasMoreWork()) {
    processChunk()
}

// вариант 3: yield() — проверяет отмену И отдаёт поток другим корутинам
for (item in hugeList) {
    yield()
    compute(item)
}
```

| Проверка | Бросает | Когда |
|---|---|---|
| `ensureActive()` | Да | По умолчанию: цикл должен прерваться, вызывающий узнает об отмене |
| `isActive` | Нет | Нужен свой выход с частичным результатом |
| `yield()` | Да | Долгий цикл монополизирует поток диспетчера |

> ⚠️ `isActive` в условии цикла — самый частый источник «тихой» отмены: цикл выходит, функция возвращает **неполный результат**, вызывающий считает его валидным. Если результат обязан быть полным — `ensureActive()`.

---

## Главная ошибка: проглоченный `CancellationException`

```kotlin
// ❌ отмена перестала работать
suspend fun load() {
    try {
        api.fetch()
    } catch (e: Exception) {          // CancellationException — тоже Exception
        log.error("ошибка загрузки", e)
        showError()
    }
}
```

Последствия хуже, чем кажется. Корутина отменена, но исключение поглощено — она продолжает выполнение как ни в чём не бывало. Пользователю показывается ошибка вместо тихого прерывания. `job.join()` в родителе ждёт дольше положенного. А если после `catch` идут ещё suspend-вызовы, они немедленно бросят `CancellationException` снова — уже из неожиданного места.

Три корректных способа:

```kotlin
// ✅ 1. перехватывать конкретное
try { api.fetch() } catch (e: IOException) { showError() }

// ✅ 2. пробросить отмену явно
try {
    api.fetch()
} catch (e: CancellationException) {
    throw e                            // сначала!
} catch (e: Exception) {
    showError()
}

// ✅ 3. currentCoroutineContext().ensureActive() в обработчике
try {
    api.fetch()
} catch (e: Exception) {
    currentCoroutineContext().ensureActive()   // если отменены — вылетит здесь
    showError()
}
```

Тот же изъян в `runCatching` — он ловит `Throwable` и потому проглатывает отмену. В suspend-коде его лучше не применять либо оборачивать проверкой.

---

## Очистка ресурсов

`try/finally` работает — исключение раскручивает стек штатно:

```kotlin
val file = openFile()
try {
    processStream(file)     // может быть отменено
} finally {
    file.close()            // выполнится
}
```

Ловушка: **в `finally` уже нельзя приостанавливаться**. Корутина в состоянии Cancelling, любая suspend-функция немедленно бросит `CancellationException`:

```kotlin
} finally {
    delay(100)                  // ❌ бросит сразу, до тела не дойдёт
    api.releaseLock(id)         // ❌ не выполнится
}
```

Решение — `NonCancellable`:

```kotlin
} finally {
    withContext(NonCancellable) {
        api.releaseLock(id)     // ✅ выполнится, несмотря на отмену
    }
}
```

> ⚠️ `NonCancellable` — **только для короткой очистки**. Родительский scope не может завершиться, пока блок выполняется: долгая работа внутри превращает корутину в зомби, которую невозможно остановить. Это единственный легальный сценарий использования — как исключение из structured concurrency, а не как способ «сделать корутину неотменяемой».

Для не-suspend ресурсов остаётся `use {}` — он основан на `try/finally` и с отменой работает корректно.

---

## Таймауты

```kotlin
withTimeout(5.seconds) { api.fetch() }        // бросает TimeoutCancellationException
withTimeoutOrNull(5.seconds) { api.fetch() }  // вернёт null
```

`TimeoutCancellationException` — подтип `CancellationException`, поэтому наследует всё поведение: не считается сбоем, не отменяет родителя, отменяет только свой блок.

Тонкость, стоящая продакшн-инцидентов:

```kotlin
// ❌ ресурс может утечь
withTimeout(1.seconds) {
    val conn = openConnection()      // успела открыться...
    conn.use { it.send(data) }       // ...а таймаут сработал между строками
}
```

Между возвратом `openConnection()` и входом в `use` есть окно, где отмена уже пришла, а `finally` ещё не установлен. Правильно — открывать ресурс **снаружи** таймаута либо использовать конструкции, гарантирующие атомарность захвата.

---

## Отмена и `Flow`

Сбор `Flow` отменяется вместе со своей корутиной, и все операторы это уважают. Два места, где нужна аккуратность:

```kotlin
// эмиссия из колбэка внешнего API
callbackFlow {
    val listener = Listener { trySend(it) }
    api.register(listener)
    awaitClose { api.unregister(listener) }    // ✅ обязателен: вызовется при отмене
}
```

Без `awaitClose` `callbackFlow` бросит ошибку при сборке — язык заставляет закрыть ресурс. Второе место — `flow { }` с блокирующим кодом внутри: он так же неотменяем, как обычный цикл, и требует `ensureActive()`.

---

## Дерево решений

```
Корутина не останавливается по cancel()?
├── Внутри чистое вычисление без suspend
│   ├── результат обязан быть полным -> ensureActive()
│   ├── нужен частичный результат    -> while (isActive)
│   └── цикл держит поток диспетчера -> yield()
├── Есть catch (e: Exception) / runCatching
│   └── пробросить CancellationException первым
└── Внутри блокирующий вызов (Thread.sleep, legacy I/O)
    └── withContext(Dispatchers.IO) + прерываемое API

Нужна очистка после отмены?
├── Не-suspend ресурс      -> try/finally или use {}
├── Suspend-очистка        -> withContext(NonCancellable) { }
└── Очистка долгая (>~100мс) -> вынести из scope: он не сможет завершиться
```

---

## Типичные ошибки

| Ошибка | Что происходит | Как правильно |
|---|---|---|
| `catch (e: Exception)` вокруг suspend | Отмена проглочена, корутина живёт дальше | Пробросить `CancellationException` первым |
| `runCatching` в suspend-коде | То же, ловит `Throwable` | Конкретные типы или `ensureActive()` после |
| Вычислительный цикл без проверок | `cancel()` ничего не делает | `ensureActive()` / `yield()` |
| Suspend-вызов в `finally` | Немедленный `CancellationException`, очистки нет | `withContext(NonCancellable)` |
| `NonCancellable` вокруг долгой работы | Зомби-корутина, scope не завершается | Только короткая очистка |
| `isActive` там, где нужен полный результат | Тихо возвращается неполный ответ | `ensureActive()` |
| `Thread.sleep` вместо `delay` | Не suspend-точка: и не отменяется, и держит поток | `delay` |
| Захват ресурса внутри `withTimeout` | Утечка в окне между захватом и `use` | Захватывать снаружи таймаута |
| Логирование `CancellationException` как ошибки | Шум в мониторинге, ложные алерты | Фильтровать по типу |

---

## Связи

- [[kotlin-coroutines]] — Job, scope, structured concurrency
- [[kotlin-coroutines-internals]] — state machine `Job` и CPS изнутри
- [[kotlin-flow]] — отмена сбора и `callbackFlow`
- [[android-coroutines-mistakes]] — те же ошибки в контексте Android
- [[android-flow-guide]] — `WhileSubscribed` как отмена по числу подписчиков
- [[error-handling]] — исключение как канал управления, а не только ошибки
- [[processes-threads-fundamentals]] — `Thread.stop()` и почему от него отказались

---

## Источники

- [Cancellation in Kotlin Coroutines — kt.academy (Marcin Moskała)](https://kt.academy/article/cc-cancellation) — самый полный разбор
- [Cancellation in coroutines — Florina Muntenescu, Android Developers](https://medium.com/androiddevelopers/cancellation-in-coroutines-aa6b90163629) — официальная позиция команды Android
- [Things every Kotlin developer should know about coroutines. Part 5: Cancellation — Max Kim](https://maxkim.eu/things-every-kotlin-developer-should-know-about-coroutines-part-5-cancellation)
- [Why Your Coroutines Won't Stop: Mastering Cooperative Cancellation — Rodrigo Kirch](https://medium.com/@rodrigokirch/why-your-coroutines-wont-stop-mastering-cooperative-cancellation-15a19c9b412e)
- **Moskała, M. "Kotlin Coroutines: Deep Dive"** — главы про отмену и обработку исключений
- [kotlinx.coroutines — Cancellation and timeouts](https://kotlinlang.org/docs/cancellation-and-timeouts.html)

---

*Проверено: 2026-07-26*

---

## Проверь себя

> [!question]- `job.cancel()` вызван, но корутина продолжает считать. Она сломана?
> Нет, она ведёт себя ровно так, как задумано. Отмена **кооперативная**: `cancel()` переводит `Job` в состояние Cancelling и выставляет `isActive = false`, но не имеет способа прервать выполняющийся код. Завершение произойдёт только там, где флаг кто-то проверит — в suspend-функции из `kotlinx.coroutines` (все они проверяют перед началом работы) или в явной проверке. Чистый вычислительный цикл таких точек не содержит, поэтому досчитает до конца. Причина решения историческая: `Thread.stop()` в Java умел прерывать принудительно и был объявлен deprecated в JDK 1.2 — принудительное прерывание оставляет объекты в наполовину изменённом состоянии с нарушенными инвариантами. Лечится добавлением `ensureActive()`, `yield()` или условия `isActive` в цикл.

> [!question]- Почему `catch (e: Exception)` вокруг suspend-вызова ломает structured concurrency?
> `CancellationException` наследуется от `Exception`, поэтому широкий catch его перехватывает — и отмена, доставляемая как исключение, просто исчезает. Дальше плохо всё: корутина продолжает выполняться, хотя её отменили; пользователю показывается ошибка там, где должно было быть тихое прерывание; `job.join()` в родителе висит дольше положенного; а следующий suspend-вызов после `catch` бросит `CancellationException` заново, уже из неожиданного места. Правильно: ловить конкретные типы (`IOException`), либо пробрасывать `catch (e: CancellationException) { throw e }` **первым** блоком, либо вызывать `currentCoroutineContext().ensureActive()` в начале обработчика. Та же проблема у `runCatching` — он ловит `Throwable`.

> [!question]- Почему `delay(100)` в блоке `finally` не выполнится, и что делать, если очистка требует suspend-вызова?
> Потому что корутина уже находится в состоянии **Cancelling**, а в нём любая попытка приостановиться немедленно бросает `CancellationException` — до тела функции управление не дойдёт. Это защита: иначе отменённая корутина могла бы ждать бесконечно и никогда не завершиться, задерживая весь родительский scope. Для суспенд-очистки существует `withContext(NonCancellable) { … }` — контекст с некэнселируемым `Job`, внутри которого приостановки снова работают. Строгое ограничение: только **короткая** очистка. Родитель не может завершиться, пока блок выполняется, поэтому долгая работа внутри `NonCancellable` создаёт зомби-корутину, которую нечем остановить. Это исключение из structured concurrency, а не способ сделать корутину неотменяемой.

> [!question]- Где здесь утечка: `withTimeout(1.seconds) { val conn = openConnection(); conn.use { it.send(data) } }`?
> В окне между возвратом `openConnection()` и входом в `use`. Соединение уже открыто, но `finally`, который его закроет, ещё не установлен — если таймаут срабатывает именно в этот момент, `CancellationException` раскручивает стек мимо ещё не установленного обработчика, и соединение остаётся висеть. Окно узкое, поэтому баг проявляется редко и нестабильно — тем неприятнее в проде. Лечение: захватывать ресурс **снаружи** блока с таймаутом (`val conn = openConnection(); withTimeout(1.seconds) { conn.use { … } }`), ограничивая таймаутом только саму работу. Общее правило: таймаут не должен охватывать захват ресурса — только его использование.

---

## Ключевые карточки

Что делает cancel() на самом деле?
?
Переводит `Job` в состояние Cancelling и выставляет `isActive = false`. Код НЕ прерывается — отмена кооперативная. Завершение произойдёт в ближайшей suspend-точке или явной проверке. Аналог `Thread.interrupt()`, а не `Thread.stop()` (последний deprecated с JDK 1.2 именно из-за небезопасности принудительного прерывания).

ensureActive() vs isActive vs yield()?
?
`ensureActive()` — бросает `CancellationException`, дефолтный выбор. `isActive` — не бросает, для выхода с частичным результатом (риск тихо вернуть неполные данные). `yield()` — проверяет отмену И отдаёт поток другим корутинам, для долгих циклов, монополизирующих диспетчер.

Почему CancellationException нельзя ловить широким catch?
?
Он наследуется от `Exception`, поэтому `catch (e: Exception)` и `runCatching` его перехватывают, и отмена исчезает: корутина живёт дальше, join висит, следующий suspend бросит заново из неожиданного места. Решение: конкретные типы, либо `catch (e: CancellationException) { throw e }` первым, либо `ensureActive()` в обработчике.

Что происходит с suspend-вызовом в finally после отмены?
?
Немедленно бросает `CancellationException` — корутина в состоянии Cancelling не может приостанавливаться. Очистка не выполнится. Решение: `withContext(NonCancellable) { }` — и только для КОРОТКОЙ очистки, иначе scope не сможет завершиться.

Почему CancellationException не считается сбоем?
?
Рантайм обрабатывает его особо: он не отменяет родителя и не попадает в `CoroutineExceptionHandler`, в отличие от всех прочих исключений, которые в structured concurrency распространяются вверх. Это штатный сигнал управления. `TimeoutCancellationException` — его подтип, наследует то же поведение.

---

## Куда дальше

| Направление | Куда | Зачем |
|-------------|------|-------|
| Основа | [[kotlin-coroutines]] | Job, scope, structured concurrency |
| Внутренности | [[kotlin-coroutines-internals]] | State machine и CPS |
| Потоки | [[kotlin-flow]] | Отмена сбора, `callbackFlow`, `awaitClose` |
| Android-специфика | [[android-coroutines-mistakes]] | Те же ошибки в реальных экранах |
| Исключения | [[error-handling]] | Исключение как канал управления |
