package shortests

import graphintro.Graph
import java.math.BigInteger

sealed interface Distance
 data class Finite(val value:BigInteger):Distance
 data object Unreachable:Distance
 data object Unbounded:Distance
private data class WeightedArc(val from:Int,val to:Int,val weight:BigInteger)
private fun arcs(g:Graph):List<WeightedArc> = (0 until g.size).flatMap{u->g.neighbors(u).map{WeightedArc(u,it.to,it.weight)}}
private fun vertex(g:Graph,v:Int){require(v in 0 until g.size)}
private fun outcome(value:BigInteger?):Distance=if(value==null)Unreachable else Finite(value)
fun bellmanFord(g:Graph,source:Int):List<Distance>{
    vertex(g,source);val edges=arcs(g);val d=arrayOfNulls<BigInteger>(g.size);d[source]=BigInteger.ZERO
    for(phase in 0 until g.size-1){
        var changed=false
        for(e in edges){val from=d[e.from]?:continue;val candidate=from+e.weight;val old=d[e.to]
            if(old==null||candidate<old){d[e.to]=candidate;changed=true}
        }
        if(!changed)break
    }
    val affected=BooleanArray(g.size);val queue=ArrayDeque<Int>()
    for(e in edges){val from=d[e.from]?:continue;val old=d[e.to]
        if((old==null||from+e.weight<old)&&!affected[e.to]){affected[e.to]=true;queue.addLast(e.to)}
    }
    while(queue.isNotEmpty())for(a in g.neighbors(queue.removeFirst()))if(!affected[a.to]){affected[a.to]=true;queue.addLast(a.to)}
    return (0 until g.size).map{if(affected[it])Unbounded else outcome(d[it])}
}
fun edgeBudget(g:Graph,source:Int,limit:Int,exact:Boolean=false):List<Distance>{
    vertex(g,source);require(limit>=0);val edges=arcs(g)
    var previous=arrayOfNulls<BigInteger>(g.size);previous[source]=BigInteger.ZERO
    repeat(limit){
        val current=if(exact)arrayOfNulls<BigInteger>(g.size)else previous.copyOf()
        for(e in edges){val from=previous[e.from]?:continue;val candidate=from+e.weight;val old=current[e.to]
            if(old==null||candidate<old)current[e.to]=candidate
        }
        previous=current
    }
    return previous.map{outcome(it)}
}
fun floydWarshall(g:Graph):List<List<Distance>>{
    val n=g.size;val d=Array(n){arrayOfNulls<BigInteger>(n)}
    for(v in 0 until n)d[v][v]=BigInteger.ZERO
    for(e in arcs(g)){val old=d[e.from][e.to];if(old==null||e.weight<old)d[e.from][e.to]=e.weight}
    for(k in 0 until n)for(i in 0 until n)for(j in 0 until n){
        val left=d[i][k]?:continue;val right=d[k][j]?:continue;val candidate=left+right;val old=d[i][j]
        if(old==null||candidate<old)d[i][j]=candidate
    }
    val negative=(0 until n).filter{d[it][it]?.signum()==-1}
    return (0 until n).map{i->(0 until n).map{j->if(negative.any{k->d[i][k]!=null&&d[k][j]!=null})Unbounded else outcome(d[i][j])}}
}
fun dagDistances(g:Graph,source:Int):List<Distance>{
    vertex(g,source);require(g.directed);val order=g.topological();require(order!=null)
    val d=arrayOfNulls<BigInteger>(g.size);d[source]=BigInteger.ZERO
    for(u in order){val from=d[u]?:continue
        for(a in g.neighbors(u)){val candidate=from+a.weight;val old=d[a.to];if(old==null||candidate<old)d[a.to]=candidate}
    }
    return d.map{outcome(it)}
}
fun johnson(g:Graph):List<List<Distance>>{
    val n=g.size;val edges=arcs(g);val h=Array(n){BigInteger.ZERO}
    for(phase in 0 until n){
        var changed=false
        for(e in edges){val candidate=h[e.from]+e.weight;if(candidate<h[e.to]){h[e.to]=candidate;changed=true}}
        if(!changed)break
        require(phase!=n-1){"Johnson requires no negative cycle anywhere"}
    }
    val shifted=edges.map{e->val w=e.weight+h[e.from]-h[e.to];check(w.signum()>=0);graphintro.Edge(e.from,e.to,w)}
    val snapshot=Graph(n,shifted,true)
    return (0 until n).map{source->snapshot.dijkstra(source).mapIndexed{v,value->outcome(value?.minus(h[source])?.plus(h[v]))}}
}
