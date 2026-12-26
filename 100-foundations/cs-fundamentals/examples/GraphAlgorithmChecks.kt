package graphalg
import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger

fun main(){
 val names=mutableListOf<String>()
 fun named(name:String,body:()->Unit){body();names.add(name)}
 fun refuses(body:()->Unit){var caught=false;try{body()}catch(_:IllegalArgumentException){caught=true};check(caught)}
 fun weighted(u:Int,v:Int,w:Long)=Edge(u,v,BigInteger.valueOf(w))
 named("multisource nearest-source subset references across512 digraphs"){
  val pairs=(0..2).flatMap{u->(0..2).map{v->u to v}}
  for(mask in 0 until 512){val edges=pairs.filterIndexed{i,_->mask and(1 shl i)!=0}.map{Edge(it.first,it.second)};val g=Graph(3,edges,true)
   for(seedMask in 0 until 8){val seeds=(0..2).filter{seedMask and(1 shl it)!=0};val(d,owner)=multiSource(g,seeds)
    for(v in 0..2){val reachable=seeds.map{g.bfs(it).distance[v]}.filter{it>=0};check(d[v]==(reachable.minOrNull()?:-1));if(d[v]>=0)check(owner[v]in seeds&&g.bfs(owner[v]).distance[v]==d[v])}
   }
  }
 }
 named("duplicate sources tie ownership empty and invalid"){
  val g=Graph(3,listOf(Edge(0,2),Edge(1,2)),true);val(d,o)=multiSource(g,listOf(1,1,0));check(d.contentEquals(intArrayOf(0,0,1))&&o.contentEquals(intArrayOf(0,1,1)))
  check(multiSource(Graph(0),emptyList()).first.isEmpty());refuses{multiSource(g,listOf(3))}
 }
 named("zero-one all729 directed weight combinations against exact Dijkstra"){
  val pairs=(0..2).flatMap{u->(0..2).filter{it!=u}.map{v->u to v}}
  for(code in 0 until 729){var x=code;val edges=mutableListOf<Edge>();for((u,v)in pairs){val digit=x%3;x/=3;if(digit>0)edges.add(weighted(u,v,(digit-1).toLong()))};val g=Graph(3,edges,true)
   for(s in 0..2)check(zeroOne(g,s)==g.dijkstra(s))
  }
 }
 named("zero-one discovery can improve through zero edges"){
  val g=Graph(3,listOf(weighted(0,1,1),weighted(0,2,0),weighted(2,1,0)),true);check(zeroOne(g,0)==listOf(BigInteger.ZERO,BigInteger.ZERO,BigInteger.ZERO))
 }
 named("zero-one domain and zero-cycle stale handling"){
  refuses{zeroOne(Graph(3,listOf(weighted(1,2,2)),true),0)};refuses{zeroOne(Graph(0),0)}
  check(zeroOne(Graph(2,listOf(weighted(0,1,1),weighted(0,1,0),weighted(1,0,0)),true),0)==listOf(BigInteger.ZERO,BigInteger.ZERO))
 }
 named("target discovery not settlement and parallel edge identity"){
  val g=Graph(3,listOf(weighted(0,1,10),weighted(0,2,1),weighted(2,1,1)),true);check(shortestRoute(g,0,1)==Route(BigInteger.TWO,listOf(0,2,1),listOf(1,2)))
  check(shortestRoute(Graph(2,listOf(weighted(0,1,9),weighted(0,1,2))),1,0)?.edgeIds==listOf(1))
 }
 named("exact route cost beyondLong self unreachable and negative contract"){
  val huge=BigInteger.ONE.shiftLeft(100);val g=Graph(4,listOf(Edge(0,1,huge),Edge(1,2,huge)),true)
  check(shortestRoute(g,0,2)?.cost==huge*BigInteger.TWO);check(shortestRoute(g,0,0)?.edgeIds==emptyList<Int>());check(shortestRoute(g,0,3)==null)
  refuses{shortestRoute(Graph(3,listOf(weighted(1,2,-1)),true),0,0)};refuses{shortestRoute(Graph(0),0,0)}
 }
 named("two-color all1024 graphs with loops against coloring enumeration"){
  val pairs=(0..3).flatMap{u->(u..3).map{v->u to v}}
  for(mask in 0 until 1024){val edges=pairs.filterIndexed{i,_->mask and(1 shl i)!=0}.map{Edge(it.first,it.second)};val g=Graph(4,edges)
   val possible=(0 until 16).any{c->edges.all{((c shr it.from)and 1)!=((c shr it.to)and 1)}};val colors=twoColor(g);check((colors!=null)==possible);if(colors!=null)check(edges.all{colors[it.from]!=colors[it.to]})
  }
 }
 named("coloring disconnected odd component duplicates and directed rejection"){
  check(twoColor(Graph(5,listOf(Edge(0,1),Edge(2,3),Edge(3,4),Edge(4,2))))==null)
  check(twoColor(Graph(2,listOf(Edge(0,1),Edge(0,1))))?.contentEquals(intArrayOf(0,1))==true);refuses{twoColor(Graph(2,directed=true))}
 }
 named("grid all512 shapes for4 and8 neighbors explicit component reference"){
  for(mask in 0 until 512){val rows=Array(3){r->CharArray(3){c->if(mask and(1 shl(r*3+c))!=0)'1'else'0'}}
   val land=(0..2).flatMap{r->(0..2).filter{rows[r][it]=='1'}.map{c->r to c}}
   for(diagonal in listOf(false,true)){val edges=mutableListOf<Edge>();for(i in land.indices)for(j in i+1 until land.size){val dx=kotlin.math.abs(land[i].first-land[j].first);val dy=kotlin.math.abs(land[i].second-land[j].second);if(maxOf(dx,dy)==1&&(diagonal||dx+dy==1))edges.add(Edge(i,j))};check(islands(rows,diagonal)==Graph(land.size,edges).components().first)}
  }
 }
 named("grid nonmutation empty ragged domain and20000-depth chain"){
  val grid=arrayOf("10".toCharArray(),"01".toCharArray());check(islands(grid)==2&&islands(grid,true)==1&&String(grid[0])=="10")
  check(islands(emptyArray())==0);check(islands(arrayOf(charArrayOf(),charArrayOf()))==0)
  refuses{islands(arrayOf(charArrayOf('1'),charArrayOf()))};refuses{islands(arrayOf(charArrayOf('x')))}
  check(islands(Array(20000){charArrayOf('1')})==1)
 }
 named("Euler trails all64 undirected simple graphs edge multiset"){
  val pairs=(0..3).flatMap{u->(u+1..3).map{v->u to v}}
  for(mask in 0 until 64){val edges=pairs.filterIndexed{i,_->mask and(1 shl i)!=0}.map{Edge(it.first,it.second)};val g=Graph(4,edges);val labels=g.components().second
   val possible=edges.isEmpty()||((0..3).filter{g.neighbors(it).isNotEmpty()}.map{labels[it]}.toSet().size==1&&(0..3).count{g.neighbors(it).size%2==1}in listOf(0,2))
   val trail=eulerTrail(g);check((trail!=null)==possible)
   if(trail!=null&&trail.isNotEmpty()){
    fun key(a:Int,b:Int):Pair<Int,Int> = minOf(a,b) to maxOf(a,b)
    check(trail.zipWithNext().map{key(it.first,it.second)}.groupingBy{it}.eachCount()==edges.map{key(it.from,it.to)}.groupingBy{it}.eachCount())}
  }
 }
 named("Euler even degrees require connected edge support"){
  check(eulerTrail(Graph(6,listOf(Edge(0,1),Edge(1,2),Edge(2,0),Edge(3,4),Edge(4,5),Edge(5,3))))==null)
 }
 named("Euler loops parallels isolates empty and direction policies"){
  val trail=eulerTrail(Graph(4,listOf(Edge(0,0),Edge(0,1),Edge(0,1))))!!;check(trail.size==4&&trail.first()==trail.last())
  check(eulerTrail(Graph(3))==emptyList<Int>());refuses{eulerTrail(Graph(2,directed=true))}
 }
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
