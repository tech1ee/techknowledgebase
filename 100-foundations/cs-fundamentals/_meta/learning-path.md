---
title: "Learning Computer Science Fundamentals"
aliases:
  - "Путь обучения CS Fundamentals"
created: 2026-02-09
modified: 2026-11-01
type: guide
status: published
tags:
  - topic/cs-fundamentals
  - type/guide
  - level/beginner
related:
  - "[[cs-fundamentals-overview]]"
  - "[[big-o-complexity]]"
  - "[[problem-solving-framework]]"
reading_time: 18
difficulty: 2
---

# Learning Computer Science Fundamentals

This route develops the ability to model a problem, select a representation, implement a solution and justify its behavior. It starts with executable programs and grows toward algorithms, specialized structures and professional integration. The seven stages provide a useful reading order, but your entry point depends on what you can already explain and do.

Begin with a small diagnostic task. Read a short program, predict its output, change one input and explain the result. Then describe its input size and count a basic operation. If those steps are unfamiliar, start at Stage 0. If they are comfortable, use the later stage assessments to locate the next missing prerequisite instead of rereading every chapter automatically.

Keep [[problem-solving-framework]] beside the entire route. Understanding the required output, proposing a small reference solution, checking assumptions and explaining correctness are useful from the first exercise. They become more precise as the representations become richer.

## How the route supports learning

A worked example supplies temporary support: it makes the state and reasoning visible before you must reconstruct them independently. Reduce that support gradually, from following an explanation to completing a missing step, then solving a changed problem. Return to the explanation when an error reveals a missing idea; merely hiding the answer does not create a useful learning task.

Prerequisites form branches. You need to understand queue behavior before relying on a BFS frontier, but you can implement the queue without writing a linked list. Bottom-up DP can begin with arrays and a valid evaluation order; recursive syntax is needed for a recursive implementation, not for every state-based solution. The diagram shows selected useful dependencies, rather than requiring every earlier chapter for every later one.

```mermaid
flowchart LR
  A[Read and change small programs] --> B[Collections and ownership]
  A --> C[Operation counts and progress]
  B --> D[Ordered scans and search]
  B --> E[Graph representations and frontiers]
  B --> F[States and evaluation order]
  C --> D
  C --> E
  C --> F
  D --> G[Specialized structures and integration]
  E --> G
  F --> G
```

Practice should target an identifiable weakness. If a boundary is wrong, draw the states around that boundary and compare a small case with an independent reference. If the algorithm is correct but you cannot justify its running time, count how often each element can enter and leave the maintained state. The next exercise should respond to that diagnosis.

