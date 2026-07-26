---
title: "Distributed Systems: карта темы"
created: 2025-12-22
modified: 2026-07-25
type: moc
status: published
confidence: high
tags:
  - topic/architecture
  - distributed-systems
  - cap
  - consistency
  - saga
  - type/moc
  - level/intermediate
related:
  - "[[architecture-overview]]"
  - "[[architecture-resilience-patterns]]"
  - "[[databases-transactions-acid]]"
prerequisites:
  - "[[microservices-vs-monolith]]"
  - "[[api-design]]"
reading_time: 6
difficulty: 6
---

# Distributed Systems: карта темы

> Распределённые системы — это trade-offs. Нет идеального решения, есть подходящее для контекста.

---

## TL;DR

- **CAP Theorem:** при network partition выбирай между Consistency и Availability. PACELC добавляет: и в остальное время выбирай между Latency и Consistency
- **Консенсус:** FLP запрещает идеальный алгоритм; Paxos и Raft жертвуют liveness, но не safety
- **Distributed transactions:** 2PC (блокирующий, атомарный), Saga (неблокирующая, eventual)
- **Кворумы и конфликты:** W + R > N настраивает consistency; LWW / vector clocks / CRDT решают, что делать с конкурентными записями
- **Главное:** понимай trade-offs, выбирай осознанно

---

## Терминология

| Термин | Значение |
|--------|----------|
| **Partition** | Network failure между узлами |
| **Consistency** | Все узлы видят одинаковые данные |
| **Availability** | Каждый запрос получает ответ |
| **Linearizability** | Самая сильная consistency — как single node |
| **Eventual Consistency** | Данные синхронизируются «в итоге» |
| **Consensus** | Согласие группы узлов на одном значении |
| **Quorum** | Минимум узлов для операции (W + R > N) |
| **Saga** | Распределённая транзакция через компенсации |
| **2PC** | Two-Phase Commit — атомарный протокол |

---

## Четыре блока темы

| Блок | Файл | О чём | Уровень |
|------|------|-------|---------|
| **Теория согласованности** | [[distributed-systems-cap-consistency]] | CAP, PACELC, иерархия моделей (linearizability → eventual), клиент-центричные гарантии | 6 |
| **Координация** | [[distributed-systems-consensus]] | FLP impossibility, Paxos, Raft, кворумы кластера, split-brain и fencing tokens | 8 |
| **Транзакции** | [[distributed-transactions-2pc-saga]] | 2PC и его отказы, Saga, компенсации, choreography vs orchestration, идемпотентность | 7 |
| **Репликация данных** | [[distributed-systems-quorum-conflicts]] | W + R > N и чего он не гарантирует, LWW, vector clocks, CRDT, tombstones | 7 |

### Порядок чтения

```
[[distributed-systems-cap-consistency]]      ← начни здесь: язык и рамка
        │
        ├──▶ [[distributed-systems-consensus]]        ← как покупается strong consistency
        │
        ├──▶ [[distributed-systems-quorum-conflicts]] ← как consistency настраивается в данных
        │
        └──▶ [[distributed-transactions-2pc-saga]]    ← что делать с транзакциями через границы
```

Если пришли из микросервисов и нужен практический ответ «как сделать заказ через три сервиса» — можно сразу в [[distributed-transactions-2pc-saga]], вернувшись к теории по ссылкам.

---

## Быстрый выбор

| Вопрос | Ответ | Где подробно |
|--------|-------|--------------|
| База отвечает stale-данными — это баг? | Скорее конфигурация: проверь модель согласованности и PACELC-класс | [[distributed-systems-cap-consistency]] |
| Сколько узлов в кластере etcd? | Нечётное: 3 или 5. Чётное не добавляет отказоустойчивости | [[distributed-systems-consensus]] |
| Два лидера одновременно | Split-brain: кворум + fencing tokens | [[distributed-systems-consensus]] |
| Транзакция через 3 микросервиса | Saga; сначала проверь, верно ли проведены границы сервисов | [[distributed-transactions-2pc-saga]] |
| Данные теряются при конкурентной записи | LWW по умолчанию; нужен CRDT или siblings | [[distributed-systems-quorum-conflicts]] |
| Счётчик лайков в нескольких DC | CRDT (G-Counter), не консенсус | [[distributed-systems-quorum-conflicts]] |
| Остаток на складе в нескольких DC | Только strong consistency — ни CRDT, ни AP | [[distributed-systems-cap-consistency]] |

---

## Связи

- [[architecture-overview]] — обзор архитектуры
- [[architecture-resilience-patterns]] — паттерны отказоустойчивости для распределённых систем
- [[databases-transactions-acid]] — ACID как локальные транзакции vs распределённые
- [[databases-replication-sharding]] — репликация БД
- [[nosql-databases-complete]] — CAP на практике в NoSQL
- [[event-driven-architecture]] — event-driven patterns
- [[synchronization-primitives]] — консенсус на уровне процессов

---

## Источники

### Фундамент

