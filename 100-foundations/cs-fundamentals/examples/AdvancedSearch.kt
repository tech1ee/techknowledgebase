package advancedstudy

import graphintro.Graph
import java.math.BigInteger
import java.util.PriorityQueue

data class Route(val cost:BigInteger,val vertices:List<Int>,val edgeIds:List<Int>,val expansions:Int=0,val reopens:Int=0)
private data class Step(val vertex:Int,val edgeId:Int)
private fun route(source:Int,target:Int,parent:Array<Pair<Int,Int>?>,cost:BigInteger,expansions:Int=0,reopens:Int=0):Route {
    val vertices=mutableListOf(target);val ids=mutableListOf<Int>();var v=target
    while(v!=source){val (u,i)=checkNotNull(parent[v]);ids.add(i);vertices.add(u);v=u}
    return Route(cost,vertices.reversed(),ids.reversed(),expansions,reopens)
}
private data class Entry(val f:BigInteger,val cost:BigInteger,val vertex:Int)
fun astar(g:Graph,source:Int,target:Int,heuristic:(Int,Int)->BigInteger={_,_->BigInteger.ZERO},requireConsistent:Boolean=false):Route? {
    require(source in 0 until g.size && target in 0 until g.size)
    val adj=Array(g.size){g.neighbors(it)}
    require(adj.all{row->row.all{it.weight.signum()>=0}})
    val h=Array(g.size){heuristic(it,target)};require(h.all{it.signum()>=0} && h[target]==BigInteger.ZERO)
    if(requireConsistent)require(adj.indices.all{u->adj[u].all{h[u]<=it.weight+h[it.to]}})
    val best=arrayOfNulls<BigInteger>(g.size);best[source]=BigInteger.ZERO
    val parent=arrayOfNulls<Pair<Int,Int>>(g.size)
    val queue=PriorityQueue<Entry>(compareBy<Entry>{it.f}.thenBy{it.cost}.thenBy{it.vertex})
    queue.add(Entry(h[source],BigInteger.ZERO,source));val expanded=BooleanArray(g.size);var expansions=0;var reopens=0
    while(queue.isNotEmpty()){
        val (_,cost,u)=queue.remove();if(cost!=best[u])continue
        if(u==target)return route(source,target,parent,cost,expansions,reopens)
        if(expanded[u])reopens++
        expanded[u]=true;expansions++
        for(a in adj[u]){
            val candidate=cost+a.weight;val old=best[a.to]
            if(old==null || candidate<old){best[a.to]=candidate;parent[a.to]=u to a.edgeId;queue.add(Entry(candidate+h[a.to],candidate,a.to))}
        }
    }
    return null
}
fun bidirectionalBfs(g:Graph,source:Int,target:Int):Route? {
    require(source in 0 until g.size && target in 0 until g.size)
    val adj=Array(g.size){g.neighbors(it)};require(adj.all{row->row.all{it.weight==BigInteger.ONE}})
    if(source==target)return Route(BigInteger.ZERO,listOf(source),emptyList())
    val reverse=Array(g.size){mutableListOf<Step>()}
    for(u in adj.indices)for(a in adj[u])reverse[a.to].add(Step(u,a.edgeId))
    var forward=listOf(source);var backward=listOf(target)
    val df=IntArray(g.size){-1};val db=IntArray(g.size){-1};df[source]=0;db[target]=0
    val pf=arrayOfNulls<Pair<Int,Int>>(g.size);val pb=arrayOfNulls<Pair<Int,Int>>(g.size);var expansions=0
    while(forward.isNotEmpty() && backward.isNotEmpty()){
        val f=forward.size<=backward.size;val layer=if(f)forward else backward;val dist=if(f)df else db;val other=if(f)db else df
        val following=mutableListOf<Int>();var bestCost:Long?=null;var meeting=-1
        for(u in layer){
            expansions++
            val neighbors=if(f)adj[u].map{Step(it.to,it.edgeId)}else reverse[u]
            for((v,i)in neighbors){
                if(dist[v]<0){dist[v]=dist[u]+1;following.add(v);(if(f)pf else pb)[v]=u to i}
                if(other[v]>=0){val candidate=dist[v].toLong()+other[v];val old=bestCost
                    if(old==null || candidate<old || candidate==old && v<meeting){bestCost=candidate;meeting=v}
                }
            }
        }
        val cost=bestCost
        if(cost!=null){
            val first=route(source,meeting,pf,BigInteger.valueOf(df[meeting].toLong()));val vertices=first.vertices.toMutableList();val ids=first.edgeIds.toMutableList();var v=meeting
            while(v!=target){val(next,i)=checkNotNull(pb[v]);vertices.add(next);ids.add(i);v=next}
            return Route(BigInteger.valueOf(cost),vertices,ids,expansions)
        }
        if(f)forward=following else backward=following
    }
    return null
}