Bloom's *Learning for Mastery* discusses differences in learning time, instructional support and feedback. Those ideas support adapting the route to demonstrated understanding; they do not establish a universal exercise quota. In this guide, solving five, ten or thirty problems is a possible planning choice, not evidence that material has crossed a fixed threshold into long-term memory. [Bloom's 1968 report](https://files.eric.ed.gov/fulltext/ED053419.pdf)

Use different kinds of questions at every stage: recall a definition, explain a mechanism, apply it, analyze a failure, evaluate alternatives and design a variation. The revised Bloom taxonomy provides a vocabulary for such objectives. These verbs describe the task you ask a learner to perform, so even a beginner can analyze a small counterexample while an experienced programmer may need to recall an unfamiliar definition. [University of Arkansas guidance](https://tips.uark.edu/using-blooms-taxonomy/)

## Stage 0: Programs, memory and cost

Read [[code-explained-from-zero]] and [[big-o-complexity]] together with small examples from [[arrays-strings]]. Learn to follow assignment, conditionals, loops and function calls, and distinguish an index from the value stored there. A useful explanation names what changes after each iteration and why the program eventually stops.

Treat memory as part of the program's behavior. Two names can refer to the same mutable object, while copying a collection creates a different outer collection. A shallow copy can still share nested mutable objects. The following example uses integer counts, so changing one dictionary entry does not change the saved dictionary's corresponding entry.

```python
events = ["read", "index", "read"]
counts = {}
for event in events:
    counts[event] = counts.get(event, 0) + 1
assert counts == {"read": 2, "index": 1}

alias = counts
snapshot = counts.copy()
counts["read"] += 1
assert alias["read"] == 3
assert snapshot["read"] == 2
```

The loop starts a missing event name at zero and adds one for each occurrence. Explain why the alias changes and the snapshot does not before moving on. Then replace the integer values with nested lists and investigate which objects a shallow copy shares. This separates understanding of references from memorizing the output of one example.

For cost analysis, choose a unit of work and an input size. Compare one scan with checking every pair, and distinguish an asymptotic bound from a measured runtime. Array indexing is constant work in a suitable random-access model, while following a linked list to an arbitrary position takes a number of pointer steps that grows with the position. Neither statement predicts every wall-clock timing on its own.

## Stage 1: Basic data structures

Continue through [[arrays-strings]], [[linked-lists]], [[stacks-queues]] and [[hash-tables]]. For each structure, explain how the representation supports its important operations, where it retains state and which input it may mutate. Implement a small version when the representation itself is the learning objective, then compare its contract with an appropriate standard library collection.

Use arrays for indexed sequences, linked nodes to study local relinking and ownership, stacks for last-in-first-out state, queues for first-in-first-out processing, and maps for lookup by a key's equality relation. Hash-table lookup has expected constant cost under suitable assumptions; hashing and comparing long keys can add work. A frequency count also needs space for the distinct keys it retains.

Assess this stage with a concrete change request. For the event counter above, ask whether the output must retain the first event's position, preserve input order, or detect conflicting records with the same identifier. Different requests require different retained information. Explain why a count alone cannot reconstruct every original event.

## Stage 2: Searching, sorting and recursive reasoning

Study [[searching-algorithms]], [[sorting-algorithms]] and [[recursion-fundamentals]]. Search questions include existence, first occurrence, insertion boundary and a monotone feasibility threshold; each needs an explicit result contract. Sorting introduces order, but it also has a construction cost and may require preserving original record identities.

For recursion, identify the base case, the smaller subproblem and a progress measure. Trace both the calls and the returns, including the storage occupied by unfinished calls. An iterative implementation can express the same computation with explicit state, and some sorts require no recursion. Choose the representation that makes the reasoning and resource limits clear.

Before advancing, explain the behavior of a search on empty input, a missing target and duplicate keys. Compare stable and unstable ordering when records share a key. Then describe why a particular binary-search update preserves the answer interval; knowing that the loop is short is not a correctness argument.

The two-pointer and binary-search chapters in [[patterns/patterns-overview]] can already be useful here. You do not need to finish advanced DP before practicing an elimination invariant on an ordered array.

## Stage 3: Trees, heaps and graphs

Read [[trees-binary]], [[heaps-priority-queues]], [[graphs]] and [[graph-algorithms]]. Separate a representation from a traversal: a tree can be traversed with recursion or an explicit stack, while a graph traversal must also control repeated visits. A binary search tree's operation cost depends on its height; a logarithmic guarantee needs an appropriate balancing policy.

A heap exposes a minimum or maximum under its ordering, rather than sorting every stored item. Graph adjacency describes which transitions exist; a queue, stack or priority frontier determines how an algorithm explores them. Follow [[shortest-paths]] when costs matter, because fewest edges and minimum total weight are different objectives.

A practical assessment is a dependency graph. Suppose task 0 produces an input for tasks 1 and 2, and task 3 requires both of those results. Run the following examples from `100-foundations/cs-fundamentals/examples/`, where the reviewed implementations live.

```python
from graph_models import Graph
from topological_models import kahn

workflow = Graph(4, [(0, 1), (0, 2), (1, 3), (2, 3)], directed=True)
result = kahn(workflow, lexical=True)
assert result.order == (0, 1, 2, 3)
assert result.unique is False

blocked = kahn(Graph(3, [(0, 1), (1, 0), (1, 2)], directed=True))
assert blocked.order is None
assert blocked.blocked == (0, 1, 2)
```

Tasks 1 and 2 can exchange positions, so one deterministic output does not imply that the dependency order is unique. In the second graph, vertices 0 and 1 form a cycle, while vertex 2 is blocked downstream. Explain why a list of blocked vertices is not automatically a list of vertices belonging to cycles. [[topological-sort-pattern]] develops the distinction.

## Stage 4: State, choice and decomposition

Work through [[dynamic-programming]], [[greedy-algorithms]], [[backtracking]] and [[divide-and-conquer]]. These chapters offer different reasons to reduce repeated or unnecessary work. DP merges histories that have the same relevant future; a greedy argument justifies a committed choice; backtracking explores candidates with reversible state; divide and conquer specifies how subproblem answers combine.

For DP, define the state in words, explain the transition and establish a valid evaluation order. For greedy reasoning, identify why a locally preferred choice can belong to an optimum. For pruning, prove that the discarded branch cannot contain a required answer. A familiar method name cannot supply these missing arguments.

Use a small exhaustive reference when the input is manageable, then compare the optimized answer and any reconstructed witness with it. Keep absence distinct from a valid zero or negative result, and examine intermediate arithmetic as well as the final answer. [[code-explained-advanced]] provides worked integrations where a representable optimum still requires wider intermediate comparisons.

You are ready to deepen this stage when you can change an objective or constraint and explain what fails. Moving from maximum compatible interval count to maximum total weight, for example, changes the justification for selecting an interval. The next stage gives a concrete endpoint contract to investigate before changing the objective itself.

## Stage 5: Patterns and transfer

Use [[patterns/patterns-overview]] to connect the full set of seventeen local pattern chapters. Practice two pointers, sliding windows, binary boundaries, graph traversals, interval ordering, monotone stacks, topological readiness, disjoint sets, DP states and bit representations alongside their foundations. The map also includes cycle trajectories, cyclic placement, heap ranks, streaming medians, k-way merge, meet-in-the-middle and advanced exact string techniques.

A pattern becomes transferable when you can state the hypothesis that makes it work and recognize when a changed input removes that hypothesis. Keywords can suggest a candidate, but a contiguous answer does not by itself establish a sliding-window movement rule. Likewise, directed input does not establish acyclicity, and using a hash does not establish collision-free equality.

For interval processing, decide whether endpoints belong to the interval. The bookings below need two rooms with half-open intervals, where a room ending at time two can be reused at time two. Closed intervals include both endpoints, so all three bookings meet at that instant.

```python
from interval_models import allocate_rooms, minMeetingRooms, minMeetingRoomsSweep

bookings = [[0, 2], [2, 3], [1, 4]]
assert minMeetingRooms(bookings) == 2
assert minMeetingRoomsSweep(bookings) == 2
assert allocate_rooms(bookings, closed=True)[0] == 3
assert bookings == [[0, 2], [2, 3], [1, 4]]
```

Explain the endpoint rule, compare the independent heap and sweep approaches, and check that this interface preserves the caller's rows. Then introduce an empty half-open booking, a closed singleton, or duplicate booking identities. [[intervals-pattern]] describes how each case changes the contract.

## Stage 6: Specialized structures and professional integration

Choose the branch your application needs: [[trees-advanced]] for ordered indexes and balancing, [[tries]] for prefixes, [[segment-tree]] or [[fenwick-tree]] for suitable update/query models, and [[sparse-table]] for supported static queries. Compare preprocessing, query work, update work, retained state and output. A structure labeled “advanced” is useful because its contract fits the workload, not because every learner must implement it before doing practical work.

Continue into [[dp-optimization]], [[string-advanced]], [[network-flow]], [[computational-geometry]] and [[persistent-structures]] when their prerequisites and use cases arise. [[code-explained-advanced]] connects mathematical recurrences to complete query engines and exact output representations. Understanding a simple interface can precede mastering every proof behind its best asymptotic bound.

Build a small integration around a real requirement. An event-processing tool could validate records, count identities, order dependent tasks, analyze occupied intervals and report results. Specify which events are equal, whether time intervals are half-open, whether the dependency graph can contain cycles and what happens when an answer is unavailable. These choices connect the algorithms to observable behavior.

Professional work also requires tests, measurement, resource budgets and clear failure handling. A correct topological order does not implement durable execution, retries or access control, and a correct interval calculation does not define a distributed clock model. Follow the relevant backend and systems chapters from [[cs-fundamentals-overview]] as those requirements enter the application.

## Plan sessions around evidence

Choose a sustainable study budget, then use each session to produce an explanation or artifact you can inspect. A useful cycle is to revisit an earlier idea, attempt one focused task, diagnose an error and record the correction. Revisit the same principle later with a changed representation or requirement, so success requires reconstructing the reasoning.

```mermaid
flowchart LR
  A[Choose a concrete learning objective] --> B[Attempt and explain a small case]
  B --> C[Compare with independent evidence]
  C --> D[Locate the missing idea]
  D --> E[Revise and retry a variation]
  E --> F[Revisit later with less support]
  F --> A
```

A sixteen-week plan can be a personal calendar, but the weeks do not define competence. Shorten a stage when you can demonstrate its prerequisites, and extend it when a specific gap remains. Keep specialization separate from the shared foundation: an interview route, a contest route and a production indexing project can branch differently after the same initial assessments.

Track a topic with four pieces of evidence: an explanation of its contract, a representative implementation or library use, a counterexample to a tempting alternative, and a justified resource bound. Add the changed task you can now solve and the point that still needs work. A checked “read” box or a cumulative problem count provides less information about what to study next.

[[deliberate-practice]], [[learning-complex-things]] and [[metacognition]] connect the learning process to wider material. [[coding-challenges]], [[leetcode-roadmap]] and [[competitive-programming-overview]] offer practice routes. Use [[100-foundations/cs-fundamentals/_meta/template-deep-dive]] to understand the chapter format, and return to [[cs-fundamentals-overview]] when choosing another branch.

## Roots and further reading

Useful historical reading includes Wood, Bruner and Ross's [*The Role of Tutoring in Problem Solving* (1976)](https://pubmed.ncbi.nlm.nih.gov/932126/), Ericsson, Krampe and Tesch-Römer's [*The Role of Deliberate Practice in the Acquisition of Expert Performance* (1993)](https://doi.org/10.1037/0033-295X.100.3.363), and Bloom's [*Learning for Mastery* (1968)](https://files.eric.ed.gov/fulltext/ED053419.pdf). Reading them alongside a specific teaching problem helps distinguish questions about guided help, practice design and instructional feedback.

Gagné's [*Presidential Address of Division 15: Learning Hierarchies* (1968)](https://doi.org/10.1080/00461526809528968), Bruner's [*The Process of Education*](https://openlibrary.org/isbn/9780674710016) and Vygotsky's [*Mind in Society*](https://openlibrary.org/isbn/9780674576292) provide further historical routes into learning theory. Book and article identity records help locate the works; the practical route above states its own objectives and assessments.

For a concrete algorithms course, [MIT's Spring 2020 6.006 syllabus](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/syllabus/) explicitly expects Python experience and discrete mathematics and uses a prerequisite assessment. It illustrates why a course called “introductory algorithms” can still need preparation. Use the zero-level material here to build that preparation when necessary.

[[cs-fundamentals-overview|← CS Fundamentals]] · [[code-explained-from-zero|Start with executable programs →]]
