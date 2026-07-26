---
title: "CAP, PACELC и модели согласованности"
created: 2026-07-25
modified: 2026-07-25
type: concept
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - cap
  - consistency
  - type/concept
  - level/intermediate
related:
  - "[[architecture-distributed-systems]]"
  - "[[distributed-systems-consensus]]"
  - "[[distributed-systems-quorum-conflicts]]"
  - "[[nosql-databases-complete]]"
prerequisites:
  - "[[architecture-distributed-systems]]"
  - "[[databases-transactions-acid]]"
reading_time: 12
difficulty: 6
---

# CAP, PACELC и модели согласованности

> P неизбежен. Настоящий вопрос не «какие две буквы из трёх», а «что мы делаем в момент partition — и что делаем в остальное время».

---

## TL;DR

- **CAP:** при network partition система выбирает между Consistency и Availability. Без partition можно иметь и то, и другое
- **PACELC:** даже без partition остаётся trade-off Latency vs Consistency — это описывает 99% времени жизни системы
- **Модели согласованности** — не бинарность, а спектр: Linearizability → Sequential → Causal → Eventual
- «AP-база» — не свойство продукта, а конфигурация: DynamoDB и Cassandra умеют оба режима per-request

---

## Терминология

| Термин | Значение |
|--------|----------|
| **Partition** | Network failure между узлами кластера |
| **Consistency (CAP)** | Каждое чтение возвращает результат последней записи (linearizability) |
| **Availability** | Каждый запрос к работающему узлу получает ответ, а не ошибку |
| **Linearizability** | Самая сильная модель — система выглядит как один узел |
| **Eventual Consistency** | Реплики сходятся «в конечном счёте», без гарантий когда |
| **Stale read** | Чтение вернуло устаревшую версию данных |

---

## CAP Theorem: формальная формулировка

> **Теорема (Brewer, 2000 — гипотеза; Gilbert & Lynch, 2002 — доказательство):** для распределённой системы хранения данных невозможно одновременно гарантировать:
> - **Consistency:** каждое чтение возвращает результат последней записи (linearizability)
> - **Availability:** каждый запрос к работающему узлу получает ответ (не ошибку)
> - **Partition tolerance:** система продолжает работать при произвольных потерях сообщений

**Критические уточнения, которые обычно теряются в пересказах:**

1. P неизбежен в реальной сети → выбор реально стоит между C и A **и только при partition**
2. В отсутствие partition можно иметь и C, и A одновременно
3. Формулировка «выбери 2 из 3» — упрощение до неверности: CA-система означает «система, не переживающая разрыв сети»

```
┌────────────────────────────────────────────────────────────────────────────┐
│                          CAP THEOREM                                        │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                         CONSISTENCY                                         │
│                              ▲                                              │
│                             ╱ ╲                                             │
│                            ╱   ╲                                            │
│                           ╱     ╲                                           │
│                          ╱       ╲                                          │
│                         ╱   CP    ╲                                         │
│                        ╱  Systems  ╲                                        │
│                       ╱             ╲                                       │
│                      ╱  • MongoDB    ╲                                      │
│                     ╱   • HBase       ╲                                     │
│                    ╱    • Redis       ╲                                     │
│                   ╱      (cluster)     ╲                                    │
│                  ╱─────────────────────╲                                   │
│                 ╱                       ╲                                   │
│                ╱         CA              ╲                                  │
│               ╱       (No partition)      ╲                                 │
│              ╱                             ╲                                │
│             ╱      • PostgreSQL             ╲                               │
│            ╱       • MySQL                   ╲                              │
│           ╱        (single node)              ╲                             │
│          ╱─────────────────────────────────────╲                           │
│         ╱                                       ╲                           │
│        ╱              AP Systems                 ╲                          │
│       ╱                                           ╲                         │
│      ╱   • Cassandra    • DynamoDB    • CouchDB   ╲                        │
│     ╱                                               ╲                       │
│    ▼─────────────────────────────────────────────────▶                     │
│  AVAILABILITY                                    PARTITION                  │
│                                                  TOLERANCE                  │
│                                                                             │
│  ⚠️  В реальной распределённой системе P неизбежен.                        │
│      Выбор между C и A делается для случая partition.                      │
│                                                                             │
└────────────────────────────────────────────────────────────────────────────┘
```

### CAP на практике

| Система | Тип | Поведение при Partition |
|---------|-----|------------------------|
| **PostgreSQL (single)** | CA | Нет partition — не применимо |
| **PostgreSQL (sync replica)** | CP | Ждёт sync replica, может быть недоступен |
| **Cassandra** | AP | Принимает writes, разрешает конфликты позже |
| **MongoDB** | CP | Primary unavailable → election → downtime |
| **DynamoDB** | Tunable | Strong или eventual consistency per request |

---

## PACELC: то, что CAP не описывает

> **PACELC (Abadi, 2010):** if **P**artition — trade-off между **A**vailability и **C**onsistency; **E**lse — trade-off между **L**atency и **C**onsistency.

