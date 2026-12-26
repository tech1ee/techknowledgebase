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