- **Fischer, M.J., Lynch, N.A., Paterson, M.S. (1985). "Impossibility of Distributed Consensus with One Faulty Process." JACM.** — FLP impossibility
- **Gilbert, S. & Lynch, N. (2002). "Brewer's Conjecture…" ACM SIGACT News.** — формальное доказательство CAP
- **Lamport, L. (1998). "The Part-Time Parliament." ACM TOCS.** — Paxos
- **Ongaro, D. & Ousterhout, J. (2014). "In Search of an Understandable Consensus Algorithm." USENIX ATC.** — Raft
- **Garcia-Molina, H. & Salem, K. (1987). "Sagas." SIGMOD.**
- **Herlihy, M. & Wing, J. (1990). "Linearizability." ACM TOPLAS.**
- **Abadi, D. (2010). "Consistency Tradeoffs in Modern Distributed Database System Design."** — PACELC

Полные списки литературы по каждому блоку — в соответствующих файлах.

### Практические руководства

- **Kleppmann, M. (2017). "Designing Data-Intensive Applications."** — Chapter 5, 7, 8, 9
- [Jepsen](https://jepsen.io/) — distributed systems testing
- [Saga Pattern](https://microservices.io/patterns/data/saga.html)
- [Google Spanner Paper](https://research.google/pubs/pub39966/)

---

*Проверено: 2026-07-25*

---

## Проверь себя

> [!question]- Четыре блока темы решают четыре разные задачи. Какие и в каком порядке они возникают при проектировании?
> 1) **Согласованность** ([[distributed-systems-cap-consistency]]) — какие гарантии нужны продукту: где допустим stale read, где нет. Это решение продуктовое и первое. 2) **Репликация и конфликты** ([[distributed-systems-quorum-conflicts]]) — как настроить хранилище под эти гарантии: W/R, стратегия слияния. 3) **Координация** ([[distributed-systems-consensus]]) — нужен ли консенсус там, где кворума не хватает (лидер, локи, инварианты). 4) **Транзакции** ([[distributed-transactions-2pc-saga]]) — как провести операцию через границы сервисов. Типичная ошибка — начинать с четвёртого пункта, выбирая Saga, не решив первого: какие гарантии вообще нужны.

> [!question]- Что общего между кворумом в Raft и кворумом W + R > N?
> Только слово. Кворум в консенсусе — большинство ⌊N/2⌋ + 1, обеспечивающее единственность решения и переизбрание лидера; он про **согласие**. Кворум в leaderless-репликации — настраиваемые W и R, обеспечивающие пересечение множеств записи и чтения; он про **видимость последней записи** и не даёт ни линеаризуемости, ни разрешения конкурентных записей. Отсюда практическое следствие: W=2, R=2 при N=3 не заменяет консенсус, и Cassandra ради настоящей линеаризуемости запускает поверх отдельный Paxos (LWT).

---

## Ключевые карточки

CAP Theorem — что РЕАЛЬНО выбираешь?
?
P (Partition Tolerance) неизбежен. Выбор между C и A делается для СЛУЧАЯ partition. CP: отвечать ошибкой, пока не восстановится consistency (MongoDB, HBase). AP: продолжать работать с возможными stale data (Cassandra, DynamoDB default). PACELC добавляет trade-off Latency vs Consistency вне partition.

Четыре блока распределённых систем?
?
Согласованность (CAP/PACELC/модели) → репликация и конфликты (кворумы, CRDT) → координация (консенсус, Raft) → транзакции (2PC, Saga). Проектирование идёт в этом порядке: сначала какие гарантии нужны, потом чем их обеспечить.

2PC vs Saga — ключевые различия?
?
2PC: блокирующий, координатор-SPOF, atomicity, все участники ждут. Saga: неблокирующая, шаги коммитятся локально, eventual consistency, компенсации при ошибке. 2PC — для нескольких БД в одной инфраструктуре. Saga — для микросервисов через сеть.

Два разных «кворума» — не перепутать?
?
Консенсус: большинство ⌊N/2⌋ + 1, про единственность решения и выборы лидера. Репликация: W + R > N, про пересечение множеств и видимость последней записи. Второй не заменяет первый — линеаризуемость даёт только консенсус.

---

## Куда дальше

| Направление | Куда | Зачем |
|-------------|------|-------|
| Начать тему | [[distributed-systems-cap-consistency]] | Язык и рамка: CAP, PACELC, модели согласованности |
| Координация | [[distributed-systems-consensus]] | FLP, Paxos, Raft, split-brain |
| Транзакции | [[distributed-transactions-2pc-saga]] | 2PC, Saga, компенсации |
| Репликация | [[distributed-systems-quorum-conflicts]] | Кворумы, vector clocks, CRDT |
| Следующий шаг | [[architecture-resilience-patterns]] | Circuit breaker, retry — как строить надёжные distributed systems |
| Углубиться | [[event-driven-architecture]] | EDA использует eventual consistency на практике |
| Практика | [[databases-replication-sharding]] | Репликация и шардинг — как данные распределяются |
| Смежная тема | [[architecture-rate-limiting]] | Distributed rate limiting — координация между узлами |
| Инфраструктура | [[kubernetes-basics]] | Kubernetes управляет distributed приложениями |
| Обзор | [[architecture-overview]] | Карта всех архитектурных тем |