Partition — редкое событие. PACELC описывает нормальный режим работы, где выбор идёт постоянно: ждать подтверждения от кворума реплик (выше latency, сильнее consistency) или ответить с локальной реплики (ниже latency, риск stale read).

| Система | PACELC-классификация | Читается как |
|---------|----------------------|--------------|
| **Cassandra** | PA/EL | При partition — availability; иначе — latency |
| **DynamoDB** | PA/EL (default) | То же, но настраивается per-request |
| **MongoDB** | PC/EC | Consistency в обоих режимах |
| **Spanner** | PC/EC | Consistency ценой latency (TrueTime + Paxos) |
| **PostgreSQL (async replica)** | PC/EL | Consistency при partition, latency в норме |

Практический вывод: выбирая базу, спрашивай не «она AP или CP», а «какой у неё режим по умолчанию в **обычный** день».

---

## Модели согласованности: иерархия

```
Linearizability (самая строгая)
    ↓  ослабление
Sequential Consistency
    ↓
Causal Consistency
    ↓
Eventual Consistency (самая слабая)
```

- **Linearizability** (Herlihy & Wing, 1990): операции упорядочены глобально, каждая «происходит мгновенно» в какой-то момент между вызовом и ответом
- **Sequential** (Lamport, 1979): операции каждого процесса упорядочены, но глобальных часов нет — разные наблюдатели могут видеть разный порядок между процессами
- **Causal** (Ahamad et al., 1995): причинно-связанные операции упорядочены; независимые могут наблюдаться в любом порядке
- **Eventual** (Vogels, 2009): «в конечном итоге все реплики сойдутся к одному значению» — без гарантий срока

```
┌────────────────────────────────────────────────────────────────────────────┐
│                      CONSISTENCY SPECTRUM                                   │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  STRONG                                                                     │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  LINEARIZABILITY                                                    │   │
│  │  • Как single-node база                                             │   │
│  │  • Каждая операция видит результат предыдущей                      │   │
│  │  • Пример: Zookeeper, etcd                                         │   │
│  │  • Cost: Высокая latency, низкая availability                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                         │
│                                   ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  SEQUENTIAL CONSISTENCY                                             │   │
│  │  • Операции одного клиента упорядочены                             │   │
│  │  • Разные клиенты могут видеть разный порядок                      │   │
│  │  • Пример: Некоторые in-memory databases                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                         │
│                                   ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CAUSAL CONSISTENCY                                                 │   │
│  │  • Причинно связанные операции упорядочены                         │   │
│  │  • Если A → B, то все видят A перед B                              │   │
│  │  • Пример: MongoDB (с causal sessions)                             │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                   │                                         │
│                                   ▼                                         │
│  WEAK                                                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  EVENTUAL CONSISTENCY                                               │   │
│  │  • Данные синхронизируются "в конечном счёте"                      │   │
│  │  • Временно могут быть разные версии                               │   │
│  │  • Пример: Cassandra, DynamoDB (default)                           │   │
│  │  • Benefit: Высокая availability, низкая latency                   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└────────────────────────────────────────────────────────────────────────────┘
```

### Клиент-центричные гарантии

Отдельная ветка, которую часто путают с моделями выше. Они формулируются не про систему, а про *сессию одного клиента*:

- **Read-your-writes:** клиент всегда видит собственные записи (иначе — «сохранил профиль, обновил страницу, изменений нет»)
- **Monotonic reads:** последовательные чтения не «откатываются» назад во времени
- **Monotonic writes:** записи одного клиента применяются в порядке отправки

Eventual consistency + read-your-writes покрывает большинство пользовательских сценариев дешевле, чем полная linearizability.

---

## Как выбирать

| Сценарий | Модель | Почему |
|----------|--------|--------|
| Баланс счёта, списание средств | Linearizability | Нельзя показать устаревшее значение |
| Inventory / остаток на складе | Linearizability (или CP-хранилище) | Oversell дороже, чем latency |
| Лента активности, комментарии | Causal | Ответ не должен появиться раньше вопроса |
| Профиль пользователя | Eventual + read-your-writes | Свои изменения видны сразу, чужие — с лагом |
| Аналитика, рекомендации | Eventual | Секунды лага не влияют на ценность |

---

## Связи

- [[architecture-distributed-systems]] — хаб темы
- [[distributed-systems-consensus]] — FLP, Paxos, Raft: как вообще достигается strong consistency
- [[distributed-systems-quorum-conflicts]] — W + R > N: как consistency настраивается кворумом
- [[distributed-transactions-2pc-saga]] — что делать, когда транзакция пересекает границы сервисов
- [[nosql-databases-complete]] — CAP на практике в NoSQL
- [[databases-replication-sharding]] — репликация как источник всех этих компромиссов

---

## Источники

