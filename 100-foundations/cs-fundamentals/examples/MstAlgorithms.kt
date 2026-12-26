package mststudy

import graphintro.Graph
import java.math.BigInteger
import java.util.PriorityQueue

class DisjointSet(n:Int){
    private val parent:IntArray
    private val size:IntArray
    var components:Int=n;private set
    init{require(n>=0);parent=IntArray(n){it};size=IntArray(n){1}}
    fun find(value:Int):Int{
        require(value in parent.indices);var root=value
        while(parent[root]!=root)root=parent[root]
        var x=value
        while(parent[x]!=x){val next=parent[x];parent[x]=root;x=next}
        return root
    }
    fun union(a:Int,b:Int):Boolean{
        var u=find(a);var v=find(b);if(u==v)return false
        if(size[u]<size[v]){val temp=u;u=v;v=temp}
        parent[v]=u;size[u]+=size[v];components--;return true
    }
}
data class Forest(val vertices:Int,val weight:BigInteger,val edgeIds:List<Int>,val components:Int){
    val isTree:Boolean get()=vertices>0&&components==1
}
data class Replacement(val weight:BigInteger,val addId:Int,val removeId:Int)
data class Alternatives(val tree:Forest,val different:Replacement?,val strict:Replacement?)
private data class Edge(val u:Int,val v:Int,val weight:BigInteger,val id:Int)
private fun edges(g:Graph):List<Edge>{
    require(!g.directed)
    val byId=mutableMapOf<Int,Edge>()
    for(u in 0 until g.size)for(a in g.neighbors(u))byId.putIfAbsent(a.edgeId,Edge(u,a.to,a.weight,a.edgeId))
    return List(byId.size){byId.getValue(it)}
}
private fun forest(n:Int,all:List<Edge>,ids:List<Int>,components:Int)=Forest(n,ids.fold(BigInteger.ZERO){sum,i->sum+all[i].weight},ids.toList(),components)
private val order=compareBy<Edge>{it.weight}.thenBy{it.id}
fun kruskal(g:Graph):Forest{
    val all=edges(g);val dsu=DisjointSet(g.size);val chosen=mutableListOf<Int>()
    for(e in all.sortedWith(order))if(dsu.union(e.u,e.v))chosen.add(e.id)
    return forest(g.size,all,chosen,dsu.components)
}
fun minimumTree(g:Graph):Forest?=kruskal(g).takeIf{it.isTree}
private data class Pending(val weight:BigInteger,val id:Int,val to:Int)
fun primLazy(g:Graph):Forest{
    val all=edges(g);val seen=BooleanArray(g.size);val chosen=mutableListOf<Int>();var components=0
    for(start in 0 until g.size)if(!seen[start]){
        components++;seen[start]=true
        val queue=PriorityQueue<Pending>(compareBy<Pending>{it.weight}.thenBy{it.id}.thenBy{it.to})
        for(a in g.neighbors(start))if(!seen[a.to])queue.add(Pending(a.weight,a.edgeId,a.to))
        while(queue.isNotEmpty()){
            val item=queue.remove();val u=item.to;if(seen[u])continue
            seen[u]=true;chosen.add(item.id)
            for(a in g.neighbors(u))if(!seen[a.to])queue.add(Pending(a.weight,a.edgeId,a.to))
        }
    }
    return forest(g.size,all,chosen,components)
}
fun primDense(g:Graph):Forest{
    val all=edges(g);val n=g.size;val matrix=Array(n){arrayOfNulls<Edge>(n)}
    for(e in all)if(e.u!=e.v){val old=matrix[e.u][e.v];if(old==null||order.compare(e,old)<0){matrix[e.u][e.v]=e;matrix[e.v][e.u]=e}}
    val seen=BooleanArray(n);val best=arrayOfNulls<Edge>(n);val chosen=mutableListOf<Int>();var components=0
    repeat(n){
        var u=-1
        for(v in 0 until n)if(!seen[v]&&best[v]!=null){val current=best[v]!!;if(u==-1||order.compare(current,best[u]!!)<0)u=v}
        if(u==-1){u=(0 until n).first{!seen[it]};components++}else chosen.add(best[u]!!.id)
        seen[u]=true
        for(v in 0 until n){val e=matrix[u][v];val old=best[v];if(!seen[v]&&e!=null&&(old==null||order.compare(e,old)<0))best[v]=e}
    }
    return forest(n,all,chosen,components)
}
fun boruvka(g:Graph):Forest{
    val all=edges(g);val dsu=DisjointSet(g.size);val chosen=mutableListOf<Int>()
    while(true){
        val cheapest=IntArray(g.size){-1}
        for(e in all){val u=dsu.find(e.u);val v=dsu.find(e.v);if(u==v)continue
            for(root in intArrayOf(u,v)){val old=cheapest[root];if(old==-1||order.compare(e,all[old])<0)cheapest[root]=e.id}
        }
        var merged=0
        for(i in cheapest)if(i!=-1){val e=all[i];if(dsu.union(e.u,e.v)){chosen.add(i);merged++}}
        if(merged==0)break
    }
    return forest(g.size,all,chosen,dsu.components)
}
data class WeightedId(val weight:BigInteger,val id:Int)
private fun topTwo(vararg lists:List<WeightedId>):List<WeightedId> = lists.flatMap{it}.sortedWith(compareByDescending<WeightedId>{it.weight}.thenBy{it.id}).distinctBy{it.weight}.take(2)
class PathTopTwo(g:Graph,tree:Forest){
    val levels:Int
    private val n=g.size
    private val depth:IntArray
    private val up:Array<IntArray>
    private val best:Array<Array<List<WeightedId>>>
    init{
        val all=edges(g);require(tree.isTree&&tree.vertices==n&&tree.edgeIds.size==n-1&&tree.edgeIds.toSet().size==n-1)
        val dsu=DisjointSet(n);val rows=Array(n){mutableListOf<Pair<Int,WeightedId>>()}
        for(id in tree.edgeIds){require(id in all.indices);val e=all[id];require(dsu.union(e.u,e.v));rows[e.u].add(e.v to WeightedId(e.weight,id));rows[e.v].add(e.u to WeightedId(e.weight,id))}
        require(dsu.components==1)
        levels=maxOf(1,32-Integer.numberOfLeadingZeros(n));depth=IntArray(n){-1};up=Array(levels){IntArray(n)};best=Array(levels){Array(n){emptyList()}}
        val stack=ArrayDeque<Int>();depth[0]=0;stack.addLast(0)
        while(stack.isNotEmpty()){
            val u=stack.removeLast()
            for((v,value)in rows[u])if(depth[v]==-1){depth[v]=depth[u]+1;up[0][v]=u;best[0][v]=listOf(value);stack.addLast(v)}
        }
        for(k in 1 until levels)for(v in 0 until n){val p=up[k-1][v];up[k][v]=up[k-1][p];best[k][v]=topTwo(best[k-1][v],best[k-1][p])}
    }
    fun query(first:Int,second:Int):List<WeightedId>{
        require(first in 0 until n&&second in 0 until n);var u=first;var v=second;var result=emptyList<WeightedId>()
        if(depth[u]<depth[v]){val temp=u;u=v;v=temp}
        val difference=depth[u]-depth[v]
        for(k in 0 until levels)if(difference and(1 shl k)!=0){result=topTwo(result,best[k][u]);u=up[k][u]}
        if(u==v)return result
        for(k in levels-1 downTo 0)if(up[k][u]!=up[k][v]){result=topTwo(result,best[k][u],best[k][v]);u=up[k][u];v=up[k][v]}
        return topTwo(result,best[0][u],best[0][v])
    }
}
fun alternatives(g:Graph):Alternatives{
    val all=edges(g);val tree=kruskal(g);require(tree.isTree)
    val index=PathTopTwo(g,tree);val selected=tree.edgeIds.toSet();var different:Replacement?=null;var strict:Replacement?=null
    val replacementOrder=compareBy<Replacement>{it.weight}.thenBy{it.addId}.thenBy{it.removeId}
    for(e in all)if(e.id !in selected&&e.u!=e.v){
        val path=index.query(e.u,e.v);val maximum=path.first();check(e.weight>=maximum.weight)
        val candidate=Replacement(tree.weight+e.weight-maximum.weight,e.id,maximum.id)
        if(different==null||replacementOrder.compare(candidate,different)<0)different=candidate
        val lower=path.firstOrNull{it.weight<e.weight}
        if(lower!=null){val value=Replacement(tree.weight+e.weight-lower.weight,e.id,lower.id);if(strict==null||replacementOrder.compare(value,strict)<0)strict=value}
    }
    return Alternatives(tree,different,strict)
}
