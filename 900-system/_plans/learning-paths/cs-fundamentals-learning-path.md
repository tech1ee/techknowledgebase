---
title: "CS Fundamentals: путь обучения"
created: 2026-02-10
modified: 2026-02-14
type: guide
tags:
  - topic/cs-fundamentals
  - type/guide
  - navigation
  - learning-path
---

# CS Fundamentals: путь обучения

> Структурированный маршрут изучения от основ до экспертного уровня.

**Рекомендуемый темп:** 2-3 файла в день (~60-90 минут). Каждый 5-й день — повторение + практика на LeetCode.

---

## Уровень 1: Основы (Beginner)
> Цель: Понять Big O, базовые структуры данных, основы рекурсии и научиться писать первый алгоритмический код
> Время: ~4 недели (~947 мин чтения)

- [ ] [[cs-fundamentals-overview]] — обзор раздела и навигация по уровням ⏱ 13m
- [ ] [[big-o-complexity]] — полное руководство по анализу сложности алгоритмов ⏱ 36m
- [ ] [[problem-solving-framework]] — UMPIRE метод и метод Полья для решения задач ⏱ 32m
- [ ] [[code-explained-from-zero]] — код с объяснением каждой строки для начинающих (Kotlin) ⏱ 64m
- [ ] [[arrays-strings]] — фундамент: непрерывная память, cache locality, random access ⏱ 82m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[linked-lists]] — узлы и указатели, singly/doubly/circular, fast-slow pointers ⏱ 85m
- [ ] [[stacks-queues]] — LIFO и FIFO, deque, monotonic stack ⏱ 79m
- [ ] [[hash-tables]] — хеш-функции, коллизии, O(1) lookup ⏱ 76m
- [ ] [[trees-binary]] — бинарные деревья и BST, обходы (DFS/BFS), балансировка ⏱ 92m
- [ ] [[heaps-priority-queues]] — min/max heap, sift up/down, top-k pattern ⏱ 87m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[graphs]] — представления графов, обходы, компоненты связности ⏱ 72m
- [ ] [[recursion-fundamentals]] — рекурсия от нуля: call stack, base case, tail call optimization ⏱ 65m
- [ ] [[sorting-algorithms]] — все виды сортировок: comparison-based и linear-time ⏱ 89m
- [ ] [[searching-algorithms]] — binary search, lower/upper bound, search on answer ⏱ 75m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

---

## Уровень 2: Рабочие навыки (Intermediate)
> Цель: Освоить основные алгоритмические паттерны и подготовиться к coding интервью
> Время: ~6 недель (~1362 мин чтения)
> Prerequisites: Level 1

### Алгоритмы (~373 мин)

- [ ] [[divide-and-conquer]] — разбиение задачи на подзадачи, Master Theorem ⏱ 41m
- [ ] [[greedy-algorithms]] — локально оптимальные решения, greedy choice property ⏱ 77m
- [ ] [[dynamic-programming]] — overlapping subproblems, memoization, tabulation ⏱ 86m
- [ ] [[backtracking]] — полный перебор с отсечением, constraint satisfaction ⏱ 84m
- [ ] [[graph-algorithms]] — BFS, DFS, Dijkstra и базовые графовые алгоритмы ⏱ 46m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[string-algorithms]] — KMP, Rabin-Karp, Z-function для pattern matching ⏱ 39m

### Паттерны (~889 мин)

> [!tip] Если готовишься к интервью, начни с patterns-overview чтобы увидеть полную картину, потом изучай по одному паттерну.

- [ ] [[patterns-overview]] — карта всех паттернов с навигацией по типу задачи ⏱ 17m
- [ ] [[two-pointers-pattern]] — два указателя для задач на отсортированные массивы и пары ⏱ 76m
- [ ] [[sliding-window-pattern]] — скользящее окно для подмассивов/подстрок ⏱ 80m
- [ ] [[fast-slow-pointers-pattern]] — Floyd's Algorithm для поиска циклов ⏱ 58m
- [ ] [[binary-search-pattern]] — бинарный поиск и его вариации (search on answer) ⏱ 35m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[cyclic-sort-pattern]] — сортировка на месте для массивов чисел [1,n] ⏱ 56m
- [ ] [[intervals-pattern]] — merge, insert, intersection для задач на интервалы ⏱ 46m
- [ ] [[dfs-bfs-patterns]] — паттерны обхода деревьев и графов ⏱ 75m
- [ ] [[dp-patterns]] — паттерны DP: knapsack, LCS, LIS ⏱ 83m
- [ ] [[top-k-elements-pattern]] — поиск k-го элемента и Top K через heap ⏱ 52m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[two-heaps-pattern]] — median в потоке данных через два heap ⏱ 51m
- [ ] [[k-way-merge-pattern]] — слияние K отсортированных списков ⏱ 60m
- [ ] [[topological-sort-pattern]] — порядок зависимостей в DAG (Kahn's BFS, DFS) ⏱ 50m
- [ ] [[monotonic-stack-pattern]] — next greater/smaller element за O(n) ⏱ 50m
- [ ] [[union-find-pattern]] — Disjoint Set Union для компонент связности ⏱ 47m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[bit-manipulation]] — побитовые операции, XOR трюки, подмножества через маски ⏱ 53m

