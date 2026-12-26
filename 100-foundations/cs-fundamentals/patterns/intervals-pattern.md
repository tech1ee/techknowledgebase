---
title: "Intervals: Endpoint Contracts, Union and Resource Scheduling"
created: 2025-12-29
modified: 2026-11-01
type: deep-dive
status: published
difficulty: intermediate
confidence: high
cs-foundations:
  - sorting-by-start-end
  - sweep-line-algorithm
  - greedy-interval-scheduling
  - overlap-detection
  - merge-operation
prerequisites:
  - "[[sorting-algorithms]]"
  - "[[heaps-priority-queues]]"
  - "[[two-pointers-pattern]]"
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/intermediate
  - pattern
  - interview
related:
  - "[[greedy-algorithms]]"
reading_time: 46
---

# Intervals Pattern

An interval is more than two numbers. Its endpoints, the meaning of inclusion and the query determine what an algorithm may merge, discard or count. Combining covered regions, finding common regions, assigning rooms and selecting activities use related order structure, but they preserve different information. Union erases duplicate coverage. A booking counter must retain every observation.

Start with [[sorting-algorithms]], [[heaps-priority-queues]] and [[two-pointers-pattern]]. The rank-boundary and ownership lessons in [[two-heaps-pattern]] also apply: define the state before relying on a queue length. This chapter keeps closed real-line intervals for set operations and half-open bookings for resource examples, so equality at a boundary has an explicit interpretation.

## Choose endpoint semantics before an overlap test

For valid closed intervals `[a,b]` and `[c,d]`, overlap means `max(a,c) <= min(b,d)`. The shared endpoint in `[1,2]` and `[2,3]` is a real intersection, and `[2,2]` is a singleton rather than an empty set. For half-open intervals `[a,b)` and `[c,d)`, the corresponding test is strict: `max(a,c) < min(b,d)`. A half-open `[t,t)` contains no points and consumes no room in the booking model here.

```mermaid
flowchart TD
 A["Intervals meet at coordinate 2"] --> B["Closed [1,2] and [2,3]: shared point 2"]
 A --> C["Half-open [1,2) and [2,3): no shared point"]
 B --> D["Closed [2,2] remains a singleton"]
 C --> E["Half-open [2,2) is empty"]
```

```python
from interval_models import overlaps
assert overlaps([1,2],[2,3])
assert not overlaps([1,2],[2,3],closed=False)
assert overlaps([2,2],[2,2])
assert not overlaps([2,2],[1,3],closed=False)
```

Overlap and coalescing are different questions. The disjoint half-open pieces `[1,2)` and `[2,3)` can be represented by their single union `[1,3)` without adding any point. A normalizer may coalesce those adjacent pieces even though the room scheduler reuses one room at coordinate 2. Conversely, the gap between closed `[1,3]` and `[5,7]` is `(3,5)`; writing `[3,5]` incorrectly includes endpoints that are already covered.

