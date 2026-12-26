package advancedstudy

import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger
import kotlin.random.Random

private fun e(u:Int,v:Int,w:Long=1)=Edge(u,v,BigInteger.valueOf(w))
private fun ref(g:Graph,s:Int,t:Int):BigInteger? {
    data class State(val v:Int,val cost:BigInteger,val seen:Set<Int>)
    val stack=ArrayDeque<State>();stack.addLast(State(s,BigInteger.ZERO,setOf(s)));var best:BigInteger?=null
    while(stack.isNotEmpty()){
        val(u,cost,seen)=stack.removeLast()
        if(u==t){val old=best;if(old==null || cost<old)best=cost;continue}
        for(a in g.neighbors(u))if(a.to !in seen)stack.addLast(State(a.to,cost+a.weight,seen+a.to))
    }
    return best
}
private fun witness(g:Graph,s:Int,t:Int,r:Route?,cost:BigInteger?){
    check(r?.cost==cost);if(r==null)return
    check(r.vertices.first()==s && r.vertices.last()==t && r.edgeIds.size+1==r.vertices.size)
    var total=BigInteger.ZERO
    for(i in r.edgeIds.indices){val a=g.neighbors(r.vertices[i]).single{it.edgeId==r.edgeIds[i] && it.to==r.vertices[i+1]};total+=a.weight}
    check(total==r.cost)
}
private fun refuses(block:()->Unit){var rejected=false;try{block()}catch(_:IllegalArgumentException){rejected=true};check(rejected)}
fun main(){
    val names=mutableListOf<String>()
    fun condition(name:String,block:()->Unit){block();names.add(name)}
    condition("all729 weighted digraphs Astar zero heuristic independent simple paths"){
        val pairs=(0..2).flatMap{u->(0..2).filter{it!=u}.map{u to it}}
        repeat(729){mask->var rest=mask;val edges=mutableListOf<Edge>();for((u,v)in pairs){val value=rest%3;rest/=3;if(value>0)edges.add(e(u,v,(value-1).toLong()))};val g=Graph(3,edges,true)
            for(s in 0..2)for(t in 0..2)witness(g,s,t,astar(g,s,t),ref(g,s,t))}
    }
    condition("all4096 directed unit graphs every terminal pair"){
        val pairs=(0..3).flatMap{u->(0..3).filter{it!=u}.map{u to it}}
        repeat(4096){mask->val g=Graph(4,pairs.mapIndexedNotNull{i,(u,v)->if(mask and (1 shl i)!=0)e(u,v)else null},true)
            for(s in 0..3)for(t in 0..3)witness(g,s,t,bidirectionalBfs(g,s,t),ref(g,s,t))}
    }
    condition("all64 undirected graphs every terminal pair"){
        val pairs=(0..3).flatMap{u->(u+1..3).map{u to it}}
        repeat(64){mask->val g=Graph(4,pairs.mapIndexedNotNull{i,(u,v)->if(mask and (1 shl i)!=0)e(u,v)else null})
            for(s in 0..3)for(t in 0..3)witness(g,s,t,bidirectionalBfs(g,s,t),ref(g,s,t))}
    }
    condition("admissible inconsistent heuristic reopens and consistency guard rejects"){
        val g=Graph(4,listOf(e(0,1,3),e(0,2,1),e(2,1,1),e(1,3,2)),true);val h=listOf(4L,0L,3L,0L).map{BigInteger.valueOf(it)}
        val r=astar(g,0,3,{u,_->h[u]});witness(g,0,3,r,BigInteger.valueOf(4));check(r?.reopens==1);refuses{astar(g,0,3,{u,_->h[u]},true)}
    }
    condition("inadmissible heuristic demonstrates wrong shortest cost"){
        val g=Graph(3,listOf(e(0,2,5),e(0,1),e(1,2)),true)
        check(astar(g,0,2,{u,_->if(u==1)BigInteger.valueOf(100)else BigInteger.ZERO})?.cost==BigInteger.valueOf(5));check(ref(g,0,2)==BigInteger.TWO)
    }
    condition("seeded200 admissible heuristics checked independently"){
        val rng=Random(271)
        repeat(200){val g=Graph(5,List(12){e(rng.nextInt(5),rng.nextInt(5),rng.nextLong(8))},true)
            for(t in 0..4){val d=List(5){ref(g,it,t)};val h=d.map{if(it==null)BigInteger.ZERO else BigInteger.valueOf(rng.nextLong(it.toLong()+1))}
                for(s in 0..4)witness(g,s,t,astar(g,s,t,{u,_->h[u]}),d[s])}}
    }
    condition("exact beyondLong parallel edge witness"){
        val huge=BigInteger.ONE.shiftLeft(100);val g=Graph(3,listOf(Edge(0,1,huge),Edge(0,1,huge/BigInteger.TWO),e(1,2,3)),true)
        val r=astar(g,0,2);witness(g,0,2,r,huge/BigInteger.TWO+BigInteger.valueOf(3));check(r?.edgeIds==listOf(1,2))
    }
    condition("zero cycles strict improvement and consistent heuristic"){
        val g=Graph(3,listOf(e(0,1,0),e(1,0,0),e(1,2,0)),true);val r=astar(g,0,2,requireConsistent=true);check(r?.vertices==listOf(0,1,2) && r.cost==BigInteger.ZERO && r.reopens==0)
    }
    condition("negative nonunit invalid heuristic and terminal domains"){
        refuses{astar(Graph(2,listOf(e(1,1,-1))),0,1)};refuses{astar(Graph(2),0,1,{_,_->BigInteger.ONE})};refuses{astar(Graph(2),0,1,{u,_->if(u==0)-BigInteger.ONE else BigInteger.ZERO})}
        for(w in listOf(0L,2L,-1L))refuses{bidirectionalBfs(Graph(3,listOf(e(0,1),e(2,2,w))),0,1)}
        refuses{astar(Graph(0),0,0)};refuses{bidirectionalBfs(Graph(2),0,2)}
    }
    condition("heuristic cached once fresh reverse queries source equal goal"){
        val g=Graph(3,listOf(e(0,1),e(1,2)),true);val calls=mutableListOf<Int>();val r=astar(g,0,2,{u,_->calls.add(u);BigInteger.ZERO})
        check(calls==listOf(0,1,2) && r==astar(g,0,2) && astar(g,2,0)==null);check(astar(g,1,1)?.vertices==listOf(1));check(bidirectionalBfs(g,1,1)?.cost==BigInteger.ZERO)
    }
    condition("directed reverse arcs loops parallel and disconnected"){
        val g=Graph(5,listOf(e(0,0),e(0,1),e(0,1),e(1,2),e(2,4),e(3,4)),true);witness(g,0,4,bidirectionalBfs(g,0,4),BigInteger.valueOf(3));check(bidirectionalBfs(g,4,0)==null)
    }
    condition("deep10000 Astar and complete layer traversal"){
        val g=Graph(10000,(0 until 9999).map{e(it,it+1)},true)
        check(astar(g,0,9999)?.cost==BigInteger.valueOf(9999));check(bidirectionalBfs(g,0,9999)?.cost==BigInteger.valueOf(9999))
    }
    println("{\"named_Kotlin_conditions\":"+names.size+",\"names\":["+names.joinToString(","){"\""+it+"\""}+"]}")
}
