package flowstudy

import java.math.BigInteger

data class Edge(val from:Int,val to:Int,val capacity:BigInteger)
data class FlowResult(val value:BigInteger,val flows:List<BigInteger>,val sourceSide:Set<Int>,val cutEdges:List<Int>,val algorithm:String,val augmentations:BigInteger,val phaseLevels:List<Int>,val cancellationArcs:BigInteger)
class FlowNetwork(val size:Int,edges:List<Edge> = emptyList()){
    val edges:List<Edge> = java.util.Collections.unmodifiableList(edges.toList())
    init{require(size>=0&&this.edges.size<=Int.MAX_VALUE/2);for(e in this.edges)require(e.from in 0 until size&&e.to in 0 until size&&e.capacity.signum()>=0)}
    fun terminals(source:Int,sink:Int){require(source in 0 until size&&sink in 0 until size&&source!=sink)}
    private data class Parent(val vertex:Int,val arc:Int)
    private data class Frame(val vertex:Int,var next:Int=0)
    fun solve(source:Int,sink:Int,algorithm:String="dinic"):FlowResult{
        terminals(source,sink);require(algorithm in listOf("dfs","edmonds_karp","dinic"))
        val adjacency=Array(size){mutableListOf<Int>()};val to=mutableListOf<Int>();val remaining=mutableListOf<BigInteger>()
        for(e in edges){val i=to.size;to.add(e.to);to.add(e.from);remaining.add(e.capacity);remaining.add(BigInteger.ZERO);adjacency[e.from].add(i);adjacency[e.to].add(i+1)}
        var value=BigInteger.ZERO;var augmentations=BigInteger.ZERO;var cancellations=BigInteger.ZERO;val phases=mutableListOf<Int>()
        fun restore(parent:Map<Int,Parent>):List<Int>{val path=mutableListOf<Int>();var v=sink;while(v!=source){val p=parent.getValue(v);path.add(p.arc);v=p.vertex};path.reverse();return path}
        fun bfsPath():List<Int>?{
            val parent=mutableMapOf(source to Parent(source,-1));val queue=ArrayDeque<Int>();queue.addLast(source)
            while(queue.isNotEmpty()){val u=queue.removeFirst();for(i in adjacency[u]){val v=to[i];if(remaining[i].signum()>0&&v !in parent){parent[v]=Parent(u,i);if(v==sink)return restore(parent);queue.addLast(v)}}}
            return null
        }
        fun dfsPath():List<Int>?{
            val parent=mutableMapOf(source to Parent(source,-1));val stack=ArrayDeque<Frame>();stack.addLast(Frame(source))
            while(stack.isNotEmpty()){
                val frame=stack.last();val u=frame.vertex
                if(frame.next==adjacency[u].size){stack.removeLast();continue}
                val i=adjacency[u][frame.next++];val v=to[i]
                if(remaining[i].signum()>0&&v !in parent){parent[v]=Parent(u,i);if(v==sink)return restore(parent);stack.addLast(Frame(v))}
            }
            return null
        }
        fun augment(path:List<Int>){
            val amount=path.minOf{remaining[it]}
            for(i in path){remaining[i]=remaining[i]-amount;remaining[i xor 1]=remaining[i xor 1]+amount;if((i and 1)==1)cancellations+=BigInteger.ONE}
            value+=amount;augmentations+=BigInteger.ONE
        }
        if(algorithm!="dinic"){
            while(true){val path=if(algorithm=="dfs")dfsPath()else bfsPath();if(path==null)break;augment(path)}
        }else{
            while(true){
                val level=IntArray(size){-1};level[source]=0;val queue=ArrayDeque<Int>();queue.addLast(source)
                while(queue.isNotEmpty()){val u=queue.removeFirst();for(i in adjacency[u])if(remaining[i].signum()>0&&level[to[i]]<0){level[to[i]]=level[u]+1;queue.addLast(to[i])}}
                if(level[sink]<0)break
                phases.add(level[sink]);val cursor=IntArray(size)
                fun levelPath():List<Int>?{
                    val vertices=mutableListOf(source);val path=mutableListOf<Int>()
                    while(vertices.isNotEmpty()){
                        val u=vertices.last();if(u==sink)return path.toList()
                        while(cursor[u]<adjacency[u].size){val i=adjacency[u][cursor[u]];if(remaining[i].signum()>0&&level[to[i]]==level[u]+1)break;cursor[u]++}
                        if(cursor[u]<adjacency[u].size){val i=adjacency[u][cursor[u]];path.add(i);vertices.add(to[i])}
                        else{vertices.removeAt(vertices.size-1);if(path.isNotEmpty()){path.removeAt(path.size-1);cursor[vertices.last()]++}}
                    }
                    return null
                }
                while(true){val path=levelPath()?:break;augment(path)}
            }
        }
        val side=mutableSetOf(source);val queue=ArrayDeque<Int>();queue.addLast(source)
        while(queue.isNotEmpty())for(i in adjacency[queue.removeFirst()])if(remaining[i].signum()>0&&side.add(to[i]))queue.addLast(to[i])
        val cut=edges.indices.filter{edges[it].from in side&&edges[it].to !in side}
        return FlowResult(value,edges.indices.map{edges[it].capacity-remaining[2*it]},side.toSet(),cut,algorithm,augmentations,phases.toList(),cancellations)
    }
}
fun verify(network:FlowNetwork,source:Int,sink:Int,result:FlowResult):Boolean{
    network.terminals(source,sink);require(result.value.signum()>=0&&result.flows.size==network.edges.size)
    val balance=Array(network.size){BigInteger.ZERO};val residual=Array(network.size){mutableListOf<Int>()}
    for((i,e)in network.edges.withIndex()){
        val flow=result.flows[i];require(flow.signum()>=0&&flow<=e.capacity)
        balance[e.from]+=flow;balance[e.to]-=flow
        if(e.capacity>flow)residual[e.from].add(e.to);if(flow.signum()>0)residual[e.to].add(e.from)
    }
    for(v in 0 until network.size)require(balance[v]==when(v){source->result.value;sink->-result.value;else->BigInteger.ZERO})
    val side=mutableSetOf(source);val stack=ArrayDeque<Int>();stack.addLast(source)
    while(stack.isNotEmpty())for(v in residual[stack.removeLast()])if(side.add(v))stack.addLast(v)
    require(sink !in side&&side==result.sourceSide)
    val cut=network.edges.indices.filter{network.edges[it].from in side&&network.edges[it].to !in side}
    require(cut==result.cutEdges&&cut.fold(BigInteger.ZERO){sum,i->sum+network.edges[i].capacity}==result.value)
    return true
}
data class Matching(val pairs:List<Pair<Int,Int>>,val leftCover:Set<Int>,val rightCover:Set<Int>){val size:Int get()=pairs.size}
fun bipartiteMatching(left:Int,right:Int,edges:List<Pair<Int,Int>>,algorithm:String="dinic"):Matching{
    require(left>=0&&right>=0&&left.toLong()+right+2<=Int.MAX_VALUE)
    val saved=edges.toList();for((u,v)in saved)require(u in 0 until left&&v in 0 until right)
    val source=left+right;val sink=source+1;val arcs=mutableListOf<Edge>()
    for(u in 0 until left)arcs.add(Edge(source,u,BigInteger.ONE))
    for(v in 0 until right)arcs.add(Edge(left+v,sink,BigInteger.ONE))
    val offset=arcs.size;for((u,v)in saved)arcs.add(Edge(u,left+v,BigInteger.ONE))
    val network=FlowNetwork(sink+1,arcs);val result=network.solve(source,sink,algorithm);verify(network,source,sink,result)
    val pairs=saved.indices.filter{result.flows[offset+it]==BigInteger.ONE}.map{saved[it]}.sortedWith(compareBy<Pair<Int,Int>>{it.first}.thenBy{it.second})
    return Matching(pairs,(0 until left).filter{it !in result.sourceSide}.toSet(),(0 until right).filter{left+it in result.sourceSide}.toSet())
}
data class Selection(val profit:BigInteger,val chosen:Set<Int>,val cutValue:BigInteger)
fun projectSelection(profits:List<BigInteger>,dependencies:List<Pair<Int,Int>>):Selection{
    val saved=profits.toList();require(saved.size<=Int.MAX_VALUE-2);val n=saved.size;val source=n;val sink=n+1
    val positive=saved.filter{it.signum()>0}.fold(BigInteger.ZERO){sum,p->sum+p};val penalty=positive+BigInteger.ONE
    val arcs=saved.mapIndexed{v,p->if(p.signum()>=0)Edge(source,v,p)else Edge(v,sink,-p)}.toMutableList()
    for((u,v)in dependencies){require(u in 0 until n&&v in 0 until n);arcs.add(Edge(u,v,penalty))}
    val network=FlowNetwork(n+2,arcs);val result=network.solve(source,sink);verify(network,source,sink,result)
    return Selection(positive-result.value,(0 until n).filter{it in result.sourceSide}.toSet(),result.value)
}
