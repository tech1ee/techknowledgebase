package graphintro

import java.math.BigInteger
import java.util.PriorityQueue

data class Edge(val from:Int,val to:Int,val weight:BigInteger=BigInteger.ONE)
data class Arc(val to:Int,val weight:BigInteger,val edgeId:Int)
data class BreadthResult(val order:List<Int>,val distance:IntArray,val parent:IntArray)

class Graph(val size:Int, edges:List<Edge> = emptyList(), val directed:Boolean=false) {
    private val rows:Array<MutableList<Arc>>
    private val saved:List<Edge>
    init {
        require(size>=0)
        rows=Array(size){mutableListOf()}
        saved=edges.toList()
        for((id,edge)in saved.withIndex()){
            vertex(edge.from);vertex(edge.to)
            rows[edge.from].add(Arc(edge.to,edge.weight,id))
            if(!directed)rows[edge.to].add(Arc(edge.from,edge.weight,id))
        }
    }
    private fun vertex(v:Int){require(v in 0 until size)}
    fun neighbors(v:Int):List<Arc>{vertex(v);return rows[v].toList()}
    fun bfs(start:Int):BreadthResult {
        vertex(start)
        val distance=IntArray(size){-1};val parent=IntArray(size){-1}
        val order=mutableListOf<Int>();val queue=ArrayDeque<Int>()
        distance[start]=0;queue.addLast(start)
        while(queue.isNotEmpty()){
            val u=queue.removeFirst();order.add(u)
            for(a in rows[u])if(distance[a.to]==-1){
                distance[a.to]=distance[u]+1;parent[a.to]=u;queue.addLast(a.to)
            }
        }
        return BreadthResult(order,distance,parent)
    }
    fun shortestPath(start:Int,end:Int):List<Int>? {
        vertex(start);vertex(end)
        val result=bfs(start)
        if(result.distance[end]==-1)return null
        val path=mutableListOf<Int>();var u=end
        while(u!=-1){path.add(u);u=result.parent[u]}
        path.reverse();return path
    }
    private data class Frame(val vertex:Int,var next:Int=0,val parentEdge:Int=-1)
    fun dfs(start:Int):Pair<List<Int>,List<Int>> {
        vertex(start)
        val seen=BooleanArray(size);val pre=mutableListOf(start);val post=mutableListOf<Int>()
        val stack=ArrayDeque<Frame>();stack.addLast(Frame(start));seen[start]=true
        while(stack.isNotEmpty()){
            val f=stack.last()
            if(f.next==rows[f.vertex].size){post.add(f.vertex);stack.removeLast()}
            else{
                val v=rows[f.vertex][f.next++].to
                if(!seen[v]){seen[v]=true;pre.add(v);stack.addLast(Frame(v))}
            }
        }
        return pre to post
    }
    fun components():Pair<Int,IntArray> {
        require(!directed)
        val label=IntArray(size){-1};var count=0
        for(start in 0 until size)if(label[start]==-1){
            val stack=ArrayDeque<Int>();stack.addLast(start);label[start]=count
            while(stack.isNotEmpty()){
                val u=stack.removeLast()
                for(a in rows[u])if(label[a.to]==-1){label[a.to]=count;stack.addLast(a.to)}
            }
            count++
        }
        return count to label
    }
    fun undirectedCycle():Boolean {
        require(!directed)
        val seen=BooleanArray(size)
        for(start in 0 until size)if(!seen[start]){
            val stack=ArrayDeque<Frame>();stack.addLast(Frame(start));seen[start]=true
            while(stack.isNotEmpty()){
                val f=stack.last()
                if(f.next==rows[f.vertex].size){stack.removeLast();continue}
                val a=rows[f.vertex][f.next++]
                if(a.edgeId==f.parentEdge)continue
                if(seen[a.to])return true
                seen[a.to]=true;stack.addLast(Frame(a.to,parentEdge=a.edgeId))
            }
        }
        return false
    }
    fun dfsTopological():List<Int>? {
        require(directed)
        val color=IntArray(size);val finish=mutableListOf<Int>()
        for(start in 0 until size)if(color[start]==0){
            val stack=ArrayDeque<Frame>();stack.addLast(Frame(start));color[start]=1
            while(stack.isNotEmpty()){
                val f=stack.last()
                if(f.next==rows[f.vertex].size){color[f.vertex]=2;finish.add(f.vertex);stack.removeLast()}
                else{
                    val v=rows[f.vertex][f.next++].to
                    if(color[v]==1)return null
                    if(color[v]==0){color[v]=1;stack.addLast(Frame(v))}
                }
            }
        }
        finish.reverse();return finish
    }
    fun topological():List<Int>? {
        require(directed)
        val degree=IntArray(size)
        for(row in rows)for(a in row)degree[a.to]=Math.addExact(degree[a.to],1)
        val queue=ArrayDeque<Int>();val result=mutableListOf<Int>()
        for(v in 0 until size)if(degree[v]==0)queue.addLast(v)
        while(queue.isNotEmpty()){
            val u=queue.removeFirst();result.add(u)
            for(a in rows[u]){degree[a.to]--;if(degree[a.to]==0)queue.addLast(a.to)}
        }
        return if(result.size==size)result else null
    }
    private data class Pending(val distance:BigInteger,val vertex:Int)
    fun dijkstra(start:Int):List<BigInteger?> {
        vertex(start);require(saved.all{it.weight.signum()>=0})
        val distance=arrayOfNulls<BigInteger>(size);distance[start]=BigInteger.ZERO
        val queue=PriorityQueue<Pending>(compareBy<Pending>{it.distance}.thenBy{it.vertex})
        queue.add(Pending(BigInteger.ZERO,start))
        while(queue.isNotEmpty()){
            val item=queue.remove()
            if(item.distance!=distance[item.vertex])continue
            for(a in rows[item.vertex]){
                val candidate=item.distance+a.weight;val old=distance[a.to]
                if(old==null||candidate<old){distance[a.to]=candidate;queue.add(Pending(candidate,a.to))}
            }
        }
        return distance.toList()
    }
}
