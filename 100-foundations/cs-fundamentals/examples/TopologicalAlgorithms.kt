package topopatterns

import graphintro.Graph
import graphintro.Edge
import graphintro.Arc
import graphalg.Route
import java.math.BigInteger
import java.util.PriorityQueue

private fun rows(graph: Graph): List<List<Arc>> {
    require(graph.directed)
    return List(graph.size) { graph.neighbors(it) }
}
private fun degrees(rows: List<List<Arc>>): IntArray {
    val result=IntArray(rows.size)
    for(row in rows)for(arc in row)result[arc.to]++
    return result
}
data class Topology(val order: List<Int>?,val prefix: List<Int>,val blocked: List<Int>,val unique: Boolean?)
fun kahn(graph: Graph,lexical: Boolean=false): Topology {
    val adjacency=rows(graph);val degree=degrees(adjacency)
    val queue=ArrayDeque<Int>();val heap=PriorityQueue<Int>()
    fun add(vertex: Int) { if(lexical)heap.add(vertex)else queue.addLast(vertex) }
    fun size()=if(lexical)heap.size else queue.size
    for(vertex in degree.indices)if(degree[vertex]==0)add(vertex)
    val result=mutableListOf<Int>();var unique=true
    while(size()>0) {
        unique=unique && size()==1
        val vertex=if(lexical)heap.remove()else queue.removeFirst();result.add(vertex)
        for(arc in adjacency[vertex]) {
            degree[arc.to]--
            if(degree[arc.to]==0)add(arc.to)
        }
    }
    val prefix=result.toList()
    return if(result.size==graph.size)Topology(prefix,prefix,emptyList(),unique)
    else Topology(null,prefix,degree.indices.filter { degree[it]>0 },null)
}
fun courseGraph(n: Int,prerequisites: List<Pair<Int,Int>>)=Graph(n,prerequisites.map { (course,before) -> Edge(before,course) },true)
fun canFinish(n: Int,prerequisites: List<Pair<Int,Int>>)=kahn(courseGraph(n,prerequisites)).order!=null
fun findOrder(n: Int,prerequisites: List<Pair<Int,Int>>)=kahn(courseGraph(n,prerequisites)).order
fun findOrderDFS(n: Int,prerequisites: List<Pair<Int,Int>>)=courseGraph(n,prerequisites).dfsTopological()
fun generations(graph: Graph): List<List<Int>>? {
    val adjacency=rows(graph);val degree=degrees(adjacency);val ready=ArrayDeque<Int>()
    for(v in degree.indices)if(degree[v]==0)ready.addLast(v)
    val result=mutableListOf<List<Int>>();var count=0
    while(ready.isNotEmpty()) {
        val layer=mutableListOf<Int>()
        repeat(ready.size) {
            val vertex=ready.removeFirst();layer.add(vertex);count++
            for(arc in adjacency[vertex]) { degree[arc.to]--;if(degree[arc.to]==0)ready.addLast(arc.to) }
        }
        result.add(layer.toList())
    }
    return if(count==graph.size)result else null
}
fun longestRoute(graph: Graph,start: Int,target: Int): Route? {
    require(graph.directed && start in 0 until graph.size && target in 0 until graph.size)
    val order=graph.dfsTopological() ?: throw IllegalArgumentException("DAG required")
    val adjacency=rows(graph);val distance=arrayOfNulls<BigInteger>(graph.size)
    val parent=IntArray(graph.size) { -1 };val parentEdge=IntArray(graph.size) { -1 };distance[start]=BigInteger.ZERO
    for(vertex in order) {
        val value=distance[vertex] ?: continue
        for(arc in adjacency[vertex]) {
            val candidate=value+arc.weight;val old=distance[arc.to]
            if(old==null || candidate>old) { distance[arc.to]=candidate;parent[arc.to]=vertex;parentEdge[arc.to]=arc.edgeId }
        }
    }
    val cost=distance[target] ?: return null
    val vertices=mutableListOf(target);val edges=mutableListOf<Int>();var cursor=target
    while(cursor!=start) { edges.add(parentEdge[cursor]);cursor=parent[cursor];vertices.add(cursor) }
    vertices.reverse();edges.reverse();return Route(cost,vertices,edges)
}
data class Critical(val starts: List<BigInteger>,val finishes: List<BigInteger>,val makespan: BigInteger,val path: List<Int>)
fun criticalPath(graph: Graph,durations: List<BigInteger>): Critical {
    require(graph.directed && durations.size==graph.size && durations.all { it>=BigInteger.ZERO })
    val order=kahn(graph).order ?: throw IllegalArgumentException("DAG required")
    if(graph.size==0)return Critical(emptyList(),emptyList(),BigInteger.ZERO,emptyList())
    val adjacency=rows(graph);val starts=MutableList(graph.size) { BigInteger.ZERO };val finishes=starts.toMutableList()
    val parent=IntArray(graph.size) { -1 }
    for(vertex in order) {
        finishes[vertex]=starts[vertex]+durations[vertex]
        for(arc in adjacency[vertex])if(parent[arc.to]== -1 || finishes[vertex]>starts[arc.to]) {
            starts[arc.to]=finishes[vertex];parent[arc.to]=vertex
        }
    }
    var sink=-1
    for(vertex in adjacency.indices)if(adjacency[vertex].isEmpty() && (sink<0 || finishes[vertex]>finishes[sink]))sink=vertex
    check(sink>=0)
    val path=mutableListOf<Int>();var cursor=sink
    while(cursor>=0) { path.add(cursor);cursor=parent[cursor] }
    path.reverse();return Critical(starts.toList(),finishes.toList(),finishes[sink],path)
}