- **Gilbert, S. & Lynch, N. (2002). "Brewer's Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services." ACM SIGACT News.** — формальное доказательство CAP
- **Abadi, D. (2010). "Consistency Tradeoffs in Modern Distributed Database System Design."** — PACELC
- **Herlihy, M. & Wing, J. (1990). "Linearizability." ACM TOPLAS.** — формальное определение линеаризуемости
- **Lamport, L. (1979). "How to Make a Multiprocessor Computer That Correctly Executes Multiprocess Programs."** — sequential consistency
- **Vogels, W. (2009). "Eventually Consistent." CACM.**
- **Kleppmann, M. (2017). "Designing Data-Intensive Applications."** — Chapter 5, 9
- [Jepsen](https://jepsen.io/) — что базы реально делают при partition, а не что обещает документация

---

*Проверено: 2026-07-25*

---

## Проверь себя

> [!question]- Ваш e-commerce использует Cassandra (AP) для каталога товаров. Два пользователя одновременно покупают последний экземпляр товара в разных дата-центрах. Что произойдёт и как это решить?
> При network partition Cassandra принимает writes в обоих DC — оба заказа будут приняты (oversell). При convergence — конфликт: два заказа на один товар. **Решения:** 1) Использовать lightweight transactions (LWT) — Paxos-based conditional update (IF quantity > 0), но это делает Cassandra медленной как CP. 2) Переместить inventory в CP-систему (PostgreSQL) — stock decrement через SERIALIZABLE транзакцию. 3) Reservation pattern: резервировать товар на 15 мин, финализировать при оплате. Вывод: для inventory AP не подходит, нужна strong consistency для критичных операций.

> [!question]- DynamoDB позволяет выбирать consistency per request. Для какого сценария вы бы использовали strong read, а для какого — eventual, и почему не всегда strong?
> **Strong read:** чтение баланса банковского счёта после пополнения — пользователь должен видеть актуальный баланс. Inventory check перед покупкой — нельзя показать наличие, если товара нет. **Eventual read:** лента активности друзей — задержка в 1-2 секунды приемлема. Рекомендации, аналитика — не критично. Каталог товаров (кроме stock). **Почему не всегда strong:** strong read в 2× дороже (reads from leader), latency выше (leader может быть далеко), throughput ниже. Для 90% запросов eventual достаточен — экономия ×2 на стоимости и latency.

> [!question]- Система классифицирована как PA/EL. Что это говорит о её поведении во вторник, когда сеть работает нормально?
> PACELC читается двумя половинами. **PA** — при partition выбирается availability. **EL** (else latency) — в нормальном режиме, когда partition нет, система тоже предпочитает низкую latency, а не consistency: отвечает с ближайшей реплики, не дожидаясь подтверждения кворума. То есть stale read возможен не только в аварии, а в обычный вторник. Именно этот факт CAP-формулировка скрывает: она описывает редкое событие, PACELC — постоянный режим.

> [!question]- Пользователь сохранил новое имя в профиле, обновил страницу — имя старое. Какая гарантия нарушена и обязательно ли ради её починки переходить на linearizability?
> Нарушена **read-your-writes** — клиент-центричная гарантия, а не полная linearizability. Чинится дёшево, без глобального strong consistency: 1) sticky session — читать с той же реплики, куда писали; 2) читать с primary в течение N секунд после записи этого клиента; 3) хранить у клиента версию/timestamp последней записи и требовать реплику не старше неё (read-after-write token). Переход на linearizability решил бы задачу, но оплачен был бы latency всех остальных запросов, которым эта гарантия не нужна.

---

## Ключевые карточки

CAP Theorem — что РЕАЛЬНО выбираешь?
?
P (Partition Tolerance) неизбежен в распределённой системе. Выбор между C и A делается для СЛУЧАЯ partition. CP: отвечать ошибкой пока не восстановится consistency (MongoDB, HBase). AP: продолжать работать с возможными stale data (Cassandra, DynamoDB default).

PACELC — что добавляет к CAP?
?
if Partition: Availability vs Consistency; Else: Latency vs Consistency. CAP описывает редкое событие (разрыв сети), PACELC — нормальный режим работы. Cassandra = PA/EL, Spanner = PC/EC.

4 уровня consistency — от сильного к слабому?
?
Linearizability → Sequential → Causal → Eventual. Linearizability: как single-node (Zookeeper, etcd), высокая latency. Sequential: операции одного клиента упорядочены. Causal: причинно связанные операции упорядочены (MongoDB). Eventual: данные синхронизируются «в итоге» (Cassandra).

Клиент-центричные гарантии — какие три?
?
Read-your-writes (вижу свои записи), monotonic reads (чтения не откатываются назад), monotonic writes (мои записи применяются в порядке отправки). Дешевле полной linearizability и покрывают большинство пользовательских сценариев.

---

## Куда дальше

| Направление | Куда | Зачем |
|-------------|------|-------|
| Как это работает внутри | [[distributed-systems-consensus]] | Paxos/Raft — механизм, которым покупается strong consistency |
| Настройка на практике | [[distributed-systems-quorum-conflicts]] | W + R > N — consistency как параметр, а не свойство |
| Транзакции | [[distributed-transactions-2pc-saga]] | Что делать, когда операция пересекает границы сервисов |
| Хранилища | [[nosql-databases-complete]] | Как конкретные базы реализуют эти модели |
| Обзор | [[architecture-distributed-systems]] | Карта темы |
