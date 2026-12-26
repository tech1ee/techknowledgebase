package shortests
import graphintro.Graph
import graphintro.Edge
import java.math.BigInteger

private fun f(value:Long)=Finite(BigInteger.valueOf(value))
private fun edge(u:Int,v:Int,w:Long)=Edge(u,v,BigInteger.valueOf(w))
private fun oracle(g:Graph,source:Int):List<Distance>{
 val reach=Array(g.size){start->val seen=BooleanArray(g.size);seen[start]=true;val stack=ArrayDeque<Int>();stack.addLast(start)
  while(stack.isNotEmpty())for(a in g.neighbors(stack.removeLast()))if(!seen[a.to]){seen[a.to]=true;stack.addLast(a.to)}
  seen}
 val bad=BooleanArray(g.size)
 for(start in 0 until g.size){
  fun cycles(u:Int,seen:Set<Int>,cost:BigInteger){for(a in g.neighbors(u)){
   if(a.to==start&&cost+a.weight<BigInteger.ZERO)bad[start]=true
   else if(a.to !in seen)cycles(a.to,seen+a.to,cost+a.weight)
  }}
  cycles(start,setOf(start),BigInteger.ZERO)
 }
 val best=arrayOfNulls<BigInteger>(g.size);best[source]=BigInteger.ZERO
 fun paths(u:Int,seen:Set<Int>,cost:BigInteger){for(a in g.neighbors(u))if(a.to !in seen){val candidate=cost+a.weight;val old=best[a.to];if(old==null||candidate<old)best[a.to]=candidate;paths(a.to,seen+a.to,candidate)}}
 paths(source,setOf(source),BigInteger.ZERO)
 return (0 until g.size).map{v->if((0 until g.size).any{k->bad[k]&&reach[source][k]&&reach[k][v]})Unbounded else best[v]?.let{Finite(it)}?:Unreachable}
}
fun main(){
 val names=mutableListOf<String>()
 fun named(name:String,body:()->Unit){body();names.add(name)}
 fun refuses(body:()->Unit){var caught=false;try{body()}catch(_:IllegalArgumentException){caught=true};check(caught)}
 fun family(body:(Graph)->Unit){val pairs=(0..2).flatMap{u->(0..2).filter{it!=u}.map{v->u to v}}
  for(code in 0 until 729){var x=code;val edges=mutableListOf<Edge>();for((u,v)in pairs){val digit=x%3;x/=3;if(digit>0)edges.add(edge(u,v,if(digit==1)-1 else 2))};body(Graph(3,edges,true))}
 }
 named("finite unreachable and unbounded outcomes"){
  check(f(0)!=Unreachable&&Unreachable!=Unbounded);check(floydWarshall(Graph(0)).isEmpty());check(johnson(Graph(0)).isEmpty());refuses{bellmanFord(Graph(0),0)}
 }
 named("729 Bellman-Ford families independent simple-path cycle oracle"){family{g->for(s in 0..2)check(bellmanFord(g,s)==oracle(g,s))}}
 named("729 Floyd families independent pair outcome oracle"){family{g->check(floydWarshall(g)==(0..2).map{oracle(g,it)})}}
 named("729 Johnson families exact outcomes or global rejection"){family{g->val expected=(0..2).map{oracle(g,it)};if(expected.any{Unbounded in it})refuses{johnson(g)}else check(johnson(g)==expected)}}
 named("negative cycle influences forward targets only"){
  val g=Graph(6,listOf(edge(0,1,2),edge(1,2,-2),edge(2,1,1),edge(2,3,7),edge(0,4,8)),true)
  check(bellmanFord(g,0)==listOf(f(0),Unbounded,Unbounded,Unbounded,f(8),Unreachable))
 }
 named("unreachable negative cycle remains unreachable from source"){
  val g=Graph(4,listOf(edge(0,1,5),edge(2,3,-2),edge(3,2,1)),true);check(bellmanFord(g,0)==listOf(f(0),f(5),Unreachable,Unreachable));refuses{johnson(g)}
 }
 named("negative undirected edges self loops zero cycles"){
  check(bellmanFord(Graph(3,listOf(edge(0,1,-1))),0)==listOf(Unbounded,Unbounded,Unreachable))
  check(floydWarshall(Graph(2,listOf(edge(0,0,-1)),true))[0][0]==Unbounded)
  check(bellmanFord(Graph(2,listOf(edge(0,1,0),edge(1,0,0)),true),0)==listOf(f(0),f(0)))
 }
 named("parallel minima and sums beyondLong"){
  val huge=BigInteger.ONE.shiftLeft(100);val g=Graph(3,listOf(Edge(0,1,huge),Edge(1,2,huge)),true)
  check(bellmanFord(g,0)[2]==Finite(huge*BigInteger.TWO));check(johnson(g)==floydWarshall(g))
  check(bellmanFord(Graph(2,listOf(edge(0,1,9),edge(0,1,-3)),true),0)[1]==f(-3))
 }
 named("huge unreachable negative edge never relaxes sentinel"){
  val g=Graph(3,listOf(Edge(1,2,BigInteger.ONE.shiftLeft(200).negate())),true);check(bellmanFord(g,0)==listOf(f(0),Unreachable,Unreachable))
 }
 named("budget snapshots exact versus at-most and zero"){
  val g=Graph(3,listOf(edge(0,1,1),edge(1,2,1)),true)
  check(edgeBudget(g,0,1)==listOf(f(0),f(1),Unreachable));check(edgeBudget(g,0,2,true)==listOf(Unreachable,Unreachable,f(2)));check(edgeBudget(g,0,0)==listOf(f(0),Unreachable,Unreachable))
  check(edgeBudget(Graph(1,listOf(edge(0,0,-2)),true),0,5)==listOf(f(-10)));refuses{edgeBudget(g,0,-1)}
 }
 named("729 budget families against explicit bounded walk enumeration"){family{g->for(limit in 0..3){
  var walks=listOf(0 to BigInteger.ZERO);val best=arrayOfNulls<BigInteger>(3);best[0]=BigInteger.ZERO
  repeat(limit){walks=walks.flatMap{(u,cost)->g.neighbors(u).map{it.to to(cost+it.weight)}};for((u,cost)in walks){val old=best[u];if(old==null||cost<old)best[u]=cost}}
  val exact=arrayOfNulls<BigInteger>(3);for((u,cost)in walks){val old=exact[u];if(old==null||cost<old)exact[u]=cost}
  check(edgeBudget(g,0,limit)==best.map{it?.let{v->Finite(v)}?:Unreachable});check(edgeBudget(g,0,limit,true)==exact.map{it?.let{v->Finite(v)}?:Unreachable})
 }}}
 named("negative DAG distances and cycle direction rejection"){
  val g=Graph(3,listOf(edge(0,1,-5),edge(1,2,2)),true);check(dagDistances(g,0)==listOf(f(0),f(-5),f(-3)))
  refuses{dagDistances(Graph(2),0)};refuses{dagDistances(Graph(2,listOf(Edge(0,1),Edge(1,0)),true),0)}
 }
 named("Floyd exact five cost and outer-k counterexample"){
  check(floydWarshall(Graph(4,listOf(edge(0,1,2),edge(0,2,1),edge(1,3,3),edge(2,3,4))))[0][3]==f(5))
  val d=Array(4){arrayOfNulls<BigInteger>(4)};for(i in 0..3)d[i][i]=BigInteger.ZERO;d[0][2]=BigInteger.ONE;d[2][3]=BigInteger.ONE;d[3][1]=BigInteger.ONE
  for(i in 0..3)for(j in 0..3)for(k in 0..3){val a=d[i][k]?:continue;val b=d[k][j]?:continue;val old=d[i][j];if(old==null||a+b<old)d[i][j]=a+b}
  check(d[0][1]==null);check(floydWarshall(Graph(4,listOf(Edge(0,2),Edge(2,3),Edge(3,1)),true))[0][1]==f(3))
 }
 named("Floyd partial negative-cycle reachability"){
  val r=floydWarshall(Graph(4,listOf(edge(0,1,1),edge(1,1,-1),edge(1,2,3)),true))
  check(r[0][0]==f(0)&&r[0][2]==Unbounded&&r[2][1]==Unreachable&&r[3][3]==f(0))
 }
 named("Johnson potential restoration signs and immutable repeated calls"){
  val g=Graph(3,listOf(edge(0,1,-4),edge(1,2,6),edge(0,2,9)),true);check(johnson(g)[0]==listOf(f(0),f(-4),f(2)));check(johnson(g)==johnson(g));check(johnson(g)==floydWarshall(g))
 }
 named("invalid sources singletons and disconnected identity"){
  check(bellmanFord(Graph(1),0)==listOf(f(0)));refuses{bellmanFord(Graph(1),1)};refuses{dagDistances(Graph(1,directed=true),-1)}
  check(floydWarshall(Graph(2))==listOf(listOf(f(0),Unreachable),listOf(Unreachable,f(0))))
 }
 println("{\"named_Kotlin_conditions\":${names.size},\"names\":["+names.joinToString(","){"\"$it\""}+"]}")
}