### Интервью (~100 мин)

- [ ] [[leetcode-roadmap]] — Blind 75, NeetCode 150, стратегия и spaced repetition ⏱ 35m
- [ ] [[common-mistakes]] — топ-5 ошибок на coding интервью и как их избежать ⏱ 45m
- [ ] [[mock-interview-guide]] — подготовка к mock интервью, платформы, чек-листы ⏱ 20m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

---

## Уровень 3: Глубокие знания (Advanced)
> Цель: Освоить продвинутые алгоритмы, сложные графовые задачи, строковые алгоритмы и продвинутые структуры данных
> Время: ~4 недели (~651 мин чтения)
> Prerequisites: Level 2

### Продвинутые структуры данных (~230 мин)

> [!tip] Segment Tree, Fenwick Tree и Sparse Table — для competitive programming. Для интервью достаточно знать концепции.

- [ ] [[trees-advanced]] — AVL и Red-Black деревья, self-balancing с гарантией O(log n) ⏱ 45m
- [ ] [[tries]] — префиксное дерево для работы со строками и автодополнением ⏱ 66m
- [ ] [[segment-tree]] — range queries и updates за O(log n), lazy propagation ⏱ 40m
- [ ] [[fenwick-tree]] — Binary Indexed Tree для prefix sum за O(log n) ⏱ 31m
- [ ] [[sparse-table]] — статические Range Minimum Query за O(1) ⏱ 48m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

### Продвинутые алгоритмы (~421 мин)

> [!tip] Shortest paths и MST — важны для интервью. Graph-advanced и string-advanced — для углублённого изучения.

- [ ] [[code-explained-advanced]] — продвинутый код с пошаговым разбором ⏱ 94m
- [ ] [[graph-advanced]] — Floyd-Warshall, Bellman-Ford, A*, bidirectional search ⏱ 64m
- [ ] [[shortest-paths]] — Dijkstra, Bellman-Ford, Floyd-Warshall, 0-1 BFS ⏱ 40m
- [ ] [[minimum-spanning-tree]] — Kruskal, Prim, Boruvka, Cut Property ⏱ 46m
- [ ] [[string-advanced]] — Suffix Array, Aho-Corasick, Manacher, Suffix Automaton ⏱ 64m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[string-algorithms-advanced]] — продвинутые строковые паттерны (KMP, Z-function, hashing) ⏱ 64m
- [ ] [[meet-in-the-middle]] — разделение пополам для сокращения перебора ⏱ 49m

---

## Уровень 4: Экспертиза (Expert)
> Цель: Competitive programming, олимпиадные алгоритмы, сложные оптимизации DP и теория чисел
> Время: ~4 недели (~458 мин чтения)
> Prerequisites: Level 3

### Продвинутые алгоритмы и структуры (~317 мин)

- [ ] [[dp-optimization]] — Convex Hull Trick, D&C optimization, SOS DP, Matrix Exponentiation ⏱ 62m
- [ ] [[network-flow]] — Ford-Fulkerson, Edmonds-Karp, Dinic, Max-Flow = Min-Cut ⏱ 36m
- [ ] [[combinatorics]] — nCr, Lucas theorem, Catalan numbers, Inclusion-Exclusion ⏱ 41m
- [ ] [[number-theory]] — GCD, modular exponentiation, Sieve, Chinese Remainder Theorem ⏱ 37m
- [ ] [[computational-geometry]] — выпуклая оболочка, пересечения отрезков, площади ⏱ 92m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

- [ ] [[persistent-structures]] — версионные структуры данных с path copying ⏱ 49m

### Competitive Programming (~132 мин)

> [!tip] Секция CP — опциональна для подготовки к интервью. Читай если участвуешь в соревнованиях.

- [ ] [[competitive-programming-overview]] — обзор CP: платформы, рейтинги, подготовка ⏱ 16m
- [ ] [[problem-classification]] — классификация задач по constraints и ключевым словам ⏱ 29m
- [ ] [[contest-strategy]] — стратегия контеста: time allocation, pivot strategy, психология ⏱ 36m
- [ ] [[implementation-tips]] — Fast I/O, templates, debugging tricks для CP ⏱ 51m

📝 **День повторения + LeetCode**
> Решить 2-3 задачи по пройденным темам

### Мета

- [ ] [[100-foundations/cs-fundamentals/_meta/learning-path]] — оригинальный учебный план по CS Fundamentals ⏱ 9m
