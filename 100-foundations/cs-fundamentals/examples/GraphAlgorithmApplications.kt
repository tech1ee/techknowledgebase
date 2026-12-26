package graphalg

import graphintro.Graph
import java.math.BigInteger
import java.util.PriorityQueue

data class Route(val cost:BigInteger,val vertices:List<Int>,val edgeIds:List<Int>)
private fun vertex(g:Graph,v:Int){require(v in 0 until g.size)}
fun multiSource(g:Graph,sources:List<Int>):Pair<IntArray,IntArray>{
    sources.forEach{vertex(g,it)}
    val distance=IntArray(g.size){-1};val owner=IntArray(g.size){-1};val queue=ArrayDeque<Int>()
    for(v in sources)if(distance[v]==-1){distance[v]=0;owner[v]=v;queue.addLast(v)}
    while(queue.isNotEmpty()){
        val u=queue.removeFirst()
        for(a in g.neighbors(u))if(distance[a.to]==-1){distance[a.to]=distance[u]+1;owner[a.to]=owner[u];queue.addLast(a.to)}
    }
    return distance to owner
}
private data class Pending(val distance:BigInteger,val vertex:Int)
fun zeroOne(g:Graph,start:Int):List<BigInteger?>{
    vertex(g,start)
    val rows=Array(g.size){g.neighbors(it)}
    require(rows.all{row->row.all{it.weight==BigInteger.ZERO||it.weight==BigInteger.ONE}})
    val distance=arrayOfNulls<BigInteger>(g.size);distance[start]=BigInteger.ZERO
    val queue=ArrayDeque<Pending>();queue.addLast(Pending(BigInteger.ZERO,start))
    while(queue.isNotEmpty()){
        val item=queue.removeFirst();if(item.distance!=distance[item.vertex])continue
        for(a in rows[item.vertex]){
            val candidate=item.distance+a.weight;val old=distance[a.to]
            if(old==null||candidate<old){
                distance[a.to]=candidate;val next=Pending(candidate,a.to)
                if(a.weight==BigInteger.ZERO)queue.addFirst(next)else queue.addLast(next)
            }
        }
    }
    return distance.toList()
}
fun shortestRoute(g:Graph,start:Int,target:Int):Route?{
    vertex(g,start);vertex(g,target)
    val rows=Array(g.size){g.neighbors(it)};require(rows.all{row->row.all{it.weight.signum()>=0}})
    val distance=arrayOfNulls<BigInteger>(g.size);val parent=IntArray(g.size){-1};val parentEdge=IntArray(g.size){-1}
    val queue=PriorityQueue<Pending>(compareBy<Pending>{it.distance}.thenBy{it.vertex})
    distance[start]=BigInteger.ZERO;queue.add(Pending(BigInteger.ZERO,start))
    while(queue.isNotEmpty()){
        val item=queue.remove();var u=item.vertex
        if(item.distance!=distance[u])continue
        if(u==target){
            val vertices=mutableListOf(u);val edges=mutableListOf<Int>()
            while(u!=start){edges.add(parentEdge[u]);u=parent[u];vertices.add(u)}
            vertices.reverse();edges.reverse();return Route(item.distance,vertices,edges)
        }
        for(a in rows[u]){
            val candidate=item.distance+a.weight;val old=distance[a.to]
            if(old==null||candidate<old){distance[a.to]=candidate;parent[a.to]=u;parentEdge[a.to]=a.edgeId;queue.add(Pending(candidate,a.to))}
        }
    }
    return null
}
fun twoColor(g:Graph):IntArray?{
    require(!g.directed);val color=IntArray(g.size){-1}
    for(start in 0 until g.size)if(color[start]==-1){
        color[start]=0;val queue=ArrayDeque<Int>();queue.addLast(start)
        while(queue.isNotEmpty()){
            val u=queue.removeFirst()
            for(a in g.neighbors(u)){
                if(color[a.to]==-1){color[a.to]=1-color[u];queue.addLast(a.to)}
                else if(color[a.to]==color[u])return null
            }
        }
    }
    return color
}
fun islands(grid:Array<CharArray>,diagonal:Boolean=false):Int{
    val rows=grid.map{it.copyOf()};val columns=rows.firstOrNull()?.size?:0
    require(rows.all{it.size==columns&&it.all{value->value=='0'||value=='1'}})
    val seen=Array(rows.size){BooleanArray(columns)}
    val moves=mutableListOf(1 to 0,-1 to 0,0 to 1,0 to -1)
    if(diagonal)moves.addAll(listOf(1 to 1,1 to -1,-1 to 1,-1 to -1))
    var count=0
    for(r in rows.indices)for(c in 0 until columns)if(rows[r][c]=='1'&&!seen[r][c]){
        count++;seen[r][c]=true;val stack=ArrayDeque<Pair<Int,Int>>();stack.addLast(r to c)
        while(stack.isNotEmpty()){
            val(x,y)=stack.removeLast()
            for((dx,dy)in moves){val nx=x+dx;val ny=y+dy
                if(nx in rows.indices&&ny in 0 until columns&&rows[nx][ny]=='1'&&!seen[nx][ny]){seen[nx][ny]=true;stack.addLast(nx to ny)}
            }
        }
    }
    return count
}
fun eulerTrail(g:Graph):List<Int>?{
    require(!g.directed);val rows=Array(g.size){g.neighbors(it)}
    val edges=rows.sumOf{it.size.toLong()}/2L;require(edges<=Int.MAX_VALUE)
    if(edges==0L)return emptyList()
    val odd=(0 until g.size).filter{rows[it].size%2==1};if(odd.size!=0&&odd.size!=2)return null
    val start=odd.firstOrNull()?:(0 until g.size).first{rows[it].isNotEmpty()}
    val used=BooleanArray(edges.toInt());var usedCount=0;val position=IntArray(g.size)
    val stack=ArrayDeque<Int>();val result=mutableListOf<Int>();stack.addLast(start)
    while(stack.isNotEmpty()){
        val u=stack.last()
        while(position[u]<rows[u].size&&used[rows[u][position[u]].edgeId])position[u]++
        if(position[u]==rows[u].size)result.add(stack.removeLast())
        else{val a=rows[u][position[u]++];used[a.edgeId]=true;usedCount++;stack.addLast(a.to)}
    }
    if(usedCount.toLong()!=edges)return null
    result.reverse();return result
}