Integer coordinates do not automatically make the underlying set discrete. Two closed singleton regions `[0,0]` and `[1,1]` leave a real gap at 0.5, whereas `[0,1]` includes it. [PostgreSQL’s range documentation](https://www.postgresql.org/docs/current/rangetypes.html) distinguishes continuous and discrete ranges and explains step-aware canonicalization, including the built-in discrete `[)` convention. Converting an inclusive integer end to an exclusive successor requires a representable successor; blindly computing `end+1` at a native maximum can overflow.

## Union keeps the running component, not only the previous row

Sort intervals by start. Once a component starts, retain its smallest start and the greatest end seen among all intervals absorbed into it. A later start at most that end belongs to the same closed component, so extend the end with a maximum. A start beyond it closes the component: all still later starts are at least as large, so no unseen interval can bridge that gap. Flush the final component after the scan.

```mermaid
flowchart LR
 A["Sorted rows: [1,10], [2,3], [4,5]"] --> B["Running component stays [1,10]"]
 B --> C["The raw previous row [2,3] does not reach [4,5]"]
 C --> D["But the running maximum end 10 does"]
 D --> E["Union result: [1,10]"]
```

Keep the running component. This invariant explains why checking raw adjacent rows is insufficient for union after nested input. Checking whether any overlap exists is a different query, and reporting every overlapping pair is different again. Five identical intervals have one union component, ten intersecting pairs and depth five. Sorting does not remove an output-size lower bound when the requested answer itself contains quadratically many pairs.

A genuine unsorted counterexample is `[[3,5],[1,2],[6,8]]`: seeing the next start below the current end alone does not establish an intersection when starts can move backwards. Sorting preserves its three separate components. The original example that labelled a correctly computed `[0,5]` union as wrong is replaced by this actual gap failure. An already ordered stream can use the scan directly; these implementations sort arbitrary resident input rather than asserting a universal sorting lower bound for every interval problem.

```python
from interval_models import merge_closed
assert merge_closed([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]
assert merge_closed([[1,10],[2,3],[4,5]]) == [[1,10]]
assert merge_closed([[3,5],[1,2],[6,8]]) == [[1,2],[3,5],[6,8]]
```

The default implementations preserve input order and endpoints, and every returned row is independently owned. The explicitly mutating `merge_in_place_owned` and `mergeInPlaceOwned` retain the useful original algorithm: they reorder the caller’s collection, modify component rows and return aliases. The choice is an ownership contract. An outer-array copy alone does not copy inner endpoint arrays, and sorting plus returned rows still requires workspace even in a mutating API. Shape, type and range checks precede all owned writes. The input must stay stable during an operation: owning the result prevents later output edits from affecting the caller, but it does not synchronize a caller that changes endpoint rows while validation or sorting is still using them.

## Insertion has three phases under a canonical-input promise

Assume the closed input already lists sorted, strictly separated components. Copy rows ending before the new start, absorb rows whose starts reach the expanding new end, then copy the untouched suffix. During absorption, the new end can grow, so the next overlap test must use its updated value. This is a linear pass because the canonical input has already solved ordering and internal overlap.

```mermaid
flowchart LR
 A["Canonical rows plus new [4,8]"] --> B["Before: retain [1,2]"]
 B --> C["Absorb [3,5], [6,7], [8,10]"]
 C --> D["Expanding component becomes [3,10]"]
 D --> E["After: retain [12,16]"]
```

```python
from interval_models import insert_closed
rows = [[1,2],[3,5],[6,7],[8,10],[12,16]]
added = [4,8]
assert insert_closed(rows,added) == [[1,2],[3,10],[12,16]]
assert added == [4,8]
assert insert_closed([], [2,2]) == [[2,2]]
```

Arbitrary overlapping or unsorted input must be normalized first or handled by an API with a different contract. The supplied Python and Java insertion functions validate the canonical promise before returning a result and copy both retained and merged rows. The original Java method deliberately updated `newInterval` and reused other arrays; the new caller-preserving interface makes those ownership decisions explicit without calling every mutating implementation invalid.

## Rooms allocated and meetings active are different heap states

For half-open positive-duration bookings, sort starts and keep one latest finish per allocated room. If the smallest finish is at most the next start, reuse that room by replacing its finish; otherwise allocate another room. Other rooms that are already idle may remain in the heap. Consequently its size never decreases, and the final size counts allocated rooms rather than only currently active bookings.

The one-pop `if` in the original method is a valid implementation of that state. A different active-only heap removes every ended meeting with a `while`, inserts the new meeting and retains the maximum size seen. Returning its final size would lose an earlier busy period. For `[[0,10],[1,2],[11,12]]`, two rooms are necessary near time 1, although only one meeting is active when the last booking starts.

```mermaid
flowchart TD
 A["At most one replacement per new booking"] --> B["Heap retains one finish per allocated room"]
 B --> C["Final size is the allocation count"]
 D["Remove every ended booking"] --> E["Heap represents only currently active meetings"]
 E --> F["Retain maximum size; final active size may be smaller"]
```

A proof establishes optimality without a throughput claim. Every moment with d simultaneous bookings needs at least d rooms. When the allocation algorithm opens room d+1, all d existing rooms have finish times later than the next start, which puts their bookings and the new booking at a common instant and proves that every feasible schedule also needs d+1 rooms. The algorithm only increases allocation when such a lower-bound witness exists, so it meets the maximum depth. The [authored Princeton scheduling notes](https://www.cs.princeton.edu/~wayne/kleinberg-tardos/pdf/04GreedyAlgorithmsI.pdf) develop this earliest-start partitioning argument.

```python
from interval_models import allocate_rooms, minMeetingRooms, active_rooms, minMeetingRoomsSweep
rows = [[0,10],[1,2],[11,12]]
assert minMeetingRooms(rows) == active_rooms(rows) == minMeetingRoomsSweep(rows) == 2
assert sum(start <= 11 < end for start,end in rows) == 1
assert allocate_rooms([[1,2],[2,3],[2,2]]) == (1,[0,0,-1])
```

The allocation result includes room IDs in original input order, with -1 for empty bookings. The heap reuses the earliest stored finish, which need not belong to the lowest room ID when several rooms are idle. All three counting implementations ignore empty half-open bookings, resolving the original heap/sweep disagreement on `[5,5]`. Actual original native execution confirms both that disagreement and the correctness of its quiet-tail allocation count. Reusable room state, rather than a blanket ban on one-pop algorithms, explains the difference.

## Event order follows the endpoint model

A sweep creates a +1 start event and a -1 end event. Under half-open semantics, process ends before starts at equal coordinates; under closed semantics, process starts before ends because a shared endpoint belongs to both intervals. Empty half-open bookings are removed before event creation, so an isolated end cannot drive the active count below zero. A closed singleton instead has a real start/end pair and contributes one at its point.

```mermaid
flowchart TD
 A["One interval ends where another begins"] --> B["Half-open: end before start; reuse capacity"]
 A --> C["Closed: start before end; shared point adds depth"]
 D["Half-open [t,t) is empty"] --> E["Create no booking events"]
 E --> F["Active counts remain nonnegative"]
```

```python
from interval_models import sweep_trace
rows = [[0,1],[1,2]]
assert sweep_trace(rows)[0] == 1
assert sweep_trace(rows,closed=True)[0] == 2
peak,trace = sweep_trace([[0,30],[5,10],[15,20]])
assert peak == 2
assert [active for _,_,active in trace] == [1,2,1,2,1,0]
```

![[../figures/interval-room-timeline.png]]

The figure uses the same executable allocation and sweep models. Its allocation count remains two after the early busy period, while current occupancy falls to zero and later becomes one. This is a coordinate/state model, not a live calendar or timing benchmark. For actual calendar exchange, [RFC 5545’s VEVENT rules](https://www.rfc-editor.org/rfc/rfc5545.html) specify an inclusive `DTSTART` and non-inclusive `DTEND`. Resolve the timestamp, time-zone and recurrence policy before applying an integer-coordinate algorithm; a displayed local time is not itself a complete ordering key.

## Two pointers preserve closed intersection points

For canonical closed lists A and B, intersect their current rows using `[max(starts),min(ends)]` when the lower bound does not exceed the upper bound. Advance the row with the earlier end: any future row in the opposite canonical list starts beyond that end, so the exhausted row cannot contribute another intersection. Equal ends permit advancing either side; the implementation advances B and remains correct.

```mermaid
flowchart LR
 A["A has one long interval [0,100]"] --> C["Intersect with each current B row"]
 B["B has many separated short intervals"] --> C
 C --> D["Earlier B end advances its pointer"]
 D --> E["Many output rows are possible despite len(A)=1"]
```

```python
from interval_models import intervalIntersection
a = [[0,2],[5,10],[13,23]]
b = [[1,5],[8,12],[15,24]]
assert intervalIntersection(a,b) == [[1,2],[5,5],[8,10],[15,23]]
shorts = [[i,i+1] for i in range(1,20,2)]
assert intervalIntersection([[0,100]],shorts) == shorts
```

The cursor scan takes O(N+M) work after the linear canonical checks and O(1) cursor state excluding output. For nonempty canonical lists, an alternating sequence of earlier ends can emit up to N+M-1 intersections, so retaining only a bound based on the shorter input would omit the storage needed for answers produced against many rows of the other list. Inputs with internal overlaps need a declared normalization or pair-labelled query instead; silently treating every sorted list as canonical can produce overlapping or missing pair records. Returned intersections are new rows and preserve singleton contacts such as `[5,5]`.

## Selecting activities does not preserve every booking

To maximize the number of compatible positive-duration half-open activities, sort by finish and select the earliest finishing compatible next activity. Replacing an optimal first choice with that earlier finish leaves at least as much space for the remaining choices, and the exchange argument repeats. This optimizes cardinality, while room allocation must accommodate every booking and union preserves covered points. Those objectives cannot share a correctness proof merely because they all sort endpoints.

```mermaid
flowchart LR
 A["Activities: long [0,3), short [0,1), short [1,2)"] --> B["Earliest finish selects two short activities"]
 B --> C["Maximum cardinality is two"]
 B --> D["With weights 10,4,4 the selected value is eight"]
 D --> E["Weighted optimum is the long activity worth ten"]
```

```python
from interval_models import select_activities, remove_covered
rows = [[0,3],[0,1],[1,2]]
chosen = select_activities(rows)
assert len(chosen) == 2
assert sum([10,4,4][i] for i in chosen) == 8
assert remove_covered([[0,4],[1,2],[0,4]]) == [0]
```

Weighted scheduling needs a different recurrence or algorithm; [[greedy-algorithms]] explains why feasible exchanges depend on the objective. The independent brute-force subset reference checks this chapter’s unweighted selection model, and zero-duration activities are rejected there rather than silently assigned a reward convention. Containment is another query: sorting by start ascending and end descending lets a running furthest end identify covered spans. Identical spans retain their earliest original representative in the provided helper; it does not delete every duplicate and lose the union.

## The partial-order connection has precise assumptions

The original Dilworth reference can be made exact. For closed intervals, define I before J when `end(I) < start(J)`. A chain is a sequence that can share one room, while an antichain consists of pairwise intersecting intervals. For a finite collection of intervals, pairwise intersection gives a common point: the greatest start does not exceed the smallest end. Thus the largest antichain has the maximum overlap depth, and Dilworth’s minimum chain partition gives the minimum resource count.

```mermaid
flowchart TD
 A["Order closed intervals by end(I) < start(J)"] --> B["Chains are compatible room schedules"]
 A --> C["Antichains are pairwise-overlapping intervals"]
 C --> D["Interval property gives a common point"]
 D --> E["Largest antichain equals maximum depth"]
 B --> F["Dilworth: minimum chain partition equals antichain width"]
 E --> F
```

Keller and Trotter’s [Dilworth section](https://www.appliedcombinatorics.org/book/s_posets_dilworth.html) states and proves the theorem, and their [interval-order section](https://www.appliedcombinatorics.org/book/s_posets_intervalorder.html) gives the strict closed-endpoint representation. Positive half-open bookings use `end(I) <= start(J)` instead; excluding empty bookings keeps this a strict ordering. This interpretation preserves the theorem’s useful connection without claiming it covers arbitrary processors, setup times or multi-resource conflicts. The direct room-allocation proof above supplies a constructive algorithm for this particular interval model.

## Costs, representations and complete programs

These arbitrary-input union, room and sweep implementations sort, giving O(N log(N+1)) work and O(N) total workspace/output. The allocation frontier alone holds one finish per allocated room; readonly snapshots, assignments and sorting storage are additional. Canonical insertion is O(N), and two-list intersection is O(N+M+R) including its R output rows. Already ordered endpoint streams, a bounded coordinate universe or a different query can change the cost; a heap is not compulsory for every interval task. These bounds count comparisons and output records, while arbitrary-precision endpoint arithmetic has its own bit cost.

Count points and measure length separately. `[2,2]` is nonempty as a closed set but has zero real-line length. Summing original durations double-counts overlaps; sum lengths of normalized components for union measure. A numeric IP range is not automatically one CIDR prefix either, because prefix alignment imposes another representation constraint. For a client that keeps labelled bookings, retain their identities separately from endpoint normalization, because one merged region can combine many meetings that need different rooms at the same time and cannot be recovered from the two union endpoints alone.

```python
from interval_models import covered_length, merge_half_open, overlaps
assert covered_length([[1,3],[5,7]]) == 4
assert covered_length([[2,2]]) == 0
assert merge_half_open([[1,2],[2,3]]) == [[1,3]]
assert merge_half_open([[1,2],[2,3]],coalesce_touch=False) == [[1,2],[2,3]]
assert not overlaps([1,2],[2,3],closed=False)
```

Save the Kotlin program as `Intervals.kt`, compile with `kotlinc Intervals.kt -include-runtime -d intervals.jar` and run `java -jar intervals.jar`. It preserves the original merge and two room-counting families, adds caller-preserving and explicitly owned variants, and distinguishes allocated from active heap state. Java’s complete insertion program follows and can be run with `javac IntervalInsert.java` then `java IntervalInsert`.

```kotlin
package intervals

import java.util.PriorityQueue

private data class Span(val start:Int,val end:Int,val id:Int)
private fun checked(rows:Array<IntArray>):List<Span> {
    for(row in rows)require(row.size==2 && row[0]<=row[1])
    return rows.mapIndexed { i,row -> Span(row[0],row[1],i) }
}

// Read-only input; every result row is newly owned.
fun merge(intervals:Array<IntArray>):Array<IntArray> {
    val ordered=checked(intervals).sortedWith(compareBy<Span>{it.start}.thenBy{it.end})
    val result=ArrayList<IntArray>()
    for(row in ordered) {
        if(result.isNotEmpty() && row.start<=result.last()[1])
            result.last()[1]=maxOf(result.last()[1],row.end)
        else result.add(intArrayOf(row.start,row.end))
    }
    return result.toTypedArray()
}

// Explicitly owned variant: changes input ordering/endpoints and returns aliases.
fun mergeInPlaceOwned(intervals:Array<IntArray>):Array<IntArray> {
    checked(intervals)
    intervals.sortBy{it[0]}
    val result=ArrayList<IntArray>()
    for(row in intervals) {
        if(result.isNotEmpty() && row[0]<=result.last()[1])
            result.last()[1]=maxOf(result.last()[1],row[1])
        else result.add(row)
    }
    return result.toTypedArray()
}

// One finish per allocated room, including rooms now idle; final size is the answer.
fun minMeetingRooms(intervals:Array<IntArray>):Int {
    val ordered=checked(intervals).filter{it.start<it.end}.sortedBy{it.start}
    val ends=PriorityQueue<Int>()
    for(row in ordered) {
        if(ends.isNotEmpty() && ends.peek()<=row.start)ends.remove()
        ends.add(row.end)
    }
    return ends.size
}

// Active-only heap: remove every ended booking and retain the historical peak.
fun minMeetingRoomsActive(intervals:Array<IntArray>):Int {
    val ordered=checked(intervals).filter{it.start<it.end}.sortedBy{it.start}
    val ends=PriorityQueue<Int>()
    var peak=0
    for(row in ordered) {
        while(ends.isNotEmpty() && ends.peek()<=row.start)ends.remove()
        ends.add(row.end);peak=maxOf(peak,ends.size)
    }
    return peak
}

fun minMeetingRoomsSweep(intervals:Array<IntArray>):Int {
    val rows=checked(intervals)
    val events=ArrayList<Pair<Int,Int>>()
    for(row in rows)if(row.start<row.end) {
        events.add(row.start to 1)
        events.add(row.end to -1)
    }
    events.sortWith(compareBy<Pair<Int,Int>>{it.first}.thenBy{it.second})
    var active=0;var peak=0
    for((_,delta)in events) { active+=delta;peak=maxOf(peak,active) }
    return peak
}

fun main() {
    check(merge(arrayOf(intArrayOf(1,3),intArrayOf(2,6),intArrayOf(8,10),intArrayOf(15,18))).contentDeepEquals(arrayOf(intArrayOf(1,6),intArrayOf(8,10),intArrayOf(15,18))))
    check(merge(arrayOf(intArrayOf(1,10),intArrayOf(2,3),intArrayOf(4,5))).contentDeepEquals(arrayOf(intArrayOf(1,10))))
    val quiet=arrayOf(intArrayOf(0,10),intArrayOf(1,2),intArrayOf(11,12))
    check(minMeetingRooms(quiet)==2)
    check(minMeetingRoomsActive(quiet)==2)
    check(minMeetingRoomsSweep(quiet)==2)
    check(minMeetingRooms(arrayOf(intArrayOf(2,2)))==0)
    val caller=arrayOf(intArrayOf(3,5),intArrayOf(1,4));val result=merge(caller);result[0][1]=99
    check(caller[0].contentEquals(intArrayOf(3,5))&&caller[1].contentEquals(intArrayOf(1,4)))
    val owned=arrayOf(intArrayOf(3,5),intArrayOf(1,4));val alias=mergeInPlaceOwned(owned)
    check(alias[0]===owned[0]&&owned[0].contentEquals(intArrayOf(1,5)))
    println("8 Kotlin interval main assertions passed")
}
```

```java
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class IntervalInsert {
    private IntervalInsert() {}
    private static void require(boolean value,String message) {
        if(!value)throw new IllegalArgumentException(message);
    }
    private static void row(int[] value) {
        require(value!=null && value.length==2 && value[0]<=value[1],"ordered endpoint pair required");
    }
    public static int[][] insert(int[][] intervals,int[] newInterval) {
        require(intervals!=null,"interval array required");
        row(newInterval);
        for(int i=0;i<intervals.length;i++) {
            row(intervals[i]);
            if(i>0)require(intervals[i-1][1]<intervals[i][0],"canonical sorted closed intervals required");
        }
        int start=newInterval[0],end=newInterval[1],i=0;
        List<int[]> result=new ArrayList<>();
        while(i<intervals.length && intervals[i][1]<start)result.add(intervals[i++].clone());
        while(i<intervals.length && intervals[i][0]<=end) {
            start=Math.min(start,intervals[i][0]);
            end=Math.max(end,intervals[i][1]);
            i++;
        }
        result.add(new int[]{start,end});
        while(i<intervals.length)result.add(intervals[i++].clone());
        return result.toArray(new int[0][]);
    }
    private static void check(boolean value) { if(!value)throw new AssertionError(); }
    public static void main(String[] args) {
        check(Arrays.deepEquals(insert(new int[][]{{1,3},{6,9}},new int[]{2,5}),new int[][]{{1,5},{6,9}}));
        check(Arrays.deepEquals(insert(new int[][]{{1,2},{3,5},{6,7},{8,10},{12,16}},new int[]{4,8}),new int[][]{{1,2},{3,10},{12,16}}));
        check(Arrays.deepEquals(insert(new int[0][],new int[]{1,1}),new int[][]{{1,1}}));
        int[][] rows={{1,2},{6,8}};int[] added={3,4};int[][] result=insert(rows,added);result[0][1]=99;result[1][1]=100;
        check(Arrays.deepEquals(rows,new int[][]{{1,2},{6,8}})&&Arrays.equals(added,new int[]{3,4}));
        System.out.println("4 Java interval main assertions passed");
    }
}
```

Run `python3 check_intervals.py` from the examples directory for 32 named Python suites, eight Python fragments, the complete Kotlin/Java programs and their separate conditions. Independent endpoint-cell membership, point depth, feasible subsets and all-pairs containment references verify the contracts. The cell oracle probes between integer endpoints as well as at them, so it cannot mistake two singleton points for a filled real interval. Original native observations document ownership and zero-duration differences separately from corrected examples.

For further study, Cormen and coauthors’ [book/errata route](https://www.cs.dartmouth.edu/~thc/) supplies activity-selection background; [Keller and Trotter’s open book](https://www.appliedcombinatorics.org/book/app-comb-2.html) develops partial orders. The [publisher catalogue for de Berg, Cheong, van Kreveld and Overmars](https://doi.org/10.1007/978-3-540-77974-2) identifies *Computational Geometry*, third edition (2008), and its line-segment-intersection chapter. These reading routes are distinguished from inspecting a full book. Java’s [PriorityQueue reference](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/PriorityQueue.html) documents the queue operations behind the native models.

Practice routes cover [merge](https://leetcode.com/problems/merge-intervals/), [insert](https://leetcode.com/problems/insert-interval/), [room count](https://leetcode.com/problems/meeting-rooms-ii/), [intersections](https://leetcode.com/problems/interval-list-intersections/), [compatible selection](https://leetcode.com/problems/non-overlapping-intervals/), [meeting compatibility](https://leetcode.com/problems/meeting-rooms/) and [covered spans](https://leetcode.com/problems/remove-covered-intervals/). Original supplementary routes remain at [Medium](https://medium.com/@piyushkashyap045/master-the-merge-intervals-pattern-your-secret-weapon-for-coding-interviews-aec54eb9023b), [the course article](https://medium.com/codex/grokking-the-coding-interview-pattern-merge-interval-6e6b1e9e038c) and [GeeksforGeeks](https://www.geeksforgeeks.org/merging-intervals/); they are navigation rather than this chapter’s claim evidence. No current problem difficulty or interview prevalence is inferred from those links.

Before continuing, explain why an empty booking differs from a closed singleton, why a one-pop allocation heap may retain idle rooms, and why intersection output can exceed the shorter input length. Construct a nested-input failure for raw-adjacent union and distinguish overlap, union measure and labelled-pair reporting. Continue to [[string-algorithms-advanced]] for representation and matching contracts, or use [[patterns-overview]] to connect the reviewed algorithm routes.
