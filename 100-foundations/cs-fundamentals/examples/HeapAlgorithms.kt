package heaps

import java.util.PriorityQueue

/** Integer min-heap. Array growth is separate from bounded-height sift work. */
class MinHeap(values:IntArray=intArrayOf()) {
    private val data=ArrayList<Int>(values.size)
    var comparisons=0L
        private set
    val size:Int get()=data.size
    init{build(values)}
    private fun less(a:Int,b:Int):Boolean{comparisons++;return a<b}
    private fun swap(a:Int,b:Int){val value=data[a];data[a]=data[b];data[b]=value}
    fun build(values:IntArray){
        data.clear();for(value in values)data.add(value);comparisons=0
        for(i in data.size/2-1 downTo 0)siftDown(i)
    }
    fun peek():Int {if(data.isEmpty())throw NoSuchElementException("empty heap");return data[0]}
    fun push(value:Int){
        data.add(value);var i=data.lastIndex
        while(i>0){val p=(i-1)/2;if(!less(data[i],data[p]))break;swap(i,p);i=p}
    }
    fun pop():Int{
        val answer=peek();val last=data.removeAt(data.lastIndex)
        if(data.isNotEmpty()){data[0]=last;siftDown(0)}
        return answer
    }
    private fun siftDown(start:Int){
        var i=start
        // Test for an existing child before computing 2*i+1.
        while(i<data.size/2){
            var child=2*i+1
            if(child+1<data.size && less(data[child+1],data[child]))child++
            if(!less(data[child],data[i]))return
            swap(i,child);i=child
        }
    }
    fun snapshot():List<Int> = data.toList()
    fun validate(){for(i in 1 until data.size)check(data[(i-1)/2]<=data[i])}
}

/** Descending result, duplicates retained; k > input size returns all input. */
fun topKLargest(values:IntArray,k:Int):List<Int>{
    require(k>=0)
    if(k==0)return emptyList()
    val queue=PriorityQueue<Int>()
    for(value in values){if(queue.size<k)queue.offer(value)else if(value>queue.peek()){queue.poll();queue.offer(value)}}
    return queue.toList().sortedDescending()
}
fun kthLargest(values:IntArray,k:Int):Int{require(k in 1..values.size);return topKLargest(values,k).last()}

class MedianFinder{
    private val lower=PriorityQueue<Int>(compareByDescending{it})
    private val upper=PriorityQueue<Int>()
    fun add(value:Int){
        lower.offer(value);upper.offer(lower.poll())
        if(upper.size>lower.size)lower.offer(upper.poll())
    }
    fun median():Double{
        if(lower.isEmpty())throw NoSuchElementException("empty stream")
        return if(lower.size>upper.size)lower.peek().toDouble()
        else (lower.peek().toLong()+upper.peek().toLong())/2.0
    }
    fun validate(){check(lower.size==upper.size || lower.size==upper.size+1);check(upper.isEmpty()||lower.peek()<=upper.peek())}
}

fun mergeSorted(inputs:List<List<Int>>):List<Int>{
    for(values in inputs)for(i in 1 until values.size)require(values[i-1]<=values[i])
    data class Cursor(val value:Int,val source:Int,val index:Int)
    val queue=PriorityQueue<Cursor>(compareBy<Cursor>{it.value}.thenBy{it.source})
    for((source,values)in inputs.withIndex())if(values.isNotEmpty())queue.offer(Cursor(values[0],source,0))
    val result=mutableListOf<Int>()
    while(queue.isNotEmpty()){
        val current=queue.poll();result.add(current.value);val next=current.index+1
        if(next<inputs[current.source].size)queue.offer(Cursor(inputs[current.source][next],current.source,next))
    }
    return result
}

/** Nonpreemptive jobs, all ready at zero, one processor; returns total waiting. */
fun totalWaitingShortestFirst(durations:IntArray):Long{
    require(durations.all{it>=0})
    val queue=PriorityQueue<Int>();for(value in durations)queue.offer(value)
    var elapsed=0L;var total=0L
    while(queue.isNotEmpty()){total=Math.addExact(total,elapsed);elapsed=Math.addExact(elapsed,queue.poll().toLong())}
    return total
}
fun distanceSquared(x:Int,y:Int):Long{
    require(x in -1_000_000_000..1_000_000_000 && y in -1_000_000_000..1_000_000_000)
    return x.toLong()*x.toLong()+y.toLong()*y.toLong()
}
